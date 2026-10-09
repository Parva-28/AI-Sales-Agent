"""Journey steps 6 and 8: an edited offering is judged again, and every plan
discovers continuously on a schedule the customer can see.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
"""
import unittest
from datetime import timedelta
from unittest.mock import AsyncMock, patch

from sqlalchemy import select

import test_billing_campaign_safety as fixtures

from app.models.db_models import BusinessProfile, DiscoveryRun, Tenant, utcnow
from app.services import scheduler

VERDICT = "app.services.business_analyzer.gemini_service.generate_object"
CONFIGURED = "app.routers.business.gemini_service.is_configured"


class OfferingRevalidationTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    async def profile(self, status="approved", reviewed_by="AI"):
        profile = BusinessProfile(tenant_id=self.tenant.id, company_name="Acme", description="SharePoint consulting",
                                  validation_status=status, reviewed_by=reviewed_by, analyzed_at=utcnow())
        self.db.add(profile)
        await self.db.commit()
        return profile

    async def edit(self, **body):
        response = await self.client.put("/business/profile", json=body)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    async def test_an_edited_offering_the_ai_finds_unsuitable_loses_its_approval(self):
        await self.profile()
        verdict = {"suitability": {"verdict": "unsuitable", "confidence": 0.95, "reason": "Online gambling."}}
        with patch(CONFIGURED, return_value=True), patch(VERDICT, new=AsyncMock(return_value=verdict)):
            body = await self.edit(description="Online casino promotions")
        self.assertEqual((body["validationStatus"], body["validationReason"]), ("rejected", "Online gambling."))

    async def test_without_an_ai_provider_the_edit_goes_to_an_administrator(self):
        await self.profile()
        with patch(CONFIGURED, return_value=False):
            body = await self.edit(services=[{"name": "Crypto signals", "description": "", "keywords": []}])
        self.assertEqual(body["validationStatus"], "needs_review")

    async def test_the_ai_never_overturns_an_administrators_rejection(self):
        await self.profile(status="rejected", reviewed_by="admin@example.invalid")
        verdict = {"suitability": {"verdict": "suitable", "confidence": 0.9, "reason": "Clear B2B consulting."}}
        with patch(CONFIGURED, return_value=True), patch(VERDICT, new=AsyncMock(return_value=verdict)):
            body = await self.edit(description="Plain SharePoint consulting")
        self.assertEqual(body["validationStatus"], "needs_review")

    async def test_editing_targeting_alone_keeps_the_verdict(self):
        await self.profile()
        judge = AsyncMock()
        with patch(CONFIGURED, return_value=True), patch(VERDICT, new=judge):
            body = await self.edit(searchQueries=["need SharePoint partner"], description="SharePoint consulting")
        self.assertEqual(body["validationStatus"], "approved")
        judge.assert_not_awaited()


class ContinuousDiscoveryTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    async def ready(self, last_run_hours_ago=None):
        self.db.add(BusinessProfile(tenant_id=self.tenant.id, company_name="Acme", validation_status="approved",
                                    analyzed_at=utcnow()))
        if last_run_hours_ago is not None:
            self.db.add(DiscoveryRun(tenant_id=self.tenant.id, trigger="manual", status="completed",
                                     criteria={"minFit": 60, "locations": ["Gujarat"]}, sources=["reddit"],
                                     started_at=utcnow() - timedelta(hours=last_run_hours_ago)))
        await self.db.commit()

    async def scheduled_runs(self):
        # The sweep creates the runs and queues them; a worker executes them on
        # its own tick, so nothing needs stubbing out to keep this side-effect
        # free any more.
        await scheduler.scheduled_discovery()
        return (await self.db.execute(select(DiscoveryRun).where(DiscoveryRun.trigger == "scheduled"))).scalars().all()

    async def opt_in(self):
        self.tenant.continuous_discovery = True
        await self.db.commit()

    async def test_a_new_workspace_searches_only_when_asked(self):
        """Leads are searched for when someone presses Run discovery, not on their own (9 Oct 2026)."""
        self.assertFalse((await self.db.get(Tenant, self.tenant.id)).continuous_discovery)
        await self.ready()
        self.assertEqual(await self.scheduled_runs(), [])
        schedule = (await self.client.get("/discovery/schedule")).json()
        self.assertEqual((schedule["enabled"], schedule["nextRunAt"]), (False, None))

    async def test_a_workspace_that_switches_rescans_on_gets_them(self):
        await self.opt_in()
        await self.ready()
        schedule = (await self.client.get("/discovery/schedule")).json()
        self.assertEqual((schedule["enabled"], schedule["intervalHours"], schedule["pausedReason"]), (True, 24, None))
        self.assertIsNotNone(schedule["nextRunAt"])

    async def test_the_trial_rescans_daily_with_the_customers_last_criteria(self):
        await self.opt_in()
        await self.ready(last_run_hours_ago=23)
        self.assertEqual(await self.scheduled_runs(), [])
        await self.db.execute(DiscoveryRun.__table__.update().values(started_at=utcnow() - timedelta(hours=25)))
        await self.db.commit()
        [run] = await self.scheduled_runs()
        self.assertEqual((run.criteria["locations"], run.sources), (["Gujarat"], ["reddit"]))

    async def test_the_schedule_says_why_it_is_paused(self):
        await self.opt_in()
        schedule = (await self.client.get("/discovery/schedule")).json()
        self.assertEqual((schedule["pausedReason"], schedule["nextRunAt"]), ("Finish your business profile first.", None))


if __name__ == "__main__":
    unittest.main()
