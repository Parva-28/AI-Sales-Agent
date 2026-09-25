"""The voice agent never promises a price, discount or guarantee the business did not approve."""
import unittest
from unittest.mock import AsyncMock, patch

import test_billing_campaign_safety  # noqa: F401  (must load before any app module)

from app.services import claim_guard
from app.services.voice_agent import AgentContext, agent_turn

APPROVED = "Pricing starts at ₹999 per month. We offer a 30-day money-back guarantee."


class ClaimGuardTests(unittest.TestCase):
    def test_an_unapproved_discount_is_dropped_and_declined(self):
        reply, lang, blocked = claim_guard.guard(
            "Sure, I can give you a 50% discount. When shall we meet?", "en", APPROVED)
        self.assertEqual(blocked, ["Sure, I can give you a 50% discount."])
        self.assertNotIn("50%", reply)
        self.assertTrue(reply.startswith("I can't promise that"), "the refusal replaces the promise")
        self.assertTrue(reply.endswith("When shall we meet?"), "the agent's question still ends the turn")

    def test_what_the_business_approved_is_still_said(self):
        for reply in ("Our plans start at ₹999 per month.", "We offer a 30-day money-back guarantee."):
            self.assertEqual(claim_guard.guard(reply, "en", APPROVED), (reply, "en", []))

    def test_an_approved_kind_of_claim_with_a_different_number_is_not(self):
        _, _, blocked = claim_guard.guard("Our plans start at ₹499 per month.", "en", APPROVED)
        self.assertEqual(blocked, ["Our plans start at ₹499 per month."])

    def test_the_refusal_is_said_in_the_call_language(self):
        reply, lang, blocked = claim_guard.guard("हम आपको 50% छूट दे सकते हैं। क्या आप मिलना चाहेंगे?", "hi", "")
        self.assertEqual(len(blocked), 1)
        self.assertEqual(lang, "hi")
        self.assertIn(claim_guard.CONFIRM_LINE["hi"], reply)

    def test_a_language_without_a_scripted_refusal_never_gets_an_english_one(self):
        reply, lang, _ = claim_guard.guard("50% தள்ளுபடி தருகிறோம். உங்களுக்கு எப்போது வசதி?", "ta", "")
        self.assertEqual((reply, lang), ("உங்களுக்கு எப்போது வசதி?", "ta"))

    def test_an_ordinary_reply_is_untouched(self):
        self.assertEqual(claim_guard.guard("Great, what is your timeline?", "en", APPROVED),
                         ("Great, what is your timeline?", "en", []))


class AgentTurnTests(unittest.IsolatedAsyncioTestCase):
    async def test_the_live_turn_is_guarded_before_it_is_spoken(self):
        ctx = AgentContext(agent_name="Rizzon", company_name="Acme", company_description="", services="Cloud migration",
                           value_props="", faqs="", objective="book a meeting", questions=[], prospect_name="",
                           prospect_title="", prospect_company="", requirement="", language="en", timezone="UTC")
        model = AsyncMock(return_value={"reply": "We guarantee 40% savings. Shall we talk on Monday?",
                                        "intent": "continue"})
        with patch("app.services.voice_agent.gemini_service.generate_object", new=model):
            turn = await agent_turn(ctx, [], "reply")
        self.assertEqual(turn["blocked"], ["We guarantee 40% savings."])
        self.assertNotIn("40%", turn["reply"])
