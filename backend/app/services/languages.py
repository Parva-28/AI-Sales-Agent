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
    "ta": {"name": "Tamil", "bcp47": "ta-IN", "say_voice": "Google.ta-IN-Standard-A", "sarvam": "ta-IN"},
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
    "ar": {"name": "Arabic", "bcp47": "ar-AE", "say_voice": "Polly.Zeina", "sarvam": None},
}

CODE_SWITCH_NOTE = (
    "Code-switch naturally to English for technical terms and product names, as a bilingual professional would."
)


def get_language(code: Optional[str]) -> dict[str, Any]:
    return LANGUAGES.get(code or "en", LANGUAGES["en"])


def language_note(code: str) -> str:
    lang = get_language(code)
    return CODE_SWITCH_NOTE if lang["sarvam"] and code not in ("en", "en-IN") else ""


def list_languages() -> list[dict[str, Any]]:
    return [{"code": c, "name": v["name"], "naturalVoice": bool(v["sarvam"])} for c, v in LANGUAGES.items()]
