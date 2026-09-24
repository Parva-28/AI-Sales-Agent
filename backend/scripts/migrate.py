"""
Apply Alembic migrations as a deploy step.

Kept out of application startup on purpose. A serverless host starts a process
per cold start, so migrating there means several processes racing the same
upgrade, every request paying for the check, and a failed migration surfacing as
a 500 on a user's request rather than as a failed deploy.

Run it against the DIRECT database URL, not a transaction pooler: a migration
needs session state (locks, temporary objects) that pgBouncer in transaction
mode does not keep between statements.

    cd backend
    DIRECT_DATABASE_URL=postgresql://... .venv/Scripts/python scripts/migrate.py
    .venv/Scripts/python scripts/migrate.py --check    # report only, change nothing
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import inspect, text  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402

from app.config import settings  # noqa: E402
from app.db import ALEMBIC_INI, MIGRATION_URL, _normalize_url  # noqa: E402

# Hosts a local run is allowed to touch without saying so explicitly.
LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")


def _is_local(url: str) -> bool:
    if url.startswith("sqlite"):
        return True
    host = url.split("@")[-1].split("/")[0].split(":")[0].lower()
    return host in LOCAL_HOSTS


def heads() -> list[str]:
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    return list(script.get_heads())


class State(str, Enum):
    """What a database turned out to be. Every one of these needs a different
    response from a deploy, so they must never be collapsed into "not at head"."""

    UNREACHABLE = "unreachable"       # could not connect or authenticate
    FRESH = "fresh"                   # connected; no alembic_version table
    UNSTAMPED = "unstamped"           # connected; the table exists but is empty
    BEHIND = "behind"                 # connected; stamped at an older revision
    AT_HEAD = "at_head"               # connected; nothing to apply
    UNKNOWN_REVISION = "unknown"      # stamped at a revision this build lacks


@dataclass(frozen=True)
class Inspection:
    state: State
    revision: str | None = None
    error: str = ""

    @property
    def reachable(self) -> bool:
        return self.state is not State.UNREACHABLE


async def inspect_database(url: str, target: str) -> Inspection:
    """Work out which of the states above this database is in.

    Connecting and reading the revision are kept apart on purpose. The old
    version wrapped both in one try/except and returned None for either, so a
    database that could not be reached was indistinguishable from an empty one —
    and a deploy gate would read an outage as "migrations pending" and carry on.
    """
    engine = create_async_engine(url)
    try:
        async with engine.connect() as conn:
            # 1. Reachable at all? Anything failing here is a connection,
            #    authentication or network problem, never a schema one.
            await conn.execute(text("SELECT 1"))

            # 2. Does the version table exist? Asked through the inspector so
            #    the answer does not depend on the dialect's error text.
            has_table = await conn.run_sync(
                lambda sync_conn: inspect(sync_conn).has_table("alembic_version"))
            if not has_table:
                return Inspection(State.FRESH)

            revision = (await conn.execute(
                text("SELECT version_num FROM alembic_version"))).scalar()
    except Exception as exc:
        detail = str(exc).splitlines()[0]
        # An error can echo the DSN, so keep only what follows the credentials.
        if "@" in detail:
            detail = detail.split("@")[-1]
        return Inspection(State.UNREACHABLE, error=f"{type(exc).__name__}: {detail[:200]}")
    finally:
        await engine.dispose()

    if not revision:
        return Inspection(State.UNSTAMPED)
    if revision == target:
        return Inspection(State.AT_HEAD, revision)
    if revision not in known_revisions():
        # The database names a migration this build does not carry: an older
        # image deployed over a newer schema. Upgrading from here is not safe.
        return Inspection(State.UNKNOWN_REVISION, revision)
    return Inspection(State.BEHIND, revision)


def known_revisions() -> set[str]:
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    return {rev.revision for rev in script.walk_revisions()}


async def apply(url: str) -> None:
    """Run `upgrade head` over a direct connection.

    Async on purpose: asyncpg is the driver this project already depends on, and
    a synchronous engine would need psycopg2 installed as well — an extra
    dependency in the deployment bundle for no gain. migrations/env.py accepts a
    live connection, which is what run_sync provides.
    """
    from alembic import command
    from alembic.config import Config

    engine = create_async_engine(url)
    try:
        async with engine.begin() as conn:
            def run(sync_conn):
                config = Config(str(ALEMBIC_INI))
                # env.py builds its own engine from the application's
                # DATABASE_URL unless it is handed a connection, so passing one
                # is what keeps this on the direct URL rather than the pooled one.
                config.attributes["connection"] = sync_conn
                command.upgrade(config, "head")

            await conn.run_sync(run)
    finally:
        await engine.dispose()


# Exit codes, so a deploy gate can branch on the outcome:
#   0  nothing to do
#   1  migrations are pending (a normal, expected state)
#   2  something is wrong and no deploy should proceed
EXIT_OK, EXIT_PENDING, EXIT_ERROR = 0, 1, 2

MESSAGES = {
    State.FRESH: ("PENDING", "fresh database — the full migration chain will run"),
    State.UNSTAMPED: ("PENDING", "alembic_version exists but is empty — nothing is recorded"),
    State.BEHIND: ("PENDING", "behind head"),
    State.AT_HEAD: ("OK", "already at head, nothing to apply"),
}


async def run(args) -> int:
    url = _normalize_url(args.url) if args.url else MIGRATION_URL
    shown = url.split("@")[-1] if "@" in url else url  # never print credentials
    print(f"database: ...@{shown}")

    targets = heads()
    if len(targets) != 1:
        print(f"FAIL: the migration graph has {len(targets)} heads: {targets}")
        print("      Merge them before deploying; `upgrade head` cannot resolve a fork.")
        return EXIT_ERROR
    target = targets[0]
    print(f"head:     {target}")

    found = await inspect_database(url, target)

    if found.state is State.UNREACHABLE:
        # The distinction that matters most: an unreachable database is a
        # failure, not a database that happens to need migrating.
        print("current:  UNKNOWN — the database could not be reached")
        print(f"FAIL: cannot connect: {found.error}")
        print("      This is a connectivity, credential or firewall problem, "
              "not a pending migration.")
        return EXIT_ERROR

    if found.state is State.UNKNOWN_REVISION:
        print(f"current:  {found.revision}")
        print(f"FAIL: the database is at '{found.revision}', which this build does not contain.")
        print("      Deploy the version that carries it, or stamp it deliberately.")
        return EXIT_ERROR

    label, explanation = MESSAGES[found.state]
    print(f"current:  {found.revision or '(no revision recorded)'}")
    print(f"{label}: {explanation}")

    if args.check:
        return EXIT_OK if found.state is State.AT_HEAD else EXIT_PENDING
    if found.state is State.AT_HEAD:
        return EXIT_OK

    if settings.db_pooled_connection and not (args.url or settings.direct_database_url):
        print("FAIL: DB_POOLED_CONNECTION is on but DIRECT_DATABASE_URL is unset.")
        print("      Migrating through a transaction pooler is not reliable.")
        return EXIT_ERROR

    # DIRECT_DATABASE_URL wins over DATABASE_URL by design, which means a local
    # run can silently reach a production database. Changing one is a deploy
    # step, so it has to be asked for rather than arrived at.
    if not _is_local(url) and not args.yes:
        print("REFUSED: this is not a local database.")
        print("         Re-run with --yes to migrate it, or pass --url for a local one.")
        return EXIT_ERROR

    await apply(url)
    after = await inspect_database(url, target)
    print(f"applied:  now at {after.revision or '(unknown)'}")
    return EXIT_OK if after.state is State.AT_HEAD else EXIT_ERROR


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report the state and exit")
    parser.add_argument("--url", help="migrate this database instead of DIRECT_DATABASE_URL")
    parser.add_argument("--yes", action="store_true",
                        help="confirm migrating a non-local database")
    return asyncio.run(run(parser.parse_args()))


if __name__ == "__main__":
    raise SystemExit(main())
