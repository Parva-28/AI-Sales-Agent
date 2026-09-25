"""
Supported call languages. Each maps to the Twilio speech-recognition / <Say>
language code and voice, and to Sarvam's code when Sarvam supports it (Sarvam
gives natural Indian-language voices; Twilio <Say> is the fallback).
"""

from typing import Any, Optional

LANGUAGES: dict[str, dict[str, Any]] = {
    "en": {"name": "English", "bcp47": "en-US", "say_voice": "Polly.Joanna", "sarvam": None},
    "en-IN": {"name": "English (India)", "bcp47": "en-IN", "say_voice": "Polly.Raveena", "sarvam": "en-IN"},
    "en-GB": {"name": "English (UK)", "bcp47": "en-GB", "say_voice": "Polly.Amy", "sarvam": None},
    "hi": {"name": "Hindi", "bcp47": "hi-IN", "say_voice": "Polly.Aditi", "sarvam": "hi-IN"},
    "bn": {"name": "Bengali", "bcp47": "bn-IN", "say_voice": "Google.bn-IN-Standard-A", "sarvam": "bn-IN"},
    # Twilio lists no ta-IN-Standard-A voice; Standard-C is on its list.
    "ta": {"name": "Tamil", "bcp47": "ta-IN", "say_voice": "Google.ta-IN-Standard-C", "sarvam": "ta-IN"},
    "te": {"name": "Telugu", "bcp47": "te-IN", "say_voice": "Google.te-IN-Standard-A", "sarvam": "te-IN"},
    "kn": {"name": "Kannada", "bcp47": "kn-IN", "say_voice": "Google.kn-IN-Standard-A", "sarvam": "kn-IN"},
    "ml": {"name": "Malayalam", "bcp47": "ml-IN", "say_voice": "Google.ml-IN-Standard-A", "sarvam": "ml-IN"},
    "mr": {"name": "Marathi", "bcp47": "mr-IN", "say_voice": "Google.mr-IN-Standard-A", "sarvam": "mr-IN"},
    "gu": {"name": "Gujarati", "bcp47": "gu-IN", "say_voice": "Google.gu-IN-Standard-A", "sarvam": "gu-IN"},
    "pa": {"name": "Punjabi", "bcp47": "pa-IN", "say_voice": "Google.pa-IN-Standard-A", "sarvam": "pa-IN"},
    "es": {"name": "Spanish", "bcp47": "es-ES", "say_voice": "Polly.Lucia", "sarvam": None},
    "fr": {"name": "French", "bcp47": "fr-FR", "say_voice": "Polly.Lea", "sarvam": None},
    "de": {"name": "German", "bcp47": "de-DE", "say_voice": "Polly.Vicki", "sarvam": None},
    "pt": {"name": "Portuguese (Brazil)", "bcp47": "pt-BR", "say_voice": "Polly.Camila", "sarvam": None},
    # Recognition is ar-AE; Twilio lists Polly.Zeina under the language code "arb".
    "ar": {"name": "Arabic", "bcp47": "ar-AE", "say_voice": "Polly.Zeina", "say_language": "arb", "sarvam": None},
}

# Which languages a phone call can switch between on its own. Twilio's only
# multilingual recognizer is <Gather language="multi"> with Deepgram nova-3, which
# covers English, Spanish, French, German, Hindi, Russian, Portuguese, Japanese,
# Italian and Dutch; these are the ones on the list above. A call in any other
# language is recognized in that language alone: the prospect can still ask to
# switch, but only if the request is understood in it, and a switch cannot be
# heard from their speech.
MULTILINGUAL_PHONE = {"en", "hi", "es", "fr", "de", "pt"}


def phone_switching(code: Optional[str]) -> str:
    """"automatic" (either way, asked or heard) or "on_request" (asking only, may be misheard)."""
    from app.config import settings

    base = (code or "en").split("-")[0].lower()
    return "automatic" if settings.multilingual_stt and base in MULTILINGUAL_PHONE else "on_request"

CODE_SWITCH_NOTE = (
    "Code-switch naturally to English for technical terms and product names, as a bilingual professional would."
)

# Indian regions, so a prospect in Ahmedabad is called in Gujarati rather than in the
# language of whoever built the campaign. Matched against the lead's location text.
REGION_LANG: dict[str, str] = {
    "gujarat": "gu", "ahmedabad": "gu", "surat": "gu", "vadodara": "gu", "rajkot": "gu", "gandhinagar": "gu",
    "maharashtra": "mr", "mumbai": "mr", "pune": "mr", "nagpur": "mr", "nashik": "mr",
    "tamil nadu": "ta", "chennai": "ta", "coimbatore": "ta", "madurai": "ta",
    "karnataka": "kn", "bengaluru": "kn", "bangalore": "kn", "mysuru": "kn", "mysore": "kn",
    "kerala": "ml", "kochi": "ml", "cochin": "ml", "thiruvananthapuram": "ml", "kozhikode": "ml",
    "telangana": "te", "hyderabad": "te", "andhra pradesh": "te", "visakhapatnam": "te", "vijayawada": "te",
    "west bengal": "bn", "kolkata": "bn", "howrah": "bn",
    "punjab": "pa", "amritsar": "pa", "ludhiana": "pa", "chandigarh": "pa", "jalandhar": "pa",
    "delhi": "hi", "new delhi": "hi", "noida": "hi", "gurugram": "hi", "gurgaon": "hi", "faridabad": "hi",
    "uttar pradesh": "hi", "lucknow": "hi", "kanpur": "hi", "rajasthan": "hi", "jaipur": "hi",
    "madhya pradesh": "hi", "bhopal": "hi", "indore": "hi", "haryana": "hi", "bihar": "hi", "patna": "hi",
}

# Country names. India resolves to Indian English, not Hindi: without a region there is
# nothing to say which of its languages a prospect speaks, and en-IN still has a natural
# voice. A known region above wins over this.
COUNTRY_LANG: dict[str, str] = {
    "india": "en-IN", "in": "en-IN",
    "united kingdom": "en-GB", "uk": "en-GB", "england": "en-GB", "scotland": "en-GB", "gb": "en-GB",
    "spain": "es", "mexico": "es", "argentina": "es", "colombia": "es", "chile": "es", "peru": "es",
    "france": "fr", "belgium": "fr",
    "germany": "de", "austria": "de", "switzerland": "de",
    "brazil": "pt", "portugal": "pt",
    "uae": "ar", "united arab emirates": "ar", "saudi arabia": "ar", "qatar": "ar", "kuwait": "ar",
    "oman": "ar", "bahrain": "ar", "egypt": "ar",
    "united states": "en", "usa": "en", "us": "en", "canada": "en", "australia": "en", "new zealand": "en",
    "singapore": "en", "ireland": "en", "south africa": "en", "nigeria": "en", "kenya": "en",
    "philippines": "en", "pakistan": "en", "bangladesh": "bn", "sri lanka": "en",
}

# Phone country calling codes -> language (longest prefix wins).
DIAL_CODE_LANG: dict[str, str] = {
    "+91": "en-IN", "+44": "en-GB", "+34": "es", "+52": "es", "+54": "es", "+57": "es", "+56": "es",
    "+33": "fr", "+49": "de", "+43": "de", "+41": "de", "+55": "pt", "+351": "pt",
    "+971": "ar", "+966": "ar", "+974": "ar", "+965": "ar", "+968": "ar", "+973": "ar", "+20": "ar",
    "+880": "bn", "+1": "en", "+61": "en", "+64": "en", "+65": "en", "+353": "en", "+27": "en",
    "+234": "en", "+254": "en", "+63": "en", "+92": "en", "+94": "en",
}


def resolve_language(country: Optional[str] = None, location: Optional[str] = None,
                     phone: Optional[str] = None) -> Optional[str]:
    """The language to call a prospect in, from where they are.

    Mirrors `resolve_timezone`: the lead's own text first, then their dialling code.
    Returns None when nothing matches, so the campaign's own choice still applies.
    """
    for text in (location, country):
        if not text:
            continue
        lowered = text.lower()
        for place, code in REGION_LANG.items():
            if place in lowered:
                return code
    for text in (country, location):
        if not text:
            continue
        lowered = text.lower()
        for place, code in COUNTRY_LANG.items():
            if (len(place) > 2 and place in lowered) or lowered.strip() == place:
                return code
    if phone and phone.strip().startswith("+"):
        digits = "+" + "".join(ch for ch in phone if ch.isdigit())
        for code in sorted(DIAL_CODE_LANG, key=len, reverse=True):
            if digits.startswith(code):
                return DIAL_CODE_LANG[code]
    return None


def get_language(code: Optional[str]) -> dict[str, Any]:
    return LANGUAGES.get(code or "en", LANGUAGES["en"])


def language_note(code: str) -> str:
    lang = get_language(code)
    return CODE_SWITCH_NOTE if lang["sarvam"] and code not in ("en", "en-IN") else ""


def list_languages() -> list[dict[str, Any]]:
    return [{"code": c, "name": v["name"], "naturalVoice": bool(v["sarvam"]), "phoneSwitching": phone_switching(c)}
            for c, v in LANGUAGES.items()]
