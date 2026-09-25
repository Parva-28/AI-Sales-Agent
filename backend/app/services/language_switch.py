"""
Live language switching on a call.

The language chosen when a call is placed is only where it starts. The prospect
can change it at any point, by asking ("Can we speak in Hindi?", "Hindi mein baat
karo", "Gujarati ma vaat kariye?") or simply by answering in another language.
`call.language` is always the language the agent is speaking now, so everything
that reads it — the prompt, speech recognition, text-to-speech, the booking offer
— follows the switch. `call.language_state` keeps the rest:

    initial   the language the call started in
    reason    why the current language is in use: initial | explicit | detected
    since     transcript index of the prospect turn that set it (-1 at the start)
    turn      transcript index of the last prospect turn evaluated (never goes back)
    pending   {"language", "count"}: evidence for another language, still building up
    events    [{from, to, reason, turn, at}]: every switch, for the call page and logs

The decision for a turn is made in code, from the finished utterance and whatever
the recognizer reports, never by the model — what a caller says cannot change the
rules, only which of them applies. `decide` is pure; `apply` stores the result.

Decision policy, per finalised prospect turn:

1. An explicit request wins and takes effect on the very next reply. A negated
   language is dropped ("Hindi mein nahi, English mein bolo" means English). A
   language that is only mentioned ("My customer speaks Hindi", "a Hindi
   website") is not a request. Two candidate languages, or "another language",
   get a short question back; a language we cannot speak gets an apology and the
   ones we can. Saying "not English" while English is in use moves to the
   language the prospect is actually speaking, else the one used before.
2. Otherwise the turn is scored: words in a native script, and the function
   words of transliterated speech ("mujhe", "hai", "ke"; "the", "we", "what").
   Names, numbers, product terms, and "haan", "okay", "theek hai" carry no
   weight. Strong evidence for another supported language switches now. Weak
   evidence must come again on a later turn before it does. Speech that mixes
   two languages about evenly (Hinglish) changes nothing. Both ways of switching
   stay available for the whole call.
3. A language the prospect asked for is protected, not locked. For the next
   EXPLICIT_HOLD_TURNS prospect turns, only strong evidence counts and it must
   hold on two turns in a row; after that one clear sentence in another language
   switches. Weak or mixed speech never undoes an explicit choice. So
   "Hindi mein bolo", then later a clear English sentence, goes back to English.
4. After a switch the agent made on its own, only strong evidence counts and it
   must hold for two turns — for the next COOLDOWN_TURNS turns, and always for a
   move back to the language it just left — so mixed speech cannot flip the call
   back and forth.
5. The recognizer's own language label is a second opinion, used only with its
   probability (Sarvam returns both; Twilio returns neither, and its Confidence
   is about the words, not the language). Below 0.6 it is ignored.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any, Optional

from app.config import settings
from app.models.db_models import Call, utcnow
from app.services.languages import LANGUAGES, get_language, phone_switching

logger = logging.getLogger(__name__)

# How long, in prospect turns, a switch the agent made on its own is protected.
COOLDOWN_TURNS = 3
# How long, in prospect turns, a language the prospect asked for is protected.
EXPLICIT_HOLD_TURNS = 2
# Consecutive turns of evidence needed when one turn is not enough.
CONFIRM_TURNS = 2
MIN_STT_PROBABILITY = 0.6
STRONG_STT_PROBABILITY = 0.85
MAX_EVENTS = 20

ACTION_INTENTS = {"handoff", "interested", "callback", "not_interested", "do_not_call"}


def base(code: Optional[str]) -> str:
    return (code or "en").split("-")[0].lower()


def english_for(language: Optional[str]) -> str:
    """The English to fall back to without changing voice family where possible."""
    if base(language) == "en" and language in LANGUAGES:
        return language  # type: ignore[return-value]
    return "en-IN" if get_language(language)["sarvam"] else "en"


def spoken_name(code: Optional[str]) -> str:
    return _NAMES["en"].get(base(code), get_language(code)["name"])


# ───────────────────────────── Recognition settings ─────────────────────────────


def gather_speech(language: str) -> dict[str, Any]:
    """Speech-recognition attributes for a Twilio <Gather> while `language` is in use.

    Twilio documents language="multi" only with speechModel="deepgram_nova-3", and a
    named speech model only with a whole-number speechTimeout. A call in a language
    that model cannot recognise keeps that language's own recognizer.
    """
    if phone_switching(language) == "automatic":
        return {"language": "multi", "speech_model": "deepgram_nova-3",
                "speech_timeout": str(max(1, settings.multilingual_speech_timeout_seconds))}
    return {"language": get_language(language)["bcp47"], "speech_timeout": "auto"}


def sarvam_stt_code(language: str) -> Optional[str]:
    """The Sarvam `language_code` to transcribe with: "unknown" asks it to detect."""
    sarvam = get_language(language)["sarvam"]
    if not sarvam:
        return None
    return "unknown" if settings.multilingual_stt else sarvam


# ───────────────────────────── Lexicon ─────────────────────────────

_NAMES: dict[str, dict[str, str]] = {
    "en": {"en": "English", "hi": "Hindi", "gu": "Gujarati", "mr": "Marathi", "bn": "Bengali", "ta": "Tamil",
           "te": "Telugu", "kn": "Kannada", "ml": "Malayalam", "pa": "Punjabi", "es": "Spanish", "fr": "French",
           "de": "German", "pt": "Portuguese", "ar": "Arabic"},
    "hi": {"en": "अंग्रेज़ी", "hi": "हिंदी", "gu": "गुजराती", "mr": "मराठी", "bn": "बांग्ला", "ta": "तमिल",
           "te": "तेलुगु", "kn": "कन्नड़", "ml": "मलयालम", "pa": "पंजाबी", "es": "स्पेनिश", "fr": "फ़्रेंच",
           "de": "जर्मन", "pt": "पुर्तगाली", "ar": "अरबी"},
    "gu": {"en": "અંગ્રેજી", "hi": "હિન્દી", "gu": "ગુજરાતી", "mr": "મરાઠી", "bn": "બંગાળી", "ta": "તમિલ",
           "te": "તેલુગુ", "kn": "કન્નડ", "ml": "મલયાલમ", "pa": "પંજાબી", "es": "સ્પેનિશ", "fr": "ફ્રેન્ચ",
           "de": "જર્મન", "pt": "પોર્ટુગીઝ", "ar": "અરબી"},
}

# Language names as spoken or transcribed. Latin names match whole words; native
# names match as a prefix, because Indian languages attach "in" to the word
# (ગુજરાતીમાં, हिंदीमध्ये, தமிழில்).
_LATIN_NAMES = {
    "english": "en", "inglish": "en", "angrezi": "en", "angreji": "en", "angrezee": "en", "inglés": "en",
    "ingles": "en", "anglais": "en", "englisch": "en", "inglês": "en",
    "hindi": "hi", "gujarati": "gu", "gujrati": "gu", "gujarathi": "gu", "marathi": "mr", "bengali": "bn",
    "bangla": "bn", "tamil": "ta", "telugu": "te", "kannada": "kn", "malayalam": "ml", "punjabi": "pa",
    "panjabi": "pa", "spanish": "es", "español": "es", "espanol": "es", "french": "fr", "français": "fr",
    "francais": "fr", "german": "de", "deutsch": "de", "portuguese": "pt", "português": "pt",
    "portugues": "pt", "arabic": "ar",
}
_NATIVE_NAMES = (
    ("अंग्रेज़ी", "en"), ("अंग्रेजी", "en"), ("इंग्लिश", "en"), ("ઇંગ્લિશ", "en"), ("અંગ્રેજી", "en"),
    ("ইংরেজি", "en"), ("ইংলিশ", "en"), ("ஆங்கில", "en"), ("இங்கிலீஷ", "en"), ("ఇంగ్లీష", "en"),
    ("ಇಂಗ್ಲಿಷ", "en"), ("ഇംഗ്ലീഷ", "en"), ("ਅੰਗਰੇਜ਼ੀ", "en"), ("ਅੰਗਰੇਜੀ", "en"), ("الإنجليزية", "en"),
    ("انجليزي", "en"), ("إنجليزي", "en"),
    ("हिंदी", "hi"), ("हिन्दी", "hi"), ("હિન્દી", "hi"), ("હિંદી", "hi"), ("হিন্দি", "hi"), ("ஹிந்தி", "hi"),
    ("హిందీ", "hi"), ("ಹಿಂದಿ", "hi"), ("ഹിന്ദി", "hi"), ("ਹਿੰਦੀ", "hi"),
    ("ગુજરાતી", "gu"), ("गुजराती", "gu"), ("मराठी", "mr"), ("বাংলা", "bn"), ("बंगाली", "bn"),
    ("बांग्ला", "bn"), ("தமிழ", "ta"), ("तमिल", "ta"), ("తెలుగు", "te"), ("तेलुगु", "te"), ("ಕನ್ನಡ", "kn"),
    ("कन्नड", "kn"), ("മലയാള", "ml"), ("मलयालम", "ml"), ("ਪੰਜਾਬੀ", "pa"), ("पंजाबी", "pa"),
    ("स्पेनिश", "es"), ("फ्रेंच", "fr"), ("फ़्रेंच", "fr"), ("अरबी", "ar"), ("العربية", "ar"), ("عربي", "ar"),
)
# Languages people ask for that this pipeline cannot speak.
_UNSUPPORTED = {
    "urdu": "Urdu", "odia": "Odia", "oriya": "Odia", "assamese": "Assamese", "nepali": "Nepali",
    "konkani": "Konkani", "sindhi": "Sindhi", "kashmiri": "Kashmiri", "sanskrit": "Sanskrit",
    "maithili": "Maithili", "bhojpuri": "Bhojpuri", "rajasthani": "Rajasthani", "marwari": "Marwari",
    "haryanvi": "Haryanvi", "tulu": "Tulu", "chinese": "Chinese", "mandarin": "Mandarin",
    "cantonese": "Cantonese", "japanese": "Japanese", "korean": "Korean", "russian": "Russian",
    "italian": "Italian", "dutch": "Dutch", "turkish": "Turkish", "persian": "Persian", "farsi": "Persian",
    "vietnamese": "Vietnamese", "indonesian": "Indonesian", "swahili": "Swahili", "hebrew": "Hebrew",
    "tagalog": "Tagalog", "sinhala": "Sinhala",
}
_UNSUPPORTED_NATIVE = (("उर्दू", "Urdu"), ("ओड़िया", "Odia"), ("ओडिया", "Odia"), ("भोजपुरी", "Bhojpuri"),
                       ("नेपाली", "Nepali"), ("اردو", "Urdu"))
# Recognizer codes for languages we do not speak (Sarvam can detect these).
_UNSUPPORTED_CODES = {"ur", "od", "or", "as", "ne", "kok", "ks", "sd", "sa", "sat", "mni", "brx", "mai", "doi"}

# Words that ask for a way of speaking. English words match exactly, so "speaks"
# (someone else) is not "speak" (to me).
_CUES = {
    "speak", "talk", "continue", "switch", "change", "reply", "respond", "answer", "explain", "converse", "chat",
    "communicate", "prefer", "rather", "comfortable", "better", "easier", "please", "pls", "plz", "kindly",
    "fine", "ok", "okay",
    "baat", "bat", "bolo", "boliye", "boliyega", "bolie", "bolein", "bolenge", "bol", "bolna", "samjhao",
    "samjhaiye", "batao", "bataiye", "chalega", "chalegi", "chalo", "chaliye", "vaat", "vat", "kaho", "kahejo",
    "boljo", "samjavo", "samjao", "sanga", "boluya", "aati", "aata", "theek", "thik",
    "बात", "बोलो", "बोलिए", "बोलिये", "बोलें", "बोलेंगे", "बोल", "समझाओ", "समझाइए", "बताओ", "बताइए", "चलेगा",
    "चलो", "चलिए", "बोला", "सांगा", "बोलूया", "आती", "आता", "ठीक",
    "વાત", "બોલો", "બોલ", "કહો", "બોલજો", "સમજાવો", "ફાવશે", "কথা", "বলুন", "বলো", "பேசுங்க", "பேசுங்கள்",
    "பேசலாமா", "பேசு", "మాట్లాడండి", "మాట్లాడు", "మాట్లాడదాం", "ಮಾತಾಡಿ", "ಮಾತನಾಡಿ", "സംസാരിക്കൂ",
    "സംസാരിക്കാമോ", "പറയൂ", "ਗੱਲ", "ਬੋਲੋ",
    "habla", "hable", "hablemos", "hablar", "parlez", "parle", "parlons", "parler", "sprechen", "sprich",
    "fale", "falar", "falamos", "تكلم", "تحدث", "نتكلم", "نتحدث",
}
# Negation attaches in the direction the language puts it: English "not" comes
# before what it negates ("not in Hindi"), Hindi "nahi" after ("Hindi mein nahi").
_NEGATES_FORWARD = {"not", "never", "don't", "dont", "doesn't", "didn't", "can't", "cant", "cannot", "won't",
                    "non", "nein", "nicht", "kein", "não", "nao", "لا"}
_NEGATES_BACKWARD = {
    "nahi", "nahin", "nai", "mat", "नहीं", "नही", "मत", "नको", "नाही", "નહીં", "નહિ", "નથી", "না", "নয়",
    "ਨਹੀਂ", "இல்லை", "வேண்டாம்", "కాదు", "వద్దు", "లేదు", "ಬೇಡ", "ಇಲ್ಲ", "വേണ്ട", "ഇല്ല",
}
_NEGATIONS = _NEGATES_FORWARD | _NEGATES_BACKWARD | {"no"}
# Words that carry a request without being about anything else. What is left over
# after them is content the reply has to deal with ("...hamara budget 5 lakh hai").
_GLUE = {
    "can", "could", "would", "will", "shall", "you", "we", "us", "me", "i", "i'd", "i'm", "let's", "lets", "let",
    "to", "the", "this", "conversation", "call", "now", "from", "onwards", "here", "rest", "of", "it", "do",
    "does", "is", "are", "be", "go", "on", "with", "a", "bit", "little", "more", "instead", "also", "too",
    "same", "language", "languages", "talking", "speaking", "if", "possible", "for", "sir", "madam",
    "bhasha", "mujhse", "mujhe", "humse", "hamse", "aap", "aapse", "aapko", "hum", "karo", "kariye", "kijiye",
    "karein", "karte", "karenge", "hain", "hai", "se", "ki", "ke", "saath", "sath", "ab", "aage", "yahan",
    "भाषा", "आप", "हम", "मुझसे", "मुझे", "हमसे", "आपसे", "है", "हैं", "से", "करो", "करिए", "कीजिए", "करें",
    "करते", "अब", "આપણે", "કરીએ", "કરો", "હવે", "સાથે", "તમે",
}
# Phrases whose "not" negates nothing, rewritten before reading.
_NEUTRAL_PHRASES = (
    (re.compile(r"\b(can'?t|cannot|couldn'?t|why don'?t|why not)\s+we\b"), "can we"),
    (re.compile(r"\b(don'?t|do not) mind\b|\bno problem\b|\bnot a problem\b|\bno issue\b|\bkoi baat nahi?n?\b"
                r"|कोई बात नहीं"), "fine"),
)
# Someone other than the two people on the call: talk about them is not a request.
_THIRD_PERSON = {
    "he", "she", "they", "his", "her", "their", "them", "customer", "customers", "client", "clients", "team",
    "staff", "people", "employees", "users", "wife", "husband", "mother", "father", "parents", "boss",
    "manager", "workers", "everyone", "someone", "family", "friend", "friends", "kids", "children",
    "speaks", "talks", "woh", "vo", "wo", "unka", "unki", "unke", "unko", "uska", "uski", "usko", "log",
    "वो", "वह", "वे", "उनका", "उनकी", "उनके", "उसका", "उसकी", "लोग", "ग्राहक",
}
# "a Hindi website": the language describes a thing, it is not how to speak.
_NOUN_AFTER = {
    "website", "site", "app", "content", "version", "translation", "translator", "support", "voice", "agent",
    "bot", "speakers", "speaker", "speaking", "market", "markets", "audience", "customers", "clients",
    "users", "news", "channel", "movie", "movies", "song", "songs", "font", "keyboard", "typing", "text",
    "subtitles", "document", "documents", "brochure", "pdf", "page", "pages", "interface", "medium", "school",
    "teacher", "class", "course", "film", "newspaper", "script", "dubbing", "voiceover", "calls", "calling",
    "campaign", "campaigns", "ads", "copy", "belt", "region", "people", "वेबसाइट", "ऐप", "कंटेंट",
}
# Words that can stand beside a bare language name without adding meaning.
_BARE_MARKERS = {"in", "mein", "me", "mai", "mei", "ma", "maa", "में", "मे", "માં", "only", "sirf", "just", "hi",
                 "ही", "please", "pls", "plz", "kindly", "en", "em"}
_GENERIC_REQUEST = re.compile(
    r"\b(another|other|different|which|what)\s+languages?\b|\bdusr[ie]\s+(language|bhasha)\b"
    r"|\bkoi\s+aur\s+(language|bhasha)\b|दूसरी\s*भाषा|कोई\s*और\s*भाषा|अन्य\s*भाषा|બીજી\s*ભાષા")

_TOKEN = re.compile(r"[^\s,.!?;:।॥\"“”‘’()\[\]{}…]+")
_CLAUSE = re.compile(r"[^,.;!?।॥\n…]+[,.;!?।॥\n…]*")
_CLAUSE_SPLIT = re.compile(r"\b(?:but|lekin|balki|instead|magar|par)\b|लेकिन|बल्कि|मगर|પણ|પરંતુ")

# Transliterated function words. Words that are common in more than one of these
# languages (to, me, main, do, is, us, se, na, ha, hi) are left out on purpose.
_LATIN_WORDS: dict[str, set[str]] = {
    "en": {"the", "a", "an", "are", "was", "were", "be", "been", "am", "i", "i'm", "im", "you", "you're", "we",
           "we're", "they", "it", "it's", "my", "your", "our", "their", "this", "that", "that's", "these",
           "those", "what", "what's", "which", "who", "how", "why", "when", "where", "can", "could", "would",
           "will", "should", "does", "did", "have", "has", "had", "for", "of", "and", "but", "or", "in", "on",
           "at", "with", "about", "from", "by", "not", "there", "here", "just", "also", "if", "then", "than",
           "very", "more", "some", "any", "all", "don't", "can't", "let's", "isn't", "need", "want", "know",
           "tell", "get", "like", "give", "its", "much", "many", "been", "doing", "going", "looking"},
    "hi": {"hai", "hain", "hu", "hoon", "hun", "tha", "thi", "nahi", "nahin", "kya", "kyu", "kyun", "kyon",
           "kaise", "kaisa", "kaisi", "kitna", "kitne", "kitni", "kab", "kahan", "kaun", "kon", "mujhe", "mujhko",
           "mera", "meri", "mere", "mai", "hum", "humein", "hame", "hamein", "hamara", "hamari", "hamare",
           "humara", "humari", "humare", "aap", "aapka", "aapki", "aapke", "aapko", "aapse", "tum", "tumhara",
           "tumhe", "yeh", "ye", "woh", "vo", "wo", "ek", "ke", "ki", "ka", "ko", "mein", "mei", "bhi", "sirf",
           "abhi", "pehle", "pahle", "baad", "baare", "bare", "liye", "lie", "saath", "sath", "aur", "lekin",
           "magar", "kyunki", "agar", "toh", "tak", "par", "batao", "bataiye", "bataye", "boliye", "bolo",
           "chahiye", "chahte", "chahta", "chahti", "sakte", "sakta", "sakti", "raha", "rahe", "rahi", "karna",
           "karni", "karo", "kariye", "kijiye", "karte", "karta", "karti", "karenge", "kar", "hoga", "hogi",
           "honge", "gaya", "gayi", "gaye", "diya", "dijiye", "dena", "lena", "dekhiye", "dekho", "samjhao",
           "samjhaiye", "samajh", "zyada", "jyada", "thoda", "bahut", "matlab", "wala", "wali", "wale", "kuch",
           "sab", "koi", "kaunsa", "jab", "tab", "yahan", "wahan", "apna", "apni", "apne", "unka", "uska",
           "iska", "inka", "bhej", "bhejo", "bhejiye", "aati", "aata", "milega", "milegi", "chalega", "hoti",
           "hota", "hote", "kaam", "paisa", "paise", "mahina", "mahine", "saal", "waise", "vaise"},
    "gu": {"che", "chhe", "chu", "chhu", "shu", "tame", "tamne", "tamaro", "tamari", "tamaru", "tamara",
           "mane", "amne", "amaro", "amari", "amaru", "amara", "kem", "ketla", "ketlu", "ketli", "kyare",
           "nathi", "hatu", "hati", "karvu", "karvanu", "joiye", "joie", "saru", "barabar", "ane", "nu",
           "vaat", "kaho", "aapo", "aapjo", "moklo", "mokli", "samjavo", "thase", "jashe", "avse", "etlu",
           "evu", "pachi", "hamna", "atyare", "aapnu", "aapni", "kaik", "badhu"},
    "mr": {"ahe", "aahe", "ahet", "aahet", "kay", "kaay", "mala", "tumhi", "amhi", "tumcha", "tumchi",
           "tumche", "amcha", "amchi", "amche", "sanga", "pahije", "kasa", "kase", "kashi", "zala", "zhala",
           "jhala", "ani", "aani", "madhe", "madhye", "sathi", "nako", "kiti", "kuthe", "kevha"},
    "es": {"el", "los", "las", "es", "estoy", "una", "pero", "yo", "usted", "nosotros", "cómo", "cuánto",
           "cuanto", "quiero", "necesito", "puede", "podemos", "hablar", "gracias", "también", "muy", "más",
           "hola", "bueno", "qué", "porque", "dónde", "cuándo", "tengo", "tiene", "hay", "del", "al", "lo",
           "mi", "este", "eso", "esto"},
    "fr": {"le", "les", "des", "du", "une", "est", "et", "je", "vous", "nous", "il", "elle", "pour", "avec",
           "mais", "qui", "quoi", "comment", "combien", "pas", "oui", "bonjour", "merci", "très", "c'est",
           "j'ai", "suis", "sont", "votre", "notre", "mon", "ce", "cette", "dans", "sur", "ça", "avez",
           "voulez", "pouvez", "aussi", "bien"},
    "de": {"der", "das", "und", "ist", "ich", "sie", "wir", "nicht", "ein", "eine", "mit", "für", "auf",
           "nein", "bitte", "danke", "wie", "warum", "können", "kann", "möchte", "haben", "habe", "sind",
           "mein", "meine", "ihr", "ihre", "unser", "aber", "oder", "auch", "sehr", "gut", "zu", "dem", "noch",
           "schon", "wann"},
    "pt": {"não", "nao", "sim", "é", "estou", "eu", "você", "voce", "nós", "com", "muito", "obrigado",
           "obrigada", "quanto", "quero", "preciso", "pode", "podemos", "falar", "meu", "minha", "seu", "sua",
           "também", "uma", "os", "isso", "isto"},
}
_MARATHI_DEVANAGARI = {"आहे", "आहेत", "नाही", "काय", "मला", "तुम्ही", "आम्ही", "तुमचा", "तुमची", "तुमचे",
                       "आमचा", "आमची", "आमचे", "सांगा", "पाहिजे", "कसे", "कसा", "झाले", "आणि", "मध्ये",
                       "साठी", "नको", "हवे", "हवा", "किती", "कुठे"}
_HINDI_DEVANAGARI = {"है", "हैं", "नहीं", "क्या", "मुझे", "आप", "हम", "आपका", "आपकी", "हमारा", "हमारी",
                     "बताओ", "बताइए", "चाहिए", "कैसे", "था", "थी", "और", "लेकिन", "में", "के", "की", "का",
                     "को", "से", "लिए", "करो", "करिए", "बोलो", "बोलिए", "मेरा", "मेरी"}
# Short answers and backchannels: they say nothing about which language is in use.
_FILLERS = {
    "haan", "han", "haa", "ha", "haanji", "hanji", "ji", "jee", "ok", "okay", "okey", "k", "hmm", "hm",
    "hmmm", "uh", "um", "umm", "ah", "oh", "accha", "achha", "acha", "achcha", "theek", "thik", "yes", "yeah",
    "yep", "yup", "ya", "no", "nope", "sure", "right", "fine", "alright", "hello", "hi", "bye", "thanks",
    "thank", "sorry", "bilkul", "zaroor", "zarur", "sahi", "please", "pls", "plz",
    "हाँ", "हां", "जी", "हम्म", "ओके", "अच्छा", "ठीक", "बिल्कुल", "ज़रूर", "जरूर", "हा", "હા", "હાં", "ના",
    "ઓકે", "sí", "si", "oui", "claro", "vale",
}
_FILLER_PHRASES = re.compile(
    r"\b(theek|thik|accha|acha|achha|sahi)\s+(hai|he|h)\b|\b(haan|han|ha)\s+ji\b|\bji\s+(haan|han)\b"
    r"|\bthank\s+you\b|ठीक\s*है|अच्छा\s*है|हाँ\s*जी|हां\s*जी|जी\s*हाँ|जी\s*हां|બરાબર\s*છે")

_SCRIPTS = (  # (first, last, language); Devanagari is split between Hindi and Marathi
    (0x0900, 0x097F, "deva"), (0x0980, 0x09FF, "bn"), (0x0A00, 0x0A7F, "pa"), (0x0A80, 0x0AFF, "gu"),
    (0x0B80, 0x0BFF, "ta"), (0x0C00, 0x0C7F, "te"), (0x0C80, 0x0CFF, "kn"), (0x0D00, 0x0D7F, "ml"),
    (0x0600, 0x06FF, "ar"),
)


def _script(token: str) -> str:
    for ch in token:
        point = ord(ch)
        for first, last, name in _SCRIPTS:
            if first <= point <= last:
                return name
        if ch.isalpha():
            return "latin"
    return ""


def _normalize(text: str) -> str:
    lowered = (text or "").lower().replace("’", "'").replace("‘", "'")
    for pattern, replacement in _NEUTRAL_PHRASES:
        lowered = pattern.sub(replacement, lowered)
    return " ".join(lowered.split())


def _tokens(text: str) -> list[str]:
    return [t.strip("'-") for t in _TOKEN.findall(text) if t.strip("'-")]


def _name_of(token: str) -> Optional[tuple[Optional[str], str]]:
    """(code, name) for a language name, code None for one we cannot speak."""
    if token in _LATIN_NAMES:
        return _LATIN_NAMES[token], token
    if token in _UNSUPPORTED:
        return None, _UNSUPPORTED[token]
    if _script(token) not in ("latin", ""):
        for stem, code in _NATIVE_NAMES:
            if token.startswith(stem):
                return code, stem
        for stem, name in _UNSUPPORTED_NATIVE:
            if token.startswith(stem):
                return None, name
    return None


# ───────────────────────────── Evidence ─────────────────────────────


@dataclass(frozen=True)
class Evidence:
    language: Optional[str]  # a base code, or None
    strength: str            # none | weak | strong | mixed
    words: int               # content words considered


NONE = Evidence(None, "none", 0)


def score(text: str) -> Evidence:
    """Which language one utterance is in, and how sure that is."""
    cleaned = _FILLER_PHRASES.sub(" ", _normalize(text))
    counts: dict[str, int] = {}
    deva: list[str] = []
    words = 0
    for token in _tokens(cleaned):
        if token in _FILLERS or any(ch.isdigit() for ch in token) or _name_of(token):
            continue
        words += 1
        script = _script(token)
        if script == "latin":
            for code, lexicon in _LATIN_WORDS.items():
                if token in lexicon:
                    counts[code] = counts.get(code, 0) + 1
        elif script == "deva":
            deva.append(token)
        elif script:
            counts[script] = counts.get(script, 0) + 1
    if deva:
        marathi = sum(1 for t in deva if t in _MARATHI_DEVANAGARI)
        hindi = sum(1 for t in deva if t in _HINDI_DEVANAGARI)
        code = "mr" if marathi > hindi else "hi"
        counts[code] = counts.get(code, 0) + len(deva)
    if words < 2 or not counts:
        return Evidence(None, "none", words)
    ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
    top, first = ranked[0]
    second = ranked[1][1] if len(ranked) > 1 else 0
    if second >= 2 and first <= 2 * second:
        return Evidence(top, "mixed", words)
    native = top not in _LATIN_WORDS
    if (native and first >= 2 and first / words >= 0.5) or \
            (first >= 3 and first >= 2 * second and first / words >= 0.4):
        return Evidence(top, "strong", words)
    if first >= 2 and first > second and first / words >= 0.25:
        return Evidence(top, "weak", words)
    return Evidence(None, "none", words)


def with_recognizer(evidence: Evidence, stt_language: Optional[str], stt_probability: Optional[float]) -> Evidence:
    """Combine the text's evidence with the recognizer's own language label.

    The label counts only with a probability; without one (or below 0.6) the text
    decides alone. A language we cannot speak is never switched to on its say-so.
    """
    try:
        probability = float(stt_probability) if stt_probability is not None else None
    except (TypeError, ValueError):
        probability = None
    if not stt_language or probability is None or not 0 <= probability <= 1 or probability < MIN_STT_PROBABILITY:
        return evidence
    heard = base(stt_language)
    if heard in _UNSUPPORTED_CODES:
        return Evidence(None, "none", evidence.words)
    if heard not in {base(code) for code in LANGUAGES}:
        return evidence
    if evidence.strength == "none" and evidence.words >= 3 and probability >= STRONG_STT_PROBABILITY:
        return Evidence(heard, "weak", evidence.words)
    if evidence.language == heard and evidence.strength == "weak" and probability >= STRONG_STT_PROBABILITY:
        return Evidence(heard, "strong", evidence.words)
    if evidence.language and evidence.language != heard and evidence.strength == "strong":
        return Evidence(evidence.language, "weak", evidence.words)  # they disagree: less sure
    return evidence


# ───────────────────────────── Explicit requests ─────────────────────────────


@dataclass(frozen=True)
class Request:
    kind: str                # switch | clarify | unsupported | away
    target: Optional[str] = None
    targets: tuple = ()      # every language asked for, when more than one
    requested: str = ""      # the name of a language we cannot speak
    avoid: frozenset = frozenset()
    only_request: bool = False


def _clauses(text: str) -> list[tuple[list[str], bool]]:
    """(tokens, ends with a question mark) for each clause of an utterance."""
    out = []
    for raw in _CLAUSE.findall(text):
        question = "?" in raw
        for part in _CLAUSE_SPLIT.split(raw):
            tokens = _tokens(part)
            if tokens:
                out.append((tokens, question))
    return out


def _negated(tokens: list[str], positions: list[int]) -> set[int]:
    """Which mentions (by token position) a negation in the clause applies to.

    "not"/"don't" reach forward up to three words ("don't switch to Hindi"), and
    back two if nothing follows ("English not Hindi" is forward). "no" reaches
    only the next word ("no Hindi"). Indian-language negations reach back up to
    three words ("Hindi mein nahi", "English samajh nahi aati") and never forward,
    so "nahi, Hindi mein bolo" is not a refusal of Hindi.
    """
    hit: set[int] = set()
    for n, token in enumerate(tokens):
        after = [p for p in positions if p > n]
        before = [p for p in positions if p < n]
        if token in _NEGATES_FORWARD or token == "no":
            reach = 1 if token == "no" else 3
            if after and after[0] - n <= reach:
                hit.add(after[0])
            elif token != "no" and before and n - before[-1] <= 2:
                hit.add(before[-1])
        elif token in _NEGATES_BACKWARD and before and n - before[-1] <= 3:
            hit.add(before[-1])
    return hit


def find_request(text: str, after_language_question: bool = False) -> Optional[Request]:
    """What the prospect asked about language in this utterance, if anything."""
    clauses = _clauses(_normalize(text))
    wanted: list[str] = []
    refused: set[str] = set()
    unsupported: list[str] = []
    bare: list[tuple[str, bool]] = []  # (code, marked: "in Hindi", "Hindi please", "Hindi?")
    free: list[str] = []               # named, neither asked for nor refused
    leftover = 0                       # words about something other than language
    generic = False
    for tokens, question in clauses:
        mentions = [(i, m) for i, m in ((i, _name_of(t)) for i, t in enumerate(tokens)) if m]
        content = [t for t in tokens if t not in _FILLERS and t not in _NEGATIONS and t not in _CUES
                   and t not in _GLUE and t not in _BARE_MARKERS and not any(c.isdigit() for c in t)]
        third = any(t in _THIRD_PERSON for t in tokens)
        if not mentions:
            if (_GENERIC_REQUEST.search(" ".join(tokens)) and any(t in _CUES for t in tokens)
                    and not third):
                generic = True
            else:
                leftover += len(content)
            continue
        positions = [i for i, _ in mentions]
        leftover += sum(1 for t in content if not _name_of(t))
        if third:  # "my customers speak Hindi": about someone else
            continue
        negated = _negated(tokens, positions)
        rest = [t for i, t in enumerate(tokens) if i not in positions]
        is_bare = all(t in _BARE_MARKERS or t in _FILLERS for t in rest)
        for i, (code, name) in mentions:
            if i in negated:
                if code:
                    refused.add(code)
                continue
            if i + 1 < len(tokens) and tokens[i + 1] in _NOUN_AFTER:
                continue
            if is_bare:
                if code:
                    bare.append((code, bool(rest) or question))
                continue
            near = tokens[max(0, i - 6):i] + tokens[i + 1:i + 7]
            if not any(t in _CUES for t in near):
                if code:
                    free.append(code)
                continue
            if code:
                wanted.append(code)
            else:
                unsupported.append(name)
    # A bare or unmarked name counts when it stands against a refused one ("not
    # Hindi, English"). A bare one also counts when it is marked, or answers our
    # own question about language.
    for code, marked in bare:
        if marked or after_language_question or refused:
            wanted.append(code)
    if refused:
        wanted.extend(free)
    only = leftover < 2
    targets = tuple(c for c in dict.fromkeys(wanted) if c not in refused)
    if len(targets) == 1:
        return Request("switch", target=targets[0], only_request=only)
    if len(targets) > 1:
        return Request("clarify", targets=targets, avoid=frozenset(refused), only_request=only)
    if unsupported:
        return Request("unsupported", requested=unsupported[0], only_request=only)
    if refused:
        return Request("away", avoid=frozenset(refused), only_request=only)
    if generic:
        return Request("clarify", only_request=only)
    return None


# ───────────────────────────── The decision ─────────────────────────────


@dataclass(frozen=True)
class Decision:
    action: str                  # keep | switch | clarify | unsupported
    language: str                # the language the next reply is in
    previous: str                # the language before this turn
    turn: int = -1               # transcript index of the prospect turn
    reason: Optional[str] = None  # explicit | detected
    request: bool = False        # the prospect talked about which language to use
    only_request: bool = False   # ...and said nothing else worth answering
    requested: str = ""          # a language we cannot speak
    pending: Optional[dict[str, Any]] = None
    evidence: Evidence = NONE


def state_of(call: Call) -> dict[str, Any]:
    state = dict(call.language_state or {})
    state.setdefault("initial", call.language or "en")
    state.setdefault("reason", "initial")
    state.setdefault("since", -1)
    state.setdefault("turn", -1)
    state.setdefault("pending", None)
    state.setdefault("events", [])
    return state


def _resolve(code: str, active: str, initial: str) -> Optional[str]:
    """A catalogue code for a base language, keeping the call's English variant."""
    if code == "en":
        for candidate in (active, initial):
            if base(candidate) == "en" and candidate in LANGUAGES:
                return candidate
        return english_for(active if get_language(active)["sarvam"] else initial)
    return code if code in LANGUAGES else None


def _prospect_turns_since(call: Call, index: int) -> int:
    return sum(1 for i, t in enumerate(call.transcript or []) if i > index and t.get("speaker") == "prospect")


def _last_agent_kind(call: Call) -> Optional[str]:
    for entry in reversed(call.transcript or []):
        if entry.get("speaker") == "agent":
            return entry.get("kind")
    return None


def decide(call: Call, text: str, stt_language: Optional[str] = None,
           stt_probability: Optional[float] = None) -> Decision:
    """The language for the reply to the prospect turn just added to the transcript."""
    active = call.language or "en"
    state = state_of(call)
    initial = state["initial"]
    turn = len(call.transcript or []) - 1
    pending = state["pending"]
    keep = Decision("keep", active, active, turn, pending=pending)
    try:
        request = find_request(text, after_language_question=_last_agent_kind(call) == "language_clarify")
        evidence = with_recognizer(score(text), stt_language, stt_probability)
    except Exception:  # a detector bug must never cost the call
        logger.exception("Language detection failed on call %s; keeping %s", call.id, active)
        return keep

    if request:
        common = dict(previous=active, turn=turn, reason="explicit", request=True,
                      only_request=request.only_request, pending=None, evidence=evidence)
        if request.kind == "clarify" and base(active) in request.targets:
            # "I speak Hindi and English": the language in use is one of them.
            return Decision("keep", active, **{**common, "reason": None, "pending": pending})
        target = request.target
        if request.kind == "away":
            if base(active) not in request.avoid:
                return Decision("keep", active, **{**common, "reason": None, "request": False,
                                                    "pending": pending})
            spoken = evidence.language if evidence.strength in ("weak", "strong") else None
            earlier = state["events"][-1]["from"] if state["events"] else initial
            target = next((base(c) for c in (spoken, earlier, initial)
                           if c and base(c) not in request.avoid and base(c) != base(active)
                           and _resolve(base(c), active, initial)), None)
            if not target:
                return Decision("clarify", active, **common)
        if request.kind in ("switch", "away") and target:
            language = _resolve(target, active, initial)
            if not language:
                return Decision("clarify", active, **common)
            if base(language) == base(active):
                return Decision("keep", active, **common)
            return Decision("switch", language, **common)
        if request.kind == "unsupported":
            return Decision("unsupported", active, **{**common, "requested": request.requested})
        return Decision("clarify", active, **common)

    if evidence.strength in ("none", "mixed") or not evidence.language:
        return Decision("keep", active, active, turn, pending=pending, evidence=evidence)
    if evidence.language == base(active):
        return Decision("keep", active, active, turn, pending=None, evidence=evidence)
    candidate = _resolve(evidence.language, active, initial)
    if not candidate:
        return Decision("keep", active, active, turn, pending=pending, evidence=evidence)

    # A language that was just switched to is protected for a few turns: only strong
    # evidence counts, and it must hold for two turns in a row. A language the
    # prospect asked for gives way only to strong evidence even after that, but then
    # to a single clear sentence. A switch the agent made on its own never goes
    # straight back to where it came from on one sentence.
    since = _prospect_turns_since(call, state["since"])
    explicit = state["reason"] == "explicit"
    detected = state["reason"] == "detected"
    settling = (explicit and since <= EXPLICIT_HOLD_TURNS) or (detected and since <= COOLDOWN_TURNS)
    returning = detected and bool(state["events"]) and base(state["events"][-1]["from"]) == evidence.language
    careful = settling or returning
    if (careful or explicit) and evidence.strength != "strong":
        return Decision("keep", active, active, turn, pending=pending, evidence=evidence)
    if evidence.strength == "strong" and not careful:
        return Decision("switch", candidate, active, turn, reason="detected", evidence=evidence)
    count = (pending or {}).get("count", 0) + 1 if (pending or {}).get("language") == evidence.language else 1
    if count >= CONFIRM_TURNS:
        return Decision("switch", candidate, active, turn, reason="detected", evidence=evidence)
    return Decision("keep", active, active, turn, pending={"language": evidence.language, "count": count},
                    evidence=evidence)


def apply(call: Call, decision: Decision) -> Optional[dict[str, Any]]:
    """Store a decision on the call. Returns the switch event, if there was one.

    A decision about a turn no newer than the last one stored is ignored, so a
    slow, superseded turn cannot put back a language the call has moved on from.
    """
    state = state_of(call)
    if decision.turn <= state["turn"]:
        return None
    state["turn"] = decision.turn
    state["pending"] = decision.pending
    event = None
    if decision.action == "switch" and decision.language != call.language:
        event = {"from": call.language, "to": decision.language, "reason": decision.reason,
                 "turn": decision.turn, "at": utcnow().isoformat()}
        state["events"] = [*state["events"], event][-MAX_EVENTS:]
        call.language = decision.language
        logger.info("Call %s switched language %s -> %s (%s)", call.id, event["from"], event["to"], event["reason"])
    # A question back ("which language?") chooses nothing; asking for the language
    # already in use does, and makes it the prospect's choice from here on.
    if event or (decision.action == "keep" and decision.reason == "explicit"):
        state["reason"], state["since"] = decision.reason, decision.turn
    call.language_state = state  # reassign: SQLAlchemy does not see in-place JSON changes
    return event


# ───────────────────────────── What the agent says ─────────────────────────────

_LINES: dict[str, dict[str, str]] = {
    "didnt_catch": {
        "en": "Sorry, I didn't catch that — could you say it again?",
        "hi": "माफ़ कीजिए, आवाज़ साफ़ नहीं आई — क्या आप फिर से कहेंगे?",
        "gu": "માફ કરશો, અવાજ બરાબર સંભળાયો નહીં — ફરીથી કહેશો?",
    },
    "goodbye": {
        "en": "It seems this isn't a good time. We'll try you again later. Goodbye!",
        "hi": "लगता है अभी सही समय नहीं है। हम बाद में फिर कॉल करेंगे। धन्यवाद!",
        "gu": "લાગે છે કે અત્યારે યોગ્ય સમય નથી. અમે પછીથી ફરી કૉલ કરીશું. આભાર!",
    },
    "ack": {"en": "Sure.", "hi": "ज़रूर।", "gu": "ચોક્કસ."},
    "switched": {
        "en": "Sure, let's continue in English.",
        "hi": "ज़रूर, हम हिंदी में बात करते हैं।",
        "gu": "ચોક્કસ, આપણે ગુજરાતીમાં વાત કરીએ.",
    },
    "clarify": {
        "en": "Of course. Which language would you prefer — {options}?",
        "hi": "ज़रूर। आप किस भाषा में बात करना चाहेंगे — {options}?",
        "gu": "ચોક્કસ. તમે કઈ ભાષામાં વાત કરવા માંગો છો — {options}?",
    },
    "unsupported": {
        "en": "I'm sorry, {requested} isn't available on this call. We can continue in {options} — which would "
              "you prefer?",
        "hi": "माफ़ कीजिए, इस कॉल पर यह भाषा उपलब्ध नहीं है। हम {options} में बात कर सकते हैं — आप कौन-सी भाषा "
              "पसंद करेंगे?",
        "gu": "માફ કરશો, આ કૉલ પર એ ભાષા ઉપલબ્ધ નથી. આપણે {options}માં વાત કરી શકીએ — તમે કઈ ભાષા પસંદ કરશો?",
    },
}
_OR = {"en": " or ", "hi": " या ", "gu": " અથવા "}


def fixed_line(key: str, language: Optional[str], **values: str) -> Optional[tuple[str, str]]:
    """(text, language) of a scripted line in `language`, or None if it has none."""
    text = _LINES[key].get(base(language))
    return (text.format(**values), language or "en") if text is not None else None


def line(key: str, language: Optional[str], **values: str) -> tuple[str, str]:
    """A scripted line in `language`, or in English — spoken in an English voice."""
    return fixed_line(key, language, **values) or fixed_line(key, english_for(language), **values)  # type: ignore


def options(call: Call, in_language: Optional[str] = None) -> str:
    """The languages to offer, named in `in_language`: the current one, where the call began, English, Hindi."""
    state = state_of(call)
    codes = list(dict.fromkeys(base(c) for c in (call.language, state["initial"], "en", "hi")))[:3]
    names = _NAMES.get(base(in_language), _NAMES["en"])
    words = [names.get(c, spoken_name(c)) for c in codes]
    joiner = _OR.get(base(in_language), " or ")
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + joiner + words[-1]


def instruction(decision: Optional[Decision]) -> str:
    """What the model must do differently this turn because of the language decision."""
    if not decision or decision.reason is None or decision.action not in ("switch", "keep"):
        return ""
    new = spoken_name(decision.language)
    if decision.action == "keep":
        return (f"The prospect asked to continue in {new}, which you are already speaking. Acknowledge that in a "
                f"few words and carry on from where the conversation was. ")
    if decision.reason == "explicit":
        return (f"The prospect has just asked to continue in {new}. From now on reply only in {new}. Begin with a "
                f"very short acknowledgement in {new}, then carry on from exactly where the conversation was: if "
                f"they also answered your last question or said anything else, respond to that and move on; "
                f"otherwise ask your last unanswered question again, in {new}. Do not greet them again, "
                f"re-introduce yourself, or restart the qualifying questions. ")
    return (f"The prospect is now speaking {new}. Reply in {new} from now on, without remarking on the change, "
            f"and continue from where the conversation was. ")


def question_instruction(call: Call, decision: Decision) -> str:
    """For the model, when the question about language has no scripted line."""
    offered = options(call)
    if decision.action == "unsupported":
        return (f"The prospect asked to speak {decision.requested}, which is not available on this call. Briefly "
                f"apologise, say you can continue in {offered}, and ask which they prefer. Say nothing else. ")
    return (f"The prospect wants to change language but it is not clear to which. Ask, in one short question, "
            f"which language they would like: {offered}. Say nothing else. ")


def scripted_question(call: Call, decision: Decision) -> Optional[tuple[str, str]]:
    key = "unsupported" if decision.action == "unsupported" else "clarify"
    return fixed_line(key, call.language, options=options(call, call.language), requested=decision.requested)


def guard_turn(turn: dict[str, Any], decision: Optional[Decision]) -> dict[str, Any]:
    """Asking to change language asks for nothing else: no transfer, meeting or callback.

    If the model gave no reply to an explicit switch, the scripted "let's continue
    in Hindi" answers it better than "sorry, I didn't catch that".
    """
    if not decision:
        return turn
    if decision.request and decision.only_request and turn.get("intent") in ACTION_INTENTS:
        turn = {**turn, "intent": "continue", "callback_at": None, "meeting_at": None}
    if turn.get("fallback") and decision.action == "switch" and decision.reason == "explicit":
        scripted = fixed_line("switched", decision.language)
        if scripted:
            turn = {**turn, "reply": scripted[0], "language": scripted[1]}
    return turn


def public_state(call: Call) -> dict[str, Any]:
    """The language state as the API shows it (camelCase, no pending evidence)."""
    state = state_of(call)
    return {
        "initialLanguage": state["initial"],
        "languageReason": state["reason"],
        "languageEvents": [{"from": e.get("from"), "to": e.get("to"), "reason": e.get("reason"),
                            "turn": e.get("turn"), "at": e.get("at")} for e in state["events"]],
    }
