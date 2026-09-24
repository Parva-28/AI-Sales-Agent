"""The Call outcomes log: one verdict per AI call, with the meeting, callback or next
retry time, and a meeting time agreed on the call is kept.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
"""
import unittest
from datetime import timedelta

from sqlalchemy import select

import test_billing_campaign_safety as fixtures

from app.models.db_models import Call, CampaignLead, Lead, Notification, utcnow
from app.services.call_analysis import apply_agent_intent


class CallOutcomeTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    async def call(self, **kw) -> Call:
        lead = Lead(tenant_id=self.tenant.id, origin="manual", dedupe_key=f"k{utcnow().timestamp()}{len(kw)}{id(kw)}",
                    prospect_name="Asha", company_name="Acme", phone="+919800000000", requirement_text="needs SharePoint",
                    source_platform="Manual")
        self.db.add(lead)
        await self.db.flush()
        call = Call(tenant_id=self.tenant.id, lead_id=lead.id, **{"status": "completed", **kw})
        self.db.add(call)
        await self.db.flush()
        return call

    async def outcomes(self, verdict=None):
        r = await self.client.get("/calls/outcomes", params={"verdict": verdict} if verdict else None)
        self.assertEqual(r.status_code, 200)
        return r.json()

    async def test_each_call_gets_one_verdict(self):
        meeting_at = utcnow() + timedelta(days=3)
        retry_at = utcnow() + timedelta(hours=2)
        await self.call(agent_outcome="interested", meeting_at=meeting_at, interest_level="hot")
        await self.call(agent_outcome="interested", interest_level="hot")
        await self.call(agent_outcome="callback", callback_requested_at=utcnow() + timedelta(days=1))
        await self.call(status="no_answer", outcome_class="no_answer", next_retry_at=retry_at, attempt_number=1)
        await self.call(agent_outcome="not_interested", interest_level="not_interested", objections=["Already has a vendor"])
        await self.call(status="in_progress")
        await self.call(status="completed", interest_level="warm", analyzed=True)
        await self.db.commit()

        data = await self.outcomes()
        self.assertEqual(data["counts"], {"meeting": 1, "interested": 1, "callback": 1, "missed": 1,
                                          "not_qualified": 1, "talked": 1, "in_progress": 1})
        missed = (await self.outcomes("missed"))["items"][0]
        self.assertIsNotNone(missed["nextTryAt"])
        self.assertEqual(missed["attempt"], 1)
        meeting = (await self.outcomes("meeting"))["items"][0]
        self.assertTrue(meeting["meetingAt"].startswith(meeting_at.date().isoformat()))
        rejected = (await self.outcomes("not_qualified"))["items"][0]
        self.assertIn("Already has a vendor", rejected["reason"])

    async def test_a_campaign_retry_comes_from_the_enrolment(self):
        call = await self.call(status="busy", outcome_class="busy", campaign_id=self.campaign.id)
        lead_id = call.lead_id
        enrolment = CampaignLead(tenant_id=self.tenant.id, campaign_id=self.campaign.id, lead_id=lead_id,
                                 status="busy", attempts=2, next_attempt_at=utcnow() + timedelta(hours=1),
                                 last_call_id=call.id)
        self.db.add(enrolment)
        await self.db.flush()
        call.campaign_lead_id = enrolment.id
        await self.db.commit()
        item = (await self.outcomes("missed"))["items"][0]
        self.assertEqual((item["attempt"], item["maxAttempts"]), (2, self.campaign.max_attempts))
        self.assertIsNotNone(item["nextTryAt"])

    async def test_a_meeting_agreed_on_the_call_is_kept_and_announced(self):
        call = await self.call(status="in_progress")
        when = utcnow() + timedelta(days=2)
        await apply_agent_intent(self.db, call, "interested", None, when)
        await self.db.commit()
        await self.db.refresh(call)
        self.assertEqual(call.meeting_at.replace(microsecond=0), when.replace(microsecond=0))
        note = (await self.db.execute(select(Notification).where(Notification.type == "meeting.booked"))).scalars().first()
        self.assertIsNotNone(note)

    async def test_a_callback_is_not_mistaken_for_a_meeting(self):
        call = await self.call(status="in_progress")
        await apply_agent_intent(self.db, call, "callback", utcnow() + timedelta(days=1), utcnow() + timedelta(days=2))
        await self.db.commit()
        await self.db.refresh(call)
        self.assertIsNone(call.meeting_at)
        self.assertIsNotNone(call.callback_requested_at)
