"""Live language switching: the language chosen before a call is only where it starts.

A prospect may ask for another language ("Can we speak in Hindi?", "Hindi mein
baat karo", "Gujarati ma vaat kariye?") or simply start answering in one. The
agent follows on the next reply — understood, written and spoken in it — without
losing the conversation, and without mistaking a mention of a language, a
"haan", or Hinglish for a switch. A language request is never consent to a text.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -p test_language_switching.py -v
Nothing leaves the machine: the model, Sarvam and Twilio are replaced, and the
database is a temporary SQLite file. These tests prove the decision policy and
its wiring through the real turn-processing code with mocked providers. They do
not prove what Twilio's recognizer transcribes or how the model phrases a reply
on a real call.
"""
import asyncio
import re
import unittest
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import httpx
import test_billing_campaign_safety as fixtures
from sqlalchemy import func, select
from twilio.request_validator import RequestValidator

from app.config import settings
from app.models.db_models import BookingInvite, BusinessProfile, Call, Lead, SmsMessage
from app.services import booking, calendly, language_switch
from app.services.gemini_service import gemini_service
from app.services.language_switch import Decision, apply, decide, find_request, score, with_recognizer
from app.services.languages import get_language
from app.services.voice_agent import call_context
from app.services.voice_service import voice_service

LANGUAGE_LINE = re.compile(r"LANGUAGE: Reply only in ([^.]+)\.")


def in_memory_call(language: str = "en-IN", first_line: str = "Hello, this is Rizzon. What is your budget?") -> Call:
    return Call(language=language, transcript=[{"speaker": "agent", "text": first_line}], language_state=None)


def say(call: Call, text: str, stt_language=None, stt_probability=None) -> Decision:
    """One prospect turn through the policy, the way the webhooks run it."""
    call.transcript = [*call.transcript, {"speaker": "prospect", "text": text}]
    decision = decide(call, text, stt_language, stt_probability)
    apply(call, decision)
    call.transcript = [*call.transcript, {"speaker": "agent", "text": "(reply)", "kind": (
        "language_clarify" if decision.action in ("clarify", "unsupported") else None)}]
    return decision


class ExplicitRequestTests(unittest.TestCase):
    def test_requests_in_english_hindi_and_gujarati(self):
        for text, target in (("Can we speak in Hindi?", "hi"), ("Please continue in English.", "en"),
                             ("Hindi mein baat karo.", "hi"), ("Gujarati ma vaat kariye?", "gu"),
                             ("हिंदी में बात करो", "hi"), ("ગુજરાતીમાં વાત કરીએ", "gu"),
                             ("Aapko Hindi aati hai?", "hi"), ("In English please", "en"), ("Hindi?", "hi")):
            with self.subTest(text=text):
                request = find_request(text)
                self.assertEqual((request.kind, request.target), ("switch", target))

    def test_a_negated_language_is_dropped(self):
        for text, target in (("Hindi mein nahi, English mein bolo", "en"),
                             ("hindi mein nahi english mein bolo", "en"),  # recognizers often drop commas
                             ("Not Hindi, English", "en"), ("English, not Hindi", "en"),
                             ("Mujhe English samajh nahi aati, Hindi mein bolo", "hi"),
                             ("Nahi, Hindi mein bolo", "hi")):  # "nahi" before a name does not refuse it
            with self.subTest(text=text):
                request = find_request(text)
                self.assertEqual((request.kind, request.target), ("switch", target))

    def test_mentioning_a_language_is_not_a_request(self):
        for text in ("My customer speaks Hindi", "We need a Hindi website", "Our Hindi content is ready",
                     "Can your agents talk to my customers in Hindi?", "Most of our buyers are Hindi speakers",
                     "Hindi", "The brochure is in English"):
            with self.subTest(text=text):
                self.assertIsNone(find_request(text))

    def test_unclear_and_unavailable_requests(self):
        self.assertEqual(find_request("Can we talk in another language?").kind, "clarify")
        self.assertEqual(find_request("Can you speak Hindi or Gujarati?").kind, "clarify")
        request = find_request("Can we speak in Japanese?")
        self.assertEqual((request.kind, request.requested), ("unsupported", "Japanese"))

    def test_a_request_with_an_answer_is_not_only_a_request(self):
        self.assertTrue(find_request("Okay, Hindi mein baat karo").only_request)
        for text in ("Hindi mein bolo, hamara budget 5 lakh hai", "hindi mein bolo hamara budget 5 lakh hai"):
            with self.subTest(text=text):
                request = find_request(text)
                self.assertEqual(request.target, "hi")
                self.assertFalse(request.only_request, "the budget answer must still be dealt with")


class EvidenceTests(unittest.TestCase):
    def test_short_answers_names_numbers_and_product_terms_carry_no_weight(self):
        for text in ("haan", "okay", "Haan ji, theek hai", "hmm ok", "हाँ जी", "Rahul Sharma", "5 lakh",
                     "SharePoint intranet chahiye", "Yes"):
            with self.subTest(text=text):
                self.assertEqual(score(text).strength, "none")

    def test_a_sentence_in_another_language_is_strong_in_either_script(self):
        for text, language in (("Mujhe pehle product ke baare mein batao.", "hi"),
                               ("मुझे पहले प्रोडक्ट के बारे में बताओ", "hi"),
                               ("मला आधी प्रॉडक्टबद्दल सांगा", "mr"),
                               ("Can you send me the details on email?", "en")):
            with self.subTest(text=text):
                self.assertEqual((score(text).language, score(text).strength), (language, "strong"))

    def test_hinglish_that_mixes_evenly_is_mixed(self):
        self.assertEqual(score("Mujhe demo chahiye but we need it fast").strength, "mixed")

    def test_recognizer_labels_count_only_with_a_probability(self):
        english = score("We can do it next week")
        self.assertEqual(with_recognizer(english, "hi-IN", 0.3), english, "below 0.6 it is ignored")
        self.assertEqual(with_recognizer(english, "hi-IN", None), english, "no probability, no say")
        self.assertEqual(with_recognizer(english, "hi-IN", "high"), english, "not a number")
        self.assertEqual(with_recognizer(english, None, 0.99), english)
        self.assertEqual(with_recognizer(english, "hi-IN", 0.95).strength, "weak", "disagreement lowers certainty")
        unsure = score("Price kitna hai")
        self.assertEqual(unsure.strength, "weak")
        self.assertEqual(with_recognizer(unsure, "hi-IN", 0.95).strength, "strong", "agreement raises it")
        urdu = with_recognizer(score("مجھے قیمت بتائیں"), "ur-IN", 0.97)
        self.assertEqual(urdu.strength, "none", "never switch to a language we cannot speak")


class PolicyTests(unittest.TestCase):
    def test_haan_and_okay_never_switch(self):
        call = in_memory_call()
        for text in ("haan", "okay", "Haan ji, theek hai", "hmm", "ok ok", "हाँ जी"):
            say(call, text)
        self.assertEqual(call.language, "en-IN")
        self.assertEqual(language_switch.state_of(call)["events"], [])
        self.assertIsNone(language_switch.state_of(call)["pending"])

    def test_weak_evidence_must_come_twice(self):
        call = in_memory_call()
        self.assertEqual(say(call, "Price kitna hai").action, "keep")
        self.assertEqual(language_switch.state_of(call)["pending"], {"language": "hi", "count": 1})
        self.assertEqual(say(call, "okay").action, "keep", "a filler neither confirms nor resets")
        self.assertEqual(score("Delivery kab hogi").strength, "weak")
        self.assertEqual(say(call, "Delivery kab hogi").action, "switch")
        self.assertEqual(call.language, "hi")

    def test_hinglish_does_not_flip_the_call_back_and_forth(self):
        call = in_memory_call()
        for text in ("Haan, budget around 5 lakh hai", "Mujhe demo chahiye but we need it fast",
                     "Timeline next month tak ka hai", "Okay, and what is the price?", "Price ka breakup bhejo",
                     "What about support?", "Support ke liye team hai kya", "And do you have references?",
                     "References bhej dijiye"):
            say(call, text)
        events = language_switch.state_of(call)["events"]
        self.assertLessEqual(len(events), 1, events)
        self.assertEqual(call.language, "hi")

    def test_after_asking_for_hindi_later_clear_english_switches_back(self):
        call = in_memory_call()
        say(call, "Hindi mein bolo")
        self.assertEqual(call.language, "hi")
        for text in ("Haan ji", "Okay", "Mujhe demo chahiye but we need it fast", "Budget kitna hai"):
            self.assertEqual(say(call, text).action, "keep", f"{text!r} must not undo the request")
        self.assertEqual(call.language, "hi")
        decision = say(call, "Can you send me the details on email?")
        self.assertEqual((decision.action, decision.reason, call.language), ("switch", "detected", "en-IN"),
                         "no second request needed")

    def test_after_asking_for_english_later_clear_hindi_switches_back(self):
        call = in_memory_call(language="hi", first_line="नमस्ते, आपका बजट क्या है?")
        say(call, "Please continue in English.")
        self.assertEqual(call.language, "en-IN")
        for text in ("Theek hai", "Price kitna hai", "Okay okay"):
            self.assertEqual(say(call, text).action, "keep", f"{text!r} must not undo the request")
        say(call, "Mujhe pehle product ke baare mein batao")
        self.assertEqual(call.language, "hi")

    def test_right_after_a_request_one_sentence_is_not_enough(self):
        call = in_memory_call()
        say(call, "Hindi mein bolo")
        self.assertEqual(say(call, "What is the price of the product?").action, "keep",
                         "a single sentence straight after the request does not undo it")
        self.assertEqual(language_switch.state_of(call)["pending"], {"language": "en", "count": 1})
        self.assertEqual(say(call, "Can you send me the details on email?").action, "switch",
                         "but it holds for at most two turns")
        self.assertEqual(call.language, "en-IN")

    def test_a_second_request_always_wins_at_once(self):
        call = in_memory_call()
        say(call, "Hindi mein bolo")
        self.assertEqual(say(call, "Please continue in English").language, "en-IN")
        self.assertEqual(say(call, "Nahi, Hindi mein hi bolo").language, "hi")

    def test_not_the_language_in_use(self):
        call = in_memory_call(language="en")
        self.assertEqual(say(call, "I don't understand English").action, "clarify",
                         "nothing says which language they want instead")
        self.assertEqual(say(call, "Mujhe English samajh nahi aati").language, "hi",
                         "the language they said it in is the one they want")
        call = in_memory_call(language="en")
        self.assertEqual(say(call, "Please don't switch to Hindi").action, "keep")

    def test_an_answer_to_our_language_question_can_be_a_bare_name(self):
        call = in_memory_call()
        self.assertEqual(say(call, "Can we talk in another language?").action, "clarify")
        self.assertEqual(say(call, "Hindi").language, "hi")

    def test_asking_which_language_does_not_lock_the_current_one(self):
        call = in_memory_call()
        self.assertEqual(say(call, "Can we talk in another language?").action, "clarify")
        self.assertEqual(say(call, "Can we speak in Japanese?").action, "unsupported")
        self.assertEqual(language_switch.state_of(call)["reason"], "initial", "nothing was chosen yet")
        say(call, "Mujhe pehle product ke baare mein batao")
        self.assertEqual(call.language, "hi", "speaking Hindi still switches")

    def test_a_superseded_turn_cannot_put_an_old_language_back(self):
        call = in_memory_call()
        call.transcript = [*call.transcript, {"speaker": "prospect", "text": "Can we speak in Hindi?"}]
        stale = decide(call, "Can we speak in Hindi?")           # decided for turn 1...
        call.transcript = [*call.transcript, {"speaker": "agent", "text": "(reply)"},
                           {"speaker": "prospect", "text": "Please continue in English."}]
        newer = decide(call, "Please continue in English.")      # ...turn 3 decided from the same state
        apply(call, newer)
        self.assertEqual(call.language, "en-IN")
        self.assertIsNone(apply(call, stale), "an older turn is ignored")
        self.assertEqual(call.language, "en-IN")
        self.assertEqual(language_switch.state_of(call)["turn"], newer.turn)

    def test_detection_failure_keeps_the_language(self):
        call = in_memory_call()
        with patch.object(language_switch, "score", side_effect=RuntimeError("bug")):
            decision = say(call, "Mujhe pehle product ke baare mein batao")
        self.assertEqual((decision.action, call.language), ("keep", "en-IN"))
        self.assertEqual(say(call, "").action, "keep")


class CapabilityTests(unittest.TestCase):
    """What the product claims per language must match what the recognizers can do."""

    def test_phone_switching_is_automatic_only_where_twilio_recognizes_several_languages(self):
        from app.services.languages import list_languages

        tiers = {l["code"]: l["phoneSwitching"] for l in list_languages()}
        self.assertEqual({c for c, t in tiers.items() if t == "automatic"},
                         {"en", "en-IN", "en-GB", "hi", "es", "fr", "de", "pt"})
        for code in ("gu", "mr", "bn", "ta", "te", "kn", "ml", "pa", "ar"):
            self.assertEqual(tiers[code], "on_request", code)
            self.assertEqual(language_switch.gather_speech(code)["speech_timeout"], "auto",
                             f"{code} keeps its own single-language recognizer")
        with patch.object(settings, "multilingual_stt", False):
            self.assertEqual({t["phoneSwitching"] for t in list_languages()}, {"on_request"})

    def test_fallback_voices_are_ones_twilio_lists(self):
        from app.services.languages import get_language

        self.assertEqual(get_language("ta")["say_voice"], "Google.ta-IN-Standard-C")
        self.assertEqual(get_language("ar")["say_language"], "arb", "Polly.Zeina is listed under arb")


class ConsentWordsTests(unittest.TestCase):
    def test_yes_counts_only_in_the_language_the_offer_was_asked_in(self):
        self.assertEqual(booking.consent_decision("હા, મોકલો", "gu"), "yes")
        self.assertEqual(booking.consent_decision("હા, મોકલો", "en-IN"), "unclear")
        self.assertEqual(booking.consent_decision("हो, पाठवा", "mr"), "yes")
        self.assertEqual(booking.consent_decision("हो", "hi"), "unclear", "हो is not yes in Hindi")
        self.assertEqual(booking.consent_decision("Ja, gerne", "de"), "yes")
        self.assertEqual(booking.consent_decision("Sí, claro", "es"), "yes")

    def test_a_no_in_any_language_is_a_no(self):
        for text, language in (("ના", "gu"), ("ના", "en"), ("नको", "hi"), ("Nein", "en"), ("No, gracias", "es"),
                               ("Sí, pero por correo", "es"), ("வேண்டாம்", "ta")):
            with self.subTest(text=text):
                self.assertEqual(booking.consent_decision(text, language), "no")

    def test_an_acknowledgement_that_asks_or_defers_is_not_a_yes(self):
        for text in ("Okay, first tell me about the product.", "Okay, English mein bolo", "Yes, is it free?",
                     "Okay, let me think", "Haan, pehle price batao", "Sure, later", "Okay what is the price"):
            with self.subTest(text=text):
                self.assertEqual(booking.consent_decision(text, "en-IN"), "unclear")
        for text in ("Yes please", "Okay, send it", "Haan bhej do", "Sure, why not?", "Go ahead"):
            with self.subTest(text=text):
                self.assertEqual(booking.consent_decision(text, "en-IN"), "yes")

    def test_a_language_request_is_not_a_yes_to_the_parser_either(self):
        for text in ("Hindi mein baat karo", "Can we speak in Hindi?", "Gujarati ma vaat kariye?"):
            with self.subTest(text=text):
                self.assertNotEqual(booking.consent_decision(text, "en-IN"), "yes")


class LiveSwitchingTests(unittest.IsolatedAsyncioTestCase):
    """Through the real phone-call turn: /twilio/voice/turn, the prompt, and speech."""

    asyncSetUp_base = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    async def asyncSetUp(self):
        await self.asyncSetUp_base()
        self.db.add(BusinessProfile(tenant_id=self.tenant.id, company_name="Futurrizon", validation_status="approved"))
        await self.db.commit()
        self.prompts: list[str] = []
        self.model_intent = "continue"
        self.model_fails = False
        self.synthesized: list[tuple[str, str]] = []
        patches = [
            patch.object(gemini_service, "generate_object", new=AsyncMock(side_effect=self.model)),
            patch.object(voice_service, "is_configured", return_value=(True, [])),
            patch.object(voice_service, "synthesize_cached", new=AsyncMock(side_effect=self.synthesize)),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    async def model(self, prompt: str, fast: bool = False):
        self.prompts.append(prompt)
        if self.model_fails:
            raise RuntimeError("provider down")
        if "has just asked to continue in Hindi" in prompt and getattr(self, "slow_hindi", False):
            await asyncio.sleep(0.4)
        language = LANGUAGE_LINE.search(prompt).group(1)
        return {"reply": f"({language}) Thank you. What timeline are you working towards?",
                "intent": self.model_intent, "is_objection": False}

    async def synthesize(self, text: str, language_code: str, timeout: float):
        self.synthesized.append((text, language_code))
        return f"audio{len(self.synthesized)}"

    async def live_call(self, language="en-IN", phone="+919800000001",
                        first_line="Hello, this is Rizzon from Futurrizon. What budget have you set aside?") -> Call:
        lead = Lead(tenant_id=self.tenant.id, origin="manual", dedupe_key=uuid4().hex, prospect_name="Rahul Sharma",
                    company_name="Acme", phone=phone, timezone="Asia/Kolkata",
                    requirement_text="Needs a SharePoint intranet", source_platform="Manual")
        self.db.add(lead)
        await self.db.flush()
        call = Call(tenant_id=self.tenant.id, lead_id=lead.id, campaign_id=self.campaign.id, channel="phone",
                    direction="outbound", status="in_progress", to_number=phone, language=language,
                    transcript=[{"speaker": "agent", "text": first_line}], turn_count=1)
        self.db.add(call)
        await self.db.commit()
        return call

    async def speak(self, call: Call, speech: str, token: str | None = None) -> httpx.Response:
        """One Gather result, signed the way Twilio signs it; `token` is its idempotency header."""
        query = f"call_id={call.id}"
        form = {"CallSid": "CAtest", "CallStatus": "in-progress", "SpeechResult": speech, "Confidence": "0.9"}
        url = f"{settings.public_base_url.rstrip('/')}/api/v1/twilio/voice/turn?{query}"
        signature = RequestValidator(settings.twilio_auth_token).compute_signature(url, form)
        headers = {"X-Twilio-Signature": signature, **({"I-Twilio-Idempotency-Token": token} if token else {})}
        response = await self.client.post(f"/twilio/voice/turn?{query}", data=form, headers=headers)
        self.assertEqual(response.status_code, 200, response.text)
        return response

    async def fresh(self, call: Call) -> Call:
        await self.db.refresh(call)
        return call

    @staticmethod
    def gather(twiml: str) -> str:
        match = re.search(r"<Gather [^>]*>", twiml)
        return match.group(0) if match else ""

    # ── 1-4, 7, 13: switching on a live call ─────────────────────────────────

    async def test_1_english_to_hindi_on_request(self):
        call = await self.live_call()
        twiml = (await self.speak(call, "Can we speak in Hindi?")).text
        call = await self.fresh(call)
        self.assertEqual(call.language, "hi")
        state = call.language_state
        self.assertEqual((state["initial"], state["reason"]), ("en-IN", "explicit"))
        self.assertEqual([(e["from"], e["to"], e["reason"]) for e in state["events"]], [("en-IN", "hi", "explicit")])
        self.assertIn("Reply only in Hindi", self.prompts[-1])
        self.assertIn("has just asked to continue in Hindi", self.prompts[-1])
        self.assertIn("do not greet them again", self.prompts[-1].lower())
        self.assertEqual(self.synthesized[-1][1], "hi-IN", "the reply is voiced in Hindi")
        self.assertIn("<Play>", twiml)
        gather = self.gather(twiml)
        self.assertIn('language="multi"', gather)
        self.assertIn('speechModel="deepgram_nova-3"', gather)
        self.assertIn('speechTimeout="1"', gather, "Twilio refuses auto with a named model")
        self.assertEqual(call.transcript[0]["text"], "Hello, this is Rizzon from Futurrizon. What budget have you set aside?")
        self.assertEqual([t["speaker"] for t in call.transcript], ["agent", "prospect", "agent"])
        self.assertEqual(call.transcript[-1]["lang"], "hi")

    async def test_2_english_to_hindi_when_the_prospect_just_speaks_it(self):
        call = await self.live_call(first_line="Hello, this is Rizzon. What is your budget?")
        await self.speak(call, "Mujhe pehle product ke baare mein batao.")
        call = await self.fresh(call)
        self.assertEqual((call.language, call.language_state["reason"]), ("hi", "detected"))
        self.assertIn("The prospect is now speaking Hindi", self.prompts[-1])
        self.assertIn("Mujhe pehle product ke baare mein batao.", self.prompts[-1], "what they said reaches the model")
        self.assertEqual(self.synthesized[-1][1], "hi-IN")

    async def test_3_hindi_to_english_on_request(self):
        call = await self.live_call(language="hi", first_line="नमस्ते, मैं Rizzon हूँ। आपका बजट क्या है?")
        await self.speak(call, "Please continue in English.")
        call = await self.fresh(call)
        self.assertEqual(call.language, "en-IN", "English in the Indian voice the call was already using")
        self.assertIn("Reply only in English (India)", self.prompts[-1])
        self.assertEqual(self.synthesized[-1][1], "en-IN")

    async def test_4_several_switches_in_one_call_keep_the_whole_conversation(self):
        call = await self.live_call()
        steps = (("Hindi mein baat karo", "hi"), ("Hindi mein nahi, English mein bolo", "en-IN"),
                 ("Gujarati ma vaat kariye?", "gu"), ("Can we speak in Hindi?", "hi"))
        for speech, language in steps:
            twiml = (await self.speak(call, speech)).text
            call = await self.fresh(call)
            self.assertEqual(call.language, language, speech)
            self.assertEqual(self.synthesized[-1][1], {"hi": "hi-IN", "en-IN": "en-IN", "gu": "gu-IN"}[language])
            if language == "gu":  # the multilingual model does not cover Gujarati
                self.assertIn('language="gu-IN"', self.gather(twiml))
                self.assertIn('speechTimeout="auto"', self.gather(twiml))
        events = call.language_state["events"]
        self.assertEqual([(e["from"], e["to"]) for e in events],
                         [("en-IN", "hi"), ("hi", "en-IN"), ("en-IN", "gu"), ("gu", "hi")])
        said = [t["text"] for t in call.transcript if t["speaker"] == "prospect"]
        self.assertEqual(said, [s for s, _ in steps])
        self.assertEqual(len(call.transcript), 1 + 2 * len(steps), "nothing was cleared to change language")
        for speech, _ in steps:
            self.assertIn(speech, self.prompts[-1], "the model always sees the full conversation")

    async def test_13_the_voice_follows_the_language_of_each_turn_even_without_natural_speech(self):
        call = await self.live_call()
        with patch.object(voice_service, "is_configured", return_value=(False, ["SARVAM_API_KEY"])):
            twiml = (await self.speak(call, "Hindi mein baat karo")).text
            self.assertIn('language="hi-IN"', twiml)
            self.assertIn('voice="Polly.Aditi"', twiml)
            twiml = (await self.speak(call, "Please continue in English")).text
            self.assertIn('language="en-IN"', twiml)
            self.assertIn('voice="Polly.Raveena"', twiml)

    async def test_13b_arabic_falls_back_to_a_voice_twilio_lists_for_it(self):
        call = await self.live_call(language="ar")
        with patch.object(voice_service, "is_configured", return_value=(False, ["SARVAM_API_KEY"])):
            twiml = (await self.speak(call, "كم السعر من فضلك؟")).text
        self.assertIn('voice="Polly.Zeina"', twiml)
        self.assertIn('language="arb"', twiml)
        self.assertIn('language="ar-AE"', self.gather(twiml), "recognition keeps the ar-AE locale")

    async def test_recognition_stays_in_one_language_when_multilingual_is_off(self):
        call = await self.live_call()
        with patch.object(settings, "multilingual_stt", False):
            gather = self.gather((await self.speak(call, "What does it cost?")).text)
        self.assertIn('language="en-IN"', gather)
        self.assertNotIn("speechModel", gather)

    # ── 5, 6, 8: things that are not a switch ────────────────────────────────

    async def test_5_haan_and_okay_do_not_switch(self):
        call = await self.live_call()
        for speech in ("haan", "Okay", "Haan ji, theek hai"):
            await self.speak(call, speech)
        call = await self.fresh(call)
        self.assertEqual(call.language, "en-IN")
        self.assertEqual(call.language_state["events"], [])
        self.assertTrue(all(lang == "en-IN" for _, lang in self.synthesized))

    async def test_8_mentioning_a_language_does_not_switch(self):
        call = await self.live_call()
        for speech in ("My customer speaks Hindi", "We need a Hindi website for them"):
            await self.speak(call, speech)
        call = await self.fresh(call)
        self.assertEqual(call.language, "en-IN")
        self.assertIn("Reply only in English (India)", self.prompts[-1])

    # ── 9, 10: requests we cannot meet, and failures ─────────────────────────

    async def test_9_an_unavailable_language_is_explained_and_the_call_goes_on(self):
        call = await self.live_call()
        twiml = (await self.speak(call, "Can we speak in Japanese?")).text
        call = await self.fresh(call)
        self.assertEqual(call.language, "en-IN")
        self.assertIn("Japanese isn't available on this call", call.transcript[-1]["text"])
        self.assertIn("English or Hindi", call.transcript[-1]["text"])
        self.assertEqual(call.transcript[-1]["kind"], "language_clarify")
        self.assertIn("<Gather", twiml)
        self.assertNotIn("<Hangup", twiml)
        self.assertEqual(self.prompts, [], "a scripted line needs no model call")
        await self.speak(call, "English is fine")
        call = await self.fresh(call)
        self.assertEqual(call.language, "en-IN")

        hindi = await self.live_call(language="hi", phone="+919800000002")
        await self.speak(hindi, "Can we speak in Japanese?")
        hindi = await self.fresh(hindi)
        self.assertIn("उपलब्ध नहीं", hindi.transcript[-1]["text"], "explained in the language in use")
        self.assertEqual(self.synthesized[-1][1], "hi-IN")

    async def test_10_a_failing_model_or_detector_never_drops_the_call(self):
        call = await self.live_call(language="ta")
        self.model_fails = True
        twiml = (await self.speak(call, "Can we speak in Japanese?")).text
        call = await self.fresh(call)
        self.assertIn("Japanese isn't available", call.transcript[-1]["text"], "English fallback, not silence")
        self.assertEqual(self.synthesized[-1][1], "en-IN", "English words in an English voice")
        self.assertNotIn("<Hangup", twiml)

        twiml = (await self.speak(call, "Hindi mein baat karo")).text
        call = await self.fresh(call)
        self.assertEqual(call.language, "hi")
        self.assertEqual(call.transcript[-1]["text"], "ज़रूर, हम हिंदी में बात करते हैं।")
        self.assertEqual(self.synthesized[-1][1], "hi-IN")

        with patch.object(language_switch, "find_request", side_effect=RuntimeError("bug")):
            twiml = (await self.speak(call, "Some words"))
        self.assertIn("<Gather", twiml.text)

    # ── 11, 12: continuity and isolation ─────────────────────────────────────

    async def test_11_switching_and_answering_in_one_turn_keeps_the_answer(self):
        call = await self.live_call()
        self.model_intent = "callback"  # whatever the model decides stands: this was more than a language request
        await self.speak(call, "Hindi mein bolo, hamara budget 5 lakh hai")
        call = await self.fresh(call)
        self.assertEqual(call.language, "hi")
        prompt = self.prompts[-1]
        self.assertIn("Prospect: Hindi mein bolo, hamara budget 5 lakh hai", prompt)
        self.assertIn("if they also answered your last question", prompt)
        self.assertIn("restart the qualifying questions", prompt)
        self.assertEqual(call.agent_outcome, "callback", "the model's reading of the rest of the turn is kept")

    async def test_12_two_calls_at_once_keep_their_own_language(self):
        first, second = await self.live_call(), await self.live_call(phone="+919800000002")
        await asyncio.gather(self.speak(first, "Can we speak in Hindi?"), self.speak(second, "What does it cost?"))
        await asyncio.gather(self.speak(first, "What does it cost?"), self.speak(second, "Gujarati ma vaat kariye?"))
        first, second = await self.fresh(first), await self.fresh(second)
        self.assertEqual((first.language, second.language), ("hi", "gu"))
        self.assertEqual([e["to"] for e in first.language_state["events"]], ["hi"])
        self.assertEqual([e["to"] for e in second.language_state["events"]], ["gu"])

    # ── 15: not consent, not a handoff ───────────────────────────────────────

    def booking_on(self):
        patcher = patch.multiple(settings, smsgate_enabled=True, smsgate_username="gateway-user",
                                 smsgate_password="gateway-secret", smsgate_device_id="DEVICE123",
                                 calendly_token="calendly-test-token",
                                 calendly_event_type_url="https://calendly.com/parvachhatrola/30min",
                                 frontend_url="https://app.example.test")
        patcher.start()
        self.addCleanup(patcher.stop)
        calendly.clear_cache()

    async def count(self, model) -> int:
        return (await self.db.execute(select(func.count()).select_from(model))).scalar_one()

    async def test_15_a_language_request_is_not_consent_to_a_text(self):
        self.booking_on()
        call = await self.live_call()
        self.model_intent = "handoff"
        await self.speak(call, "Can I talk to a real person?")
        call = await self.fresh(call)
        self.assertEqual(call.transcript[-1]["text"], booking.OFFER_TEXT)
        self.model_intent = "continue"

        again = (await self.speak(call, "Okay, Hindi mein baat karo")).text
        call = await self.fresh(call)
        self.assertEqual((await self.count(BookingInvite), await self.count(SmsMessage)), (0, 0),
                         "'okay' inside a language request is not a yes")
        self.assertEqual(call.language, "hi")
        self.assertIn(booking.OFFER_BY_LANGUAGE["hi"], call.transcript[-1]["text"], "the same question, in Hindi")
        self.assertNotIn("<Hangup", again)
        self.assertTrue(booking.awaiting_consent(call), "the offer is still waiting for a real answer")
        self.assertEqual([t.get("kind") for t in call.transcript].count("booking_offer"), 1,
                         "changing language does not use up one of the two asks")

        await self.speak(call, "Haan, bhej dijiye")
        self.assertEqual((await self.count(BookingInvite), await self.count(SmsMessage)), (1, 1))

    async def test_15c_an_okay_that_defers_or_asks_is_not_consent(self):
        self.booking_on()
        call = await self.live_call()
        self.model_intent = "handoff"
        await self.speak(call, "Can I talk to a real person?")
        self.model_intent = "continue"

        twiml = (await self.speak(call, "Okay, first tell me about the product.")).text
        call = await self.fresh(call)
        self.assertEqual((await self.count(BookingInvite), await self.count(SmsMessage)), (0, 0))
        self.assertNotIn("<Hangup", twiml)
        self.assertTrue(booking.awaiting_consent(call), "still waiting for an answer")
        self.assertIn("their answer was not a clear yes or no", self.prompts[-1],
                      "the model answers what they asked, then asks again")

        await self.speak(call, "Yes please")
        self.assertEqual((await self.count(BookingInvite), await self.count(SmsMessage)), (1, 1))

    async def test_15d_changing_language_twice_during_the_offer_sends_nothing_until_yes(self):
        self.booking_on()
        call = await self.live_call()
        self.model_intent = "handoff"
        await self.speak(call, "Can I talk to a real person?")
        self.model_intent = "continue"
        await self.speak(call, "Okay, Hindi mein baat karo")
        await self.speak(call, "Okay, English mein bolo")
        call = await self.fresh(call)
        self.assertEqual((await self.count(BookingInvite), await self.count(SmsMessage)), (0, 0))
        self.assertEqual(call.language, "en-IN")
        self.assertIn(booking.OFFER_TEXT, call.transcript[-1]["text"], "the offer again, in English")
        self.assertTrue(booking.awaiting_consent(call))
        await self.speak(call, "Yes, go ahead")
        self.assertEqual((await self.count(BookingInvite), await self.count(SmsMessage)), (1, 1))

    async def test_15e_a_retried_or_doubled_yes_sends_one_text(self):
        self.booking_on()
        call = await self.live_call()
        self.model_intent = "handoff"
        await self.speak(call, "Can I talk to a real person?")
        self.model_intent = "continue"
        first, doubled = await asyncio.gather(self.speak(call, "Yes please", token="tok-yes"),
                                              self.speak(call, "Yes please", token="tok-yes"))
        retried = await self.speak(call, "Yes please", token="tok-yes")  # after both finished
        for response in (first, doubled, retried):
            self.assertIn("<Hangup", response.text, "every copy gets the same, final answer")
        call = await self.fresh(call)
        self.assertEqual((await self.count(BookingInvite), await self.count(SmsMessage)), (1, 1))
        self.assertEqual([t["text"] for t in call.transcript if t["speaker"] == "prospect"].count("Yes please"), 1)

    # ── 16: an explicit choice is protected, not locked ──────────────────────

    async def test_16_after_asking_for_hindi_a_clear_english_sentence_switches_back(self):
        call = await self.live_call()
        await self.speak(call, "Hindi mein bolo")
        for speech in ("Haan ji", "Okay", "Mujhe demo chahiye but we need it fast"):
            await self.speak(call, speech)
        call = await self.fresh(call)
        self.assertEqual(call.language, "hi", "acknowledgements and mixed speech do not undo the request")
        await self.speak(call, "Can you send me the details on email?")
        call = await self.fresh(call)
        self.assertEqual(call.language, "en-IN")
        self.assertEqual([(e["to"], e["reason"]) for e in call.language_state["events"]],
                         [("hi", "explicit"), ("en-IN", "detected")])
        self.assertIn("The prospect is now speaking English", self.prompts[-1])
        self.assertEqual(self.synthesized[-1][1], "en-IN")

    async def test_16b_after_asking_for_english_a_clear_hindi_sentence_switches_back(self):
        call = await self.live_call(language="hi", first_line="नमस्ते, मैं Rizzon हूँ। आपका बजट क्या है?")
        await self.speak(call, "Please continue in English.")
        for speech in ("Theek hai", "Okay okay", "Price kitna hai"):
            await self.speak(call, speech)
        call = await self.fresh(call)
        self.assertEqual(call.language, "en-IN")
        await self.speak(call, "Mujhe pehle product ke baare mein batao")
        call = await self.fresh(call)
        self.assertEqual((call.language, call.language_state["reason"]), ("hi", "detected"))
        self.assertEqual(self.synthesized[-1][1], "hi-IN")

    # ── 17: one turn at a time per call, and retries are not run twice ───────

    async def test_17_a_retried_webhook_is_answered_again_not_run_again(self):
        call = await self.live_call()
        first = await self.speak(call, "Can we speak in Hindi?", token="tok-1")
        calls_to_model = len(self.prompts)
        retry = await self.speak(call, "Can we speak in Hindi?", token="tok-1")
        call = await self.fresh(call)
        self.assertEqual(len(self.prompts), calls_to_model, "no second model call")
        self.assertEqual(len(call.transcript), 3, "no second copy of the turn")
        self.assertEqual(len(call.language_state["events"]), 1)
        for response in (first, retry):
            self.assertIn("<Gather", response.text)
            self.assertIn("<Play>", response.text)
        self.assertEqual(self.synthesized[-1][1], "hi-IN", "the retry is spoken in the same language")

    async def test_17b_overlapping_turns_for_one_call_cannot_overwrite_each_other(self):
        call = await self.live_call()
        self.slow_hindi = True  # the Hindi request is still being answered when the other arrives
        hindi, other = await asyncio.gather(self.speak(call, "Can we speak in Hindi?"),
                                            self.speak(call, "What does it cost?"))
        call = await self.fresh(call)
        said = [t["text"] for t in call.transcript if t["speaker"] == "prospect"]
        self.assertEqual(len(said), 1, "exactly one of the two was processed")
        self.assertEqual(len(self.prompts), 1, "and only it reached the model")
        loser = other if said == ["Can we speak in Hindi?"] else hindi
        self.assertNotIn("<Play>", loser.text, "the other says nothing and listens again")
        self.assertIn("<Gather", loser.text)
        switched = said == ["Can we speak in Hindi?"]
        self.assertEqual(call.language, "hi" if switched else "en-IN", "language and transcript agree")
        self.assertEqual(len(call.language_state["events"]), 1 if switched else 0)

    async def test_17c_the_same_words_sent_twice_at_once_are_answered_once(self):
        call = await self.live_call()
        self.slow_hindi = True
        first, second = await asyncio.gather(self.speak(call, "Can we speak in Hindi?"),
                                             self.speak(call, "Can we speak in Hindi?"))
        call = await self.fresh(call)
        self.assertEqual(len(self.prompts), 1)
        self.assertEqual(len(call.transcript), 3)
        for response in (first, second):
            self.assertIn("<Play>", response.text, "both copies get the reply")

    # ── 18: the per-call context cache follows the language ──────────────────

    async def test_18_a_context_cached_while_ringing_follows_a_switch(self):
        call = await self.live_call()
        cached = await call_context(self.db, call)  # what preparing the opening does while it rings
        self.assertEqual(cached.language, "en-IN")
        await self.speak(call, "What does it cost?")
        self.assertIn("Reply only in English (India)", self.prompts[-1])
        await self.speak(call, "Hindi mein bolo")
        self.assertIn("Reply only in Hindi", self.prompts[-1], "the cached context must not keep English")
        self.assertEqual(self.synthesized[-1][1], "hi-IN")
        await self.speak(call, "Hamara budget 5 lakh hai")
        prompt = self.prompts[-1]
        self.assertIn("Reply only in Hindi", prompt)
        for earlier in ("What budget have you set aside?", "What does it cost?", "Hindi mein bolo"):
            self.assertIn(earlier, prompt, "the conversation so far goes with every turn")

    async def test_19_the_manual_test_script_behaves_as_documented(self):
        """The real-call script, step by step, with the result each step must give."""
        call = await self.live_call()
        steps = (("Hindi mein bolo.", "hi"),                                   # asked: switch now
                 ("Haan ji.", "hi"), ("Okay.", "hi"),                          # acknowledgements: no switch
                 ("Can you send me the details on email?", "en-IN"),          # a clear sentence, past the hold
                 ("Mujhe pehle product ke baare mein batao.", "en-IN"),       # straight back needs two...
                 ("Aapka price kya hai aur delivery kab tak hogi?", "hi"))    # ...in a row
        for speech, expected in steps:
            await self.speak(call, speech)
            call = await self.fresh(call)
            self.assertEqual(call.language, expected, speech)
            self.assertIn(f"Reply only in {get_language(expected)['name']}", self.prompts[-1], speech)

        fresh_call = await self.live_call(phone="+919800000002")
        for speech, expected in (("Hindi mein bolo.", "hi"),
                                 ("What is the price of the product?", "hi"),  # one sentence inside the hold
                                 ("Can you send me the details on email?", "en-IN")):  # the second one switches
            await self.speak(fresh_call, speech)
            fresh_call = await self.fresh(fresh_call)
            self.assertEqual(fresh_call.language, expected, speech)

    async def test_15b_a_language_request_is_not_a_request_for_a_person(self):
        self.booking_on()
        self.tenant.handoff_number = "+919811111111"
        await self.db.commit()
        call = await self.live_call()
        self.model_intent = "handoff"  # a model that misreads the request
        twiml = (await self.speak(call, "Can we speak in Hindi?")).text
        call = await self.fresh(call)
        self.assertNotIn("<Dial", twiml)
        self.assertNotIn("<Hangup", twiml)
        self.assertNotIn("booking_offer", [t.get("kind") for t in call.transcript])
        self.assertIsNone(call.agent_outcome)
        self.assertEqual(await self.count(BookingInvite), 0)


class BrowserTestCallTests(unittest.IsolatedAsyncioTestCase):
    """The in-browser test call: Sarvam detects the language, and a stale turn is refused."""

    asyncSetUp_base = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    async def asyncSetUp(self):
        await self.asyncSetUp_base()
        self.lead = Lead(tenant_id=self.tenant.id, origin="manual", dedupe_key=uuid4().hex, prospect_name="Rahul",
                         company_name="Acme", phone="+919800000001", requirement_text="Needs an intranet",
                         source_platform="Manual")
        self.db.add(self.lead)
        await self.db.commit()
        self.spoken: list[str] = []
        self.slow_hindi = False
        patches = [
            patch.object(settings, "sarvam_api_key", "sarvam-test-key"),
            patch.object(gemini_service, "is_configured", return_value=True),
            patch.object(gemini_service, "generate_object", new=AsyncMock(side_effect=self.model)),
            patch.object(voice_service, "text_to_speech", new=AsyncMock(side_effect=self.tts)),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    async def model(self, prompt: str, fast: bool = False):
        if self.slow_hindi and "has just asked to continue in Hindi" in prompt:
            await asyncio.sleep(0.4)
        return {"reply": f"({LANGUAGE_LINE.search(prompt).group(1)}) Tell me more.", "intent": "continue"}

    async def tts(self, text: str, language_code: str) -> str:
        self.spoken.append(language_code)
        return ""

    async def start(self, language="en-IN") -> str:
        started = await self.client.post("/voice/sessions", json={"leadId": self.lead.id, "language": language})
        self.assertEqual(started.status_code, 200, started.text)
        self.assertEqual(started.json()["language"], language)
        return started.json()["call"]["id"]

    async def test_sarvam_detects_the_language_and_the_reply_follows(self):
        call_id = await self.start()
        seen: list[httpx.Request] = []
        real = httpx.AsyncClient

        def handler(request: httpx.Request) -> httpx.Response:
            seen.append(request)
            return httpx.Response(200, json={"request_id": "r1", "transcript": "मुझे पहले प्रोडक्ट के बारे में बताओ",
                                             "language_code": "hi-IN", "language_probability": 0.97})

        def client(*args, **kwargs):
            kwargs["transport"] = httpx.MockTransport(handler)
            return real(*args, **kwargs)

        with patch("app.services.voice_service.httpx.AsyncClient", new=client):
            turn = await self.client.post(f"/voice/sessions/{call_id}/turn",
                                          files={"audio": ("turn.webm", b"\x1a\x45", "audio/webm")})
        self.assertEqual(turn.status_code, 200, turn.text)
        body = seen[0].content
        self.assertIn(b'name="language_code"\r\n\r\nunknown', body, "Sarvam is asked to detect, not told")
        self.assertIn(b'name="model"\r\n\r\nsaaras:v3', body)
        data = turn.json()
        self.assertEqual((data["language"], data["activeLanguage"]), ("hi", "hi"))
        self.assertEqual(data["languageChange"]["reason"], "detected")
        self.assertEqual(self.spoken[-1], "hi-IN")

    async def test_missing_or_malformed_recognizer_metadata_is_ignored(self):
        call_id = await self.start()
        real = httpx.AsyncClient

        def client(*args, **kwargs):
            kwargs["transport"] = httpx.MockTransport(lambda r: httpx.Response(200, json={
                "transcript": "What does it cost?", "language_code": None, "language_probability": 7}))
            return real(*args, **kwargs)

        with patch("app.services.voice_service.httpx.AsyncClient", new=client):
            heard = await voice_service.transcribe(b"x", "turn.webm", "unknown")
            turn = await self.client.post(f"/voice/sessions/{call_id}/turn",
                                          files={"audio": ("turn.webm", b"x", "audio/webm")})
        self.assertEqual((heard.language_code, heard.language_probability), (None, None))
        self.assertEqual(turn.json()["activeLanguage"], "en-IN")

    async def test_14_overlapping_turns_cannot_overwrite_each_other(self):
        call_id = await self.start()
        self.slow_hindi = True  # the Hindi turn is still running when the other arrives
        hindi, other = await asyncio.gather(
            self.client.post(f"/voice/sessions/{call_id}/turn", data={"text": "Can we speak in Hindi?"}),
            self.client.post(f"/voice/sessions/{call_id}/turn", data={"text": "What does it cost?"}))
        self.assertEqual(sorted((hindi.status_code, other.status_code)), [200, 409], "one saved, one refused")
        call = await self.db.get(Call, call_id)
        await self.db.refresh(call)
        said = [t["text"] for t in call.transcript if t["speaker"] == "prospect"]
        saved = hindi if hindi.status_code == 200 else other
        self.assertEqual(said, [saved.json()["prospectText"]], "only the saved turn is in the transcript")
        self.assertEqual(call.language, saved.json()["activeLanguage"], "and its language is the call's")
        again = await self.client.post(f"/voice/sessions/{call_id}/turn", data={"text": "Can we speak in Hindi?"})
        self.assertEqual((again.status_code, again.json()["activeLanguage"]), (200, "hi"), "sending again works")

    async def test_the_call_page_shows_where_it_started_and_every_switch(self):
        call_id = await self.start()
        await self.client.post(f"/voice/sessions/{call_id}/turn", data={"text": "Hindi mein baat karo"})
        shown = (await self.client.get(f"/calls/{call_id}")).json()
        self.assertEqual((shown["language"], shown["initialLanguage"], shown["languageReason"]),
                         ("hi", "en-IN", "explicit"))
        self.assertEqual([(e["from"], e["to"], e["reason"]) for e in shown["languageEvents"]],
                         [("en-IN", "hi", "explicit")])
        self.assertNotIn("pending", shown)
        listed = (await self.client.get("/calls")).json()["items"][0]
        self.assertEqual((listed["initialLanguage"], listed["language"]), ("en-IN", "hi"))


if __name__ == "__main__":
    unittest.main()
