"""`migrate.py --check` must say which of several very different things is true.

This exists because of a real defect: the first version wrapped connecting and
reading the revision in one try/except and returned None for either, so a
database that could not be reached looked exactly like an empty one. A deploy
gate reading that would treat an outage — wrong password, firewall, database
asleep — as "migrations pending" and carry on regardless.

So each state is asserted separately, and the exit codes are asserted too,
because a script is only a gate if the thing calling it can branch on the answer.

Nothing here touches a real database: every case is a local SQLite file, except
the unreachable one, which uses a port nothing listens on so it fails fast.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
"""
import asyncio
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from scripts.migrate import (EXIT_ERROR, EXIT_OK, EXIT_PENDING, Inspection, State,
                             heads, inspect_database, known_revisions, run)

HEAD = heads()[0]
# Nothing listens on port 1, so this refuses immediately rather than hanging on
# a DNS lookup the way a made-up hostname would.
UNREACHABLE_URL = "postgresql+asyncpg://user:pass@127.0.0.1:1/nothing"


class StateDetectionTests(unittest.IsolatedAsyncioTestCase):
    """The four states the deploy gate has to tell apart, plus two more."""

    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.path = Path(self._dir.name) / "probe.db"
        self.url = f"sqlite+aiosqlite:///{self.path.as_posix()}"

    def tearDown(self):
        self._dir.cleanup()

    async def stamp(self, revision: str | None, *, make_table: bool = True):
        """Build a SQLite file in a given migration state, without Alembic."""
        engine = create_async_engine(self.url)
        async with engine.begin() as conn:
            await conn.execute(text("CREATE TABLE IF NOT EXISTS marker (id INTEGER)"))
            if make_table:
                await conn.execute(text(
                    "CREATE TABLE IF NOT EXISTS alembic_version (version_num VARCHAR(32) NOT NULL)"))
                if revision:
                    await conn.execute(text("INSERT INTO alembic_version VALUES (:r)"),
                                       {"r": revision})
        await engine.dispose()

    # ── the four required states ─────────────────────────────────────────────

    async def test_an_unreachable_database_is_an_error_not_a_pending_migration(self):
        found = await inspect_database(UNREACHABLE_URL, HEAD)
        self.assertIs(found.state, State.UNREACHABLE)
        self.assertFalse(found.reachable)
        self.assertTrue(found.error, "the reason must be reported")
        # The defect this test exists for: it must not look like an empty database.
        self.assertIsNot(found.state, State.FRESH)
        self.assertIsNone(found.revision)

    async def test_a_fresh_database_has_no_version_table(self):
        await self.stamp(None, make_table=False)
        found = await inspect_database(self.url, HEAD)
        self.assertIs(found.state, State.FRESH)
        self.assertTrue(found.reachable)
        self.assertIsNone(found.revision)

    async def test_a_database_behind_head_reports_where_it_actually_is(self):
        await self.stamp("0001_baseline")
        found = await inspect_database(self.url, HEAD)
        self.assertIs(found.state, State.BEHIND)
        self.assertEqual(found.revision, "0001_baseline")

    async def test_a_database_at_head_is_recognised(self):
        await self.stamp(HEAD)
        found = await inspect_database(self.url, HEAD)
        self.assertIs(found.state, State.AT_HEAD)
        self.assertEqual(found.revision, HEAD)

    # ── two more the split makes visible ─────────────────────────────────────

    async def test_an_empty_version_table_is_not_the_same_as_a_fresh_database(self):
        await self.stamp(None, make_table=True)
        found = await inspect_database(self.url, HEAD)
        self.assertIs(found.state, State.UNSTAMPED)

    async def test_a_revision_this_build_does_not_carry_is_refused(self):
        # An older image deployed over a newer schema: upgrading would be wrong.
        await self.stamp("9999_from_the_future")
        found = await inspect_database(self.url, HEAD)
        self.assertIs(found.state, State.UNKNOWN_REVISION)
        self.assertEqual(found.revision, "9999_from_the_future")

    async def test_every_real_revision_counts_as_known(self):
        self.assertIn(HEAD, known_revisions())
        self.assertIn("0001_baseline", known_revisions())
        self.assertNotIn("9999_from_the_future", known_revisions())

    async def test_the_error_text_never_carries_credentials(self):
        found = await inspect_database(
            "postgresql+asyncpg://sneaky_user:sup3rs3cret@127.0.0.1:1/db", HEAD)
        self.assertIs(found.state, State.UNREACHABLE)
        self.assertNotIn("sup3rs3cret", found.error)
        self.assertNotIn("sneaky_user", found.error)


class CheckExitCodeTests(unittest.IsolatedAsyncioTestCase):
    """What the calling script sees. A gate is only a gate if it can branch."""

    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.path = Path(self._dir.name) / "probe.db"
        self.url = f"sqlite+aiosqlite:///{self.path.as_posix()}"

    def tearDown(self):
        self._dir.cleanup()

    async def check(self, url: str) -> int:
        return await run(Namespace(check=True, url=url, yes=False))

    async def stamp(self, revision):
        engine = create_async_engine(self.url)
        async with engine.begin() as conn:
            await conn.execute(text(
                "CREATE TABLE IF NOT EXISTS alembic_version (version_num VARCHAR(32) NOT NULL)"))
            await conn.execute(text("INSERT INTO alembic_version VALUES (:r)"), {"r": revision})
        await engine.dispose()

    async def test_unreachable_exits_as_an_error_not_as_pending(self):
        code = await self.check(UNREACHABLE_URL)
        self.assertEqual(code, EXIT_ERROR)
        # The whole point: an outage must not be confused with ordinary work.
        self.assertNotEqual(code, EXIT_PENDING)

    async def test_a_fresh_database_exits_pending(self):
        engine = create_async_engine(self.url)
        async with engine.begin() as conn:
            await conn.execute(text("CREATE TABLE marker (id INTEGER)"))
        await engine.dispose()
        self.assertEqual(await self.check(self.url), EXIT_PENDING)

    async def test_a_database_behind_head_exits_pending(self):
        await self.stamp("0001_baseline")
        self.assertEqual(await self.check(self.url), EXIT_PENDING)

    async def test_a_database_at_head_exits_zero(self):
        await self.stamp(HEAD)
        self.assertEqual(await self.check(self.url), EXIT_OK)

    async def test_an_unknown_revision_exits_as_an_error(self):
        await self.stamp("9999_from_the_future")
        self.assertEqual(await self.check(self.url), EXIT_ERROR)

    async def test_a_forked_graph_is_refused_before_anything_is_touched(self):
        with patch("scripts.migrate.heads", return_value=["0012_email_approval", HEAD]):
            self.assertEqual(await self.check(self.url), EXIT_ERROR)

    async def test_check_never_applies_anything(self):
        await self.stamp("0001_baseline")
        with patch("scripts.migrate.apply") as applied:
            self.assertEqual(await self.check(self.url), EXIT_PENDING)
        applied.assert_not_called()
        # And the database is exactly as it was.
        engine = create_async_engine(self.url)
        async with engine.connect() as conn:
            still = (await conn.execute(text("SELECT version_num FROM alembic_version"))).scalar()
        await engine.dispose()
        self.assertEqual(still, "0001_baseline")

    async def test_an_unreachable_database_is_never_migrated(self):
        # Without --check and without --yes: the run must stop at the connection
        # failure, long before the remote-target guard or an upgrade.
        with patch("scripts.migrate.apply") as applied:
            code = await run(Namespace(check=False, url=UNREACHABLE_URL, yes=True))
        self.assertEqual(code, EXIT_ERROR)
        applied.assert_not_called()


class ReportingTests(unittest.IsolatedAsyncioTestCase):
    """The words printed matter: somebody reads them at 3am mid-deploy."""

    async def output_for(self, inspection: Inspection) -> str:
        from contextlib import redirect_stdout
        from io import StringIO

        buffer = StringIO()
        with patch("scripts.migrate.inspect_database", return_value=inspection), \
             redirect_stdout(buffer):
            await run(Namespace(check=True, url="sqlite+aiosqlite:///:memory:", yes=False))
        return buffer.getvalue()

    async def test_an_outage_is_not_described_as_a_pending_migration(self):
        text_out = await self.output_for(
            Inspection(State.UNREACHABLE, error="OSError: connection refused"))
        self.assertIn("could not be reached", text_out)
        self.assertIn("not a pending migration", text_out)
        self.assertNotIn("fresh database", text_out)

    async def test_a_fresh_database_says_so_plainly(self):
        self.assertIn("fresh database", await self.output_for(Inspection(State.FRESH)))

    async def test_being_behind_names_the_revision(self):
        self.assertIn("0001_baseline",
                      await self.output_for(Inspection(State.BEHIND, "0001_baseline")))

    async def test_at_head_says_there_is_nothing_to_do(self):
        self.assertIn("nothing to apply",
                      await self.output_for(Inspection(State.AT_HEAD, HEAD)))


if __name__ == "__main__":
    unittest.main()
