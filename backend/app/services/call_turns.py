"""
The rules for one turn of a live phone call.

A call reaches us in one of two ways: Twilio <Gather>, one webhook per utterance
(routers/twilio_webhooks.py), or Conversation Relay, one WebSocket for the whole
call (routers/voice_relay.py). What the agent may do with what it heard is the
same either way and is decided here: whether a machine answered, whether a word
was too unclear to act on (where Twilio says how sure it was, which it does on
<Gather> only), which language to speak, whether the prospect agreed to a text,
when a silent line is let go and when a long call is closed.

Neither path may answer the prospect without going through `take_turn`, or the
call loses those rules.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.db_models import Call, Tenant, utcnow
from app.services import booking, handoff, language_switch
from app.services.call_analysis import apply_agent_intent, prospect_spoke
from app.services.relay import heard_part
from app.services.voice_agent import (MAX_TURNS, call_context, language_question, record_question_turn,
                                      sounds_like_voicemail)

# Silent turns in a row before the call is let go: one check, then a goodbye.
MAX_SILENT_TURNS = 2

# What happens once the agent's line has been spoken.
LISTEN, TRANSFER, HANG_UP = "listen", "transfer", "hang_up"

Turn = dict[str, Any]
# voice_agent.agent_turn, or a path's own wrapper around it.
Agent = Callable[..., Awaitable[Turn]]
# Seconds the model may still take, worked out at the moment it is asked.
Deadline = Callable[[], Optional[float]]


@dataclass(frozen=True)
class Outcome:
    """What a turn came to: the agent's next line, or None when a machine should get the voicemail."""

    turn: Optional[Turn]
    heard: str = ""  # the greeting that gave the machine away, when there was one


async def find_call(db: AsyncSession, call_id: Optional[str],
                    call_sid: Optional[str] = None) -> Optional[tuple[Call, Tenant]]:
    """The call and its workspace in one round trip: every one costs time the caller spends waiting."""
    query = select(Call, Tenant).join(Tenant, Tenant.id == Call.tenant_id)
    row = (await db.execute(query.where(Call.id == call_id))).first() if call_id else None
    if not row and call_sid:
        row = (await db.execute(query.where(Call.provider_call_sid == call_sid))).first()
    return (row[0], row[1]) if row else None


def append_line(call: Call, speaker: str, text: str, **extra: Any) -> None:
    # Reassign (not append in place) so SQLAlchemy detects the JSON change.
    call.transcript = [*(call.transcript or []), {"speaker": speaker, "text": text, "at": utcnow().isoformat(), **extra}]
    call.turn_count = len(call.transcript)


def unclear(speech: str, confidence: Optional[str], call: Call) -> bool:
    """A word or two the recognizer was not sure of, which the agent has not just asked to hear again."""
    try:
        score = float(confidence)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return False
    if score >= settings.speech_min_confidence or len(speech.split()) > 2:
        return False
    last_agent = next((line for line in reversed(call.transcript or []) if line.get("speaker") == "agent"), None)
    return not (last_agent and last_agent.get("kind") == "unclear")


def _scripted(key: str, call: Call, intent: str, **extra: Any) -> Turn:
    """One of our own fixed lines as a turn."""
    text, spoken = language_switch.line(key, call.language)
    return {"reply": text, "language": spoken, "intent": intent, "is_objection": False, "callback_at": None,
            "meeting_at": None, "blocked": [], **extra}


async def model_turn(db: AsyncSession, call: Call, tenant: Optional[Tenant], mode: str, *, agent: Agent,
                     deadline: Deadline, decision: Optional[language_switch.Decision] = None) -> Turn:
    """Ask the model for the next line, and hold the answer to the platform's rules.

    `decision` is this turn's language decision, already applied to the call.
    """
    ctx = await call_context(db, call, tenant)
    turn = await agent(ctx, call.transcript or [], mode, deadline=deadline(),
                       extra_instruction=language_switch.instruction(decision))
    turn = language_switch.guard_turn(turn, decision)
    # A request for a person becomes the booking-link offer when one can be sent.
    turn = await booking.intercept_turn(db, call, turn)
    record_question_turn(call, turn, ctx.questions)
    return turn


async def take_turn(db: AsyncSession, call: Call, tenant: Optional[Tenant], speech: str, *, agent: Agent,
                    deadline: Deadline, confidence: Optional[str] = None, heard_question: bool = True) -> Outcome:
    """What the agent does about `speech`, or about silence when it is empty.

    `heard_question` is False for words said before the agent's last line could be heard,
    which only a path that listens while the agent speaks can receive.

    The caller has claimed the call for this turn and commits afterwards. The
    prospect's words are on the transcript when this returns; the agent's line is
    not, until `record_reply`.
    """
    if not speech:
        return await _silent_turn(db, call, tenant, agent, deadline)
    # Without machine detection (refused on trial accounts) an unanswered mobile
    # reaches us as speech: its voicemail greeting. Leave the message instead of
    # interviewing a recording.
    if not prospect_spoke(call) and sounds_like_voicemail(speech):
        return Outcome(None, heard=speech)
    call.silence_count = 0
    append_line(call, "prospect", speech, confidence=confidence)
    if unclear(speech, confidence, call):
        # Not taken as an answer, and not as a language: the question stays where it was.
        return Outcome(_scripted("didnt_catch", call, "continue", kind="unclear"))
    # Twilio reports no language it is sure of, and its Confidence is about the words, so
    # the words alone decide. The reply is written and spoken in the result.
    decision = language_switch.decide(call, speech)
    language_switch.apply(call, decision)
    if decision.action in ("clarify", "unsupported"):
        return Outcome(await language_question(db, call, decision, deadline=deadline()))
    if booking.awaiting_consent(call):
        early_yes = not heard_question and booking.consent_decision(speech, call.language) == "yes"
        if decision.request or early_yes:
            # "Hindi mein bolo" answers neither yes nor no, even with an "okay" in it: ask the
            # same question again in the language they chose. A yes to something said earlier
            # is not a yes to this question either; a no is a no whenever it was said.
            return Outcome(await booking.repeat_offer(db, call, deadline=deadline()))
        # The answer to "shall I text you the link?" is read by code, not the model.
        return Outcome(await booking.consent_turn(db, call, speech, deadline=deadline()))
    mode = "wrap_up" if call.turn_count >= MAX_TURNS else "reply"
    return Outcome(await model_turn(db, call, tenant, mode, agent=agent, deadline=deadline, decision=decision))


async def _silent_turn(db: AsyncSession, call: Call, tenant: Optional[Tenant], agent: Agent,
                       deadline: Deadline) -> Outcome:
    call.silence_count += 1
    if call.silence_count < MAX_SILENT_TURNS:
        return Outcome(await model_turn(db, call, tenant, "silence", agent=agent, deadline=deadline))
    if not prospect_spoke(call):
        # Nobody has said a word. Most often that is an answering machine whose
        # greeting finished before the agent did, so leave the message rather
        # than a goodbye recorded into an empty mailbox.
        return Outcome(None)
    return Outcome(_scripted("goodbye", call, "end"))


async def record_reply(db: AsyncSession, call: Call, turn: Turn, request_id: str = "") -> str:
    """Write the agent's line on the call and act on what it decided.

    Returns what follows the line: LISTEN, TRANSFER or HANG_UP. `request_id` (Twilio's
    idempotency token on a webhook) is kept on the line, so a retry of the same request
    is answered with it again instead of being run twice. The caller commits, and only
    then starts any text message in `turn["sms_ids"]`: a send can never run ahead of the
    record of the consent it rests on.
    """
    ends = turn["intent"] != "continue"
    append_line(call, "agent", turn["reply"], objection=turn["is_objection"] or None,
                # Carried on the turn, not read from the call again, so words and voice match.
                lang=turn.get("language") or call.language,
                **({"kind": turn["kind"]} if turn.get("kind") else {}),
                **({"blocked": turn["blocked"]} if turn.get("blocked") else {}),
                **({"request": request_id} if request_id else {}),
                # The outcome the agent decided on this line, so the call page can mark the moment.
                **({"end": True, "intent": turn["intent"]} if ends else {}))
    if not ends:
        return LISTEN
    await apply_agent_intent(db, call, turn["intent"], turn["callback_at"], turn.get("meeting_at"))
    # Already in the session with the call, so this costs no round trip.
    tenant = await db.get(Tenant, call.tenant_id)
    # Someone who has just agreed to a booking text is not also put through.
    if turn["intent"] == "handoff" and not turn.get("booking_sent") and handoff.can_transfer(call, tenant):
        # They asked for a person, and that person is taking transfers right now. The same
        # check decided what the agent just said, so it never promises a transfer that does
        # not happen.
        start_transfer(call, tenant)
        return TRANSFER
    return HANG_UP


def start_transfer(call: Call, tenant: Optional[Tenant]) -> None:
    """Note on the call that the prospect is being put through; the path then rings the person."""
    call.transfer_status, call.transferred_at = handoff.RINGING, utcnow()
    who = handoff.person(tenant)
    append_line(call, "system", f"Putting the call through to {who}", kind="transfer", to=who)


def keep_heard(call: Call, heard: str) -> bool:
    """The caller spoke over the agent's last line: keep only the words they heard.

    What was cut off was never said, so the model must be free to say it again. When it
    was the question whether to text the booking link, asked for the first time or
    again, the whole offer is withdrawn: a "yes" that comes after three words of the
    question is not consent to it.
    """
    transcript = call.transcript or []
    index = next((i for i in range(len(transcript) - 1, -1, -1) if transcript[i].get("speaker") == "agent"), None)
    if index is None:
        return False
    line = transcript[index]
    text = line.get("text") or ""
    kept = heard_part(text, heard)
    if len(kept) >= len(" ".join(text.split())):
        return False
    cut = {**line, "text": kept or "…", "interrupted": True}
    lines = [*transcript[:index], cut, *transcript[index + 1:]]
    call.transcript = [_without_offer(entry) for entry in lines] if booking.awaiting_consent(call) else lines
    return True


def _without_offer(line: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in line.items() if (key, value) != ("kind", "booking_offer")}
