"""
Browser test calls — talk to your AI agent from the web/mobile app (microphone,
or typed replies) before it calls real prospects. Uses the exact same agent,
business profile, FAQs and post-call analysis as phone calls.
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.activity import record_usage
from app.core.entitlements import ensure_active
from app.core.locks import claim_call_turn
from app.core.security import CurrentUser, get_current_user
from app.core.serializers import call_out
from app.db import get_db
from app.models.db_models import Call, Campaign, Lead, utcnow
from app.services import language_switch
from app.services.call_analysis import analyze_call, apply_agent_intent
from app.services.gemini_service import gemini_service
from app.services.languages import LANGUAGES, get_language
from app.services.voice_agent import MAX_TURNS, agent_turn, call_context, language_question, record_question_turn
from app.services.voice_service import voice_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/voice", tags=["Voice test calls"])


@router.get("/status")
async def status(current: CurrentUser = Depends(get_current_user)):
    return {"llm": gemini_service.is_configured(), "speechToText": voice_service.stt_available(),
            "naturalVoice": voice_service.stt_available()}


async def _speak(text: str, language: str) -> str:
    lang = get_language(language)
    if not (voice_service.stt_available() and lang["sarvam"]):
        return ""  # the client falls back to the browser's speech synthesis
    try:
        return await voice_service.text_to_speech(text, lang["sarvam"])
    except Exception as e:
        logger.warning("TTS failed for test call: %s", e)
        return ""


def _append(call: Call, speaker: str, text: str, **extra) -> None:
    call.transcript = [*(call.transcript or []), {"speaker": speaker, "text": text, "at": utcnow().isoformat(), **extra}]
    call.turn_count = len(call.transcript)


class SessionStart(BaseModel):
    leadId: str
    language: str = "en"
    campaignId: Optional[str] = None


@router.post("/sessions")
async def start_session(body: SessionStart, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    ensure_active(current.tenant)
    if not gemini_service.is_configured():
        raise HTTPException(503, "No AI provider is configured.")
    if body.language not in LANGUAGES:
        raise HTTPException(400, "Unsupported language")
    lead = await db.get(Lead, body.leadId)
    if not lead or lead.tenant_id != current.tenant_id:
        raise HTTPException(404, "Lead not found")
    if body.campaignId:
        campaign = await db.get(Campaign, body.campaignId)
        if not campaign or campaign.tenant_id != current.tenant_id:
            raise HTTPException(404, "Campaign not found")
    call = Call(tenant_id=current.tenant_id, lead_id=lead.id, campaign_id=body.campaignId, direction="outbound",
                channel="web", status="in_progress", language=body.language, started_at=utcnow())
    db.add(call)
    await db.flush()
    ctx = await call_context(db, call)
    turn = await agent_turn(ctx, [], "opening")
    _append(call, "agent", turn["reply"], lang=turn["language"])
    await db.commit()
    return {"call": call_out(call, lead), "reply": turn["reply"], "audio": await _speak(turn["reply"], turn["language"]),
            "language": turn["language"], "activeLanguage": call.language, "intent": turn["intent"], "ended": False}


@router.post("/sessions/{call_id}/turn")
async def session_turn(
    call_id: str,
    audio: Optional[UploadFile] = File(None),
    text: str = Form(""),
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    call = await db.get(Call, call_id)
    if not call or call.tenant_id != current.tenant_id or call.channel != "web":
        raise HTTPException(404, "Test call not found")
    if call.status != "in_progress":
        raise HTTPException(409, "This call has ended.")

    prospect_text = text.strip()
    heard = None
    if audio is not None and not prospect_text:
        code = language_switch.sarvam_stt_code(call.language)
        if not voice_service.stt_available() or not code:
            raise HTTPException(400, "Server speech recognition isn't available for this language — send text instead.")
        data = await audio.read()
        heard = await voice_service.transcribe(data, audio.filename or "turn.webm", code,
                                               audio.content_type or "audio/webm")
        prospect_text = heard.transcript
    if not prospect_text:
        raise HTTPException(400, "Say or type something first.")

    # Before anything is written: a second request for this call waits here, then loses.
    if not await claim_call_turn(db, call):
        await db.rollback()
        raise HTTPException(409, "Another turn of this call was saved first, so this one was discarded.")
    _append(call, "prospect", prospect_text)
    decision = language_switch.decide(call, prospect_text, heard.language_code if heard else None,
                                      heard.language_probability if heard else None)
    change = language_switch.apply(call, decision)
    if decision.action in ("clarify", "unsupported"):
        turn = await language_question(db, call, decision)
    else:
        ctx = await call_context(db, call)
        turn = await agent_turn(ctx, call.transcript, "wrap_up" if call.turn_count >= MAX_TURNS else "reply",
                                extra_instruction=language_switch.instruction(decision))
        turn = language_switch.guard_turn(turn, decision)
        record_question_turn(call, turn, ctx.questions)
    _append(call, "agent", turn["reply"], objection=turn["is_objection"] or None, lang=turn["language"],
            **({"kind": turn["kind"]} if turn.get("kind") else {}),
            **({"blocked": turn["blocked"]} if turn.get("blocked") else {}),
            # The outcome the agent decided on this line, so the call page can mark the moment.
            **({"intent": turn["intent"]} if turn["intent"] != "continue" else {}))
    ended = turn["intent"] != "continue"
    if ended:
        await apply_agent_intent(db, call, turn["intent"], turn["callback_at"], turn.get("meeting_at"))
    await db.commit()
    return {"prospectText": prospect_text, "reply": turn["reply"], "audio": await _speak(turn["reply"], turn["language"]),
            "language": turn["language"], "activeLanguage": call.language, "languageChange": change,
            "intent": turn["intent"], "isObjection": turn["is_objection"], "ended": ended,
            "blocked": turn.get("blocked") or []}


@router.post("/sessions/{call_id}/end")
async def end_session(call_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    call = await db.get(Call, call_id)
    if not call or call.tenant_id != current.tenant_id or call.channel != "web":
        raise HTTPException(404, "Test call not found")
    if call.status == "in_progress":
        call.status = "completed"
        call.ended_at = utcnow()
        call.duration_seconds = int((call.ended_at - call.started_at).total_seconds()) if call.started_at else 0
        record_usage(db, call.tenant_id, "voice_seconds", call.duration_seconds, call.id)
    await analyze_call(db, call)
    await db.commit()
    lead = await db.get(Lead, call.lead_id) if call.lead_id else None
    return {**call_out(call, lead), "followUpEmail": call.follow_up_email, "agentOutcome": call.agent_outcome}
