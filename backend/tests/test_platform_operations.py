"""Schema migrations, background-job leases and the operational health check.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
Everything runs against the temporary SQLite database created by the fixtures.
"""
import unittest
from datetime import timedelta
from unittest.mock import AsyncMock, patch

import test_billing_campaign_safety as fixtures
from sqlalchemy import select, text

from app.core import locks
from app.db import BASELINE_REVISION, SessionLocal, engine, init_db
from app.models.db_models import JobLock, utcnow
from app.services import scheduler


class MigrationTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    async def revision(self) -> str | None:
        async with engine.connect() as conn:
            return (await conn.execute(text("SELECT version_num FROM alembic_version"))).scalar()

    async def test_startup_records_the_newest_revision(self):
        head = await self.revision()
        self.assertIsNotNone(head)
        self.assertNotEqual(head, BASELINE_REVISION, "head should be past the baseline once a change is added")

    async def test_tables_added_after_the_baseline_exist(self):
        # job_locks arrived in a migration, not in create_all — proof the upgrade ran.
        async with engine.connect() as conn:
            await conn.execute(select(JobLock).limit(1))

    async def test_database_from_before_migrations_is_stamped_not_rebuilt(self):
        """A database built by the old create_all() keeps its rows and gains the history."""
        async with engine.begin() as conn:
            await conn.execute(text("DROP TABLE alembic_version"))
        tenant_count = await self.count_tenants()
        await init_db()
        self.assertEqual(await self.revision(), await self.head_of_repo())
        self.assertEqual(await self.count_tenants(), tenant_count, "existing rows must survive the upgrade")

    async def test_older_database_missing_new_tables_is_upgraded(self):
        """The real upgrade path: a create_all() database from before migrations existed.

        Every table added after the baseline is removed, which is what such a
        database actually looks like, and startup must add them back.
        """
        added_since_baseline = await self.tables_added_after_baseline()
        self.assertTrue(added_since_baseline, "this test only means something once a table has been added")
        async with engine.begin() as conn:
            await conn.execute(text("DROP TABLE alembic_version"))
            for table in added_since_baseline:
                await conn.execute(text(f"DROP TABLE {table}"))
        tenant_count = await self.count_tenants()
        await init_db()
        self.assertEqual(await self.revision(), await self.head_of_repo())
        self.assertEqual(await self.count_tenants(), tenant_count, "existing rows must survive the upgrade")
        async with engine.connect() as conn:
            for table in added_since_baseline:
                await conn.execute(text(f"SELECT 1 FROM {table}"))  # Re-created by the migrations.

    async def tables_added_after_baseline(self) -> list[str]:
        """Model tables that the baseline migration does not create."""
        import re
        from pathlib import Path

        from app.db import ALEMBIC_INI, Base

        versions = ALEMBIC_INI.parent / "migrations" / "versions"
        baseline = next(f for f in versions.glob("*.py") if BASELINE_REVISION in f.read_text(encoding="utf-8").split("down_revision")[0])
        in_baseline = set(re.findall(r"op\.create_table\(.(\w+).", baseline.read_text(encoding="utf-8")))
        return sorted(set(Base.metadata.tables) - in_baseline)

    async def count_tenants(self) -> int:
        async with engine.connect() as conn:
            return (await conn.execute(text("SELECT COUNT(*) FROM tenants"))).scalar()

    async def head_of_repo(self) -> str:
        from alembic.config import Config
        from alembic.script import ScriptDirectory

        from app.db import ALEMBIC_INI

        return ScriptDirectory.from_config(Config(str(ALEMBIC_INI))).get_current_head()


class JobLockTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    async def test_second_instance_cannot_hold_the_same_lease(self):
        async with locks.job_lock("campaign_tick", 300) as first:
            self.assertTrue(first)
            async with locks.job_lock("campaign_tick", 300) as second:
                self.assertFalse(second, "a held lease must not be handed out twice")

    async def test_lease_is_released_when_the_job_finishes(self):
        async with locks.job_lock("campaign_tick", 300) as held:
            self.assertTrue(held)
        async with locks.job_lock("campaign_tick", 300) as after:
            self.assertTrue(after, "the next tick must be able to run")

    async def test_crashed_holder_does_not_block_the_job_forever(self):
        async with SessionLocal() as db:
            db.add(JobLock(name="campaign_tick", holder="dead-instance:1:abcdef",
                           acquired_at=utcnow() - timedelta(hours=2), expires_at=utcnow() - timedelta(seconds=1)))
            await db.commit()
        async with locks.job_lock("campaign_tick", 300) as held:
            self.assertTrue(held, "an expired lease must be reclaimed")
            async with SessionLocal() as db:
                self.assertEqual((await db.get(JobLock, "campaign_tick")).holder, locks.HOLDER)

    async def test_a_failing_job_still_frees_its_lease(self):
        with self.assertRaises(RuntimeError):
            async with locks.job_lock("campaign_tick", 300):
                raise RuntimeError("job blew up")
        async with locks.job_lock("campaign_tick", 300) as after:
            self.assertTrue(after)

    async def test_different_jobs_do_not_block_each_other(self):
        async with locks.job_lock("campaign_tick", 300) as campaign:
            async with locks.job_lock("discovery_tick", 300) as discovery:
                self.assertTrue(campaign and discovery)

    async def test_scheduler_skips_the_tick_another_instance_is_running(self):
        job = AsyncMock()
        async with locks.job_lock("campaign_tick", 300):
            await scheduler.locked("campaign_tick", 300, job)
        job.assert_not_awaited()
        await scheduler.locked("campaign_tick", 300, job)
        job.assert_awaited_once()

    async def test_campaign_engine_only_runs_under_its_lease(self):
        with patch("app.services.campaign_engine.tick", new=AsyncMock()) as engine_tick:
            async with locks.job_lock("campaign_tick", 300):
                await scheduler.campaign_tick()
            engine_tick.assert_not_awaited()
            await scheduler.campaign_tick()
            engine_tick.assert_awaited_once()


class HealthTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    async def test_health_reports_the_live_schema_revision(self):
        result = await self.client.get("/health")
        self.assertEqual(result.status_code, 200)
        body = result.json()
        self.assertEqual(body["status"], "healthy")
        self.assertTrue(body["database"]["ok"])
        self.assertIsNotNone(body["database"]["schemaRevision"])

    async def test_unreachable_database_fails_the_health_check(self):
        with patch("app.main.database_status", new=AsyncMock(
                return_value={"ok": False, "dialect": "postgresql", "error": "OperationalError"})):
            result = await self.client.get("/health")
        self.assertEqual(result.status_code, 503, "the host must take a broken instance out of rotation")
        self.assertEqual(result.json()["status"], "degraded")

    async def test_health_never_leaks_the_connection_string(self):
        from app.db import database_status

        with patch("sqlalchemy.ext.asyncio.AsyncEngine.connect",
                   side_effect=RuntimeError("password=hunter2 host=db.internal")):
            status = await database_status()
        self.assertFalse(status["ok"])
        self.assertEqual(status["error"], "RuntimeError")
        self.assertNotIn("hunter2", str(status))


if __name__ == "__main__":
    unittest.main()
