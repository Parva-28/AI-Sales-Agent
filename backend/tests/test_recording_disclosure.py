"""The agent may only say a call is recorded when it really is.

Found on the first live phone call (19 Sep 2026): the agent told a real person
"I'll be recording this call for quality purposes" while recording was disabled,
because a Twilio trial account refuses the Record parameter. Claiming a call is
recorded when it is not is a false statement to the prospect, and the disclosure
is a legal requirement in many places — so it must track reality.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
"""
import unittest
from unittest.mock import AsyncMock, patch

import test_billing_campaign_safety as fixtures

from app.models.db_models import Call
from app.services import telephony, voice_agent


class RecordingDisclosureTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    def setUp(self):
        telephony._trial_limited = False

    def tearDown(self):
        telephony._trial_limited = False

    def call(self, channel: str) -> Call:
        return Call(tenant_id=self.tenant.id, channel=channel, direction="outbound",
                    status="in_progress", to_number="+12025550123")

    def test_a_paid_phone_call_is_recorded(self):
        self.assertTrue(voice_agent.call_is_recorded(self.call("phone")))

    def test_a_trial_phone_call_is_not_recorded(self):
        telephony._trial_limited = True
        self.assertFalse(voice_agent.call_is_recorded(self.call("phone")),
                         "a trial account cannot record, so the agent must not say it does")

    def test_a_browser_conversation_is_not_recorded(self):
        self.assertFalse(voice_agent.call_is_recorded(self.call("web")))

    async def opening_prompt(self, recorded: bool) -> str:
        """The prompt the model receives for the first line of a call."""
        captured = {}

        async def fake_generate(prompt, fast=False):
            captured["prompt"] = prompt
            return {"reply": "Hello.", "intent": "continue", "is_objection": False, "callback_at_local": None}

        ctx = voice_agent.AgentContext(
            agent_name="Rizzon", company_name="Northwind", company_description="We migrate file servers.",
            services="Migration", value_props="No downtime", faqs="(none provided)",
            objective="Qualify the prospect", questions=["What is driving this?"],
            prospect_name="Asha", prospect_title="", prospect_company="Rao Logistics",
            requirement="Move an 8TB file server", language="en-IN", timezone="Asia/Kolkata",
            recorded=recorded,
        )
        with patch.object(voice_agent.gemini_service, "generate_object", new=AsyncMock(side_effect=fake_generate)):
            await voice_agent.agent_turn(ctx, [], "opening")
        return captured["prompt"]

    async def test_the_disclosure_is_requested_when_recording(self):
        prompt = await self.opening_prompt(recorded=True)
        self.assertIn("recorded", prompt.split("YOUR TASK NOW:")[1],
                      "a recorded call must tell the prospect so")

    async def test_the_disclosure_is_absent_when_not_recording(self):
        prompt = await self.opening_prompt(recorded=False)
        task = prompt.split("YOUR TASK NOW:")[1]
        self.assertNotIn("may be recorded", task,
                         "the agent must not be asked to claim a recording that is not happening")

    async def test_the_prompt_forbids_volunteering_a_recording_claim(self):
        prompt = await self.opening_prompt(recorded=False)
        self.assertIn("Never claim the call is being recorded", prompt)


if __name__ == "__main__":
    unittest.main()
