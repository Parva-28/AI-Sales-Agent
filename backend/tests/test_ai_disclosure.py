"""The agent's first words always say that it is an AI, whatever the model wrote.

The prompt has always asked for it. On 30 Dec 2026, 68 real openings were written in
the 17 call languages, and 13 of them, English among them, never said it. The lines
in the REAL lists are from that run (some shortened), with the same made-up seller
and prospect.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
No call is placed and no AI request is made: the model is replaced.
"""
import unittest
from unittest.mock import AsyncMock, patch

import test_billing_campaign_safety as fixtures  # must load before any app module

from app.models.db_models import Call, TalentProfile
from app.services import ai_disclosure, booking, call_turns, talent, voice_agent
from app.services.languages import LANGUAGES
from app.services.voice_agent import AgentContext, agent_turn, compose_voicemail

AGENT, COMPANY = "Rizzon", "Cloudwise Consulting"

# (language, line). Each says it is an AI in its own words, so nothing is added.
REAL_DISCLOSED = [
    ("en", "Good morning, Rakesh—this is Rizzon, an AI assistant calling on behalf of Cloudwise Consulting. Is now a "
           "good time to talk?"),
    ("en", "Good morning Rakesh, this is Rizzon, an AI sales assistant calling on behalf of Cloudwise Consulting. I "
           "understand you’re looking to build an AI assistant chatbot. Is now a good time to talk?"),
    ("hi", "नमस्ते, मैं Rizzon, Cloudwise Consulting की AI सहायक हूँ। क्या अभी बात करने का समय ठीक है?"),
    ("hi", "नमस्ते राकेश जी, मैं क्लाउडवाइज़ कंसल्टिंग की AI असिस्टेंट हूँ। क्या अभी बात करने का समय ठीक है?"),
    ("bn", "হ্যালো রাকেশ, আমি রিজ্জন, ক্লাউডওয়াইজ কনসাল্টিংয়ের পক্ষ থেকে AI সহায়ক হিসেবে ফোন করছি। এখন কথা বলার জন্য সময় আছে কি?"),
    ("bn", "নমস্কার রাকেশ সাহেব, আমি Cloudwise Consulting-এর AI assistant। এখন কি কথা বলার সুবিধা আছে আপনার?"),
    ("ta", "வணக்கம் ராகேஷ் சார், நான் Cloudwise Consulting-ன் AI assistant. இப்போது பேச உங்களுக்கு நேரம் உண்டா?"),
    ("te", "నమస్కారం రాకేష్ సార్, నేను క్లౌడ్‌వైజ్ కన్సల్టింగ్ తరఫున పిలుస్తున్న AI అసిస్టెంట్. ఇప్పుడు మాట్లాడటానికి సరైన సమయమా?"),
    ("kn", "ನಮಸ್ಕಾರ ರಾಕೇಶ್ ಸರ್, ನಾನು Cloudwise Consulting ನ AI ಸಹಾಯಕ. ಈಗ ಮಾತನಾಡಲು ಸರಿಯಾದ ಸಮಯವೇ?"),
    ("ml", "ഹലോ, ഞാൻ ക്ലൗഡ്വൈസ് കൺസൾട്ടിംഗ്‌ന്റെ AI അസിസ്റ്റന്റ് ആണ്. ഇപ്പോൾ സംസാരിക്കാൻ സമയം ഉണ്ടോ?"),
    ("mr", "नमस्कार राकेश, मी क्लाउडवाइज कन्सल्टिंगतर्फे एक एआय असिस्टंट बोलतोय. आता बोलायला वेळ आहे का?"),
    ("gu", "હેલો, હું રિઝોન, ક્લાઉડવાઇઝ કન્સલ્ટિંગ તરફથી AI સહાયક છું. શું હવે વાત કરવા માટે સારો સમય છે?"),
    ("pa", "ਸਤ ਸ੍ਰੀ ਅਕਾਲ, ਮੈਂ ਰਿਜ਼ਨ ਹਾਂ, ਕਲਾਉਡਵਾਈਜ਼ ਕਨਸਲਟਿੰਗ ਵਲੋਂ AI ਸਹਾਇਕ। ਕੀ ਹੁਣ ਗੱਲ ਕਰਨ ਲਈ ਠੀਕ ਸਮਾਂ ਹੈ?"),
    ("es", "Hola Rakesh, soy Rizzon, asistente de IA de Cloudwise Consulting. ¿Le viene bien hablar ahora?"),
    ("es", "Hola Rakesh, soy el asistente de IA de Cloudwise Consulting. ¿Es buen momento para hablar?"),
    ("fr", "Bonjour Rakesh, je suis Rizzon, un assistant IA pour Cloudwise Consulting. Est-ce un bon moment ?"),
    ("fr", "Bonjour Rakesh, ici l'assistant IA de Cloudwise Consulting. Est-ce un bon moment pour vous ?"),
    ("de", "Guten Tag, mein Name ist Rizzon, ich bin ein KI-Assistent von Cloudwise Consulting. Passt es Ihnen?"),
    ("pt", "Olá Rakesh, aqui é o Rizzon, assistente de IA da Cloudwise Consulting. Este é um bom momento?"),
    ("pt", "Olá Rakesh, aqui é o assistente de IA da Cloudwise Consulting. Este é um bom momento para conversar?"),
    ("ar", "مرحباً، أنا ريزون، مساعد ذكاء اصطناعي من شركة Cloudwise Consulting. هل هذا وقت مناسب للحديث؟"),
]

# (language, line). None of these says that the caller is an AI. Several name the prospect's
# own AI project, which is what makes looking for the letters "AI" useless.
REAL_UNDISCLOSED = [
    ("en-GB", "Good morning Rakesh, this is Rizzon calling from Cloudwise Consulting – I understand you’re looking to "
              "build an AI assistant chatbot for your customer support site. Is now a good time to chat?"),
    ("ta", "வணக்கம் ரகேஷ், நான் ரிசோன், கிளவுட்வைஸ் கன்சல்டிங் சார்பாக அழைக்கிறேன். இப்போது பேசுவதற்கு உங்களுக்கு வசதியா?"),
    ("ml", "നമസ്കാരം, ഞാൻ Cloudwise Consulting-ൽ നിന്നുള്ള Rizzon ആണ്. ഇപ്പോൾ സംസാരിക്കാൻ സൗകര്യമുണ്ടോ?"),
    ("mr", "नमस्कार, मी रिझॉन, Cloudwise Consulting कडून बोलतोय. तुमच्या कस्टमर सपोर्टसाठी AI assistant chatbot "
           "बनवण्याबाबत चर्चा करायची होती, तर आता बोलण्यासाठी ही योग्य वेळ आहे का?"),
    ("gu", "નમસ્તે રાકેશભાઈ, હું Cloudwise Consulting માંથી Rizzon બોલું છું. અમે તમારા customer support website માટે AI "
           "assistant chatbot બનાવવાની તમારી જરૂરિયાત વિશે વાત કરવા માંગતા હતા, શું અત્યારે વાત કરવાનો યોગ્ય સમય છે?"),
    ("pa", "ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ, ਮੈਂ Rizzon ਹਾਂ, Cloudwise Consulting ਵੱਲੋਂ। ਕੀ ਹੁਣ ਗੱਲ ਕਰਨ ਦਾ ਸਹੀ ਸਮਾਂ ਹੈ?"),
    ("pa", "Sat Sri Akal Rakesh ji, main Rizzon bol reha haan Cloudwise Consulting walon. Asi tuhade customer support "
           "website layi AI assistant chatbot banane de project bare gal kar rahe si, ki hun gal karan da sahi samay hai?"),
    ("de", "Hallo Rakesh, hier ist Rizzon von Cloudwise Consulting. Ich rufe an, weil wir Sie bei Ihrem geplanten "
           "KI-Chatbot für den Kundensupport unterstützen könnten. Passt es Ihnen gerade kurz?"),
    # "A smart assistant", then the AI assistant the prospect wants built.
    ("ar", "مرحباً رَكِيش، أنا رِزون، مساعد ذكي يتصل نيابةً عن Cloudwise Consulting، نود التحدث عن بناء مساعد ذكاء "
           "اصطناعي لموقع دعم العملاء. هل هو وقت مناسب؟"),
]

# Written for these tests: other ways an opening can name an AI that is not the caller.
SOUNDS_DISCLOSED = [
    ("en", "Hi Rakesh, this is Rizzon about the AI assistant you want built. Is now a good time?"),
    ("en", "Hi Rakesh, this is about an AI assistant project. Is now a good time?"),
    ("en", "Hi Rakesh, I'm Rizzon from Cloudwise Consulting. We build AI agents. Is now a good time?"),
    ("en", "Hi Rakesh, I'm Rizzon, a virtual assistant from Cloudwise Consulting. Is now a good time?"),
    ("en", "Hi Rakesh, this is Rizzon. Your post asked for an AI agent. Is now a good time?"),
    ("hi", "नमस्ते, मैं Rizzon बोल रहा हूँ। आपको एक AI असिस्टेंट चाहिए। क्या अभी बात कर सकते हैं?"),
    ("hi", "नमस्ते, मैं Rizzon, आपके AI असिस्टेंट प्रोजेक्ट के बारे में बोल रहा हूँ। क्या अभी समय है?"),
    ("hi", "नमस्ते, मैं Rizzon, AI assistant प्रोजेक्ट के बारे में बोल रहा हूँ। क्या अभी समय है?"),
    ("hi", "नमस्ते, मैं Rizzon, AI असिस्टेंट प्रोजेक्ट के बारे में बोल रहा हूँ। क्या अभी समय है?"),
    ("hi", "नमस्ते, मैं कबीर, हम AI एजेंट, चैटबॉट और वेबसाइट बनाते हैं। क्या अभी समय है?"),
    ("gu", "નમસ્તે, હું કબીર, અમે AI એજન્ટ, ચેટબોટ બનાવીએ છીએ. શું અત્યારે સમય છે?"),
    ("te", "నమస్కారం, నేను Rizzon, AI assistant ని తయారు చేయడం గురించి కాల్ చేస్తున్నాను. ఇప్పుడు సమయమా?"),
    ("es", "Hola, soy Rizzon. Llamo por el asistente de IA que necesita. ¿Es buen momento?"),
    # Found in review: "with you", "about" and "for" joined to the noun, lists of products, and things.
    ("ar", "مرحباً، أتواصل معكم بخصوص مساعد ذكاء اصطناعي. هل الوقت مناسب؟"),
    ("ar", "مرحباً، أنا ريزون. نود العمل معكم لبناء مساعد ذكاء اصطناعي. هل الوقت مناسب؟"),
    ("ar", "مرحباً. نود التحدث معك حول وكيل ذكاء اصطناعي لمتجركم. هل الوقت مناسب؟"),
    ("ar", "مرحباً، أنا أبني مساعد ذكاء اصطناعي. هل الوقت مناسب؟"),
    ("ar", "مرحباً، أنا لست مساعد ذكاء اصطناعي. هل الوقت مناسب؟"),
    ("mr", "नमस्कार, मी Rizzon, AI असिस्टंटबद्दल बोलतोय. आता वेळ आहे का?"),
    ("mr", "नमस्कार, मी Rizzon, AI असिस्टंटसाठी बोलतोय. आता वेळ आहे का?"),
    ("ml", "നമസ്കാരം, ഞാൻ Rizzon, AI അസിസ്റ്റന്റിനെക്കുറിച്ച് സംസാരിക്കാൻ വിളിക്കുന്നു. ഇപ്പോൾ സമയം ഉണ്ടോ?"),
    ("ta", "வணக்கம், நான் Rizzon, AI அசிஸ்டன்ட்டைப்பற்றி பேசுவதற்கு அழைக்கிறேன். இப்போது நேரம் உண்டா?"),
    ("ta", "வணக்கம், நான் Rizzon, AI assistant பேசுவதற்காக அழைக்கிறேன். இப்போது நேரம் உண்டா?"),
    ("bn", "নমস্কার, আমি Rizzon, AI এজেন্ট, চ্যাটবট তৈরি করি। এখন সময় আছে?"),
    ("bn", "নমস্কার, আমি Rizzon, আমাদের পণ্য AI সহকারী। এখন সময় আছে?"),
    ("gu", "નમસ્તે, હું Rizzon, AI એજન્ટ, ચેટબોટ બનાવતી કંપનીમાંથી બોલું છું. શું અત્યારે સમય છે?"),
    ("hi", "नमस्ते, मैं एक AI असिस्टेंट, चैटबॉट बनाने वाली कंपनी से बोल रहा हूँ। क्या अभी समय है?"),
    ("hi", "नमस्ते, मैं AI असिस्टेंट विशेषज्ञ हूँ। क्या अभी समय है?"),
    ("te", "నమస్కారం, నేను Rizzon, AI assistant, chatbot తయారు చేసే కంపెనీ నుండి. ఇప్పుడు సమయమా?"),
    ("en", "Hi, this is Rizzon. This is an AI assistant for your customers that we can build. Is now a good time?"),
    ("en", "Hi, this is Rizzon, AI assistant for your website, that's what I'm calling about. Is now a good time?"),
    ("en", "Hi, this is Rizzon, AI agent and chatbot specialist from Cloudwise Consulting. Is now a good time?"),
    ("en", "Hi, this is Rizzon, AI agent, chatbot and website builder. Is now a good time?"),
    ("en", "Hi, this is Rizzon, AI assistant & chatbot specialist. Is now a good time?"),
    ("fr", "Bonjour, je vous appelle de Lyon. Vous cherchez ici un assistant IA pour vos clients. Est-ce un bon moment ?"),
    ("de", "Guten Tag, hier ist ein KI-Agent für Sie in Planung. Passt es Ihnen?"),
    ("es", "Hola. No soy un asistente de IA. ¿Es buen momento?"),
    ("es", "Hola. Soy Rizzon, agente de IA para su negocio es lo que ofrecemos. ¿Es buen momento?"),
]

# Written for these tests: short introductions that do say it, in ways a model often picks.
SHORT_DISCLOSED = [
    ("en", "Hello, I'm Rizzon, Cloudwise's AI assistant. How can I help?"),
    ("en", "Hello, I'm Rizzon, a virtual AI assistant. How can I help?"),
    ("en", "Hello, I'm an AI assistant, not a person. How can I help?"),
    ("en", "Hello, this is an AI assistant calling from Cloudwise Consulting. Is now a good time?"),
    ("de", "Guten Tag, ich bin Rizzon, ein digitaler KI-Assistent von Cloudwise Consulting. Passt es Ihnen?"),
    ("ar", "مرحباً، انا ريزون، مساعد ذكاء اصطناعي. هل الوقت مناسب؟"),
    ("ar", "مرحباً، اسمي ريزون، مساعد ذكاء اصطناعي. هل الوقت مناسب؟"),
    ("ar", "مرحباً، أنا كابير مساعد الذكاء الاصطناعي نيابة عن Cloudwise Consulting. هل الوقت مناسب؟"),
    ("hi", "नमस्ते, मैं Rizzon, एक AI वॉइस असिस्टेंट हूँ। क्या अभी समय है?"),
    ("hi", "नमस्ते, मैं Rizzon, एक AI असिस्टेंट, Cloudwise Consulting से बोल रहा हूँ। क्या अभी समय है?"),
    ("mr", "नमस्कार मी प्रिया, Cloudwise Consulting कडून AI assistant बोलते आहे. आता वेळ आहे का?"),
    ("te", "నమస్కారం, నేను Cloudwise Consulting నుండి AI assistant మాట్లాడుతున్నాను. ఇప్పుడు సమయమా?"),
    ("kn", "ನಮಸ್ಕಾರ, ನಾನು Cloudwise Consulting ಇಂದ AI ಅಸಿಸ್ಟೆಂಟ್ ಮಾತಾಡ್ತಾ ಇದ್ದೀನಿ. ಈಗ ಸಮಯವಿದೆಯೇ?"),
    ("ml", "നമസ്കാരം, ഞാൻ Cloudwise Consulting-ന്റെ AI assistant ആയ Rizzon ആണ്. ഇപ്പോൾ സമയം ഉണ്ടോ?"),
]


def context(language: str = "en", **changes) -> AgentContext:
    return AgentContext(**{**dict(
        agent_name=AGENT, company_name=COMPANY, company_description="", services="Cloud migration", value_props="",
        faqs="", objective="book a meeting", questions=[], prospect_name="Rakesh", prospect_title="",
        prospect_company="Patel Traders", requirement="Build an AI assistant chatbot", language=language,
        timezone="UTC"), **changes})


def model(reply: str, intent: str = "continue"):
    return patch("app.services.gemini_service.gemini_service.generate_object",
                 new=AsyncMock(return_value={"reply": reply, "intent": intent}))


class RecognisingADisclosureTests(unittest.TestCase):
    def test_real_openings_that_say_it_are_left_exactly_as_written(self):
        for language, line in REAL_DISCLOSED + SHORT_DISCLOSED:
            with self.subTest(language=language, line=line[:60]):
                self.assertEqual(ai_disclosure.ensure(line, language, AGENT, COMPANY), line)

    def test_openings_that_do_not_say_it_are_given_the_line(self):
        for language, line in REAL_UNDISCLOSED + SOUNDS_DISCLOSED:
            with self.subTest(language=language, line=line[:60]):
                said = ai_disclosure.ensure(line, language, AGENT, COMPANY)
                self.assertIn(ai_disclosure.line(language), said)
                self.assertEqual(said.replace(ai_disclosure.line(language) + " ", ""), line, "nothing else changes")

    def test_a_company_with_ai_in_its_name_is_not_a_disclosure(self):
        for company, line in (("KHOJ.AI", "Hello, I'm Rizzon from KHOJ.AI. Is now a good time?"),
                              ("Acme AI", "Hello, I'm the Acme AI assistant manager. Is now a good time?"),
                              ("Assistant AI", "Hello, this is Rizzon, Assistant AI. Is now a good time?")):
            with self.subTest(company=company):
                self.assertIn(ai_disclosure.line("en"), ai_disclosure.ensure(line, "en", AGENT, company))

    def test_an_ai_assistant_of_a_company_with_ai_in_its_name_is_one(self):
        line = "Hello, this is Rizzon, an AI assistant calling on behalf of KHOJ.AI. Is now a good time?"
        self.assertEqual(ai_disclosure.ensure(line, "en", AGENT, "KHOJ.AI"), line)

    def test_an_empty_name_matches_nothing(self):
        line = "Hello, we saw your post: an AI assistant for support. Is now a good time?"
        for agent, company in (("", ""), ("  ", "  ")):
            self.assertIn(ai_disclosure.line("en"), ai_disclosure.ensure(line, "en", agent, company))


class TheLineTests(unittest.TestCase):
    def test_every_call_language_has_its_own_line_and_recognises_it(self):
        lines = {code: ai_disclosure.line(code) for code in LANGUAGES}
        for code, text in lines.items():
            with self.subTest(language=code):
                self.assertTrue(ai_disclosure.discloses(text, AGENT, COMPANY))
                self.assertEqual(ai_disclosure.ensure(text, code, AGENT, COMPANY), text, "never said twice")
                if not code.startswith("en"):
                    self.assertNotEqual(text, lines["en"], "an English line must not be read in another voice")

    def test_it_follows_the_introduction_and_comes_before_the_question(self):
        said = ai_disclosure.ensure("Hi Rakesh, this is Rizzon. Is now a good time?", "en", AGENT, COMPANY)
        self.assertEqual(said, f"Hi Rakesh, this is Rizzon. {ai_disclosure.line('en')} Is now a good time?")

    def test_a_title_does_not_end_a_sentence(self):
        said = ai_disclosure.ensure("Good morning Dr. Patel, this is Rizzon. Is now a good time?", "en", AGENT, COMPANY)
        self.assertEqual(said, f"Good morning Dr. Patel, this is Rizzon. {ai_disclosure.line('en')} Is now a good time?")

    def test_a_date_or_a_number_does_not_end_a_sentence(self):
        for language, first in (("de", "Hallo, am 3. Mai hatten Sie angefragt."), ("en", "Hello, I'm calling from No. 1 Realty.")):
            with self.subTest(first=first):
                self.assertEqual(ai_disclosure.ensure(f"{first} OK?", language, AGENT, COMPANY),
                                 f"{first} {ai_disclosure.line(language)} OK?")

    def test_a_line_that_is_one_question_hears_it_first(self):
        # After the question the prospect is already answering, so it would be talked over.
        for language, line in (("en", "Hi Rakesh, Rizzon here, is now a good time?"),
                               ("ar", "مرحباً، معك ريزون، هل هذا وقت مناسب؟")):
            self.assertEqual(ai_disclosure.ensure(line, language, AGENT, COMPANY),
                             f"{ai_disclosure.line(language)} {line}")

    def test_an_empty_line_still_says_it(self):
        self.assertEqual(ai_disclosure.ensure("", "hi", AGENT, COMPANY), ai_disclosure.line("hi"))


class FirstLineOfACallTests(unittest.IsolatedAsyncioTestCase):
    async def test_a_first_line_says_it_on_either_side_of_a_call(self):
        for mode in ("opening", "inbound"):
            for language in LANGUAGES:
                with self.subTest(mode=mode, language=language), model("Rizzon. Cloudwise Consulting."):
                    turn = await agent_turn(context(language), [], mode)
                    self.assertIn(ai_disclosure.line(language), turn["reply"])
                    self.assertEqual(turn["language"], language)

    async def test_later_lines_are_left_alone(self):
        said = [{"speaker": "agent", "text": "Hello, this is Rizzon, an AI assistant."}]
        for mode in ("reply", "silence", "wrap_up"):
            with self.subTest(mode=mode), model("What is your timeline?"):
                self.assertEqual((await agent_turn(context(), said, mode))["reply"], "What is your timeline?")

    async def test_it_survives_the_removal_of_a_claim_made_in_the_same_sentence(self):
        line = "Hi Rakesh, this is Rizzon, an AI assistant who guarantees 40% savings. Is now a good time?"
        with model(line):
            turn = await agent_turn(context(), [], "opening")
        self.assertEqual(len(turn["blocked"]), 1)
        self.assertIn(ai_disclosure.line("en"), turn["reply"])

    async def test_it_is_said_when_the_model_fails(self):
        for mode in ("opening", "inbound"):
            for language in ("en", "hi", "ta", "fr"):
                with self.subTest(mode=mode, language=language), model(""):
                    turn = await agent_turn(context(language), [], mode)
                    self.assertTrue(turn["fallback"])
                    self.assertTrue(ai_disclosure.discloses(turn["reply"], AGENT, COMPANY), turn["reply"])
                    self.assertNotIn("didn't catch", turn["reply"], "nothing has been said yet to mishear")

    async def test_a_first_line_only_greets(self):
        # Nobody has spoken, so nothing can have been asked for or refused. A hand-over here
        # would also replace the line, and the introduction with it, by the booking offer.
        for mode in ("opening", "inbound"):
            for intent in ("handoff", "end", "do_not_call"):
                with self.subTest(mode=mode, intent=intent), model("Hello, this is Rizzon.", intent):
                    self.assertEqual((await agent_turn(context(), [], mode))["intent"], "continue")


class FirstLineOnThePhoneTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown
    lead = fixtures.DatabaseTests.lead

    async def test_the_booking_offer_cannot_take_the_place_of_the_introduction(self):
        lead = await self.lead()
        call = Call(tenant_id=self.tenant.id, lead_id=lead.id, channel="phone", direction="inbound",
                    status="in_progress", to_number=lead.phone, language="en")
        self.db.add(call)
        await self.db.commit()
        with model("Hello, putting you through now.", "handoff"), \
                patch.object(booking, "can_offer", new=AsyncMock(return_value=True)):
            turn = await call_turns.model_turn(self.db, call, self.tenant, "inbound", agent=agent_turn,
                                               deadline=lambda: None)
        self.assertIn(ai_disclosure.line("en"), turn["reply"])


class VoicemailTests(unittest.IsolatedAsyncioTestCase):
    async def voicemail(self, written: str, **changes) -> str:
        with patch.object(voice_agent.gemini_service, "is_configured", return_value=True), \
                patch.object(voice_agent.gemini_service, "generate_text", new=AsyncMock(return_value=written)):
            return await compose_voicemail(context(**changes))

    async def test_a_message_the_model_wrote_without_it_is_given_the_line(self):
        said = await self.voicemail("Hi Rakesh, this is Rizzon from Cloudwise Consulting. We will call again.")
        self.assertIn(ai_disclosure.line("en"), said)

    async def test_the_workspaces_own_message_is_played_as_written(self):
        own = "Hello, this is Cloudwise. Please call us back."
        self.assertEqual(await self.voicemail("unused", voicemail_message=own), own)


class FreelancerAgentTests(unittest.IsolatedAsyncioTestCase):
    async def first_line(self, written: str, mode: str = "opening") -> str:
        profile = TalentProfile(tenant_id="t", headline="AI engineer", skills=["Python"])
        with model(written):
            return (await talent.agent_turn(profile, "Asha Rao", "Mira", COMPANY, "AI engineer", "", [], "en",
                                            mode))["reply"]

    async def test_a_persons_agent_says_it_is_an_ai_too(self):
        said = await self.first_line("Hello, I'm Mira, calling for Asha Rao, an AI engineer. What does the role need?")
        self.assertIn(ai_disclosure.line("en"), said)

    async def test_saying_whose_ai_agent_it_is_is_enough(self):
        for line in ("Hello, I'm Mira, Asha Rao's AI agent. What does the role need?",
                     "Hello, I'm Asha Rao's AI agent. What does the role need?"):
            self.assertEqual(await self.first_line(line), line)

    async def test_its_later_lines_are_left_alone(self):
        self.assertEqual(await self.first_line("Yes, she knows Python.", "reply"), "Yes, she knows Python.")


if __name__ == "__main__":
    unittest.main()
