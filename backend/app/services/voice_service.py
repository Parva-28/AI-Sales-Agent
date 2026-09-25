"""
Sarvam AI speech services: speech-to-text for browser test calls and natural
multilingual text-to-speech for both browser and phone calls.

Sarvam API contract: https://docs.sarvam.ai — header `api-subscription-key`,
TTS field `language_code`, bulbul:v3 speakers (e.g. priya, shubh, neha),
TTS response `{"audios": ["<base64 WAV>"]}`, STT accepts WebM/Opus directly.
STT `language_code` "unknown" auto-detects; the response then carries
`language_code` (null if undetected) and `language_probability` (0.0-1.0).
"""

import asyncio
import logging
from dataclasses import dataclass
from typing import List, Optional

import httpx

from app.config import settings
from app.services import audio_cache
from app.services.gemini_service import gemini_service

logger = logging.getLogger(__name__)

SARVAM_STT_URL = "https://api.sarvam.ai/speech-to-text"
SARVAM_TTS_URL = "https://api.sarvam.ai/text-to-speech"


@dataclass(frozen=True)
class Transcription:
    transcript: str
    language_code: Optional[str] = None           # what the recognizer says it heard, e.g. "hi-IN"
    language_probability: Optional[float] = None  # only when it was asked to detect


class VoiceService:
    def stt_available(self) -> bool:
        return bool(settings.sarvam_api_key)

    def is_configured(self) -> tuple[bool, List[str]]:
        missing: List[str] = []
        if not settings.sarvam_api_key:
            missing.append("SARVAM_API_KEY")
        if not gemini_service.is_configured():
            missing.append("an AI provider key")
        return (len(missing) == 0, missing)

    async def transcribe(self, audio_bytes: bytes, filename: str, language_code: str,
                         content_type: str = "audio/webm") -> Transcription:
        """Speech to text. `language_code="unknown"` asks Sarvam to detect the language.

        Sarvam then reports the BCP-47 code it heard (null when it could not tell)
        and a `language_probability` from 0 to 1. Both are passed on only when they
        have the documented shape; anything else is treated as not reported.
        """
        if not settings.sarvam_api_key:
            raise RuntimeError("SARVAM_API_KEY is not configured.")
        headers = {"api-subscription-key": settings.sarvam_api_key}
        data = {"model": settings.sarvam_stt_model, "language_code": language_code}
        files = {"file": (filename or "turn.webm", audio_bytes, content_type or "audio/webm")}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(SARVAM_STT_URL, headers=headers, data=data, files=files)
            if resp.status_code != 200:
                logger.error("Sarvam STT error %d: %s", resp.status_code, resp.text)
                raise RuntimeError(f"Speech recognition failed ({resp.status_code})")
            body = resp.json()
        heard = body.get("language_code")
        probability = body.get("language_probability")
        valid = isinstance(probability, (int, float)) and not isinstance(probability, bool) and 0 <= probability <= 1
        return Transcription(transcript=(body.get("transcript") or "").strip(),
                             language_code=heard if isinstance(heard, str) and heard else None,
                             language_probability=float(probability) if valid else None)

    async def text_to_speech(self, text: str, language_code: str) -> str:
        """Returns base64-encoded WAV audio ('' if text is empty)."""
        if not settings.sarvam_api_key:
            raise RuntimeError("SARVAM_API_KEY is not configured.")
        if not text.strip():
            return ""
        headers = {"api-subscription-key": settings.sarvam_api_key, "Content-Type": "application/json"}
        payload = {
            "text": text[:2400],
            "language_code": language_code,
            "model": settings.sarvam_tts_model,
            "speaker": settings.sarvam_tts_speaker,
            "pace": 1.05,
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(SARVAM_TTS_URL, headers=headers, json=payload)
            if resp.status_code != 200:
                logger.error("Sarvam TTS error %d: %s", resp.status_code, resp.text)
                raise RuntimeError(f"Speech synthesis failed ({resp.status_code})")
            audios = resp.json().get("audios") or []
            return audios[0] if audios else ""

    async def synthesize_cached(self, text: str, language_code: str, timeout: float) -> Optional[str]:
        """Speak `text` into the audio cache and return its id, or None to fall back.

        Telephony webhooks are answered on a deadline — Twilio hangs up on a slow
        reply — and synthesis is the slowest step in a turn. Returning None lets the
        caller use the telephony provider's own voice instead of losing the call.
        """
        if not settings.sarvam_api_key or not text.strip():
            return None
        try:
            audio = await asyncio.wait_for(self.text_to_speech(text, language_code), timeout)
        except asyncio.TimeoutError:
            logger.warning("Speech synthesis passed %.1fs; using the telephony voice instead", timeout)
            return None
        except Exception as e:
            logger.warning("Speech synthesis failed, using the telephony voice instead: %s", e)
            return None
        return audio_cache.put_base64_wav(audio) if audio else None


voice_service = VoiceService()
