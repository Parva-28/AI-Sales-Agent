"""Answering the phone before Twilio gives up.

Twilio asks what to say the moment the prospect answers, and hangs up if the
reply is slow — about five seconds on a trial account, measured against live
calls on 20 Sep 2026. Writing the opening line takes seconds and synthesising a
natural Indian voice for it takes several more, so the prospect heard silence
and then "we could not reach your server".

The opening is therefore prepared while the phone rings, and any synthesis done
inside a webhook is capped and falls back to the telephony provider's voice.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
No call is placed and no AI or speech request is made: both are replaced.
"""
import asyncio
import base64
import time
import unittest
from unittest.mock import AsyncMock, patch

import test_billing_campaign_safety as fixtures
from twilio.request_validator import RequestValidator

from app.config import settings
from app.models.db_models import Call
from app.services import audio_cache, call_opening
from app.services.voice_agent import build_context
from app.services.voice_service import voice_service

OPENING = {"reply": "Good morning, this is Rizzon, an AI assistant calling on behalf of Futurrizon.",
           "intent": "continue", "is_objection": False, "callback_at": None}
WAV = base64.b64encode(b"RIFF----WAVEfmt ").decode()


class CallFixture(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown
    lead = fixtures.DatabaseTests.lead

    def setUp(self):
        call_opening._prepared.clear()

    def tearDown(self):
        call_opening._prepared.clear()

    async def a_call(self, language: str = "en-IN") -> Call:
        lead = await self.lead()
        call = Call(tenant_id=self.tenant.id, lead_id=lead.id, channel="phone", direction="outbound",
                    status="queued", to_number=lead.phone, language=language)
        self.db.add(call)
        await self.db.commit()
        return call

    async def answer(self, call: Call):
        """The webhook Twilio calls the moment the prospect picks up."""
        path, query = "/api/v1/twilio/voice/answer", f"call_id={call.id}"
        form = {"CallSid": "CAtest", "CallStatus": "in-progress", "AnsweredBy": "human"}
        url = f"{settings.public_base_url.rstrip('/')}{path}?{query}"
        signature = RequestValidator(settings.twilio_auth_token).compute_signature(url, form)
        return await self.client.post(f"/twilio/voice/answer?{query}", data=form,
                                      headers={"X-Twilio-Signature": signature})


class PreparedOpeningTests(CallFixture):
    async def test_the_opening_is_written_and_voiced_while_the_phone_rings(self):
        call = await self.a_call()
        with patch("app.services.call_opening.agent_turn", new=AsyncMock(return_value=OPENING)), \
             patch.object(voice_service, "is_configured", return_value=(True, [])), \
             patch.object(voice_service, "synthesize_cached", new=AsyncMock(return_value="audio-1")):
            await call_opening.prepare(call.id)
        prepared = call_opening.take(call.id)
        self.assertEqual(prepared["turn"]["reply"], OPENING["reply"])
        self.assertEqual(prepared["audio_id"], "audio-1", "the voice is made in advance, not during the webhook")

    async def test_an_opening_is_handed_over_only_once(self):
        call = await self.a_call()
        with patch("app.services.call_opening.agent_turn", new=AsyncMock(return_value=OPENING)), \
             patch.object(voice_service, "is_configured", return_value=(False, ["SARVAM_API_KEY"])):
            await call_opening.prepare(call.id)
        self.assertIsNotNone(call_opening.take(call.id))
        self.assertIsNone(call_opening.take(call.id), "a second webhook must not replay the same greeting")

    async def test_a_stale_opening_is_not_used(self):
        call = await self.a_call()
        call_opening._prepared[call.id] = (time.monotonic() - 1, {"turn": OPENING, "audio_id": None})
        self.assertIsNone(call_opening.take(call.id))

    async def test_a_call_that_never_arrives_is_given_up_on_quietly(self):
        with patch.object(call_opening, "_ROW_ATTEMPTS", 2), patch.object(call_opening, "_ROW_WAIT_SECONDS", 0):
            await call_opening.prepare("call_never_committed")
        self.assertIsNone(call_opening.take("call_never_committed"))

    async def test_a_failure_while_preparing_never_reaches_the_dialler(self):
        call = await self.a_call()
        with patch("app.services.call_opening.agent_turn", new=AsyncMock(side_effect=RuntimeError("model down"))):
            await call_opening.prepare(call.id)  # must not raise: the call is already ringing
        self.assertIsNone(call_opening.take(call.id))


class SynthesisDeadlineTests(unittest.IsolatedAsyncioTestCase):
    async def test_slow_speech_is_abandoned_for_the_telephony_voice(self):
        async def never_returns(text, language_code):
            await asyncio.sleep(5)
            return WAV

        with patch.object(settings, "sarvam_api_key", "test-key"), \
             patch.object(voice_service, "text_to_speech", new=never_returns):
            started = time.monotonic()
            self.assertIsNone(await voice_service.synthesize_cached("Hello", "en-IN", 0.2))
            self.assertLess(time.monotonic() - started, 2, "the webhook must not wait for slow speech")

    async def test_a_speech_failure_falls_back_instead_of_raising(self):
        with patch.object(settings, "sarvam_api_key", "test-key"), \
             patch.object(voice_service, "text_to_speech", new=AsyncMock(side_effect=RuntimeError("sarvam down"))):
            self.assertIsNone(await voice_service.synthesize_cached("Hello", "en-IN", 5))

    async def test_speech_that_arrives_in_time_is_cached_for_twilio_to_fetch(self):
        with patch.object(settings, "sarvam_api_key", "test-key"), \
             patch.object(voice_service, "text_to_speech", new=AsyncMock(return_value=WAV)):
            audio_id = await voice_service.synthesize_cached("Hello", "en-IN", 5)
        self.assertEqual(audio_cache.get(audio_id), base64.b64decode(WAV))


class AnswerWebhookTests(CallFixture):
    """The webhook Twilio calls when the prospect picks up."""

    async def test_a_prepared_greeting_is_played_without_asking_the_model_again(self):
        call = await self.a_call()
        call_opening._prepared[call.id] = (time.monotonic() + 60, {"turn": OPENING, "audio_id": "audio-42"})
        with patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock()) as model:
            response = await self.answer(call)
        self.assertEqual(response.status_code, 200)
        self.assertIn("/twilio/audio/audio-42", response.text, "the voice made while ringing must be the one played")
        self.assertEqual(model.await_count, 0, "answering must not wait for the model a second time")
        await self.db.refresh(call)
        self.assertEqual([t["text"] for t in call.transcript], [OPENING["reply"]])

    async def test_without_a_prepared_greeting_the_line_is_written_live(self):
        call = await self.a_call(language="en")
        with patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock(return_value=OPENING)) as model:
            response = await self.answer(call)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(model.await_count, 1)
        self.assertIn("<Say", response.text)

    async def test_speech_that_would_arrive_too_late_never_delays_the_answer(self):
        """The whole webhook is on a deadline, not just the speech step."""
        call = await self.a_call(language="en-IN")

        async def slow_speech(text, language_code):
            await asyncio.sleep(3)
            return WAV

        with patch.object(settings, "voice_reply_budget_seconds", 1.0), \
             patch.object(settings, "sarvam_api_key", "test-key"), \
             patch.object(voice_service, "is_configured", return_value=(True, [])), \
             patch.object(voice_service, "text_to_speech", new=slow_speech), \
             patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock(return_value=OPENING)):
            started = time.monotonic()
            response = await self.answer(call)
            elapsed = time.monotonic() - started
        self.assertIn("<Say", response.text, "the prospect hears the provider's voice rather than silence")
        self.assertLess(elapsed, 2.5, "Twilio hangs up on a slow answer, so the wait is bounded")

    async def test_a_model_that_never_answers_costs_the_reply_not_the_call(self):
        """A rate-limited provider retries with growing waits. The call cannot wait with it."""
        call = await self.a_call(language="en")

        async def never_answers(_prompt):
            await asyncio.sleep(30)

        with patch.object(settings, "voice_reply_budget_seconds", 1.5), \
             patch("app.services.voice_agent.gemini_service.generate_object", new=never_answers):
            started = time.monotonic()
            response = await self.answer(call)
            elapsed = time.monotonic() - started

        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 5, "Twilio gives up at about five seconds")
        self.assertIn("<Say", response.text, "the prospect hears a holding line rather than silence")
        await self.db.refresh(call)
        self.assertTrue(call.transcript, "whatever was said is still on the record")

    async def test_the_model_is_given_the_budget_that_speech_will_not_need(self):
        call = await self.a_call(language="en")
        with patch.object(settings, "voice_reply_budget_seconds", 4.0), \
             patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock(return_value=OPENING)) as model:
            await self.answer(call)
        self.assertAlmostEqual(model.await_args.kwargs["deadline"], 3.0, delta=0.01,
                               msg="the model gets the webhook budget less the reserve speech needs")


class HandoffTests(CallFixture):
    """Asking for a person. Either the call is transferred, or nobody claims it was."""

    async def handoff(self, call: Call):
        turn = {**OPENING, "intent": "handoff"}
        with patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock(return_value=turn)):
            return await self.answer(call)

    async def test_a_prospect_asking_for_a_person_is_put_through(self):
        call = await self.a_call(language="en")
        call.from_number = "+15550001111"
        self.tenant.handoff_number = "+919876543210"
        await self.db.commit()
        response = await self.handoff(call)
        self.assertIn("<Dial", response.text, "the prospect asked for a human and must reach one")
        self.assertIn("+919876543210", response.text)
        await self.db.refresh(call)
        self.assertTrue(any(t.get("kind") == "transfer" for t in call.transcript),
                        "the transfer belongs on the record")

    async def test_with_nowhere_to_transfer_the_call_simply_ends(self):
        call = await self.a_call(language="en")
        self.tenant.handoff_number = None
        await self.db.commit()
        response = await self.handoff(call)
        self.assertNotIn("<Dial", response.text, "there is no number to put them through to")
        self.assertIn("<Hangup", response.text)

    async def test_the_agent_is_told_it_can_transfer_only_when_it_can(self):
        """The agent may not offer to put someone through with nowhere to send them."""
        call = await self.a_call(language="en")
        self.assertFalse((await build_context(self.db, call)).can_transfer)
        self.tenant.handoff_number = "+919876543210"
        await self.db.commit()
        self.assertTrue((await build_context(self.db, call)).can_transfer)

    async def test_a_browser_call_is_never_transferred(self):
        call = await self.a_call(language="en")
        call.channel = "web"
        self.tenant.handoff_number = "+919876543210"
        await self.db.commit()
        self.assertFalse((await build_context(self.db, call)).can_transfer,
                         "a browser test call has no line to transfer")


class TimeBudgetTests(unittest.TestCase):
    def test_a_slow_model_leaves_less_time_for_speech(self):
        from app.routers.twilio_webhooks import _time_left

        with patch.object(settings, "voice_reply_budget_seconds", 4.0):
            self.assertAlmostEqual(_time_left(time.monotonic() - 1.0), 3.0, delta=0.2)
            self.assertEqual(_time_left(time.monotonic() - 99), 0.5, "a floor, so a fast voice is still attempted")
            self.assertEqual(_time_left(None), 4.0)


if __name__ == "__main__":
    unittest.main()
