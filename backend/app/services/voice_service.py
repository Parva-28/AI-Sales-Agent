"""
Voice service — orchestrates the real-time voice qualification pipeline:
browser mic audio -> Sarvam speech-to-text -> LLM turn (via the shared
gemini_service, whichever provider is configured) -> Sarvam text-to-speech
-> audio back to the browser.

Sarvam API contract verified directly against https://docs.sarvam.ai on
2026-09-03 (endpoints, headers, field names, response shapes).
"""

import logging
from typing import Any, Dict, List

import httpx

from app.config import settings
from app.services.gemini_service import gemini_service

logger = logging.getLogger(__name__)

SARVAM_STT_URL = "https://api.sarvam.ai/speech-to-text"
SARVAM_TTS_URL = "https://api.sarvam.ai/text-to-speech"

LANGUAGE_CODES = {"en": "en-IN", "hi": "hi-IN"}

LANGUAGE_INSTRUCTIONS = {
    "en": "Speak in professional, conversational English.",
    "hi": (
        "Speak primarily in Hindi, but code-switch naturally to English for technical "
        "terms and product names (e.g. SharePoint, Microsoft 365, migration) exactly as "
        "a bilingual Indian sales professional would in real conversation."
    ),
}


class VoiceService:
    """Orchestrates Sarvam STT/TTS and the shared LLM service for live voice calls."""

    def to_language_code(self, language: str) -> str:
        return LANGUAGE_CODES.get(language, "en-IN")

    def is_configured(self) -> tuple[bool, List[str]]:
        missing: List[str] = []
        if not settings.sarvam_api_key:
            missing.append("SARVAM_API_KEY")
        if gemini_service._detect_provider() == "none":
            missing.append("GROQ_API_KEY or GEMINI_API_KEY")
        return (len(missing) == 0, missing)

    async def speech_to_text(self, audio_bytes: bytes, filename: str, language_code: str) -> str:
        """Transcribe a recorded audio turn. Accepts browser-native WebM/Opus directly."""
        if not settings.sarvam_api_key:
            raise RuntimeError("SARVAM_API_KEY is not configured.")

        headers = {"api-subscription-key": settings.sarvam_api_key}
        data = {"model": settings.sarvam_stt_model, "language_code": language_code}
        files = {"file": (filename or "turn.webm", audio_bytes, "audio/webm")}

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(SARVAM_STT_URL, headers=headers, data=data, files=files)
            if resp.status_code != 200:
                logger.error("Sarvam STT error %d: %s", resp.status_code, resp.text)
                raise RuntimeError(f"Sarvam STT error ({resp.status_code}): {resp.text}")
            return (resp.json().get("transcript") or "").strip()

    async def text_to_speech(self, text: str, language_code: str) -> str:
        """Synthesize speech and return base64-encoded WAV audio (empty string if text is empty)."""
        if not settings.sarvam_api_key:
            raise RuntimeError("SARVAM_API_KEY is not configured.")
        if not text.strip():
            return ""

        headers = {
            "api-subscription-key": settings.sarvam_api_key,
            "Content-Type": "application/json",
        }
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
                raise RuntimeError(f"Sarvam TTS error ({resp.status_code}): {resp.text}")
            audios = resp.json().get("audios") or []
            return audios[0] if audios else ""

    async def generate_turn(
        self,
        lead_context: Dict[str, Any],
        history: List[Dict[str, str]],
        language: str,
    ) -> Dict[str, Any]:
        """Generate the agent's next spoken line + control flags via the shared LLM service.

        Reuses gemini_service._generate_json(), which already carries the
        retry-on-malformed-JSON and rate-limit backoff logic proven out on the
        discovery/scoring/recommendation endpoints — a voice call makes several
        of these calls per turn, so that hardening matters even more here.
        """
        template = gemini_service._load_prompt("voice_qualification_prompt.txt")

        transcript = "\n".join(
            f"{'Agent' if turn.get('speaker') == 'agent' else 'Prospect'}: {turn.get('text', '')}"
            for turn in history
        ) or "(the call has just connected — nothing said yet)"

        is_opening = len(history) == 0
        turn_instruction = (
            "Greet the prospect warmly by name, reference their stated requirement, and open the conversation."
            if is_opening
            else "Respond naturally to what the prospect just said and continue qualifying them."
        )

        prompt = template.format(
            company_name="Futurrizon IT Solutions",
            prospect_name=lead_context.get("prospect_name") or "there",
            job_title=lead_context.get("job_title") or "",
            company_name_lead=lead_context.get("company_name") or "their company",
            requirement_text=lead_context.get("requirement_text") or "",
            qualifying_questions=", ".join(lead_context.get("qualifying_questions") or []),
            language_instruction=LANGUAGE_INSTRUCTIONS.get(language, LANGUAGE_INSTRUCTIONS["en"]),
            conversation_transcript=transcript,
            turn_instruction=turn_instruction,
        )

        result = await gemini_service._generate_json(prompt)
        result = gemini_service._unwrap_single_object(result)

        return {
            "agent_reply_text": (
                result.get("agent_reply_text")
                or "Could you tell me a little more about what you're looking for?"
            ).strip(),
            "is_objection": bool(result.get("is_objection")),
            "call_should_end": bool(result.get("call_should_end")),
        }


voice_service = VoiceService()
