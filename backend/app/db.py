"""
Async SQLAlchemy engine/session setup. Works with SQLite (local dev) and
PostgreSQL (production) — the dialect comes from DATABASE_URL.
"""

import logging
import time
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

from sqlalchemy import Connection, event, exc, inspect, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

logger = logging.getLogger(__name__)

ALEMBIC_INI = Path(__file__).resolve().parent.parent / "alembic.ini"
# The revision describing the schema as it stood when migrations were introduced.
BASELINE_REVISION = "0001_baseline"


def _normalize_url(url: str) -> str:
    # Managed Postgres hosts hand out postgres:// or postgresql:// URLs;
    # SQLAlchemy's async engine needs the asyncpg driver spelled out.
    if url.startswith("postgres://"):
        return "postgresql+asyncpg://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+asyncpg://" + url[len("postgresql://"):]
    return url


DATABASE_URL = _normalize_url(settings.database_url)
IS_SQLITE = DATABASE_URL.startswith("sqlite")
# Alembic needs a direct connection: a transaction-mode pooler cannot hold the
# session state a migration runs in.
MIGRATION_URL = _normalize_url(settings.direct_database_url or settings.database_url)


def _engine_kwargs() -> dict[str, Any]:
    """Pool settings for the host this process is running on.

    An always-on server wants a warm pool. A serverless instance wants the
    smallest pool it can get: every concurrent invocation is its own process
    holding its own connections, and a Postgres connection limit is reached far
    sooner that way than by traffic.
    """
    if IS_SQLITE:
        # SQLite has one write lock for the whole file, and a live call's turn holds it while the
        # model writes (up to 8 s, routers/voice_relay.py). Another write waits for that instead
        # of failing after the default 5 s.
        return {"connect_args": {"check_same_thread": False, "timeout": 15}}

    kwargs: dict[str, Any] = {
        # No ping before every checkout: to a distant database it is a whole extra
        # round trip on every request. A connection idle long enough to have been
        # cut is replaced on checkout instead (_replace_idle, below).
        "pool_pre_ping": False,
        "pool_size": max(1, settings.db_pool_size),
        "max_overflow": max(0, settings.db_max_overflow),
        # Opening a connection to a distant database costs about three seconds,
        # and a Twilio webhook has about five. Recycling every five minutes put
        # that cost inside live calls, so connections now live for half an hour
        # and the most recently used one is handed out first: the warm
        # connections stay warm and only idle ones age out.
        "pool_recycle": 1800,
        "pool_use_lifo": True,
    }
    # Supabase's transaction pooler listens on 6543; treat it as pooled even when
    # DB_POOLED_CONNECTION was not set, or every second query fails.
    if settings.db_pooled_connection or ":6543/" in DATABASE_URL:
        # pgBouncer in transaction mode hands each transaction a different
        # backend, so a prepared statement cached by asyncpg may not exist on
        # the next one. Turning the cache off is the documented fix.
        kwargs["connect_args"] = {"statement_cache_size": 0,
                                  "prepared_statement_cache_size": 0}
    return kwargs


engine = create_async_engine(DATABASE_URL, echo=False, **_engine_kwargs())

# The load balancer in front of a hosted Postgres (AWS: 350 s) silently drops a TCP
# connection left idle, and the next query on it fails. Rather than ping before every
# checkout, which costs a round trip on every request, a connection that sat unused
# longer than this is swapped for a fresh one when it is next taken out.
IDLE_REPLACE_SECONDS = 240


def _replace_idle(_dbapi_conn: Any, record: Any, _proxy: Any) -> None:
    idle_since = record.info.pop("idle_since", None)
    if idle_since is not None and time.monotonic() - idle_since > IDLE_REPLACE_SECONDS:
        # The pool discards this connection and hands out a new one.
        raise exc.DisconnectionError("connection idle past the load balancer's timeout")


def _mark_idle(_dbapi_conn: Any, record: Any) -> None:
    record.info["idle_since"] = time.monotonic()


if not IS_SQLITE:
    event.listen(engine.sync_engine, "checkout", _replace_idle)
    event.listen(engine.sync_engine, "checkin", _mark_idle)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session


def _alembic_config(connection: Connection):
    """Alembic configured to reuse an already-open connection (see migrations/env.py)."""
    from alembic.config import Config

    config = Config(str(ALEMBIC_INI))
    config.attributes["connection"] = connection
    return config


def _apply_migrations(connection: Connection) -> None:
    from alembic import command
    from alembic.util.exc import CommandError

    from app.models import db_models  # noqa: F401  — every table must be on Base.metadata

    tables = set(inspect(connection).get_table_names())
    config = _alembic_config(connection)
    if "tenants" not in tables:
        # Empty database (a new deployment, or a test that dropped every table):
        # migrations build the whole schema. A version left behind by the dropped
        # tables would otherwise make Alembic believe the work was already done.
        if "alembic_version" in tables:
            connection.execute(text("DELETE FROM alembic_version"))
        command.upgrade(config, "head")
        return
    if "alembic_version" not in tables:
        # Built by a release that used create_all(). Record where it actually
        # stands before upgrading: a database already holding every current table
        # must not be sent through migrations that would re-create them.
        target = "head" if set(Base.metadata.tables) <= tables else BASELINE_REVISION
        logger.info("Existing database has no migration history — stamping %s", target)
        command.stamp(config, target)
    try:
        command.upgrade(config, "head")
    except CommandError as exc:
        if "Can't locate revision" not in str(exc):
            raise
        # The database names a migration this build does not carry: usually an
        # older image deployed over a newer schema, or a revision that was
        # rewritten after it had already been applied somewhere.
        recorded = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
        raise RuntimeError(
            f"The database is recorded at migration '{recorded}', which is not in this build. "
            f"Deploy the version that contains it, or, if you are certain the schema matches, "
            f"run: alembic stamp <the revision this build should be at>."
        ) from exc


async def init_db() -> None:
    """Bring the database up to the newest migration.

    Schema changes live in backend/migrations, never in create_all(), so a column
    added to an existing table actually reaches a database that already has data.
    """
    # Import models so every table is registered on Base.metadata for autogenerate.
    from app.models import db_models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(_apply_migrations)


async def database_status() -> dict[str, Any]:
    """Whether the database answers, and which migration it is on.

    The error is reported as its exception type only: the message can contain
    the connection string, which must never reach an unauthenticated response.
    """
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            revision = (await conn.execute(text("SELECT version_num FROM alembic_version"))).scalar()
        return {"ok": True, "dialect": engine.dialect.name, "schemaRevision": revision}
    except Exception as exc:
        logger.exception("Database health check failed")
        return {"ok": False, "dialect": engine.dialect.name, "error": type(exc).__name__}
