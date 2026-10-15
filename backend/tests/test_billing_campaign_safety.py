"""Offline regressions. Fixtures live only in a temporary SQLite database.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
No calls, payments, AI requests, or changes to the application database occur.
"""
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, patch
from uuid import uuid4

# backend/.env points DATABASE_URL at a real database, and DatabaseTests drops every
# table before each test. The scratch URL below only takes effect if nothing has
# loaded the app's settings yet; a test module that imported app.* first once bound
# the suite to the production database and dropped all of it (25 Sep 2026). So
# refuse to run at all in that order, and check again before every drop.
if "app.config" in sys.modules or "app.db" in sys.modules:
    raise RuntimeError("The app was imported before the test fixtures, so the tests would use the database "
                       "in backend/.env. Put `import test_billing_campaign_safety` above every app import.")

_scratch = tempfile.TemporaryDirectory(prefix="khoj-regressions-")
# The webhook tests sign requests with TWILIO_AUTH_TOKEN and the app verifies against
# it, and valid_signature() refuses an empty token outright. Pin one here or the suite
# is green only on a machine whose .env happens to carry a real Twilio token.
os.environ.update(DATABASE_URL=f"sqlite+aiosqlite:///{Path(_scratch.name).as_posix()}/test.db",
                  DEBUG="false", RUN_SCHEDULER="false", JWT_SECRET="regression-only-" + "x" * 40,
                  TWILIO_AUTH_TOKEN="regression-only-twilio-token",
                  # A developer's .env may carry real SMS and Calendly keys. Tests that
                  # need the booking link turn it on themselves; everything else must
                  # see a server where it is off, or a handoff test becomes a text offer.
                  SMSGATE_ENABLED="false", CALENDLY_TOKEN="", BOOKING_FOLLOWUP_ENABLED="false",
                  SMSGATE_WEBHOOK_SIGNING_KEY="",
                  # Production ships with automatic calls paused; the tests exercise the diallers.
                  AUTOMATIC_CALLS_PAUSED="false",
                  # Migrations run against DIRECT_DATABASE_URL when it is set, whatever
                  # DATABASE_URL says, so a .env carrying the production one must not reach here.
                  DIRECT_DATABASE_URL="",
                  # No test may reach a real AI, voice, email, calling or search service with a
                  # developer's own keys: each test that needs one replaces it.
                  **{f"{name}_API_{suffix}": "" for name in ("GEMINI", "GROQ", "OPENROUTER", "OPENAI", "SARVAM")
                     for suffix in ("KEY", "KEYS")},
                  AI_PROVIDER="auto", AI_MODEL="", AI_PROVIDER_ORDER="", AI_FAST_PROVIDER_ORDER="",
                  OPENROUTER_MODELS="", RESEND_API_KEY="", TWILIO_ACCOUNT_SID="", TWILIO_PHONE_NUMBER="",
                  PLATFORM_CALL_ALLOWLIST="", TAVILY_API_KEY="", HUNTER_API_KEY="", X_BEARER_TOKEN="",
                  SAM_GOV_API_KEY="", REDDIT_CLIENT_ID="", REDDIT_CLIENT_SECRET="")

import httpx
from sqlalchemy import select

from app.config import settings
from app.core.security import start_session
from app.db import Base, SessionLocal, engine, init_db
from app.main import app
from app.models.db_models import AuditLog, BusinessProfile, Call, Campaign, CampaignLead, Lead, Tenant, User
from app.services import campaign_engine as ce
from app.services.timezones import next_monthly_run

# A developer's .env may run work in-process (IN_PROCESS_WORK=true on a local server).
# Tests start that work themselves where they mean to; anywhere else it races them for
# the SQLite file ("database is locked"). Follow RUN_SCHEDULER, as an unset server does.
settings.in_process_work = None

UTC = timezone.utc


class CalendarTests(unittest.TestCase):
    def test_short_month_keeps_original_anchor(self):
        anchor = datetime(2027, 1, 31, 10, tzinfo=UTC)
        feb = next_monthly_run(anchor, anchor, "UTC")
        self.assertEqual(feb, datetime(2027, 2, 28, 10, tzinfo=UTC))
        self.assertEqual(next_monthly_run(feb, anchor, "UTC"), datetime(2027, 3, 31, 10, tzinfo=UTC))

    def test_leap_year_and_year_rollover(self):
        anchor = datetime(2028, 1, 31, 10, tzinfo=UTC)
        self.assertEqual(next_monthly_run(anchor, anchor, "UTC"), datetime(2028, 2, 29, 10, tzinfo=UTC))
        december = datetime(2027, 12, 31, 10, tzinfo=UTC)
        self.assertEqual(next_monthly_run(december, december, "UTC"), datetime(2028, 1, 31, 10, tzinfo=UTC))

    def test_local_time_survives_dst(self):
        anchor = datetime(2027, 2, 20, 15, tzinfo=UTC)  # 10 AM New York
        self.assertEqual(next_monthly_run(anchor, anchor, "America/New_York"),
                         datetime(2027, 3, 20, 14, tzinfo=UTC))

    def test_month_uses_campaign_timezone(self):
        anchor = datetime(2027, 1, 31, 20, tzinfo=UTC)  # February 1 in India
        self.assertEqual(next_monthly_run(anchor, anchor, "Asia/Kolkata"),
                         datetime(2027, 2, 28, 20, tzinfo=UTC))


def assert_scratch_database() -> None:
    """Refuse to go on unless the engine is the temporary SQLite file made above."""
    url = engine.url
    if not (url.drivername.startswith("sqlite") and str(url.database or "").startswith(Path(_scratch.name).as_posix())):
        raise RuntimeError(f"Refusing to drop tables: the test engine points at {url.drivername}://"
                           f"{url.host or url.database}, not the scratch database.")


class DatabaseTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        assert_scratch_database()
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        await init_db()
        self.db = SessionLocal()
        self.tenant = Tenant(name="Regression fixture")
        self.db.add(self.tenant)
        await self.db.flush()
        self.user = User(tenant_id=self.tenant.id, name="Test owner", email="owner@example.invalid",
                         password_hash="unused", role="owner")
        self.campaign = Campaign(tenant_id=self.tenant.id, name="Regression campaign", recurrence="monthly",
                                 start_at=datetime(2027, 1, 31, 10, tzinfo=UTC))
        self.db.add_all([self.user, self.campaign])
        await self.db.commit()
        self.tokens = await start_session(self.db, self.user)
        await self.db.commit()
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test/api/v1",
                                       headers={"Authorization": f"Bearer {self.tokens['token']}"})

    async def asyncTearDown(self):
        await self.client.aclose()
        await self.db.close()
        await engine.dispose()

    async def lead(self, status="new"):
        lead = Lead(tenant_id=self.tenant.id, status=status, phone="+12025550123", dedupe_key=uuid4().hex)
        self.db.add(lead)
        await self.db.flush()
        return lead

    async def response(self, lead, **kw):
        call = Call(tenant_id=lead.tenant_id, lead_id=lead.id, status="completed", channel="phone",
                    transcript=[{"speaker": "prospect", "text": "Please send details to my team."}], **kw)
        self.db.add(call)
        await self.db.flush()
        return call

    async def test_missing_payment_returns_503_and_preserves_plan_quotas_audit(self):
        with patch.object(settings, "stripe_secret_key", ""), patch.object(settings, "manual_billing", False):
            before = (await self.client.get("/billing/subscription")).json()
            for plan in ("starter", "growth", "enterprise"):
                result = await self.client.post("/billing/change-plan", json={"plan": plan})
                self.assertEqual(result.status_code, 503)
            after = (await self.client.get("/billing/subscription")).json()
        self.assertEqual(before, after)
        self.assertEqual((await self.db.execute(select(AuditLog))).scalars().all(), [])

    async def test_invalid_plan_still_rejected(self):
        self.assertEqual((await self.client.post("/billing/change-plan", json={"plan": "trial"})).status_code, 400)

    async def test_configured_checkout_does_not_activate_plan(self):
        provider_response = httpx.Response(200, json={"url": "https://checkout.stripe.com/test-only"})
        with patch.object(settings, "stripe_secret_key", "test-only"), \
                patch("app.routers.billing.httpx.AsyncClient.post", new=AsyncMock(return_value=provider_response)):
            # Use request() so only the provider's post() is replaced.
            result = await self.client.request("POST", "/billing/change-plan", json={"plan": "growth"})
        self.assertEqual(result.status_code, 200)
        self.assertIn("checkoutUrl", result.json())
        await self.db.refresh(self.tenant)
        self.assertEqual(self.tenant.plan, "trial")

    async def test_enrollment_rejects_responded_status_and_history(self):
        contacted, stale, fresh = await self.lead("contacted"), await self.lead(), await self.lead()
        await self.response(stale)  # Still unanalyzed, lead status not updated.
        await self.db.commit()
        result = await self.client.post(f"/campaigns/{self.campaign.id}/leads",
                                        json={"leadIds": [contacted.id, stale.id, fresh.id]})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["added"], 1)
        self.assertEqual(len(result.json()["skipped"]), 2)

    async def test_browser_practice_does_not_block_real_outreach(self):
        lead = await self.lead()
        call = await self.response(lead)
        call.channel = "web"
        await self.db.flush()
        self.assertFalse(await ce.response_blocks_call(self.db, lead))

    async def test_only_original_explicit_callback_is_allowed(self):
        lead = await self.lead("callback")
        when = datetime(2027, 2, 1, 10, tzinfo=UTC)
        call = await self.response(lead, agent_outcome="callback", callback_requested_at=when)
        cl = CampaignLead(tenant_id=self.tenant.id, campaign_id=self.campaign.id, lead_id=lead.id,
                          status="callback_scheduled", callback_at=when, last_call_id=call.id)
        self.assertFalse(await ce.response_blocks_call(self.db, lead, cl))
        self.assertTrue(await ce.response_blocks_call(self.db, lead))
        cl.last_call_id = "different-call"
        self.assertTrue(await ce.response_blocks_call(self.db, lead, cl))
        cl.last_call_id = call.id
        lead.status = "do_not_call"
        self.assertTrue(await ce.response_blocks_call(self.db, lead, cl))

    async def test_repeat_keeps_completed_and_skips_unanalyzed_responses(self):
        now = datetime(2027, 2, 28, 10, tzinfo=UTC)
        self.campaign.status, self.campaign.run_count, self.campaign.next_run_at = "scheduled", 1, now
        rows = []
        for status in ("completed", "unreachable", "failed"):
            lead = await self.lead()
            cl = CampaignLead(tenant_id=self.tenant.id, campaign_id=self.campaign.id, lead_id=lead.id,
                              status=status, attempts=3)
            self.db.add(cl)
            rows.append(cl)
            if status == "failed":
                await self.response(lead)
        await self.db.flush()
        await ce._start_due_campaigns(self.db, now)
        self.assertEqual([cl.status for cl in rows], ["completed", "pending", "skipped"])
        self.assertEqual(rows[0].attempts, 3)
        self.assertEqual(rows[1].attempts, 0)

    async def test_dial_guard_stops_existing_queue_without_analysis(self):
        lead = await self.lead()
        await self.response(lead)
        cl = CampaignLead(tenant_id=self.tenant.id, campaign_id=self.campaign.id, lead_id=lead.id, status="pending")
        self.db.add_all([cl, BusinessProfile(tenant_id=self.tenant.id, validation_status="approved")])
        await self.db.flush()
        with patch.object(ce, "telephony_status", return_value={"ready": True}), \
                patch.object(ce, "create_and_dial", new=AsyncMock()) as dial:
            await ce._process_campaign(self.db, self.campaign, datetime(2027, 2, 1, 10, tzinfo=UTC))
        dial.assert_not_awaited()
        self.assertEqual(cl.status, "skipped")

    async def test_finish_persists_calendar_date_visible_in_api(self):
        await ce._maybe_finish(self.db, self.campaign, datetime(2027, 1, 31, 12, tzinfo=UTC))
        await self.db.commit()
        result = await self.client.get(f"/campaigns/{self.campaign.id}")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(datetime.fromisoformat(result.json()["nextRunAt"]), datetime(2027, 2, 28, 10, tzinfo=UTC))


if __name__ == "__main__":
    unittest.main()
