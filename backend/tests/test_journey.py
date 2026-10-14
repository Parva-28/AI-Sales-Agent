"""The dashboard's journey tracker.

Each stage is lit only by the workspace's own data, and when AI calling cannot
start yet the endpoint says why, so the dashboard points at what unlocks it.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -p test_journey.py -v
"""
import unittest
from unittest.mock import patch

import test_billing_campaign_safety as fixtures

from app.models.db_models import BusinessProfile, Call, Lead, Tenant

READY = {"ready": True, "reason": "", "mode": "platform", "limitations": []}
NOT_READY = {"ready": False, "reason": "No phone number", "mode": "platform", "limitations": []}


class JourneyTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown
    lead = fixtures.DatabaseTests.lead

    async def journey(self, telephony=READY) -> dict:
        with patch("app.services.telephony.telephony_status", return_value=telephony):
            response = await self.client.get("/analytics/journey")
        self.assertEqual(response.status_code, 200)
        return response.json()

    async def approve(self, status="approved"):
        self.tenant.calling_enabled = True
        self.db.add(BusinessProfile(tenant_id=self.tenant.id, validation_status=status))
        await self.db.commit()

    def stages(self, body: dict) -> dict:
        return {s["key"]: (s["done"], s["count"]) for s in body["stages"]}

    async def test_a_new_workspace_has_done_nothing_yet(self):
        await self.approve()
        body = await self.journey()
        self.assertEqual([s["key"] for s in body["stages"]],
                         ["find", "check", "practise", "call", "review", "follow_up"])
        self.assertFalse(any(s["done"] for s in body["stages"]))
        self.assertIsNone(body["callBlocker"])

    async def test_each_stage_is_lit_by_real_activity(self):
        await self.approve()
        await self.lead("new")
        reviewed = await self.lead("reviewed")
        interested = await self.lead("interested")
        self.db.add_all([
            Call(tenant_id=self.tenant.id, lead_id=reviewed.id, channel="web", status="completed"),
            # A phone call nobody talked on is a call, but not a conversation to review.
            Call(tenant_id=self.tenant.id, lead_id=reviewed.id, channel="phone", status="no_answer"),
            Call(tenant_id=self.tenant.id, lead_id=interested.id, channel="phone", status="completed",
                 analyzed=True, sentiment="positive", interest_level="hot"),
        ])
        await self.db.commit()
        stages = self.stages(await self.journey())
        self.assertEqual(stages["find"], (True, 3))
        self.assertEqual(stages["check"], (True, 2), "only leads past 'new' were checked")
        self.assertEqual(stages["practise"], (True, 1))
        self.assertEqual(stages["call"], (True, 2))
        self.assertEqual(stages["review"], (True, 1))
        self.assertEqual(stages["follow_up"], (True, 1))

    async def test_a_practice_call_is_not_a_real_call(self):
        await self.approve()
        lead = await self.lead()
        self.db.add(Call(tenant_id=self.tenant.id, lead_id=lead.id, channel="web", status="completed",
                         analyzed=True, sentiment="positive"))
        await self.db.commit()
        stages = self.stages(await self.journey())
        self.assertEqual(stages["practise"], (True, 1))
        self.assertEqual(stages["call"], (False, 0))
        self.assertEqual(stages["review"], (False, 0))

    async def test_says_why_calling_cannot_start(self):
        self.tenant.calling_enabled = False
        await self.db.commit()
        self.assertEqual((await self.journey())["callBlocker"], "plan")

        await self.approve("needs_review")
        self.assertEqual((await self.journey())["callBlocker"], "review")

    async def test_rejected_details_block_calling(self):
        await self.approve("rejected")
        self.assertEqual((await self.journey())["callBlocker"], "rejected")

    async def test_no_phone_line_blocks_calling(self):
        await self.approve()
        self.assertEqual((await self.journey(NOT_READY))["callBlocker"], "telephony")

    async def test_another_workspace_is_not_counted(self):
        await self.approve()
        other = Tenant(name="Someone else")
        self.db.add(other)
        await self.db.flush()
        self.db.add(Lead(tenant_id=other.id, status="interested", dedupe_key="other-1"))
        await self.db.commit()
        stages = self.stages(await self.journey())
        self.assertEqual(stages["find"], (False, 0))
        self.assertEqual(stages["follow_up"], (False, 0))


if __name__ == "__main__":
    unittest.main()
