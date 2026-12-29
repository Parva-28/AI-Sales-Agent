"""
Making sure the agent's first words say that it is an AI.

The prompt asks for it, and the model usually obeys: on 30 Dec 2026, 13 of 68
real openings in the 17 call languages did not. So the first line of a call is
checked here before it is spoken, and one scripted sentence is added when it
does not say so.

Finding the letters "AI" proves nothing. "This is Rizzon, I see you want an AI
assistant built" names the prospect's project, and many companies have AI in
their name. A line counts only when the speaker says it of itself ("I'm Rizzon,
an AI assistant", "मैं Cloudwise की AI असिस्टेंट हूँ"). Any wording that is not
recognised gets the sentence too: hearing it twice is harmless, never hearing it
is not.
"""

from __future__ import annotations

import logging
import re
import unicodedata

logger = logging.getLogger(__name__)

# What is added, in every call language (languages.LANGUAGES). It says "not a person" so
# that it still reads naturally after an introduction the patterns below did not recognise.
LINES = {
    "en": "I'm an AI assistant, not a person.",
    "hi": "मैं एक AI असिस्टेंट हूँ, इंसान नहीं।",
    "bn": "আমি একটি AI সহকারী, মানুষ নই।",
    "ta": "நான் ஒரு AI உதவியாளர், மனிதர் அல்ல.",
    "te": "నేను AI అసిస్టెంట్‌ని, మనిషిని కాదు.",
    "kn": "ನಾನು AI ಸಹಾಯಕ, ಮನುಷ್ಯನಲ್ಲ.",
    "ml": "ഞാൻ ഒരു AI അസിസ്റ്റന്റാണ്, മനുഷ്യനല്ല.",
    "mr": "मी एक AI असिस्टंट आहे, माणूस नाही.",
    "gu": "હું એક AI આસિસ્ટન્ટ છું, માણસ નથી.",
    "pa": "ਮੈਂ ਇੱਕ AI ਅਸਿਸਟੈਂਟ ਹਾਂ, ਇਨਸਾਨ ਨਹੀਂ।",
    "es": "Soy un asistente de IA, no una persona.",
    "fr": "Je suis un assistant IA, pas une personne.",
    "de": "Ich bin ein KI-Assistent, kein Mensch.",
    "pt": "Sou um assistente de IA, não uma pessoa.",
    "ar": "أنا مساعد ذكاء اصطناعي، ولست شخصًا حقيقيًا.",
}

# Joiners and soft hyphens inside words, and Arabic vowel marks: written or not, the same word.
_INVISIBLE = re.compile("[\u00ad\u200b-\u200d\u064b-\u0652]")
_SAME_SIGN = str.maketrans({"\u2010": "-", "\u2011": "-", "’": "'"})


def _plain(text: str) -> str:
    return _INVISIBLE.sub("", unicodedata.normalize("NFC", text)).translate(_SAME_SIGN)


# ───────────────────────────── "AI assistant" ─────────────────────────────

# Every form is spelled out rather than matched by its beginning: these languages join "about",
# "for" and "to" to the noun, and "AI असिस्टंटबद्दल बोलतोय" is "speaking about the AI assistant".
#
# The abbreviation is matched in capitals only: "ai" is a word in French and in Hinglish. A dot
# before it is a web address or a company name ("KHOJ.AI").
_AI = (r"(?:(?<![A-Za-z.])(?:AI|A\.I\.|IA|KI)(?![A-Za-z])"
       r"|(?i:artificial intelligence|inteligencia artificial|intelligence artificielle|inteligência artificial)"
       r"|ए\.?\s?आई\.?|ए\.?\s?आय\.?|એ\.?\s?આઈ\.?|এ\.?\s?আই\.?|ਏ\.?\s?ਆਈ\.?|ஏ\.?\s?ஐ\.?|ఏ\.?\s?ఐ\.?|ಎ\.?\s?ಐ\.?|എ\.?\s?ഐ\.?)")
_LATIN_NOUN = r"(?i:assistant|assistante|asistente|assistente|assistent|assistentin|agent|agente)(?![A-Za-z-])"
_INDIAN_NOUN = (
    rf"(?:{_LATIN_NOUN}"
    r"|असिस्ट(?:ें|ैं|ं|ॅ|ेन्|न्|ॅन्)ट|सहायक|सहायिका|सहाय्यक|सहाय्यिका|एजेंट|एजेन्ट|एजंट"
    r"|[આઅએ]સિસ્ટે?(?:ન્|ં)ટ|સહાયક|સહાયિકા|એજે?(?:ન્|ં)ટ"
    r"|অ্যাসিস্ট(?:্যান্|েন্|ান্)ট|সহকারী|সহকারি|সহায়ক|সহায়িকা|এজেন্ট"
    r"|ਅਸਿਸਟ(?:ੈਂ|ੇਂ|ੰ)ਟ|ਸਹਾਇਕ|ਏਜੰਟ|ਏਜੇਂਟ"
    r"|உதவியாளர்|உதவியாளன்|அசிஸ்டெ?(?:ன்|ண்)ட்|ஏஜெ?(?:ன்|ண்)ட்"
    r"|(?:అసిస్టె?ంట్|ఏజెంట్|సహాయకు(?:డి|రాలి))(?:ని|ను)?|సహాయకుడు|సహాయకురాలు"
    r"|ಅಸಿಸ್ಟೆ?ಂಟ್|ಸಹಾಯಕ[ಿ]?|ಸಹಾಯಕ[ನಳ]ು|ಏಜೆಂಟ್"
    r"|(?:അസിസ്റ്റ|ഏജ)(?:ന്റ|ൻറ|ൻ്റ)(?:്|ാണ്|ായ)|സഹായി(?:യാണ്|യായ)?)")
_KIND = r"(?:(?:sales|voice|virtual|phone|powered|based|सेल्स|वॉइस|वॉयस|સેલ્સ|વોઇસ|সেলস|ভয়েস)[\s-]+)?"

# ───────────────────────────── ...said by the speaker of itself ─────────────────────────────

_CLAUSE = r"(?:^|[.,!?؟،:–—-]\s*)"

# European languages: "I'm", the agent's own name ({name}), or "this is" where a clause begins.
_SPEAKER = (r"(?:(?<![A-Za-z])(?<![Nn]o )(?<![Nn]ão )(?:{name}|(?i:I'm|I am|soy|je suis|ich bin|sou))"
            rf"|{_CLAUSE}(?i:this is|ici|hier ist|hier spricht|aqui é|aqui fala))(?![A-Za-z])")
_ARTICLE = (r"(?:[\s,–—-]|(?<=[\s,–—-])(?:(?i:here|an|a|the|your|virtual|digital|automated|un|una|el|la|su|une|le|votre"
            r"|ein|eine|der|die|Ihr|Ihre|digitaler|digitale|um|uma|o|seu|sua)(?![A-Za-z])|[^\s.,!?']+'s)|l'|'s)*")
# What may come next. Anything else would make it a thing ("an AI assistant project"), one of
# several things ("AI agent, chatbot and website builder") or an offer ("for your website").
_OFFER = (r"(?!\s+(?:you|your|a|an|the|our|Sie|Ihr\w*|ein\w*|den|die|das|unser\w*|su|sus|tu|votre|vos|seu|sua|un|una|une"
          r"|um|uma)\b)")
_END = r"\s*(?:$|[.!?–—-])"
_THEN = (rf"(?={_END}|\s*,?\s+(?:{{name}}|calling|phoning|speaking|working|acting|helping|representing|here|on behalf"
         rf"|not a|kein|der|(?:from|for|of|with|at|von|für|bei){_OFFER})(?![A-Za-z]))")
_THEN_ROMANCE = (rf"(?={_END}|\s*,?\s+(?:{{name}}|d'|(?:no una|não uma|pas une|en nombre|em nome|au nom|chez"
                 rf"|(?:de|da|do|del|pour|para){_OFFER})(?![A-Za-z])))")
_EUROPEAN = _plain(
    rf"{_SPEAKER}{_ARTICLE}(?:{_AI}[\s-]*{_KIND}{_LATIN_NOUN}(?:{_THEN}|{_THEN_ROMANCE})"
    rf"|{_LATIN_NOUN}(?:\s(?:virtual|virtuel|virtuelle|vocal|vocale))?\s(?:de |d'|con |com )?{_AI}{_THEN_ROMANCE})")

# Arabic: "I'm / my name is / you're with" where a clause begins. "معكم" inside one is only "with
# you". A name in between needs its comma, unless it is followed by "the AI assistant" and does
# not look like a verb or a preposition ("I build", "I'm from", "I'm not").
_ARABIC_NOUN = r"(?:مساعد|مساعدة|وكيل|وكيلة)(?:\sافتراضي|\sافتراضية)?\s"
_ARABIC = _plain(
    rf"{_CLAUSE}و?(?:(?:أنا|انا)\s+(?:{_ARABIC_NOUN})(?:يعمل )?(?:بال|ال)?ذكاء (?:ال)?[اإ]صطناعي"
    rf"|(?:أنا|انا|اسمي|معك|معكم)\s+(?!لست|ليس|لا\s)[^\s،,.!?؟]+(?:\s+(?!لست|ليس|لا\s)[^\s،,.!?؟]+){{0,2}}\s*[،,]\s*{_ARABIC_NOUN}"
    r"(?:يعمل )?(?:بال|ال)?ذكاء (?:ال)?[اإ]صطناعي"
    rf"|(?:أنا|انا|معك|معكم)\s+(?![أآال]|من\s|في\s|عن\s|على\s|مع|بخصوص|بشأن|بصدد|حول|غير)[^\s،,.!?؟]+\s+{_ARABIC_NOUN}"
    r"الذكاء ال[اإ]صطناعي)")

# Indian languages: "I ... AI assistant" and then "am", "as", "speaking", the company or the
# end of the sentence, with no "you" or "we" in between: those are about what the prospect
# wants or what the company makes. A comma alone may be the start of a list of products.
_I = "मैं|मी|હું|ਮੈਂ|আমি|நான்|నేను|ನಾನು|ഞാൻ|ഞാന്"
_AM = (r"हूँ|हूं|बोल(?: रह|त)|के रूप में|के तौर पर|आहे|म्हणून|છું|બોલ(?:ી રહ|ું)|તરીકે|ਹਾਂ|ਬੋਲ ਰਹ|ਵਜੋਂ|হিসেবে|হিসাবে|বলছি"
       r"|பேசு(?:ற|கிற)|(?:ని\s+)?మాట్లాడుతు|ಮಾತನಾಡುತ್ತ|ಮಾತಾಡ(?:್ತ|ುತ್ತ)|ಆಗಿ|ആണ്|ആയ|സംസാരിക്കുന്ന")
_OWNER = "\x01"  # stands in the text where the company's name was
_INDIAN = _plain(rf"(?:^|(?<=[\s,–—-]))(?:{_I})(?=[\s,])(?P<between>[^.!?।:]{{0,90}}?){_AI}[\s-]*{_KIND}{_INDIAN_NOUN}"
                 rf"(?:\s+{{name}})?(?:\s*(?:$|[.!?।–—]|,\s*{_OWNER})|\s+(?:{_AM}))")
_NOT_I = re.compile(_plain(r"(?<![^\s,–—-])(?:आप|तुम|તમ|આપ|ਤੁਹਾ|ਤੁਸ|আপন|உங்க|நீங்க|మీ|ನಿಮ್ಮ|ನೀವು|നിങ്ങ|താങ്ക"
                           r"|हम|आम्ही|आमच|અમે|અમાર|ਅਸੀਂ|ਸਾਡ|আমরা|আমাদের|நாங்க|எங்க|మేము|మా\s|ನಾವು|ನಮ್ಮ|ഞങ്ങ|നമ്മ)"))

# ───────────────────────────── Where the sentence goes ─────────────────────────────

_SENTENCE_END = re.compile(r"[.!?।؟](?=\s)")
# A full stop after one of these belongs to the word: "Good morning Dr. Patel", "am 3. Mai".
_SHORTENED = re.compile(r"(?:^|\s)(?:[A-Za-z]|\d{1,2}|No|Nr|Mr|Mrs|Ms|Dr|Prof|Sr|Sra|Dra|Mme|Hr|Fr|St|Ltd|Pvt|Inc|Co|डॉ|श्री|ડૉ|ડો|શ્રી|ডা|ড"
                        r"|ਡਾ|ਸ਼੍ਰੀ|திரு|டாக்டர்|డా|శ్రీ|ಡಾ|ಶ್ರೀ|ഡോ|ശ്രീ|د|أ)$")


def line(language: str) -> str:
    """The scripted sentence in a call language."""
    return LINES.get((language or "en").split("-")[0].lower(), LINES["en"])


def discloses(text: str, agent_name: str, speaks_for: str) -> bool:
    """Whether the speaker says in `text` that it is an AI assistant or agent."""
    text = _plain(text)
    if any(_plain(said) in text for said in LINES.values()):
        return True
    owner = _plain(speaks_for or "").strip()
    if owner:
        text = re.sub(re.escape(owner), _OWNER, text, flags=re.I)
    name = re.escape(_plain(agent_name or "").strip()) or r"(?!)"  # an empty name matches nothing
    if re.search(_EUROPEAN.replace("{name}", name), text.replace(_OWNER, "")) or re.search(_ARABIC, text):
        return True
    return any(not _NOT_I.search(found["between"]) for found in re.finditer(_INDIAN.replace("{name}", name), text))


def ensure(text: str, language: str, agent_name: str, speaks_for: str) -> str:
    """`text`, with the scripted sentence added when the speaker does not say it is an AI.

    `speaks_for` is the company or person it represents, whose name is never evidence.
    """
    if discloses(text, agent_name, speaks_for):
        return text
    logger.info("A first line did not say that it is an AI; the scripted sentence was added (%s)", language)
    said, text = line(language), text.strip()
    end = next((found.end() for found in _SENTENCE_END.finditer(text)
                if not (found[0] == "." and _SHORTENED.search(text[:found.start()]))), len(text))
    first, rest = text[:end], text[end:].strip()
    if not first or first[-1] in "?؟":
        return f"{said} {text}".strip()  # after a question the prospect is already answering
    if first[-1] not in ".!।":
        first += "."
    return f"{first} {said} {rest}".strip()
