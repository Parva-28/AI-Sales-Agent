"""
Voice router — real-time AI voice qualification calls.
GET  /api/v1/voice/status
POST /api/v1/voice/start
POST /api/v1/voice/chat
"""

import json
import logging

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.models.schemas import VoiceChatResponse, VoiceStartRequest, VoiceStatusResponse
from app.services.voice_service import voice_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/voice/status", response_model=VoiceStatusResponse)
async def voice_status():
    """Report whether the voice pipeline (Sarvam + an LLM provider) is ready to use."""
    configured, missing = voice_service.is_configured()
    return VoiceStatusResponse(configured=configured, missing=missing)


@router.post("/voice/start", response_model=VoiceChatResponse)
async def start_call(request: VoiceStartRequest):
    """Generate the AI agent's opening line for a new call (no audio input yet)."""
    configured, missing = voice_service.is_configured()
    if not configured:
        raise HTTPException(status_code=503, detail=f"Voice agent not configured — missing: {', '.join(missing)}")
    try:
        lang_code = voice_service.to_language_code(request.language)
        turn = await voice_service.generate_turn(
            lead_context=request.lead_context.model_dump(),
            history=[],
            language=request.language,
        )
        audio_b64 = await voice_service.text_to_speech(turn["agent_reply_text"], lang_code)

        return VoiceChatResponse(
            agent_reply_text=turn["agent_reply_text"],
            agent_audio_base64=audio_b64,
            is_objection=turn["is_objection"],
            call_should_end=turn["call_should_end"],
        )
    except RuntimeError as config_err:
        raise HTTPException(status_code=503, detail=str(config_err))
    except Exception as e:
        logger.exception("Voice call start failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Voice call start failed: {str(e)}")


@router.post("/voice/chat", response_model=VoiceChatResponse)
async def voice_chat(
    audio: UploadFile = File(..., description="Recorded prospect audio for this turn"),
    lead_context: str = Form(..., description="JSON-encoded VoiceLeadContext"),
    conversation_history: str = Form("[]", description="JSON-encoded list of {speaker, text} turns so far"),
    language: str = Form("en"),
):
    """Process one full voice-call turn: transcribe the prospect's audio, generate the
    agent's reply, and synthesize it back to speech."""
    configured, missing = voice_service.is_configured()
    if not configured:
        raise HTTPException(status_code=503, detail=f"Voice agent not configured — missing: {', '.join(missing)}")
    try:
        context = json.loads(lead_context)
        history = json.loads(conversation_history)
        lang_code = voice_service.to_language_code(language)

        audio_bytes = await audio.read()
        prospect_text = await voice_service.speech_to_text(audio_bytes, audio.filename or "turn.webm", lang_code)

        history_with_turn = history + [{"speaker": "prospect", "text": prospect_text}]
        turn = await voice_service.generate_turn(lead_context=context, history=history_with_turn, language=language)

        audio_b64 = await voice_service.text_to_speech(turn["agent_reply_text"], lang_code)

        return VoiceChatResponse(
            prospect_transcript=prospect_text,
            agent_reply_text=turn["agent_reply_text"],
            agent_audio_base64=audio_b64,
            is_objection=turn["is_objection"],
            call_should_end=turn["call_should_end"],
        )
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"Malformed lead_context/conversation_history JSON: {e}")
    except RuntimeError as config_err:
        raise HTTPException(status_code=503, detail=str(config_err))
    except Exception as e:
        logger.exception("Voice chat turn failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Voice turn failed: {str(e)}")
