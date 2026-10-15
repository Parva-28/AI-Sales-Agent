"""
Twilio webhooks — the live phone conversation loop. Each prospect utterance is
transcribed by Twilio <Gather>, answered by the AI agent, and spoken back with
Sarvam (natural Indian-language voices) or Twilio <Say>. All requests are
verified with Twilio's signature.
"""

import hmac
import logging
import time
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from twilio.twiml.voice_response import Gather, VoiceResponse

from app.config import settings
from app.core.activity import audit, notify
from app.core.locks import claim_call_turn
from app.core.security import decrypt_secret
from app.db import get_db
from app.models.db_models import Call, Lead, Tenant, utcnow
from app.services import audio_cache, booking, call_opening, followup, handoff, jobs, language_switch, sms_outbox
from app.services.call_analysis import apply_agent_intent, prospect_spoke
from app.services.campaign_engine import handle_status
from app.services.languages import get_language
from app.services.phones import phone_digits
from app.services.telephony import valid_signature, webhook_url
from app.services.call_analysis import planned_retry_at
from app.services.voice_agent import (MAX_TURNS, agent_turn, call_context, compose_voicemail, language_question,
                                      record_question_turn,
                                      sounds_like_voicemail)
from app.services.voice_service import voice_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/twilio", tags=["Telephony webhooks"])

MACHINE_ANSWERS = {"machine_end_beep", "machine_end_silence", "machine_end_other", "fax"}
# Twilio's header for telling a retried webhook from a new one: a retry carries the
# same token (docs: Webhooks (HTTP callbacks): Connection Overrides).
IDEMPOTENCY_HEADER = "I-Twilio-Idempotency-Token"

# Twilio gives a webhook about five seconds. Loading the call from a distant database
# can take a good share of that, so the model is given what is actually left, less
# this much kept back to save the reply. A model that is too slow costs the caller a
# "sorry, I didn't catch that", not the call.
SAVE_RESERVE_SECONDS = 0.5
# Below this, natural speech is not attempted: the provider's own voice is instant.
MIN_SYNTHESIS_SECONDS = 0.3


def twiml(vr: VoiceResponse) -> Response:
    return Response(content=str(vr), media_type="application/xml")


def _signed_urls(request: Request) -> list[str]:
    """The addresses Twilio may have signed for this request.

    Twilio signs the exact URL it was given. That is normally PUBLIC_BASE_URL plus
    the path, but a proxy in between can mean the scheme Twilio used is not the one
    configured, so both are tried. Each still needs a valid HMAC with our token.
    """
    query = f"?{request.url.query}" if request.url.query else ""
    configured = settings.public_base_url.rstrip("/") + request.url.path + query
    urls = [configured]
    for scheme in ("https", "http"):
        variant = f"{scheme}://{configured.split('://', 1)[-1]}"
        if variant not in urls:
            urls.append(variant)
    return urls


def _expected_account_sid(tenant: Optional[Tenant]) -> str:
    if tenant and tenant.telephony_mode == "own":
        return decrypt_secret(tenant.twilio_account_sid_enc)
    return settings.twilio_account_sid


async def _verified_form(request: Request, tenant: Optional[Tenant], call: Optional[Call] = None) -> dict:
    form = dict(await request.form())
    signature = request.headers.get("X-Twilio-Signature", "")
    urls = _signed_urls(request)
    if any(valid_signature(tenant, url, form, signature) for url in urls):
        return form
    if settings.debug and not signature:
        logger.warning("Accepting unsigned Twilio webhook in DEBUG mode: %s", request.url.path)
        return form
    # Seen live on 25 Sep 2026 (Railway, Twilio trial account): after the trial
    # announcement Twilio fetches the answer URL with no X-Twilio-Signature at all and
    # only seven fields, while the same call's status callbacks arrive signed. Such a
    # request is accepted only when it carries this call's CallSid (34 characters, known
    # only to Twilio and us) and our account SID, and — when it is unsigned — only while
    # the call is live, so nothing can be replayed against a finished call.
    account_sid = _expected_account_sid(tenant)
    # A live transfer's requests come from the leg ringing the person, whose own
    # CallSid is new; that leg names this call as its parent.
    call_sid = str(form.get("CallSid") or "")
    parent_sid = str(form.get("ParentCallSid") or "")
    proves_call = bool(call is not None and call.provider_call_sid and account_sid
                       and (hmac.compare_digest(call_sid, call.provider_call_sid)
                            or hmac.compare_digest(parent_sid, call.provider_call_sid))
                       and hmac.compare_digest(str(form.get("AccountSid") or ""), account_sid))
    if proves_call and (signature or call.status in ("queued", "ringing", "in_progress")):
        logger.warning("Twilio request to %s %s; accepted on this call's CallSid. Signed URL tried: %s; "
                       "fields received: %s", request.url.path,
                       "with a mismatched signature" if signature else "without a signature",
                       urls, sorted(form))
        return form
    logger.warning("Rejected Twilio webhook %s: signature mismatch. Signed URL tried: %s; fields received: %s; "
                   "signature header present: %s", request.url.path, urls, sorted(form), bool(signature))
    raise HTTPException(403, "Invalid Twilio signature")
    return form


async def _load_call(db: AsyncSession, call_id: Optional[str], call_sid: Optional[str] = None) -> tuple[Call, Tenant]:
    """The call and its workspace in one round trip: every one costs time Twilio is counting."""
    query = select(Call, Tenant).join(Tenant, Tenant.id == Call.tenant_id)
    row = (await db.execute(query.where(Call.id == call_id))).first() if call_id else None
    if not row and call_sid:
        row = (await db.execute(query.where(Call.provider_call_sid == call_sid))).first()
    if not row:
        raise HTTPException(404, "Unknown call")
    return row[0], row[1]


def _remaining(started: Optional[float]) -> float:
    """Seconds of the webhook's budget still unspent (may be negative)."""
    if started is None:
        return settings.voice_reply_budget_seconds
    return settings.voice_reply_budget_seconds - (time.monotonic() - started)


def _time_left(started: Optional[float]) -> float:
    """Seconds of the webhook's budget still unspent, with a floor to try at all."""
    return max(0.5, _remaining(started))


def _model_deadline(started: Optional[float]) -> float:
    """What the model may spend: the budget left after loading, less the time to save."""
    return max(0.1, _remaining(started) - SAVE_RESERVE_SECONDS)


async def _speak(target, text: str, language: str, audio_id: Optional[str] = None,
                 started: Optional[float] = None, synthesize: bool = True) -> None:
    """Add speech to a VoiceResponse/Gather: natural audio when there is time, else <Say>.

    `audio_id` is speech prepared while the phone was ringing. Without it the audio is
    synthesised here, with only the time this webhook has left: Twilio hangs up on a slow
    answer, and a call in the provider's voice beats no call at all. `synthesize=False`
    says the voice was already tried (while ringing) and must not be made again.
    """
    lang = get_language(language)
    configured, _ = voice_service.is_configured()
    budget = _remaining(started) - SAVE_RESERVE_SECONDS
    if (audio_id is None and synthesize and configured and lang["sarvam"]
            and budget >= MIN_SYNTHESIS_SECONDS):
        audio_id = await voice_service.synthesize_cached(text, lang["sarvam"], budget)
    if audio_id:
        target.play(webhook_url(f"/audio/{audio_id}"))
        return
    target.say(text, voice=lang["say_voice"], language=lang.get("say_language") or lang["bcp47"])


def _gather(call: Call) -> Gather:
    # Listens in a mode that can hear the prospect change language, where one exists.
    return Gather(input="speech", action=webhook_url("/voice/turn", call_id=call.id), method="POST",
                  timeout=6, action_on_empty_result=True, **language_switch.gather_speech(call.language))


def _append(call: Call, speaker: str, text: str, **extra) -> None:
    # Reassign (not append in place) so SQLAlchemy detects the JSON change.
    call.transcript = [*(call.transcript or []), {"speaker": speaker, "text": text, "at": utcnow().isoformat(), **extra}]
    call.turn_count = len(call.transcript)


def _dial_person(vr: VoiceResponse, call: Call, number: str) -> None:
    """Ring the person; they hear who is waiting and press 1 to take the call.

    The `action` is what keeps the prospect safe: whatever happens on the person's
    side, Twilio comes back to /voice/transfer/result rather than ending the call.
    """
    dial = vr.dial(caller_id=call.from_number or None, timeout=handoff.RING_SECONDS,
                   action=webhook_url("/voice/transfer/result", call_id=call.id), method="POST")
    dial.number(number, url=webhook_url("/voice/transfer/whisper", call_id=call.id), method="POST")


def _start_transfer(vr: VoiceResponse, call: Call, tenant: Tenant) -> None:
    call.transfer_status, call.transferred_at = handoff.RINGING, utcnow()
    who = handoff.person(tenant)
    _append(call, "system", f"Putting the call through to {who}", kind="transfer", to=who)
    _dial_person(vr, call, tenant.handoff_number or "")


async def _reply(db: AsyncSession, call: Call, turn: dict, audio_id: Optional[str] = None,
                 started: Optional[float] = None, synthesize: bool = True, request_id: str = "") -> Response:
    """Record one agent turn on the call and answer Twilio with it.

    The turn is spoken in the language its text was written in, carried on the
    turn itself rather than read from the call again, so words and voice match.
    `request_id` (Twilio's idempotency token) is kept on the line, so a retry of
    the same request is answered with it again instead of being run twice.
    """
    spoken = turn.get("language") or call.language
    ends = turn["intent"] != "continue"
    _append(call, "agent", turn["reply"], objection=turn["is_objection"] or None, lang=spoken,
            **({"kind": turn["kind"]} if turn.get("kind") else {}),
            **({"blocked": turn["blocked"]} if turn.get("blocked") else {}),
            **({"request": request_id} if request_id else {}),
            # The outcome the agent decided on this line, so the call page can mark the moment.
            **({"end": True, "intent": turn["intent"]} if ends else {}))
    vr = VoiceResponse()
    if ends:
        await apply_agent_intent(db, call, turn["intent"], turn["callback_at"], turn.get("meeting_at"))
        await _speak(vr, turn["reply"], spoken, audio_id, started, synthesize)
        # Already in the session with the call, so this costs no round trip.
        tenant = await db.get(Tenant, call.tenant_id)
        # Someone who has just agreed to a booking text is not also put through.
        if turn["intent"] == "handoff" and not turn.get("booking_sent") and handoff.can_transfer(call, tenant):
            # They asked for a person, and that person is taking transfers right now.
            # The same check decided what the agent just said, so it never promises a
            # transfer that does not happen.
            _start_transfer(vr, call, tenant)
        else:
            vr.hangup()
    else:
        gather = _gather(call)
        await _speak(gather, turn["reply"], spoken, audio_id, started, synthesize)
        vr.append(gather)
        vr.redirect(webhook_url("/voice/turn", call_id=call.id), method="POST")
    await db.commit()
    # Only once the invite and its message are committed: a send can never run
    # ahead of the record of the consent it rests on.
    for sms_id in turn.get("sms_ids") or []:
        sms_outbox.send_soon(sms_id)
    return twiml(vr)


def _unclear(speech: str, confidence: Optional[str], call: Call) -> bool:
    """A word or two the recognizer was not sure of, which the agent has not just asked to hear again."""
    try:
        score = float(confidence)
    except (TypeError, ValueError):
        return False
    if score >= settings.speech_min_confidence or len(speech.split()) > 2:
        return False
    last_agent = next((line for line in reversed(call.transcript or []) if line.get("speaker") == "agent"), None)
    return not (last_agent and last_agent.get("kind") == "unclear")


async def _respond_with_turn(db: AsyncSession, call: Call, mode: str, started: Optional[float] = None,
                             decision: Optional[language_switch.Decision] = None, request_id: str = "",
                             tenant: Optional[Tenant] = None) -> Response:
    """Ask the model for the next line. `started` is when the webhook began, so the time
    already spent loading the call counts against the model's deadline. `decision` is
    this turn's language decision, already applied to the call."""
    started = started if started is not None else time.monotonic()
    ctx = await call_context(db, call, tenant)
    turn = await agent_turn(ctx, call.transcript or [], mode, deadline=_model_deadline(started),
                            extra_instruction=language_switch.instruction(decision))
    turn = language_switch.guard_turn(turn, decision)
    # A request for a person becomes the booking-link offer when one can be sent.
    turn = await booking.intercept_turn(db, call, turn)
    record_question_turn(call, turn, ctx.questions)
    return await _reply(db, call, turn, started=started, request_id=request_id)


def _answered(call: Call, request_id: str) -> Optional[int]:
    """The transcript index of the agent line that already answered this request, if any."""
    if not request_id:
        return None
    return next((i for i, t in enumerate(call.transcript or [])
                 if t.get("speaker") == "agent" and t.get("request") == request_id), None)


def _answer_to_same_words(call: Call, speech: str) -> Optional[int]:
    """The agent line that answered `speech`, when it is what the prospect said last.

    Used only after losing the claim to a request that was running at the same
    moment: then the same words mean the same utterance, sent twice.
    """
    transcript = call.transcript or []
    said = [i for i, t in enumerate(transcript) if t.get("speaker") == "prospect"]
    if not speech or not said or (transcript[said[-1]].get("text") or "").strip() != speech:
        return None
    return next((i for i in range(len(transcript) - 1, said[-1], -1) if transcript[i].get("speaker") == "agent"),
                None)


async def _repeat(db: AsyncSession, call: Call, index: int, started: float) -> Response:
    """Answer a repeated request exactly as the first was answered, and do nothing again:
    no model call, no language decision, no text message, no transcript line."""
    entry = call.transcript[index]
    vr = VoiceResponse()
    spoken = entry.get("lang") or call.language
    if entry.get("end") or entry.get("kind") == "voicemail":
        await _speak(vr, entry.get("text") or "", spoken, started=started)
        after = call.transcript[index + 1:index + 2]
        tenant = await db.get(Tenant, call.tenant_id)
        if after and after[0].get("kind") == "transfer" and tenant and tenant.handoff_number:
            # The first answer to this request started a transfer that never reached Twilio.
            _dial_person(vr, call, tenant.handoff_number)
        else:
            vr.hangup()
    else:
        gather = _gather(call)
        await _speak(gather, entry.get("text") or "", spoken, started=started)
        vr.append(gather)
        vr.redirect(webhook_url("/voice/turn", call_id=call.id), method="POST")
    return twiml(vr)


def _listen_again(call: Call) -> Response:
    """For a turn that lost to a newer one: say nothing, and keep listening."""
    vr = VoiceResponse()
    vr.append(_gather(call))
    vr.redirect(webhook_url("/voice/turn", call_id=call.id), method="POST")
    return twiml(vr)


async def _leave_voicemail(db: AsyncSession, call: Call, started: Optional[float] = None,
                           heard: str = "", request_id: str = "") -> Response:
    """Speak the message onto the machine, note that it was left, and end the call.

    `heard` is the greeting that gave the machine away when the telephony provider
    could not. It is recorded as context, never as something the prospect said, so
    the call still counts as unanswered and is tried again later.
    """
    ctx = await call_context(db, call)
    # The voicemail names the time of the next automatic attempt, so the prospect
    # knows a real call is coming rather than a vague "we'll try again".
    retry_at = await planned_retry_at(db, call)
    message = await compose_voicemail(ctx, retry_at)
    vr = VoiceResponse()
    if heard:
        _append(call, "system", heard, kind="voicemail_greeting")
        vr.pause(length=1)  # the beep usually follows the greeting
    await _speak(vr, message, call.language, started=started)
    _append(call, "agent", message, kind="voicemail", **({"request": request_id} if request_id else {}))
    call.voicemail_left = True
    call.status = "voicemail"
    vr.hangup()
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
    started = time.monotonic()
    call, tenant = await _load_call(db, call_id)
    form = await _verified_form(request, tenant, call)
    answered_by = form.get("AnsweredBy")
    call.answered_by = answered_by
    call.provider_call_sid = call.provider_call_sid or form.get("CallSid")
    call.started_at = call.started_at or utcnow()
    vr = VoiceResponse()

    if answered_by in MACHINE_ANSWERS:  # DetectMessageEnd => the beep has passed
        return await _leave_voicemail(db, call, started)
    if answered_by == "machine_start":
        # The greeting has only just begun; the message would be talked over, so this
        # attempt ends and the retry carries it.
        call.status = "voicemail"
        vr.hangup()
        await db.commit()
        return twiml(vr)

    call.status = "in_progress"
    # Written (and usually voiced) while the phone rang. A line still being written is
    # waited for rather than written a second time; a voice still being made is waited
    # for briefly, then the line is spoken in the provider's voice.
    prepared = await call_opening.take(call.id, wait=_remaining(started) - SAVE_RESERVE_SECONDS)
    if prepared:
        return await _reply(db, call, prepared["turn"], prepared["audio_id"], started, synthesize=False)
    return await _respond_with_turn(db, call, "opening", started, tenant=tenant)


@router.post("/voice/turn")
async def turn(request: Request, call_id: str, db: AsyncSession = Depends(get_db)):
    started = time.monotonic()
    call, tenant = await _load_call(db, call_id)
    form = await _verified_form(request, tenant, call)
    speech = (form.get("SpeechResult") or "").strip()
    # Twilio sends the same token again when it retries a request.
    request_id = (request.headers.get(IDEMPOTENCY_HEADER) or "")[:120]
    answered = _answered(call, request_id)
    if answered is not None:
        return await _repeat(db, call, answered, started)
    if not await claim_call_turn(db, call):
        # Another request for this call was answered while this one was loading.
        await db.rollback()
        await db.refresh(call)
        answered = _answered(call, request_id) if request_id else _answer_to_same_words(call, speech)
        if answered is not None:
            return await _repeat(db, call, answered, started)
        logger.warning("Call %s: a turn arrived while another was being answered; it was not processed", call.id)
        return _listen_again(call)
    if speech:
        # Without machine detection (refused on trial accounts) an unanswered mobile
        # reaches us as speech: its voicemail greeting. Leave the message instead of
        # interviewing a recording.
        if not prospect_spoke(call) and sounds_like_voicemail(speech):
            return await _leave_voicemail(db, call, started, heard=speech, request_id=request_id)
        call.silence_count = 0
        _append(call, "prospect", speech, confidence=form.get("Confidence"))
        if _unclear(speech, form.get("Confidence"), call):
            # Not taken as an answer, and not as a language: the question stays where it was.
            text, spoken = language_switch.line("didnt_catch", call.language)
            turn = {"reply": text, "language": spoken, "intent": "continue", "is_objection": False,
                    "callback_at": None, "meeting_at": None, "kind": "unclear", "blocked": []}
            return await _reply(db, call, turn, started=started, request_id=request_id)
        # Twilio reports no language, and its Confidence is about the words, so the
        # words alone decide. The reply below is written and spoken in the result.
        decision = language_switch.decide(call, speech)
        language_switch.apply(call, decision)
        if decision.action in ("clarify", "unsupported"):
            turn = await language_question(db, call, decision, deadline=_model_deadline(started))
            return await _reply(db, call, turn, started=started, request_id=request_id)
        if booking.awaiting_consent(call):
            if decision.request:
                # "Hindi mein bolo" answers neither yes nor no, even with an "okay" in it:
                # ask the same question again in the language they chose.
                turn = await booking.repeat_offer(db, call, deadline=_model_deadline(started))
                return await _reply(db, call, turn, started=started, request_id=request_id)
            # The answer to "shall I text you the link?" is read by code, not the model.
            turn = await booking.consent_turn(db, call, speech, deadline=_model_deadline(started))
            return await _reply(db, call, turn, started=started, request_id=request_id)
        mode = "wrap_up" if call.turn_count >= MAX_TURNS else "reply"
        return await _respond_with_turn(db, call, mode, started, decision, request_id, tenant=tenant)
    call.silence_count += 1
    if call.silence_count >= 2:
        if not prospect_spoke(call):
            # Nobody has said a word. Most often that is an answering machine whose
            # greeting finished before the agent did, so leave the message rather
            # than a goodbye recorded into an empty mailbox.
            return await _leave_voicemail(db, call, started, request_id=request_id)
        vr = VoiceResponse()
        goodbye, spoken = language_switch.line("goodbye", call.language)
        _append(call, "agent", goodbye, lang=spoken, end=True, **({"request": request_id} if request_id else {}))
        await apply_agent_intent(db, call, "end")
        await _speak(vr, goodbye, spoken, started=started)
        vr.hangup()
        await db.commit()
        return twiml(vr)
    return await _respond_with_turn(db, call, "silence", started, request_id=request_id, tenant=tenant)


@router.post("/voice/status")
async def status(request: Request, call_id: Optional[str] = None, db: AsyncSession = Depends(get_db)):
    raw = dict(await request.form())
    call, tenant = await _load_call(db, call_id, raw.get("CallSid"))
    form = await _verified_form(request, tenant, call)
    try:
        duration = int(form.get("CallDuration") or 0)
    except ValueError:
        duration = 0
    # SipResponseCode tells a number that does not exist (404) from a phone that is off.
    await handle_status(db, call, form.get("CallStatus", ""), duration, form.get("AnsweredBy"),
                        sip_code=str(form.get("SipResponseCode") or ""))
    if call.direction == "inbound" and call.ended_at and not call.analyzed:
        # A provider webhook can be retried, and this endpoint can be served by a
        # process that ends the moment it answers. Queueing is idempotent on
        # (kind, key), so a retry is one analysis, not two.
        await jobs.enqueue(db, "call_analysis", key=call.id,
                           payload={"callId": call.id}, tenant_id=call.tenant_id)
    await db.commit()
    if call.ended_at:
        # The analysis was queued above or by handle_status; start it now rather
        # than at the next worker tick, so the call page fills in within seconds.
        jobs.run_soon()
        # Likewise the follow-up text and email this call may have queued.
        if call.direction == "outbound" and call.channel == "phone":
            followup.send_queued_soon()
    return Response(status_code=204)


@router.post("/voice/recording")
async def recording(request: Request, call_id: str, db: AsyncSession = Depends(get_db)):
    call, tenant = await _load_call(db, call_id)
    form = await _verified_form(request, tenant, call)
    if form.get("RecordingStatus") == "completed" and form.get("RecordingUrl"):
        call.recording_url = form["RecordingUrl"]
        await db.commit()
    return Response(status_code=204)


# ───────────────────────────── Live transfer to a person ─────────────────────────────


def _briefing_voice() -> dict:
    # The person taking transfers works for the workspace; they hear an Indian English voice.
    return get_language("en-IN")


@router.post("/voice/transfer/whisper")
async def transfer_whisper(request: Request, call_id: str, db: AsyncSession = Depends(get_db)):
    """Played to the person being transferred to, before the prospect is connected.

    They hear who is waiting and why, and only pressing 1 puts the prospect through.
    A voicemail box presses nothing, so it can never take the prospect.
    """
    call, tenant = await _load_call(db, call_id)
    await _verified_form(request, tenant, call)
    lead = await db.get(Lead, call.lead_id) if call.lead_id else None
    voice = _briefing_voice()
    vr = VoiceResponse()
    gather = Gather(input="dtmf", num_digits=1, timeout=handoff.ACCEPT_SECONDS,
                    action=webhook_url("/voice/transfer/accept", call_id=call.id), method="POST")
    gather.say(handoff.briefing(lead), voice=voice["say_voice"], language=voice["bcp47"])
    vr.append(gather)
    vr.say("No key was pressed, so your AI agent will keep the caller. Goodbye.",
           voice=voice["say_voice"], language=voice["bcp47"])
    vr.hangup()
    return twiml(vr)


@router.post("/voice/transfer/accept")
async def transfer_accept(request: Request, call_id: str, db: AsyncSession = Depends(get_db)):
    """The person's answer to the briefing. 1 connects them; anything else hands the prospect back."""
    call, tenant = await _load_call(db, call_id)
    form = await _verified_form(request, tenant, call)
    vr = VoiceResponse()
    if str(form.get("Digits") or "").strip() == "1":
        voice = _briefing_voice()
        # An empty finish to this document is what tells Twilio to connect the two.
        vr.say("Connecting you now.", voice=voice["say_voice"], language=voice["bcp47"])
    else:
        vr.hangup()
    return twiml(vr)


@router.post("/voice/transfer/result")
async def transfer_result(request: Request, call_id: str, db: AsyncSession = Depends(get_db)):
    """Where Twilio returns once the transfer is over, taken or not.

    Connected: the person and the prospect have finished talking, so the call ends.
    Not connected: the agent comes back on the line and arranges a call back. The
    prospect is never hung up on because nobody picked up.
    """
    started = time.monotonic()
    call, tenant = await _load_call(db, call_id)
    form = await _verified_form(request, tenant, call)
    request_id = (request.headers.get(IDEMPOTENCY_HEADER) or "")[:120]
    answered = _answered(call, request_id)
    if answered is not None:
        return await _repeat(db, call, answered, started)

    outcome = handoff.result_status(str(form.get("DialCallStatus") or ""), form.get("DialBridged"))
    who = handoff.person(tenant)
    vr = VoiceResponse()
    if call.transfer_status == handoff.CONNECTED or (
            call.transfer_status in handoff.NOT_CONNECTED and outcome != handoff.CONNECTED):
        # A repeat of a result already recorded: change nothing, keep listening.
        if call.transfer_status == handoff.CONNECTED or call.ended_at:
            vr.hangup()
            return twiml(vr)
        return _listen_again(call)

    if not await claim_call_turn(db, call):
        await db.rollback()
        await db.refresh(call)
        answered = _answered(call, request_id)
        return await _repeat(db, call, answered, started) if answered is not None else _listen_again(call)

    if outcome == handoff.CONNECTED:
        call.transfer_status = outcome
        _append(call, "system", f"{who} took the call. The AI left the conversation.", kind="transfer_connected",
                to=who)
        await db.commit()
        vr.hangup()
        return twiml(vr)

    call.transfer_status = outcome
    _append(call, "system", f"{who} could not take the call ({handoff.REASONS.get(outcome, outcome)}). "
                            "The AI is back on the line.", kind="transfer_failed", to=who, reason=outcome)
    lead = await db.get(Lead, call.lead_id) if call.lead_id else None
    caller = (lead.prospect_name or lead.company_name) if lead else None
    notify(db, call.tenant_id, "call.transfer_missed", f"Missed live transfer from {caller or 'a prospect'}",
           "They asked to speak to you. Your AI agent is arranging a call back.", f"/calls/{call.id}")
    if call.ended_at or call.status != "in_progress":
        # The prospect is no longer there to come back to.
        await db.commit()
        vr.hangup()
        return twiml(vr)
    return await _respond_with_turn(db, call, "transfer_failed", started, request_id=request_id, tenant=tenant)


@router.post("/voice/inbound")
async def inbound(request: Request, db: AsyncSession = Depends(get_db)):
    """A prospect calls the tenant's number (e.g. returning a voicemail)."""
    started = time.monotonic()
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
    return await _respond_with_turn(db, call, "inbound", started, tenant=tenant)
