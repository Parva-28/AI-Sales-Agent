"""The cron triggers that replace the in-process scheduler on a serverless host.

These endpoints are the only unauthenticated-by-session surface in the API, and
they start work that dials prospects and sends email. So most of what is tested
here is refusal: no secret configured, wrong secret, absent secret, unknown job.

The other half is that the trigger is *only* a trigger — it runs the same leased
job the scheduler runs, so two overlapping cron deliveries cannot both do the
work. That is what makes at-least-once cron safe against this design.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
"""
import unittest
from unittest.mock import AsyncMock, patch

import test_billing_campaign_safety as fixtures

from app.config import settings
from app.core.locks import job_lock
from app.routers import cron

SECRET = "cron-secret-for-tests"


class CronAuthTests(fixtures.DatabaseTests):
    """Who may pull the trigger."""

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self._settings = patch.object(settings, "cron_secret", SECRET)
        self._settings.start()
        # The client carries a user's bearer token; the cron endpoints must not
        # care about it either way, so it is overridden per request below.
        self.auth = {"Authorization": f"Bearer {SECRET}"}

    async def asyncTearDown(self):
        self._settings.stop()
        await super().asyncTearDown()

    async def test_the_secret_runs_the_job(self):
        runner = AsyncMock()
        with patch.dict(cron.JOBS, {"delivery": runner}):
            response = await self.client.post("/cron/delivery", headers=self.auth)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["job"], "delivery")
        self.assertTrue(response.json()["ok"])
        runner.assert_awaited_once()

    async def test_a_wrong_secret_is_refused_and_runs_nothing(self):
        runner = AsyncMock()
        with patch.dict(cron.JOBS, {"delivery": runner}):
            response = await self.client.post("/cron/delivery",
                                              headers={"Authorization": "Bearer not-the-secret"})
        self.assertEqual(response.status_code, 401)
        runner.assert_not_awaited()

    async def test_no_credentials_at_all_is_refused(self):
        runner = AsyncMock()
        with patch.dict(cron.JOBS, {"delivery": runner}):
            response = await self.client.post("/cron/delivery", headers={"Authorization": ""})
        self.assertEqual(response.status_code, 401)
        runner.assert_not_awaited()

    async def test_a_users_session_token_does_not_open_the_cron_endpoints(self):
        # The signed-in user's own token is not the cron secret, and holding one
        # must not stand in for the other.
        runner = AsyncMock()
        with patch.dict(cron.JOBS, {"delivery": runner}):
            response = await self.client.post("/cron/delivery")  # the fixture's user token
        self.assertEqual(response.status_code, 401)
        runner.assert_not_awaited()

    async def test_the_endpoints_do_not_exist_when_no_secret_is_configured(self):
        runner = AsyncMock()
        with patch.object(settings, "cron_secret", ""), patch.dict(cron.JOBS, {"delivery": runner}):
            for response in (await self.client.post("/cron/delivery", headers=self.auth),
                             await self.client.get("/cron", headers=self.auth)):
                self.assertEqual(response.status_code, 404)
        runner.assert_not_awaited()

    async def test_an_unknown_job_is_a_404_not_a_500(self):
        response = await self.client.post("/cron/drop-everything", headers=self.auth)
        self.assertEqual(response.status_code, 404)

    async def test_a_secret_in_a_header_or_query_string_also_works(self):
        # Not every scheduler can set an Authorization header.
        with patch.dict(cron.JOBS, {"delivery": AsyncMock()}):
            header = await self.client.post("/cron/delivery",
                                            headers={"Authorization": "", "X-Cron-Secret": SECRET})
            query = await self.client.post(f"/cron/delivery?secret={SECRET}",
                                           headers={"Authorization": ""})
        self.assertEqual((header.status_code, query.status_code), (200, 200))

    async def test_every_scheduled_job_is_reachable_by_name(self):
        listing = (await self.client.get("/cron", headers=self.auth)).json()
        self.assertEqual(set(listing["jobs"]), set(cron.JOBS))
        for name in cron.JOBS:
            with patch.dict(cron.JOBS, {name: AsyncMock()}):
                response = await self.client.post(f"/cron/{name}", headers=self.auth)
            self.assertEqual(response.status_code, 200, name)

    async def test_a_failing_job_reports_500_without_leaking_the_reason(self):
        with patch.dict(cron.JOBS, {"delivery": AsyncMock(side_effect=RuntimeError("asyncpg: host x.y"))}):
            response = await self.client.post("/cron/delivery", headers=self.auth)
        self.assertEqual(response.status_code, 500)
        self.assertNotIn("asyncpg", response.text)


class CronConcurrencyTests(fixtures.DatabaseTests):
    """Cron is at-least-once, so the lease has to be what protects the work."""

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self._settings = patch.object(settings, "cron_secret", SECRET)
        self._settings.start()
        self.auth = {"Authorization": f"Bearer {SECRET}"}

    async def asyncTearDown(self):
        self._settings.stop()
        await super().asyncTearDown()

    async def test_an_overlapping_delivery_does_not_run_the_job_twice(self):
        # Hold the lease the delivery job takes, exactly as a still-running
        # invocation on another instance would.
        ran = AsyncMock()
        async with job_lock("delivery_tick", 300) as held:
            self.assertTrue(held)
            with patch("app.services.delivery.tick", new=ran):
                response = await self.client.post("/cron/delivery", headers=self.auth)
        self.assertEqual(response.status_code, 200)
        # Answered 200 — a skipped tick is normal and must not make cron retry —
        # but the work itself did not happen a second time.
        ran.assert_not_awaited()

    async def test_the_job_runs_once_the_lease_is_free_again(self):
        ran = AsyncMock()
        with patch("app.services.delivery.tick", new=ran):
            response = await self.client.post("/cron/delivery", headers=self.auth)
        self.assertEqual(response.status_code, 200)
        ran.assert_awaited_once()

    async def test_the_trigger_calls_the_same_function_the_scheduler_calls(self):
        # If these ever diverge there would be two code paths able to dial a
        # prospect, which is the failure this whole design exists to prevent.
        from app.services import scheduler

        self.assertEqual(cron.JOBS["campaign"], scheduler.campaign_tick)
        self.assertEqual(cron.JOBS["delivery"], scheduler.delivery_tick)
        self.assertEqual(cron.JOBS["email-outbox"], scheduler.email_outbox_tick)
        self.assertEqual(cron.JOBS["recovery"], scheduler.recovery_tick)


if __name__ == "__main__":
    unittest.main()
