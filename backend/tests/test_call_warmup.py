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
from app.routers import twilio_webhooks
from app.services import audio_cache, call_opening
from app.services.voice_agent import build_context
from app.services.voice_service import voice_service

OPENING = {"reply": "Good morning, this is Rizzon, an AI assistant calling on behalf of Futurrizon.",
           "intent": "continue", "is_objection": False, "callback_at": None}
WAV = base64.b64encode(b"RIFF----WAVEfmt ").decode()


def ready(turn, audio_id, expires=None) -> "call_opening.Opening":
    """An opening fully prepared while the phone rang."""
    entry = call_opening.Opening(expires=expires if expires is not None else time.monotonic() + 60,
                                 turn=turn, audio_id=audio_id)
    entry.text_ready.set()
    entry.audio_ready.set()
    return entry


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
        prepared = await call_opening.take(call.id)
        self.assertEqual(prepared["turn"]["reply"], OPENING["reply"])
        self.assertEqual(prepared["audio_id"], "audio-1", "the voice is made in advance, not during the webhook")

    async def test_an_opening_is_handed_over_only_once(self):
        call = await self.a_call()
        with patch("app.services.call_opening.agent_turn", new=AsyncMock(return_value=OPENING)), \
             patch.object(voice_service, "is_configured", return_value=(False, ["SARVAM_API_KEY"])):
            await call_opening.prepare(call.id)
        self.assertIsNotNone(await call_opening.take(call.id))
        self.assertIsNone(await call_opening.take(call.id), "a second webhook must not replay the same greeting")

    async def test_a_stale_opening_is_not_used(self):
        call = await self.a_call()
        call_opening._prepared[call.id] = ready(OPENING, None, expires=time.monotonic() - 1)
        self.assertIsNone(await call_opening.take(call.id))

    async def test_a_call_that_never_arrives_is_given_up_on_quietly(self):
        with patch.object(call_opening, "_ROW_ATTEMPTS", 2), patch.object(call_opening, "_ROW_WAIT_SECONDS", 0):
            await call_opening.prepare("call_never_committed")
        self.assertIsNone(await call_opening.take("call_never_committed"))

    async def test_a_failure_while_preparing_never_reaches_the_dialler(self):
        call = await self.a_call()
        with patch("app.services.call_opening.agent_turn", new=AsyncMock(side_effect=RuntimeError("model down"))):
            await call_opening.prepare(call.id)  # must not raise: the call is already ringing
        prepared = await call_opening.take(call.id)
        self.assertIn("AI assistant calling on behalf of", prepared["turn"]["reply"],
                      "the prospect still hears a plain greeting")
        self.assertIsNone(prepared["audio_id"])


class GreetingHandoverTests(CallFixture):
    """The prospect answers while the greeting is still being prepared."""

    async def test_a_greeting_still_being_written_is_waited_for_not_written_twice(self):
        call = await self.a_call(language="en")

        async def slow_opening(*_args, **_kwargs):
            await asyncio.sleep(0.4)
            return OPENING

        with patch("app.services.call_opening.agent_turn", new=slow_opening), \
             patch.object(voice_service, "is_configured", return_value=(False, ["SARVAM_API_KEY"])), \
             patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock()) as live_model:
            preparing = asyncio.create_task(call_opening.prepare(call.id))
            await asyncio.sleep(0.1)  # the prospect picks up on the first ring
            response = await self.answer(call)
            await preparing
        self.assertIn(OPENING["reply"], response.text)
        self.assertEqual(live_model.await_count, 0, "the greeting is never written a second time")

    async def test_a_voice_that_is_not_ready_is_waited_for_briefly_then_skipped(self):
        call = await self.a_call(language="en-IN")
        async def late_voice(*_args, **_kwargs):
            await asyncio.sleep(5)
            return "audio-late"

        synthesis = AsyncMock(side_effect=late_voice)
        with patch("app.services.call_opening.agent_turn", new=AsyncMock(return_value=OPENING)), \
             patch.object(voice_service, "is_configured", return_value=(True, [])), \
             patch.object(voice_service, "synthesize_cached", new=synthesis), \
             patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock()) as live_model:
            preparing = asyncio.create_task(call_opening.prepare(call.id))
            await asyncio.sleep(0.1)
            started = time.monotonic()
            response = await self.answer(call)
            elapsed = time.monotonic() - started
            preparing.cancel()
        self.assertIn("<Say", response.text, "the written line in the provider's voice")
        self.assertIn(OPENING["reply"], response.text)
        self.assertLess(elapsed, call_opening.AUDIO_WAIT_SECONDS + 1.0, "only a short wait for the voice")
        self.assertEqual(synthesis.await_count, 1, "the voice is not made a second time inside the webhook")
        self.assertEqual(live_model.await_count, 0)

    async def test_a_model_too_slow_for_the_call_gives_a_plain_greeting(self):
        call = await self.a_call(language="en")

        async def never_writes(*_args, **_kwargs):
            await asyncio.sleep(30)

        with patch.object(settings, "voice_reply_budget_seconds", 1.0), \
             patch("app.services.call_opening.agent_turn", new=never_writes), \
             patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock()) as live_model:
            preparing = asyncio.create_task(call_opening.prepare(call.id))
            await asyncio.sleep(0.2)
            started = time.monotonic()
            response = await self.answer(call)
            elapsed = time.monotonic() - started
            preparing.cancel()
        self.assertIn("AI assistant calling on behalf of", response.text)
        self.assertLess(elapsed, 1.5, "answered inside Twilio's patience")
        self.assertEqual(live_model.await_count, 0, "not written twice, even when late")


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
        call_opening._prepared[call.id] = ready(OPENING, "audio-42")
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

        async def never_answers(_prompt, fast=False):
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

    async def test_the_model_is_given_what_is_left_of_the_budget(self):
        call = await self.a_call(language="en")
        with patch.object(settings, "voice_reply_budget_seconds", 4.0), \
             patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock(return_value=OPENING)) as model:
            await self.answer(call)
        deadline = model.await_args.kwargs["deadline"]
        self.assertLess(deadline, 3.5, "time spent loading the call and half a second to save it are not the model's")
        self.assertGreater(deadline, 3.0, "a fast load leaves the model nearly all of it")

    async def test_a_slow_database_load_shrinks_the_model_deadline(self):
        """Loading the call from a distant database is time Twilio is already counting."""
        call = await self.a_call(language="en")
        real_load = twilio_webhooks._load_call

        async def slow_load(*args, **kwargs):
            await asyncio.sleep(1.5)
            return await real_load(*args, **kwargs)

        with patch.object(settings, "voice_reply_budget_seconds", 4.0), \
             patch.object(twilio_webhooks, "_load_call", new=slow_load), \
             patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock(return_value=OPENING)) as model:
            await self.answer(call)
        deadline = model.await_args.kwargs["deadline"]
        self.assertLess(deadline, 2.05, "4s budget - 1.5s already spent loading - 0.5s to save")
        self.assertGreater(deadline, 1.7)


class SignatureTests(CallFixture):
    """Which Twilio requests are believed. A forged one must never be."""

    ACCOUNT = "AC" + "0" * 32
    CALL_SID = "CA" + "7" * 32

    async def post_answer(self, call: Call, *, signature: str, call_sid: str, account: str = ACCOUNT):
        form = {"CallSid": call_sid, "AccountSid": account, "CallStatus": "in-progress"}
        with patch.object(settings, "twilio_account_sid", self.ACCOUNT), \
             patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock(return_value=OPENING)):
            return await self.client.post(f"/twilio/voice/answer?call_id={call.id}", data=form,
                                          headers={"X-Twilio-Signature": signature} if signature else {})

    async def a_placed_call(self) -> Call:
        call = await self.a_call(language="en")
        call.provider_call_sid = self.CALL_SID
        await self.db.commit()
        return call

    async def test_a_signature_twilio_made_for_the_http_address_is_accepted(self):
        call = await self.a_placed_call()
        form = {"CallSid": self.CALL_SID, "AccountSid": self.ACCOUNT, "CallStatus": "in-progress"}
        http_url = (settings.public_base_url.rstrip("/").replace("https://", "http://", 1)
                    + f"/api/v1/twilio/voice/answer?call_id={call.id}")
        signature = RequestValidator(settings.twilio_auth_token).compute_signature(http_url, form)
        self.assertEqual((await self.post_answer(call, signature=signature, call_sid=self.CALL_SID)).status_code, 200)

    async def test_a_mismatched_signature_is_accepted_only_with_this_calls_sid(self):
        call = await self.a_placed_call()
        with self.assertLogs("app.routers.twilio_webhooks", level="WARNING") as logs:
            accepted = await self.post_answer(call, signature="not-the-right-signature", call_sid=self.CALL_SID)
        self.assertEqual(accepted.status_code, 200)
        self.assertIn("accepted on this call's CallSid", "\n".join(logs.output), "the mismatch is logged")

    async def test_the_unsigned_answer_a_trial_account_sends_is_accepted_for_a_live_call(self):
        """Railway log, 25 Sep 2026: after the trial announcement Twilio fetched the answer
        URL with no signature and seven fields; the same call's status callbacks were signed."""
        call = await self.a_placed_call()
        response = await self.post_answer(call, signature="", call_sid=self.CALL_SID)
        self.assertEqual(response.status_code, 200)
        self.assertIn(OPENING["reply"], response.text)

    async def test_forgeries_are_still_refused(self):
        call = await self.a_placed_call()
        for label, kwargs in (
            ("another call's sid", {"signature": "bad", "call_sid": "CA" + "8" * 32}),
            ("another call's sid, unsigned", {"signature": "", "call_sid": "CA" + "8" * 32}),
            ("another account", {"signature": "bad", "call_sid": self.CALL_SID, "account": "AC" + "9" * 32}),
        ):
            with self.subTest(label):
                self.assertEqual((await self.post_answer(call, **kwargs)).status_code, 403)
        await self.db.refresh(call)
        self.assertEqual(call.transcript or [], [], "a refused request changes nothing")

        call.status = "completed"  # an unsigned request cannot be replayed against a finished call
        await self.db.commit()
        self.assertEqual((await self.post_answer(call, signature="", call_sid=self.CALL_SID)).status_code, 403)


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
