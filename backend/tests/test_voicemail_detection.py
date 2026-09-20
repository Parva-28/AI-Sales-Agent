"""Leaving a voicemail when the telephony provider will not say a machine answered.

A Twilio trial account refuses the machine-detection parameter, so an unanswered
mobile reaches the agent as ordinary speech: the voicemail service's greeting.
Reported from a live call on 20 Sep 2026 — an iPhone sent the call to voicemail
after ten seconds and the agent tried to interview the recording.

The greeting itself is now the signal. What it must never do is mistake a person
for a machine, so only an instruction to leave or record a message counts.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
No call is placed and no AI or speech request is made: both are replaced.
"""
import unittest
from unittest.mock import AsyncMock, patch

import test_billing_campaign_safety as fixtures
from twilio.request_validator import RequestValidator

from app.config import settings
from app.models.db_models import Call
from app.services.call_analysis import prospect_spoke
from app.services.campaign_engine import handle_status
from app.services.voice_agent import sounds_like_voicemail
from app.services.voice_service import voice_service

MESSAGE = "Hello, this is Rizzon from Futurrizon. I called about your SharePoint intranet. I will try again at 9 AM."
GREETING = "The person you have called is not available. Please leave a message after the tone."
REPLY = {"reply": "Thanks — what is driving this requirement?", "intent": "continue",
         "is_objection": False, "callback_at": None}


class GreetingRecognitionTests(unittest.TestCase):
    def test_voicemail_greetings_are_recognised(self):
        for text in (
            GREETING,
            "Hi, you have reached the voicemail of Parva. Record your message after the beep.",
            "Please record your voicemail after the beep",
            "You have reached the voicemail box of the person you are calling",
            "कृपया बीप के बाद अपना संदेश छोड़ें",
        ):
            with self.subTest(text=text[:40]):
                self.assertTrue(sounds_like_voicemail(text))

    def test_a_half_heard_greeting_is_still_recognised(self):
        """Live call, 20 Sep 2026: the agent's own greeting covered the start of this."""
        self.assertTrue(sounds_like_voicemail("Trying to reach is not available."))

    def test_carrier_greetings_are_recognised(self):
        for text in (
            "The number you have dialled is currently switched off. Please try again later.",
            "The subscriber you are trying to call is out of coverage area",
            "The person you are calling is busy, please try again later",
        ):
            with self.subTest(text=text[:40]):
                self.assertTrue(sounds_like_voicemail(text))

    def test_a_person_is_never_mistaken_for_a_machine(self):
        """Talking over a real prospect with a recorded message is the worse failure."""
        for text in (
            "Yes, now is a good time. What is this about?",
            "I am not available right now, call me next week",
            "He is not available, can you call back later?",
            "Sorry, we are not available for a call this week",
            "Sorry, can you send the details on email instead?",
            "We already have a SharePoint partner, thanks",
            "Leave it with me and I will think about it",
            "Hello? Who is this?",
        ):
            with self.subTest(text=text[:40]):
                self.assertFalse(sounds_like_voicemail(text))


class VoicemailTurnTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown
    lead = fixtures.DatabaseTests.lead

    async def a_ringing_call(self) -> Call:
        """A call the agent has already greeted, waiting for the first answer."""
        lead = await self.lead()
        call = Call(tenant_id=self.tenant.id, lead_id=lead.id, channel="phone", direction="outbound",
                    status="in_progress", to_number=lead.phone, language="en-IN",
                    transcript=[{"speaker": "agent", "text": "Good morning, this is Rizzon."}], turn_count=1)
        self.db.add(call)
        await self.db.commit()
        return call

    async def speak(self, call: Call, speech: str):
        query = f"call_id={call.id}"
        form = {"CallSid": "CAtest", "CallStatus": "in-progress", "SpeechResult": speech, "Confidence": "0.9"}
        url = f"{settings.public_base_url.rstrip('/')}/api/v1/twilio/voice/turn?{query}"
        signature = RequestValidator(settings.twilio_auth_token).compute_signature(url, form)
        with patch.object(voice_service, "is_configured", return_value=(False, ["SARVAM_API_KEY"])):
            return await self.client.post(f"/twilio/voice/turn?{query}", data=form,
                                          headers={"X-Twilio-Signature": signature})

    async def test_a_greeting_gets_the_message_instead_of_an_interview(self):
        call = await self.a_ringing_call()
        with patch("app.routers.twilio_webhooks.compose_voicemail", new=AsyncMock(return_value=MESSAGE)), \
             patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock()) as model:
            response = await self.speak(call, GREETING)

        self.assertEqual(response.status_code, 200)
        self.assertIn(MESSAGE, response.text)
        self.assertIn("<Hangup", response.text, "there is nobody to talk to")
        self.assertEqual(model.await_count, 0, "the agent must not answer a recording")
        await self.db.refresh(call)
        self.assertTrue(call.voicemail_left)
        self.assertEqual(call.status, "voicemail")
        self.assertFalse(prospect_spoke(call), "a greeting is not the prospect speaking")
        self.assertEqual([t.get("kind") for t in call.transcript][1:], ["voicemail_greeting", "voicemail"])

    async def test_a_person_gets_the_conversation(self):
        call = await self.a_ringing_call()
        with patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock(return_value=REPLY)) as model, \
             patch("app.routers.twilio_webhooks.compose_voicemail", new=AsyncMock()) as voicemail:
            response = await self.speak(call, "Yes, now is a good time. What is this about?")

        self.assertIn("<Gather", response.text, "the call carries on")
        self.assertEqual(model.await_count, 1)
        self.assertEqual(voicemail.await_count, 0)
        await self.db.refresh(call)
        self.assertFalse(call.voicemail_left)
        self.assertTrue(prospect_spoke(call))

    async def test_silence_from_someone_who_never_spoke_gets_the_message(self):
        """A machine whose greeting ended before the agent did leaves only silence."""
        call = await self.a_ringing_call()
        call.silence_count = 1
        await self.db.commit()
        with patch("app.routers.twilio_webhooks.compose_voicemail", new=AsyncMock(return_value=MESSAGE)):
            response = await self.speak(call, "")

        self.assertIn(MESSAGE, response.text, "a goodbye into an empty mailbox helps nobody")
        await self.db.refresh(call)
        self.assertTrue(call.voicemail_left)

    async def test_someone_who_did_speak_gets_a_goodbye_not_a_voicemail(self):
        call = await self.a_ringing_call()
        with patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock(return_value=REPLY)):
            await self.speak(call, "Yes, go ahead.")
        await self.db.refresh(call)
        call.silence_count = 1
        await self.db.commit()

        with patch("app.routers.twilio_webhooks.compose_voicemail", new=AsyncMock()) as voicemail:
            response = await self.speak(call, "")

        self.assertEqual(voicemail.await_count, 0, "a person who has spoken is not a machine")
        self.assertIn("try you again later", response.text)

    async def test_a_call_that_reached_voicemail_is_tried_again(self):
        call = await self.a_ringing_call()
        with patch("app.routers.twilio_webhooks.compose_voicemail", new=AsyncMock(return_value=MESSAGE)):
            await self.speak(call, GREETING)
        await self.db.refresh(call)

        await handle_status(self.db, call, "completed", 14, None)
        self.assertEqual(call.status, "voicemail", "a machine answering is not a conversation")
        self.assertIsNotNone(call.next_retry_at, "the prospect was never reached, so the AI tries again")
        self.assertIn("voicemail", (call.summary or "").lower())


if __name__ == "__main__":
    unittest.main()
