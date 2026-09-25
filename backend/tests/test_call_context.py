"""Reading a live call's context once, not on every turn.

Building the agent's context takes six database round trips: 1.6-2.8 s against the
Tokyo database on 25 Sep 2026, most of a turn's 4 s budget. A call's context is now
read once and reused for its turns; what can change mid-call is worked out again
from the call itself each turn.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
No database, AI or telephony request is made.
"""
import unittest
from unittest.mock import AsyncMock, patch

import test_billing_campaign_safety  # noqa: F401  first: points the app at a scratch database

from app.config import settings
from app.models.db_models import Call
from app.services import voice_agent
from app.services.voice_agent import AgentContext, call_context


def a_context(**overrides) -> AgentContext:
    values = dict(agent_name="Rizzon", company_name="Futurrizon", company_description="", services="",
                  value_props="", faqs="", objective="", questions=[], prospect_name="Asha",
                  prospect_title="", prospect_company="Acme", requirement="", language="en-IN",
                  timezone="Asia/Kolkata", recorded=True, can_text_link=True)
    values.update(overrides)
    return AgentContext(**values)


class CallContextTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        voice_agent._contexts.clear()
        self.call = Call(id="call_ctx_test", tenant_id="t1", channel="phone", direction="outbound",
                         status="in_progress", transcript=[])

    def tearDown(self):
        voice_agent._contexts.clear()

    async def test_a_call_context_is_read_once_and_reused(self):
        build = AsyncMock(return_value=a_context())
        with patch("app.services.voice_agent.build_context", new=build), \
                patch("app.services.telephony.trial_limited", return_value=False):
            first = await call_context(None, self.call)
            second = await call_context(None, self.call)
        build.assert_awaited_once()
        self.assertEqual(first, second)

    async def test_the_link_is_not_offered_again_once_it_was_handled(self):
        with patch("app.services.voice_agent.build_context", new=AsyncMock(return_value=a_context())), \
                patch("app.services.telephony.trial_limited", return_value=False):
            self.assertTrue((await call_context(None, self.call)).can_text_link)
            for marker in ("booking_offer", "booking_declined", "booking_consent", "booking_unavailable"):
                with self.subTest(marker=marker):
                    self.call.transcript = [{"speaker": "system", "text": "", "kind": marker}]
                    self.assertFalse((await call_context(None, self.call)).can_text_link)

    async def test_a_link_that_could_not_be_offered_is_never_offered(self):
        with patch("app.services.voice_agent.build_context",
                   new=AsyncMock(return_value=a_context(can_text_link=False))), \
                patch("app.services.telephony.trial_limited", return_value=False):
            await call_context(None, self.call)
            self.assertFalse((await call_context(None, self.call)).can_text_link)

    async def test_recording_is_worked_out_again_each_turn(self):
        with patch("app.services.voice_agent.build_context", new=AsyncMock(return_value=a_context())):
            with patch("app.services.telephony.trial_limited", return_value=False):
                await call_context(None, self.call)
            # A trial account discovered after the context was read cannot record.
            with patch("app.services.telephony.trial_limited", return_value=True):
                self.assertFalse((await call_context(None, self.call)).recorded)

    async def test_each_call_has_its_own_context(self):
        other = Call(id="call_ctx_other", tenant_id="t1", channel="phone", direction="outbound", transcript=[])
        build = AsyncMock(side_effect=[a_context(prospect_name="Asha"), a_context(prospect_name="Ravi")])
        with patch("app.services.voice_agent.build_context", new=build), \
                patch("app.services.telephony.trial_limited", return_value=False):
            self.assertEqual((await call_context(None, self.call)).prospect_name, "Asha")
            self.assertEqual((await call_context(None, other)).prospect_name, "Ravi")


class OpeningPreparationSettingTests(unittest.TestCase):
    def test_opening_preparation_follows_the_scheduler_unless_set(self):
        for run_scheduler, override, expected in ((True, None, True), (False, None, False),
                                                  (False, True, True), (True, False, False)):
            with self.subTest(run_scheduler=run_scheduler, override=override), \
                    patch.object(settings, "run_scheduler", run_scheduler), \
                    patch.object(settings, "in_process_work", None), \
                    patch.object(settings, "prepare_call_openings", override):
                self.assertEqual(settings.prepares_call_openings, expected)


if __name__ == "__main__":
    unittest.main()
