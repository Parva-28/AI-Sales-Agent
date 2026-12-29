"""Live calls over Twilio Conversation Relay: a WebSocket instead of one webhook per turn.

The caller can interrupt, the agent answers sentence by sentence, and every rule the
<Gather> path follows (voicemail, language, booking consent, turn limit, approved
claims) still decides what happens, because both paths use services/call_turns.py.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -p test_voice_relay.py -v
Nothing leaves the machine: the tests play Twilio's side of the WebSocket in this
process, and the model is replaced. They prove our side of the documented messages.
They do not prove how a real call sounds, or what Twilio's recognizer transcribes.
"""
import asyncio
import json
import re
import unittest
from collections import deque
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import test_billing_campaign_safety as fixtures
from sqlalchemy import func, select
from twilio.request_validator import RequestValidator

from app.config import Settings, settings
from app.main import app
from app.models.db_models import BackgroundJob, BookingInvite, BusinessProfile, Call, DoNotCall, Lead, SmsMessage
from app.routers import voice_relay
from app.services import booking, call_opening, call_turns, calendly, claim_guard, handoff, relay, voice_agent
from app.services.gemini_service import gemini_service
from app.services.voice_service import voice_service

BASE = "https://khoj.example.test"
CALL_SID = "CA" + "1" * 32
OPENING = "Hello, this is Rizzon, an AI assistant from Futurrizon. Is now a good time?"
WAIT = 10  # seconds a test waits for a message before it fails


def signature_for(url: str, form: dict | None = None) -> str:
    return RequestValidator(settings.twilio_auth_token).compute_signature(url, form or {})


class TwilioSocket:
    """Twilio's end of the WebSocket, connected to the app in this event loop."""

    def __init__(self, call_id: str, signature: str | None = None):
        path = f"/api/v1/twilio/voice/relay/{call_id}"
        if signature is None:
            signature = signature_for(f"wss://khoj.example.test{path}")
        headers = [(b"host", b"khoj.example.test")]
        if signature:
            headers.append((b"x-twilio-signature", signature.encode()))
        self.scope = {"type": "websocket", "asgi": {"version": "3.0"}, "http_version": "1.1", "scheme": "ws",
                      "path": path, "raw_path": path.encode(), "query_string": b"", "root_path": "",
                      "headers": headers, "client": ("twilio", 1), "server": ("test", 80), "subprotocols": []}
        self.inbound: asyncio.Queue = asyncio.Queue()
        self.outbound: asyncio.Queue = asyncio.Queue()
        self.accepted = False

    async def __aenter__(self) -> "TwilioSocket":
        self.inbound.put_nowait({"type": "websocket.connect"})
        self.task = asyncio.create_task(app(self.scope, self.inbound.get, self.outbound.put))
        self.accepted = (await asyncio.wait_for(self.outbound.get(), WAIT))["type"] == "websocket.accept"
        return self

    async def __aexit__(self, *_exc) -> None:
        await self.hang_up()

    async def hang_up(self) -> None:
        self.inbound.put_nowait({"type": "websocket.disconnect", "code": 1000})
        await asyncio.wait_for(self.task, WAIT)

    def send(self, **message) -> None:
        self.inbound.put_nowait({"type": "websocket.receive", "text": json.dumps(message)})

    def setup(self, call_sid: str = CALL_SID) -> None:
        self.send(type="setup", sessionId="VX" + "0" * 32, callSid=call_sid, direction="outbound-api",
                  customParameters={})

    def say(self, words: str, lang: str = "en") -> None:
        self.send(type="prompt", voicePrompt=words, lang=lang, last=True)

    async def receive(self) -> dict:
        event = await asyncio.wait_for(self.outbound.get(), WAIT)
        return json.loads(event["text"]) if event["type"] == "websocket.send" else event

    async def reply(self) -> list[dict]:
        """Every message up to the one that finishes a spoken reply."""
        messages = [await self.receive()]
        while not (messages[-1]["type"] == "text" and messages[-1]["last"]):
            messages.append(await self.receive())
        return messages


def spoken(messages: list[dict]) -> str:
    return "".join(m["token"] for m in messages if m["type"] == "text")


# ───────────────────────────── The protocol, without a call ─────────────────────────────


class HeardWordsTests(unittest.TestCase):
    LINE = "Thanks. We move file shares to SharePoint. What timeline suits you?"

    def test_the_line_ends_where_the_caller_cut_in(self):
        self.assertEqual(relay.heard_part(self.LINE, "Thanks. We move file"), "Thanks. We move file")

    def test_words_reported_from_a_later_sentence_keep_the_ones_before_it(self):
        self.assertEqual(relay.heard_part(self.LINE, "What timeline"),
                         "Thanks. We move file shares to SharePoint. What timeline")

    def test_words_spoken_differently_from_how_they_were_written_are_counted(self):
        self.assertEqual(relay.heard_part("We have 8 TB of space. Shall we talk?", "We have eight terabytes"),
                         "We have 8 TB")

    def test_nothing_heard_leaves_nothing(self):
        self.assertEqual(relay.heard_part(self.LINE, "  "), "")


class SentenceGuardTests(unittest.TestCase):
    def test_each_sentence_is_checked_on_its_own(self):
        sentences, language, blocked = claim_guard.guard_sentences(
            "Good question. We give 50% off. We guarantee results. When shall we talk?", "en", "")
        self.assertEqual(sentences, ["Good question.", claim_guard.CONFIRM_LINE["en"], "When shall we talk?"],
                         "one refusal, however many claims were dropped")
        self.assertEqual((language, blocked), ("en", ["We give 50% off.", "We guarantee results."]))

    def test_an_approved_claim_is_kept(self):
        self.assertEqual(claim_guard.guard_sentences("Plans start at ₹999.", "en", "Plans start at ₹999 a month"),
                         (["Plans start at ₹999."], "en", []))

    def test_an_english_refusal_is_never_mixed_into_another_language(self):
        sentences, language, _ = claim_guard.guard_sentences("50% தள்ளுபடி. எப்போது வசதி?", "ta", "")
        self.assertEqual((sentences, language), (["எப்போது வசதி?"], "ta"))
        sentences, language, _ = claim_guard.guard_sentences("50% தள்ளுபடி.", "ta", "")
        self.assertEqual((sentences, language), ([claim_guard.CONFIRM_LINE["en"]], "en"))


class HandOffDataTests(unittest.TestCase):
    def test_what_we_sent_comes_back(self):
        message = relay.end_message(relay.VOICEMAIL, heard="Please leave a message")
        self.assertEqual(message["type"], "end")
        self.assertEqual(relay.next_step(message["handoffData"]), (relay.VOICEMAIL, "Please leave a message"))

    def test_anything_else_means_no_instruction(self):
        for data in (None, "", "not json", "[]", '{"next": "format the disk"}', '{"next": 3}'):
            with self.subTest(data=data):
                self.assertEqual(relay.next_step(data), ("", ""))

    def test_a_long_greeting_is_cut_to_size_whoever_sent_it(self):
        data = json.dumps({"next": relay.VOICEMAIL, "heard": "x" * 9000})
        self.assertEqual(len(relay.next_step(data)[1]), relay.MAX_HEARD_CHARS)


# ───────────────────────────── Calls ─────────────────────────────


class RelayFixture(unittest.IsolatedAsyncioTestCase):
    asyncSetUp_base = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    async def asyncSetUp(self):
        await self.asyncSetUp_base()
        self.db.add(BusinessProfile(tenant_id=self.tenant.id, company_name="Futurrizon", validation_status="approved"))
        await self.db.commit()
        self.prompts: list[str] = []
        self.answers: list[dict] = []  # what the model says next; then a stock reply
        self.model_waits: list[asyncio.Event] = []  # the model answers only once each is set
        call_opening._prepared.clear()
        for p in (patch.object(settings, "conversation_relay_enabled", True),
                  patch.object(settings, "public_base_url", BASE),
                  patch.object(gemini_service, "generate_object", new=AsyncMock(side_effect=self.model)),
                  patch.object(voice_service, "is_configured", return_value=(False, ["SARVAM_API_KEY"])),
                  # Tests that are about waiting set these themselves.
                  patch.object(relay, "speaking_seconds", return_value=0.0),
                  patch.object(voice_relay, "OVERLAP_SECONDS", 0.0),
                  patch.object(voice_relay, "SILENCE_SECONDS", 60.0)):
            p.start()
            self.addCleanup(p.stop)

    async def model(self, prompt: str, fast: bool = False) -> dict:
        self.prompts.append(prompt)
        if self.model_waits:
            await self.model_waits.pop(0).wait()
        answer = self.answers.pop(0) if self.answers else {}
        if isinstance(answer, Exception):
            raise answer
        return {"reply": "Thank you. What timeline are you working towards?", "intent": "continue",
                "is_objection": False, **answer}

    async def live_call(self, language="en-IN", transcript=None, **fields) -> Call:
        lead = Lead(tenant_id=self.tenant.id, origin="manual", dedupe_key=uuid4().hex, prospect_name="Asha",
                    company_name="Acme", phone="+919800000001", timezone="Asia/Kolkata",
                    requirement_text="Needs a SharePoint intranet", source_platform="Manual")
        self.db.add(lead)
        await self.db.flush()
        lines = [{"speaker": "agent", "text": OPENING}] if transcript is None else transcript
        call = Call(**{**dict(tenant_id=self.tenant.id, lead_id=lead.id, channel="phone", direction="outbound",
                              status="in_progress", to_number=lead.phone, from_number="+15550001111",
                              language=language, provider_call_sid=CALL_SID, transcript=lines,
                              turn_count=len(lines)), **fields})
        self.db.add(call)
        await self.db.commit()
        return call

    async def fresh(self, call: Call) -> Call:
        await self.db.refresh(call)
        return call

    async def post(self, path: str, form: dict, query: str = ""):
        """A webhook signed the way Twilio signs it."""
        target = f"/twilio{path}{'?' + query if query else ''}"
        return await self.client.post(target, data=form,
                                      headers={"X-Twilio-Signature": signature_for(f"{BASE}/api/v1{target}", form)})

    async def answer(self, call: Call, **form):
        return await self.post("/voice/answer", {"CallSid": CALL_SID, "CallStatus": "in-progress",
                                                 "AnsweredBy": "human", **form}, f"call_id={call.id}")

    async def ended(self, call: Call, status: str = "ended", handoff_data: str = ""):
        return await self.post("/voice/relay/ended", {"CallSid": CALL_SID, "CallStatus": "in-progress",
                                                      "SessionStatus": status, "HandoffData": handoff_data},
                               f"call_id={call.id}")

    def booking_on(self) -> None:
        patcher = patch.multiple(settings, smsgate_enabled=True, smsgate_username="gateway-user",
                                 smsgate_password="gateway-secret", smsgate_device_id="DEVICE123",
                                 calendly_token="calendly-test-token",
                                 calendly_event_type_url="https://calendly.com/example/30min",
                                 frontend_url="https://app.example.test")
        patcher.start()
        self.addCleanup(patcher.stop)
        calendly.clear_cache()

    def said_while_replying(self, twilio: TwilioSocket, words: str):
        """The caller says `words` once the reply is decided, and before it is sent."""
        record, said = call_turns.record_reply, []

        async def record_reply(*args, **kwargs):
            then = await record(*args, **kwargs)
            if not said:
                said.append(words)
                twilio.say(words)
                await asyncio.sleep(0.05)
            return then

        return patch.object(call_turns, "record_reply", new=record_reply)

    async def count(self, model) -> int:
        return (await self.db.execute(select(func.count()).select_from(model))).scalar_one()


class AnsweringTests(RelayFixture):
    """What Twilio is told to do when a call starts."""

    async def test_it_is_off_unless_switched_on(self):
        self.assertIs(Settings.model_fields["conversation_relay_enabled"].default, False)
        call = await self.live_call(transcript=[])
        with patch.object(settings, "conversation_relay_enabled", False):
            response = await self.answer(call)
            async with TwilioSocket(call.id) as twilio:
                self.assertFalse(twilio.accepted, "the socket is closed too")
        self.assertIn("<Gather", response.text)
        self.assertNotIn("ConversationRelay", response.text)

    async def test_an_answered_call_is_connected_to_the_socket(self):
        call = await self.live_call(transcript=[], status="ringing")
        response = await self.answer(call)
        self.assertEqual(response.status_code, 200)
        tag = re.search(r"<ConversationRelay [^>]*>", response.text).group(0)
        self.assertIn(f'url="wss://khoj.example.test/api/v1/twilio/voice/relay/{call.id}"', tag)
        self.assertIn('ttsLanguage="en-IN"', tag)
        self.assertIn('transcriptionLanguage="multi"', tag, "it must hear a caller change to Hindi")
        self.assertIn('transcriptionProvider="Deepgram"', tag, "Twilio allows multi with Deepgram only")
        self.assertIn('<Language code="hi-IN"', response.text, "Hindi must be ready before anyone asks for it")
        self.assertIn(f'action="{BASE}/api/v1/twilio/voice/relay/ended?call_id={call.id}"', response.text)
        self.assertNotIn("<Gather", response.text)
        self.assertEqual(self.prompts, [], "the greeting is written once the socket is open")
        self.assertEqual((await self.fresh(call)).status, "in_progress")

    async def test_one_language_recognition_when_multilingual_is_off(self):
        call = await self.live_call(transcript=[], language="hi")
        with patch.object(settings, "multilingual_stt", False):
            response = await self.answer(call)
        self.assertIn('transcriptionLanguage="hi-IN"', response.text)

    async def test_a_language_the_relay_does_not_cover_keeps_the_gather_path(self):
        call = await self.live_call(transcript=[], language="gu")
        response = await self.answer(call)
        self.assertIn("<Gather", response.text)
        self.assertNotIn("ConversationRelay", response.text)

    async def test_an_answering_machine_still_gets_the_message(self):
        call = await self.live_call(transcript=[])
        response = await self.answer(call, AnsweredBy="machine_end_beep")
        self.assertNotIn("ConversationRelay", response.text)
        self.assertIn("<Hangup", response.text)
        self.assertTrue((await self.fresh(call)).voicemail_left)

    async def test_an_incoming_call_is_connected_too(self):
        self.tenant.twilio_from_number = "+15550001111"
        await self.db.commit()
        response = await self.post("/voice/inbound", {"CallSid": CALL_SID, "From": "+919800000009",
                                                      "To": "+15550001111"})
        self.assertIn("<ConversationRelay", response.text)
        call = (await self.db.execute(select(Call).where(Call.provider_call_sid == CALL_SID))).scalar_one()
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            await twilio.reply()
        self.assertIn("The prospect is calling you", self.prompts[0])


class SignatureTests(RelayFixture):
    async def test_a_bad_or_missing_signature_is_refused(self):
        call, other = await self.live_call(), await self.live_call(provider_call_sid="CA" + "2" * 32)
        path = "wss://khoj.example.test/api/v1/twilio/voice/relay/"
        for name, signature in (("missing", ""), ("wrong", "bm90IGEgc2lnbmF0dXJl"),
                                ("for another call", signature_for(path + other.id)),
                                ("another token", RequestValidator("someone-else").compute_signature(path + call.id, {}))):
            with self.subTest(name):
                async with TwilioSocket(call.id, signature) as twilio:
                    self.assertFalse(twilio.accepted)
        self.assertEqual(self.prompts, [])
        self.assertEqual(len((await self.fresh(call)).transcript), 1, "nothing about the call changed")

    async def test_the_https_form_of_the_same_address_is_accepted(self):
        """Twilio's docs do not say which scheme it signs, so either form of our own address will do."""
        call = await self.live_call()
        signature = signature_for(f"{BASE}/api/v1/twilio/voice/relay/{call.id}")
        async with TwilioSocket(call.id, signature) as twilio:
            self.assertTrue(twilio.accepted)

    async def test_an_unknown_or_finished_call_is_refused(self):
        finished = await self.live_call(status="completed")
        for call_id in ("call_unknown", finished.id):
            with self.subTest(call_id):
                async with TwilioSocket(call_id) as twilio:
                    self.assertFalse(twilio.accepted)

    async def test_a_call_that_is_not_on_the_phone_is_refused(self):
        browser = await self.live_call(channel="web", provider_call_sid=None)
        async with TwilioSocket(browser.id) as twilio:
            self.assertFalse(twilio.accepted)

    async def test_a_flood_of_bad_connections_does_not_reach_the_database(self):
        call = await self.live_call()
        with patch.object(voice_relay, "_refused", deque()), \
             patch.object(voice_relay, "MAX_REFUSALS_PER_MINUTE", 3), \
             patch.object(call_turns, "find_call", wraps=call_turns.find_call) as looked_up:
            for _ in range(6):
                async with TwilioSocket(call.id, "bm90IGEgc2lnbmF0dXJl") as twilio:
                    self.assertFalse(twilio.accepted)
        self.assertEqual(looked_up.call_count, 3)

    async def test_a_socket_that_never_says_which_call_it_is_for_is_closed(self):
        call = await self.live_call()
        with patch.object(voice_relay, "SETUP_SECONDS", 0.05):
            async with TwilioSocket(call.id) as twilio:
                self.assertEqual((await twilio.receive())["type"], "websocket.close")

    async def test_a_session_for_a_different_phone_call_is_closed(self):
        call = await self.live_call(transcript=[])
        async with TwilioSocket(call.id) as twilio:
            twilio.setup(call_sid="CA" + "9" * 32)
            self.assertEqual((await twilio.receive())["type"], "websocket.close")
        self.assertEqual(self.prompts, [])


class ConversationTests(RelayFixture):
    async def test_the_greeting_prepared_while_ringing_is_spoken_once_connected(self):
        call = await self.live_call(transcript=[])
        entry = call_opening.Opening(expires=float("inf"), turn={
            "reply": OPENING, "intent": "continue", "is_objection": False, "callback_at": None})
        entry.text_ready.set()
        entry.audio_ready.set()
        call_opening._prepared[call.id] = entry
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            greeting = await twilio.reply()
        self.assertEqual(spoken(greeting), OPENING)
        self.assertTrue(all(m["interruptible"] is False for m in greeting),
                        "saying it is an AI, and that the call is recorded, must not be cut off")
        self.assertEqual(self.prompts, [], "written while the phone rang, so not written again")
        self.assertEqual([t["text"] for t in (await self.fresh(call)).transcript], [OPENING])

    async def test_a_normal_turn_is_answered_sentence_by_sentence(self):
        call = await self.live_call()
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.say("Yes, go ahead please.")
            reply = await twilio.reply()
        self.assertEqual([(m["token"], m["last"]) for m in reply],
                         [("Thank you. ", False), ("What timeline are you working towards?", True)])
        self.assertTrue(all(m["lang"] == "en-IN" and m["interruptible"] for m in reply))
        call = await self.fresh(call)
        self.assertEqual([(t["speaker"], t["text"]) for t in call.transcript],
                         [("agent", OPENING), ("prospect", "Yes, go ahead please."),
                          ("agent", "Thank you. What timeline are you working towards?")])
        self.assertEqual(call.turn_count, 3)
        self.assertIn("Prospect: Yes, go ahead please.", self.prompts[-1])

    async def test_a_sentence_the_recognizer_split_in_two_gets_one_answer(self):
        call = await self.live_call()
        thinking = asyncio.Event()
        self.model_waits = [thinking]  # still writing when the rest of the sentence arrives
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.say("We need it")
            while not self.prompts:
                await asyncio.sleep(0.01)
            twilio.say("by the end of March.")
            await twilio.reply()
        call = await self.fresh(call)
        self.assertEqual([t["text"] for t in call.transcript if t["speaker"] == "prospect"],
                         ["We need it by the end of March."])
        self.assertEqual(len(call.transcript), 3, "one answer, not two")

    async def test_a_hello_said_before_the_greeting_is_answered_by_it(self):
        call = await self.live_call(transcript=[])
        self.answers = [{"reply": OPENING}]
        with patch.object(voice_relay, "OVERLAP_SECONDS", 60.0):
            async with TwilioSocket(call.id) as twilio:
                twilio.setup()
                twilio.say("Hello?")
                await twilio.reply()
                twilio.say("Hello?")
        self.assertEqual(len(self.prompts), 1)
        self.assertEqual([t["text"] for t in (await self.fresh(call)).transcript], [OPENING])

    async def test_more_than_a_hello_before_the_greeting_gets_its_own_answer(self):
        call = await self.live_call(transcript=[])
        self.answers = [{"reply": OPENING}, {"reply": "Sorry. We will not call again.", "intent": "do_not_call"}]
        with patch.object(voice_relay, "OVERLAP_SECONDS", 60.0):
            async with TwilioSocket(call.id) as twilio:
                twilio.setup()
                twilio.say("Stop calling me.")
                await twilio.reply()
                self.assertEqual(spoken(await twilio.reply()), "Sorry. We will not call again.")
        self.assertEqual((await self.fresh(call)).agent_outcome, "do_not_call")

    async def test_a_machine_that_speaks_before_the_greeting_is_not_greeted(self):
        call = await self.live_call(transcript=[])
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.say("Please leave a message after the tone.")
            end = await twilio.receive()
        self.assertEqual(relay.next_step(end["handoffData"]),
                         (relay.VOICEMAIL, "Please leave a message after the tone."))

    async def test_a_long_call_is_wrapped_up(self):
        lines = [{"speaker": s, "text": f"line {i}"} for i in range(8) for s in ("agent", "prospect")]
        call = await self.live_call(transcript=lines)
        self.assertGreaterEqual(len(lines) + 1, voice_agent.MAX_TURNS)
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.say("And another thing.")
            await twilio.reply()
            end = await twilio.receive()
        self.assertIn("The call has run long", self.prompts[-1])
        self.assertEqual((end["type"], relay.next_step(end["handoffData"])[0]), ("end", relay.HANG_UP))
        self.assertEqual((await self.fresh(call)).agent_outcome, "end")

    async def test_a_model_that_fails_costs_a_repeat_not_the_call(self):
        call = await self.live_call()
        self.answers = [RuntimeError("provider down")]
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.say("What does it cost?")
            self.assertIn("didn't catch that", spoken(await twilio.reply()))

    async def test_a_fault_on_our_side_hands_the_call_to_the_gather_path(self):
        call = await self.live_call()
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            with patch("app.services.call_turns.call_context", side_effect=RuntimeError("database down")), \
                 self.assertLogs("app.routers.voice_relay", level="ERROR"):
                twilio.say("What does it cost?")
                end = await twilio.receive()
        self.assertEqual(relay.next_step(end["handoffData"])[0], relay.GATHER)

    async def test_messages_we_do_not_know_and_errors_are_survived(self):
        call = await self.live_call()
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.inbound.put_nowait({"type": "websocket.receive", "text": "not json"})
            twilio.inbound.put_nowait({"type": "websocket.receive", "text": '["a list"]'})
            twilio.send(type="info", name="something new", value=1)
            with self.assertLogs("app.routers.voice_relay", level="WARNING") as logs:
                twilio.send(type="error", description="Invalid message received")
                twilio.say("Are you there?")
                await twilio.reply()
        self.assertTrue(any("Invalid message received" in line for line in logs.output))

    async def test_words_said_while_hanging_up_still_count(self):
        """Someone who says "never call me again" and hangs up has still said it."""
        call = await self.live_call()
        thinking = asyncio.Event()
        self.model_waits = [thinking]
        self.answers = [{"reply": "Sorry about that. We will not call again.", "intent": "do_not_call"}]
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.say("Never call me again.")
            while not self.prompts:
                await asyncio.sleep(0.01)
            twilio.inbound.put_nowait({"type": "websocket.disconnect", "code": 1000})
            await asyncio.sleep(0.05)
            thinking.set()
            await asyncio.wait_for(twilio.task, WAIT)
        self.assertEqual((await self.fresh(call)).agent_outcome, "do_not_call")
        self.assertEqual(await self.count(DoNotCall), 1)

    async def test_the_end_of_the_call_waits_for_the_last_words(self):
        """Twilio reports the call over while they are being answered. Judged without them, it is a
        call nobody spoke on: retried, and never analysed."""
        call = await self.live_call()
        thinking = asyncio.Event()
        self.model_waits = [thinking]
        self.answers = [{"reply": "Sorry about that. We will not call again.", "intent": "do_not_call"}]
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.say("Please never call me again, I have told you people before.")
            while not self.prompts:
                await asyncio.sleep(0.01)
            twilio.inbound.put_nowait({"type": "websocket.disconnect", "code": 1000})
            over = asyncio.create_task(self.post("/voice/status", {
                "CallSid": CALL_SID, "CallStatus": "completed", "CallDuration": "40"}, f"call_id={call.id}"))
            await asyncio.sleep(0.3)
            thinking.set()
            self.assertEqual((await over).status_code, 204)
            await asyncio.wait_for(twilio.task, WAIT)
        call = await self.fresh(call)
        self.assertEqual((call.status, call.agent_outcome), ("completed", "do_not_call"))
        jobs = (await self.db.execute(select(BackgroundJob.kind).where(BackgroundJob.key == call.id))).scalars().all()
        self.assertEqual(jobs, ["call_analysis"])

    async def test_words_said_before_the_goodbye_was_heard_are_answered(self):
        call = await self.live_call()
        self.answers = [{"reply": "No problem. Goodbye.", "intent": "not_interested"},
                        {"reply": "Understood. We will not call again.", "intent": "do_not_call"}]
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            with self.said_while_replying(twilio, "And never call me again."):
                twilio.say("Not interested.")
                await twilio.reply()
                self.assertEqual(spoken(await twilio.reply()), "Understood. We will not call again.")
                self.assertEqual((await twilio.receive())["type"], "end")
        self.assertEqual(await self.count(DoNotCall), 1)

    async def test_a_session_the_call_has_moved_on_from_changes_nothing(self):
        """Twilio gave up on the socket without telling us, and the call went on over <Gather>."""
        call = await self.live_call()
        with patch.object(voice_relay, "SILENCE_SECONDS", 0.5):
            async with TwilioSocket(call.id) as twilio:
                twilio.setup()
                twilio.say("Go on.")
                await twilio.reply()
                call = await self.fresh(call)
                call_turns.append_line(call, "prospect", "Hello?")
                call_turns.append_line(call, "agent", "Yes, I am here.")
                await self.db.commit()
                with self.assertLogs("app.routers.voice_relay", level="ERROR"):
                    end = await twilio.receive()
        self.assertEqual(end["type"], "end")
        self.assertEqual((await self.fresh(call)).transcript[-1]["text"], "Yes, I am here.")

    async def test_silence_after_the_call_is_over_is_not_a_turn(self):
        call = await self.live_call()
        with patch.object(voice_relay, "SILENCE_SECONDS", 0.3):
            async with TwilioSocket(call.id) as twilio:
                twilio.setup()
                await asyncio.sleep(0.1)
                call.status = "completed"
                await self.db.commit()
                await asyncio.sleep(0.6)
        self.assertEqual((self.prompts, len((await self.fresh(call)).transcript)), ([], 1))


class InterruptionTests(RelayFixture):
    async def test_only_the_words_the_caller_heard_stay_in_the_transcript(self):
        call = await self.live_call()
        self.answers = [{"reply": "We build intranets on SharePoint. We also train your staff. What is your budget?"}]
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.say("What do you do?")
            await twilio.reply()
            twilio.send(type="interrupt", utteranceUntilInterrupt="We build intranets on",
                        durationUntilInterruptMs=900)
            twilio.say("Sorry, who is this?")
            await twilio.reply()
        line = (await self.fresh(call)).transcript[2]
        self.assertEqual((line["text"], line["interrupted"]), ("We build intranets on", True))
        self.assertNotIn("train your staff", self.prompts[-1], "the model must not think it was heard")
        self.assertIn("We build intranets on", self.prompts[-1])

    async def test_a_line_heard_to_the_end_is_left_alone(self):
        call = await self.live_call()
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.send(type="interrupt", utteranceUntilInterrupt=OPENING, durationUntilInterruptMs=4000)
            twilio.say("Yes.")
            await twilio.reply()
        self.assertNotIn("interrupted", (await self.fresh(call)).transcript[0])

    async def test_a_yes_to_an_offer_nobody_heard_is_not_consent(self):
        self.booking_on()
        call = await self.live_call()
        self.answers = [{"reply": "Let me connect you.", "intent": "handoff"}]
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.say("Can I talk to a real person?")
            self.assertEqual(spoken(await twilio.reply()), booking.OFFER_TEXT)
            twilio.send(type="interrupt", utteranceUntilInterrupt="I can text", durationUntilInterruptMs=300)
            twilio.say("Yes, hello?")
            await twilio.reply()
        self.assertEqual((await self.count(BookingInvite), await self.count(SmsMessage)), (0, 0))
        self.assertFalse(booking.awaiting_consent(await self.fresh(call)))

    async def test_cutting_off_a_repeated_offer_withdraws_the_offer(self):
        """Asked twice, or again in another language: the last time of asking was not heard."""
        self.booking_on()
        for name, kind in (("asked again", {"kind": "booking_offer"}), ("repeated", {})):
            with self.subTest(name):
                sid = "CA" + uuid4().hex
                call = await self.live_call(provider_call_sid=sid, transcript=[
                    {"speaker": "agent", "text": booking.OFFER_TEXT, "kind": "booking_offer"},
                    {"speaker": "prospect", "text": "What is it about?"},
                    {"speaker": "agent", "text": f"It is about the intranet. {booking.OFFER_TEXT}", **kind}])
                async with TwilioSocket(call.id) as twilio:
                    twilio.setup(call_sid=sid)
                    twilio.send(type="interrupt", utteranceUntilInterrupt="It is about", durationUntilInterruptMs=300)
                    twilio.say("Yes, go on.")
                    await twilio.reply()
                self.assertEqual((await self.count(BookingInvite), await self.count(SmsMessage)), (0, 0))

    async def test_a_yes_said_before_the_question_was_heard_is_not_consent(self):
        self.booking_on()
        call = await self.live_call()
        self.answers = [{"reply": "Let me connect you.", "intent": "handoff"}]
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            with self.said_while_replying(twilio, "Yes, okay."):
                twilio.say("Can I talk to a real person?")
                self.assertEqual(spoken(await twilio.reply()), booking.OFFER_TEXT)
                self.assertIn(booking.OFFER_TEXT, spoken(await twilio.reply()), "so it is asked again")
            self.assertEqual((await self.count(BookingInvite), await self.count(SmsMessage)), (0, 0))
            with patch("app.services.sms_outbox.send_soon"):
                twilio.say("Yes, send it.")
                await twilio.reply()
        self.assertEqual(await self.count(SmsMessage), 1, "a yes to the question they heard still counts")

    async def test_a_cut_in_during_an_answer_is_noted_before_the_words_after_it(self):
        self.booking_on()
        call = await self.live_call(transcript=[
            {"speaker": "agent", "text": booking.OFFER_TEXT, "kind": "booking_offer"}])
        writing = asyncio.Event()
        self.model_waits = [writing]
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.say("Hmm.")
            while not self.prompts:
                await asyncio.sleep(0.01)
            twilio.send(type="interrupt", utteranceUntilInterrupt="I can text", durationUntilInterruptMs=300)
            twilio.say("Yes.")
            await asyncio.sleep(0.05)
            writing.set()
            await twilio.reply()
        self.assertEqual((await self.count(BookingInvite), await self.count(SmsMessage)), (0, 0))
        self.assertEqual((await self.fresh(call)).transcript[0]["text"], "I can text")

    async def test_a_no_that_follows_a_yes_stops_the_text(self):
        self.booking_on()
        call = await self.live_call(language="hi", transcript=[
            {"speaker": "agent", "text": booking.OFFER_BY_LANGUAGE["hi"], "kind": "booking_offer"}])
        writing = asyncio.Event()
        self.model_waits = [writing]
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.say("Haan ji.", lang="hi")
            while not self.prompts:
                await asyncio.sleep(0.01)
            twilio.say("Nahi nahi, mat bhejiye.", lang="hi")
            await asyncio.sleep(0.05)
            writing.set()
            await twilio.reply()
        self.assertEqual((await self.count(BookingInvite), await self.count(SmsMessage)), (0, 0))


class SilenceTests(RelayFixture):
    async def test_one_check_then_a_goodbye(self):
        call = await self.live_call()
        self.answers = [{}, {"reply": "Are you still there?"}]
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.say("Go on.")
            with patch.object(voice_relay, "SILENCE_SECONDS", 0.05):
                await twilio.reply()
                check, goodbye = await twilio.reply(), await twilio.reply()
                end = await twilio.receive()
        self.assertEqual(spoken(check), "Are you still there?")
        self.assertIn("The prospect has not said anything", self.prompts[1])
        self.assertIn("try you again later", spoken(goodbye))
        self.assertEqual(relay.next_step(end["handoffData"])[0], relay.HANG_UP)
        self.assertEqual((await self.fresh(call)).agent_outcome, "end")

    async def test_speaking_again_starts_the_count_over(self):
        call = await self.live_call(silence_count=1)
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.say("Yes, I am here.")
            await twilio.reply()
        self.assertEqual((await self.fresh(call)).silence_count, 0)

    async def test_someone_talking_over_the_agent_is_not_silent(self):
        """Their words arrive only once they stop, which can take longer than the silence limit."""
        call = await self.live_call(silence_count=1, transcript=[{"speaker": "agent", "text": OPENING},
                                                                {"speaker": "prospect", "text": "Yes."},
                                                                {"speaker": "agent", "text": "Are you still there?"}])
        with patch.object(voice_relay, "SILENCE_SECONDS", 0.3), patch.object(voice_relay, "CUT_IN_SECONDS", 1.0):
            async with TwilioSocket(call.id) as twilio:
                twilio.setup()
                twilio.send(type="interrupt", utteranceUntilInterrupt="Are you", durationUntilInterruptMs=200)
                await asyncio.sleep(0.6)
                self.assertTrue(twilio.outbound.empty(), "past the silence limit, but they are talking")
                twilio.say("Yes, sorry, I was looking for the number.")
                self.assertIn("What timeline", spoken(await twilio.reply()))
        self.assertEqual((await self.fresh(call)).silence_count, 0)

    async def test_the_wait_starts_when_the_agent_has_finished_speaking(self):
        call = await self.live_call()
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            with patch.object(voice_relay, "SILENCE_SECONDS", 0.05), \
                 patch.object(relay, "speaking_seconds", return_value=1.0):
                twilio.say("Go on.")
                await twilio.reply()
                await asyncio.sleep(0.5)
                self.assertTrue(twilio.outbound.empty(), "the agent is still talking")
                await twilio.reply()

    async def test_silence_from_someone_who_never_spoke_is_treated_as_a_machine(self):
        call = await self.live_call(silence_count=1)
        with patch.object(voice_relay, "SILENCE_SECONDS", 0.05):
            async with TwilioSocket(call.id) as twilio:
                twilio.setup()
                end = await twilio.receive()
        self.assertEqual(relay.next_step(end["handoffData"]), (relay.VOICEMAIL, ""))


class RulesTests(RelayFixture):
    """The rules of the <Gather> path, on this one."""

    async def test_an_unapproved_claim_is_never_sent(self):
        call = await self.live_call()
        self.answers = [{"reply": "Sure. I can give you a 50% discount. When shall we meet?"}]
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.say("Can you do it cheaper?")
            reply = spoken(await twilio.reply())
        self.assertNotIn("50%", reply)
        self.assertIn("I can't promise that", reply)
        self.assertTrue(reply.endswith("When shall we meet?"))
        line = (await self.fresh(call)).transcript[-1]
        self.assertEqual((line["text"], line["blocked"]), (reply, ["I can give you a 50% discount."]))

    async def test_the_socket_checks_every_sentence_itself(self):
        """Whatever wrote the line, nothing unapproved goes out of this door."""
        call = await self.live_call()
        unchecked = {"reply": "We guarantee it. Shall we talk?", "language": "en-IN", "intent": "continue",
                     "is_objection": False, "callback_at": None, "meeting_at": None, "answered": None, "blocked": []}
        with patch.object(voice_relay, "agent_turn", new=AsyncMock(return_value=unchecked)):
            async with TwilioSocket(call.id) as twilio:
                twilio.setup()
                twilio.say("Does it work?")
                reply = spoken(await twilio.reply())
        self.assertNotIn("guarantee", reply)
        self.assertEqual((await self.fresh(call)).transcript[-1]["blocked"], ["We guarantee it."])

    async def test_a_request_for_hindi_changes_the_language(self):
        call = await self.live_call()
        self.answers = [{"reply": "ज़रूर। आपका बजट क्या है?"}, {}]
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.say("Can we speak in Hindi?")
            change, *reply = await twilio.reply()
            twilio.say("Paanch lakh.", lang="hi")
            again = await twilio.reply()
        self.assertEqual(change, {"type": "language", "ttsLanguage": "hi-IN"})
        self.assertEqual({m["lang"] for m in reply}, {"hi-IN"})
        self.assertEqual(spoken(reply), "ज़रूर। आपका बजट क्या है?")
        self.assertEqual([m["type"] for m in again], ["text", "text"], "the change is announced once")
        self.assertIn("Reply only in Hindi", self.prompts[0])
        call = await self.fresh(call)
        self.assertEqual((call.language, call.language_state["reason"]), ("hi", "explicit"))
        self.assertEqual(call.transcript[2]["lang"], "hi")

    async def test_recognition_follows_the_language_when_it_hears_only_one(self):
        call = await self.live_call()
        with patch.object(settings, "multilingual_stt", False):
            async with TwilioSocket(call.id) as twilio:
                twilio.setup()
                twilio.say("Can we speak in Hindi?")
                change = await twilio.receive()
        self.assertEqual(change, {"type": "language", "ttsLanguage": "hi-IN", "transcriptionLanguage": "hi-IN"})

    async def test_a_language_the_relay_does_not_cover_moves_the_call_to_gather(self):
        call = await self.live_call()
        self.answers = [{"reply": "ચોક્કસ. તમારું બજેટ શું છે?"}]
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.say("Gujarati ma vaat kariye?")
            end = await twilio.receive()
        self.assertEqual(relay.next_step(end["handoffData"])[0], relay.GATHER)
        response = await self.ended(call, handoff_data=end["handoffData"])
        self.assertIn("ચોક્કસ. તમારું બજેટ શું છે?", response.text, "the answer already written, not a new one")
        self.assertIn('language="gu-IN"', response.text)
        self.assertIn("<Gather", response.text)
        self.assertEqual(len(self.prompts), 1)

    async def test_a_voicemail_greeting_is_left_a_message(self):
        call = await self.live_call()
        greeting = "Please leave a message after the tone."
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.say(greeting)
            end = await twilio.receive()
        self.assertEqual(self.prompts, [], "the agent must not interview a recording")
        response = await self.ended(call, handoff_data=end["handoffData"])
        self.assertIn("<Hangup", response.text)
        call = await self.fresh(call)
        self.assertEqual((call.status, call.voicemail_left), ("voicemail", True))
        self.assertEqual([(t.get("kind"), t["speaker"]) for t in call.transcript][1:],
                         [("voicemail_greeting", "system"), ("voicemail", "agent")])

    async def test_consent_to_a_text_is_read_by_code(self):
        self.booking_on()
        call = await self.live_call()
        self.answers = [{"reply": "Let me connect you.", "intent": "handoff"}]
        with patch("app.services.sms_outbox.send_soon") as send_soon:
            async with TwilioSocket(call.id) as twilio:
                twilio.setup()
                twilio.say("Can I talk to a real person?")
                await twilio.reply()
                self.assertEqual(await self.count(SmsMessage), 0, "nothing before a yes")
                twilio.say("Yes please.")
                await twilio.reply()
                end = await twilio.receive()
        self.assertEqual((await self.count(BookingInvite), await self.count(SmsMessage)), (1, 1))
        self.assertEqual(send_soon.call_count, 1)
        self.assertEqual(relay.next_step(end["handoffData"])[0], relay.HANG_UP)

    async def test_asking_for_a_person_rings_them(self):
        call = await self.live_call()
        self.tenant.handoff_number, self.tenant.handoff_name = "+919876543210", "Parva"
        await self.db.commit()
        self.answers = [{"reply": "Of course, putting you through now.", "intent": "handoff"}]
        async with TwilioSocket(call.id) as twilio:
            twilio.setup()
            twilio.say("Can I talk to a real person?")
            reply = await twilio.reply()
            end = await twilio.receive()
        self.assertFalse(reply[-1]["interruptible"], "a closing line is heard to the end")
        self.assertEqual(relay.next_step(end["handoffData"])[0], relay.TRANSFER)
        response = await self.ended(call, handoff_data=end["handoffData"])
        self.assertIn("<Dial", response.text)
        self.assertIn("+919876543210", response.text)
        call = await self.fresh(call)
        self.assertEqual(call.transfer_status, handoff.RINGING)
        self.assertEqual([t.get("kind") for t in call.transcript if t["speaker"] == "system"], ["transfer"])

    async def test_the_goodbye_is_spoken_before_the_call_is_ended(self):
        """Twilio does not say that ending a session lets the last words finish."""
        call = await self.live_call()
        self.answers = [{"reply": "No problem. Goodbye.", "intent": "not_interested"}]
        with patch.object(relay, "speaking_seconds", return_value=0.5):
            async with TwilioSocket(call.id) as twilio:
                twilio.setup()
                twilio.say("Not interested.")
                await twilio.reply()
                await asyncio.sleep(0.2)
                self.assertTrue(twilio.outbound.empty())
                self.assertEqual((await twilio.receive())["type"], "end")


class AfterTheSessionTests(RelayFixture):
    """Where Twilio returns once the WebSocket session is over."""

    async def test_a_caller_who_hung_up_leaves_nothing_to_do(self):
        call = await self.live_call()
        response = await self.ended(call, status="completed")
        self.assertIn("<Hangup", response.text)
        self.assertEqual(self.prompts, [])

    async def test_a_session_that_never_opened_becomes_a_gather_call(self):
        call = await self.live_call(transcript=[])
        self.answers = [{"reply": OPENING}]
        response = await self.ended(call, status="failed")
        self.assertIn("<Gather", response.text)
        self.assertIn("Is now a good time?", response.text)
        self.assertEqual([t["text"] for t in (await self.fresh(call)).transcript], [OPENING])

    async def test_a_session_that_broke_picks_up_where_it_was(self):
        call = await self.live_call()
        response = await self.ended(call, status="failed")
        self.assertIn("Is now a good time?", response.text, "the last line is said again, as it may not have been heard")
        self.assertIn("<Gather", response.text)
        self.assertEqual(self.prompts, [])

    async def test_a_session_that_broke_while_the_caller_was_talking_listens(self):
        call = await self.live_call(transcript=[{"speaker": "agent", "text": "We build intranets", "interrupted": True}])
        response = await self.ended(call, status="failed")
        self.assertIn("<Gather", response.text)
        self.assertNotIn("We build intranets", response.text, "half a sentence is not said again")

    async def test_a_session_our_own_server_dropped_is_carried_on(self):
        """A restart closes the socket: there is no instruction, but the caller is still there."""
        call = await self.live_call()
        self.assertIn("<Gather", (await self.ended(call, status="ended")).text)

    async def test_a_finished_call_is_not_brought_back(self):
        call = await self.live_call(status="completed")
        self.assertIn("<Hangup", (await self.ended(call, status="failed")).text)

    async def test_nobody_is_rung_unless_the_session_started_a_transfer(self):
        call = await self.live_call()
        self.tenant.handoff_number = "+919876543210"
        await self.db.commit()
        response = await self.ended(call, handoff_data=relay.end_message(relay.TRANSFER)["handoffData"])
        self.assertNotIn("+919876543210", response.text)

    async def test_an_unsigned_callback_is_refused(self):
        call = await self.live_call()
        response = await self.client.post(f"/twilio/voice/relay/ended?call_id={call.id}",
                                          data={"SessionStatus": "failed"})
        self.assertEqual(response.status_code, 403)


class PreparedOpeningTests(RelayFixture):
    async def test_no_voice_is_made_for_a_greeting_the_relay_will_speak(self):
        call = await self.live_call(transcript=[], status="queued")
        with patch.object(voice_service, "is_configured", return_value=(True, [])), \
             patch.object(voice_service, "synthesize_cached", new=AsyncMock(return_value="audio-1")) as made:
            await call_opening.prepare(call.id)
        self.assertEqual(made.await_count, 0, "Conversation Relay cannot use it, and it costs credit")
        self.assertIsNotNone(call_opening._prepared[call.id].turn)


if __name__ == "__main__":
    unittest.main()
