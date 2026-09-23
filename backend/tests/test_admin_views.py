"""The admin views the brief asks for: users, lead quality, voice agents, settings.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
"""
import unittest
from datetime import timedelta

import httpx
import test_billing_campaign_safety as fixtures

from app.core.security import start_session
from app.main import app
from app.models.db_models import Call, Lead, User, utcnow


class AdminViewTests(unittest.IsolatedAsyncioTestCase):
    lead = fixtures.DatabaseTests.lead

    async def asyncSetUp(self):
        await fixtures.DatabaseTests.asyncSetUp(self)
        self.admin = User(tenant_id=self.tenant.id, name="Platform admin", email="admin@example.invalid",
                          password_hash="unused", role="platform_admin")
        self.db.add(self.admin)
        await self.db.commit()
        tokens = await start_session(self.db, self.admin)
        await self.db.commit()
        self.as_admin = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test/api/v1",
                                          headers={"Authorization": f"Bearer {tokens['token']}"})

    async def asyncTearDown(self):
        await self.as_admin.aclose()
        await fixtures.DatabaseTests.asyncTearDown(self)

    async def test_the_views_are_for_platform_admins_only(self):
        for path in ("/admin/users", "/admin/lead-quality", "/admin/voice-agents", "/admin/settings"):
            self.assertEqual((await self.client.get(path)).status_code, 403, path)

    async def test_a_suspended_user_is_locked_out_at_once(self):
        response = await self.as_admin.patch(f"/admin/users/{self.user.id}", json={"isActive": False})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertFalse(response.json()["isActive"])
        self.assertEqual((await self.client.get("/auth/me")).status_code, 401, "their session no longer works")

    async def test_an_admin_cannot_be_suspended_from_here(self):
        response = await self.as_admin.patch(f"/admin/users/{self.admin.id}", json={"isActive": False})
        self.assertEqual(response.status_code, 400)

    async def test_lead_quality_flags_a_source_full_of_stale_uncontactable_leads(self):
        for _ in range(6):
            lead = await self.lead()
            lead.origin, lead.source_platform, lead.fit_total = "discovered", "Freelancer.com", 20
            lead.phone, lead.source_posted_at = None, utcnow() - timedelta(days=90)
        await self.db.commit()
        body = (await self.as_admin.get("/admin/lead-quality")).json()
        freelancer = next(s for s in body["sources"] if s["source"] == "Freelancer.com")
        self.assertEqual(freelancer["stalePct"], 100)
        self.assertIn("mostly older than 30 days", freelancer["flags"])
        self.assertIn("low fit scores", freelancer["flags"])
        self.assertIn("almost no contact details", freelancer["flags"])

    async def test_each_campaign_agent_reports_how_its_calls_went(self):
        lead = await self.lead()
        for status, outcome in (("completed", "handoff"), ("no_answer", None)):
            self.db.add(Call(tenant_id=self.tenant.id, lead_id=lead.id, campaign_id=self.campaign.id,
                             channel="phone", status=status, agent_outcome=outcome, duration_seconds=60))
        await self.db.commit()
        agent = next(a for a in (await self.as_admin.get("/admin/voice-agents")).json()
                     if a["campaignId"] == self.campaign.id)
        self.assertEqual((agent["calls"], agent["connected"], agent["handoffs"]), (2, 1, 1))
        self.assertEqual(agent["connectRatePct"], 50)

    async def test_settings_are_shown_not_editable(self):
        body = (await self.as_admin.get("/admin/settings")).json()
        self.assertIn("integrations", body)
        self.assertEqual((await self.as_admin.put("/admin/settings", json={})).status_code, 405)


if __name__ == "__main__":
    unittest.main()
