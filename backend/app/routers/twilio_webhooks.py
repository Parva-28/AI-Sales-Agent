"""
Twilio webhooks — the live phone conversation loop. Each prospect utterance is
transcribed by Twilio <Gather>, answered by the AI agent, and spoken back with
Sarvam (natural Indian-language voices) or Twilio <Say>. All requests are
verified with Twilio's signature.
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from twilio.twiml.voice_response import Gather, VoiceResponse

from app.config import settings
from app.core.activity import audit
from app.db import get_db
from app.models.db_models import Call, Lead, Tenant, utcnow
from app.services import audio_cache
from app.services.call_analysis import apply_agent_intent
from app.services.campaign_engine import _spawn, handle_status
from app.services.call_analysis import analyze_call_background
from app.services.languages import get_language
from app.services.phones import phone_digits
from app.services.telephony import valid_signature, webhook_url
from app.services.call_analysis import planned_retry_at
from app.services.voice_agent import MAX_TURNS, agent_turn, build_context, compose_voicemail
from app.services.voice_service import voice_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/twilio", tags=["Telephony webhooks"])

MACHINE_ANSWERS = {"machine_end_beep", "machine_end_silence", "machine_end_other", "fax"}


def twiml(vr: VoiceResponse) -> Response:
    return Response(content=str(vr), media_type="application/xml")


async def _verified_form(request: Request, tenant: Optional[Tenant]) -> dict:
    form = dict(await request.form())
    url = settings.public_base_url.rstrip("/") + request.url.path + (f"?{request.url.query}" if request.url.query else "")
    signature = request.headers.get("X-Twilio-Signature", "")
    if not valid_signature(tenant, url, form, signature):
        if settings.debug and not signature:
            logger.warning("Accepting unsigned Twilio webhook in DEBUG mode: %s", request.url.path)
        else:
            raise HTTPException(403, "Invalid Twilio signature")
    return form


async def _load_call(db: AsyncSession, call_id: Optional[str], call_sid: Optional[str] = None) -> tuple[Call, Tenant]:
    call = await db.get(Call, call_id) if call_id else None
    if not call and call_sid:
        call = (await db.execute(select(Call).where(Call.provider_call_sid == call_sid))).scalar_one_or_none()
    if not call:
        raise HTTPException(404, "Unknown call")
    return call, await db.get(Tenant, call.tenant_id)


async def _speak(target, text: str, language: str) -> None:
    """Add speech to a VoiceResponse/Gather: Sarvam audio when available, else Twilio <Say>."""
    lang = get_language(language)
    configured, _ = voice_service.is_configured()
    if configured and lang["sarvam"]:
        try:
            b64 = await voice_service.text_to_speech(text, lang["sarvam"])
            if b64:
                target.play(webhook_url(f"/audio/{audio_cache.put_base64_wav(b64)}"))
                return
        except Exception as e:
            logger.warning("Sarvam TTS failed, falling back to <Say>: %s", e)
    target.say(text, voice=lang["say_voice"], language=lang["bcp47"])


def _gather(call: Call) -> Gather:
    lang = get_language(call.language)
    return Gather(input="speech", action=webhook_url("/voice/turn", call_id=call.id), method="POST",
                  language=lang["bcp47"], speech_timeout="auto", timeout=6, action_on_empty_result=True)


def _append(call: Call, speaker: str, text: str, **extra) -> None:
    # Reassign (not append in place) so SQLAlchemy detects the JSON change.
    call.transcript = [*(call.transcript or []), {"speaker": speaker, "text": text, "at": utcnow().isoformat(), **extra}]
    call.turn_count = len(call.transcript)


async def _respond_with_turn(db: AsyncSession, call: Call, mode: str) -> Response:
    ctx = await build_context(db, call)
    turn = await agent_turn(ctx, call.transcript or [], mode)
    _append(call, "agent", turn["reply"], objection=turn["is_objection"] or None)
    vr = VoiceResponse()
    if turn["intent"] != "continue":
        await apply_agent_intent(db, call, turn["intent"], turn["callback_at"])
        await _speak(vr, turn["reply"], call.language)
        vr.hangup()
    else:
        gather = _gather(call)
        await _speak(gather, turn["reply"], call.language)
        vr.append(gather)
        vr.redirect(webhook_url("/voice/turn", call_id=call.id), method="POST")
    await db.commit()
    return twiml(vr)


@router.get("/audio/{audio_id}")
async def audio(audio_id: str):
    data = audio_cache.get(audio_id)
    if data is None:
        raise HTTPException(404, "Audio expired")
    return Response(content=data, media_type="audio/wav")


@router.post("/voice/answer")
async def answer(request: Request, call_id: str, db: AsyncSession = Depends(get_db)):
    call, tenant = await _load_call(db, call_id)
    form = await _verified_form(request, tenant)
    answered_by = form.get("AnsweredBy")
    call.answered_by = answered_by
    call.provider_call_sid = call.provider_call_sid or form.get("CallSid")
    call.started_at = call.started_at or utcnow()
    vr = VoiceResponse()

    if answered_by in MACHINE_ANSWERS or answered_by == "machine_start":
        ctx = await build_context(db, call)
        # The voicemail names the time of the next automatic attempt, so the prospect
        # knows a real call is coming rather than a vague "we'll try again".
        retry_at = await planned_retry_at(db, call)
        message = await compose_voicemail(ctx, retry_at)
        if answered_by != "machine_start":  # DetectMessageEnd => the beep has passed, leave the message
            await _speak(vr, message, call.language)
            _append(call, "agent", message, kind="voicemail")
            call.voicemail_left = True
        call.status = "voicemail"
        vr.hangup()
        await db.commit()
        return twiml(vr)

    call.status = "in_progress"
    return await _respond_with_turn(db, call, "opening")


@router.post("/voice/turn")
async def turn(request: Request, call_id: str, db: AsyncSession = Depends(get_db)):
    call, tenant = await _load_call(db, call_id)
    form = await _verified_form(request, tenant)
    speech = (form.get("SpeechResult") or "").strip()
    if speech:
        call.silence_count = 0
        _append(call, "prospect", speech, confidence=form.get("Confidence"))
        mode = "wrap_up" if call.turn_count >= MAX_TURNS else "reply"
    else:
        call.silence_count += 1
        if call.silence_count >= 2:
            vr = VoiceResponse()
            goodbye = "It seems this isn't a good time. We'll try you again later. Goodbye!"
            _append(call, "agent", goodbye)
            await apply_agent_intent(db, call, "end")
            await _speak(vr, goodbye, call.language)
            vr.hangup()
            await db.commit()
            return twiml(vr)
        mode = "silence"
    return await _respond_with_turn(db, call, mode)


@router.post("/voice/status")
async def status(request: Request, call_id: Optional[str] = None, db: AsyncSession = Depends(get_db)):
    raw = dict(await request.form())
    call, tenant = await _load_call(db, call_id, raw.get("CallSid"))
    form = await _verified_form(request, tenant)
    try:
        duration = int(form.get("CallDuration") or 0)
    except ValueError:
        duration = 0
    await handle_status(db, call, form.get("CallStatus", ""), duration, form.get("AnsweredBy"))
    if call.direction == "inbound" and call.ended_at and not call.analyzed:
        _spawn(analyze_call_background(call.id))
    await db.commit()
    return Response(status_code=204)


@router.post("/voice/recording")
async def recording(request: Request, call_id: str, db: AsyncSession = Depends(get_db)):
    call, tenant = await _load_call(db, call_id)
    form = await _verified_form(request, tenant)
    if form.get("RecordingStatus") == "completed" and form.get("RecordingUrl"):
        call.recording_url = form["RecordingUrl"]
        await db.commit()
    return Response(status_code=204)


@router.post("/voice/inbound")
async def inbound(request: Request, db: AsyncSession = Depends(get_db)):
    """A prospect calls the tenant's number (e.g. returning a voicemail)."""
    raw = dict(await request.form())
    to_digits, from_number = phone_digits(raw.get("To")), raw.get("From", "")
    tenant = next((t for t in (await db.execute(select(Tenant).where(Tenant.twilio_from_number.is_not(None)))).scalars()
                   if phone_digits(t.twilio_from_number) == to_digits), None)
    lead_q = select(Lead).where(Lead.phone.is_not(None)).order_by(Lead.updated_at.desc())
    if tenant:
        lead_q = lead_q.where(Lead.tenant_id == tenant.id)
    lead = next((l for l in (await db.execute(lead_q.limit(2000))).scalars()
                 if phone_digits(l.phone) == phone_digits(from_number)), None)
    tenant = tenant or (await db.get(Tenant, lead.tenant_id) if lead else None)
    await _verified_form(request, tenant)

    vr = VoiceResponse()
    if not tenant:
        vr.say("Thank you for calling. We could not identify this line. Goodbye.")
        vr.hangup()
        return twiml(vr)

    last_call = None
    if lead:
        last_call = (await db.execute(select(Call).where(Call.lead_id == lead.id).order_by(Call.created_at.desc()).limit(1))).scalar_one_or_none()
    call = Call(tenant_id=tenant.id, lead_id=lead.id if lead else None, campaign_id=last_call.campaign_id if last_call else None,
                direction="inbound", channel="phone", provider_call_sid=raw.get("CallSid"), from_number=from_number,
                to_number=raw.get("To"), status="in_progress", started_at=utcnow(),
                language=(lead.preferred_language if lead and lead.preferred_language else last_call.language if last_call else "en"))
    db.add(call)
    await db.flush()
    audit(db, "call.inbound", tenant_id=tenant.id, target_type="call", target_id=call.id, detail={"from": from_number})
    return await _respond_with_turn(db, call, "inbound")
