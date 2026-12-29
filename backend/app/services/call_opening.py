"""The agent's first line, made ready while the phone is still ringing.

Twilio asks what to say the moment the prospect answers, and hangs up if that
answer is slow — about five seconds on a trial account, measured on 20 Sep 2026
against a live call. Writing the opening line takes a couple of seconds and
synthesising a natural Indian voice for it takes about five more, so answering
from scratch loses the call before the agent says a word.

Dialling gives us the ringing time for free, so the opening line and its audio
are prepared then, and the answer webhook only collects the result:

* The line is available the moment the model has written it; the voice follows
  when it is ready. A prospect who answers before the voice exists gets the
  line in the telephony provider's voice after a short wait, never silence.
* The line is never written twice. A webhook that arrives while the model is
  still writing waits for that same line, within its own deadline. If the model
  is later still, a plain greeting built from the call's context is used.

`take` returns None only when nothing was prepared for this call in this
process (a second worker took the webhook, or the row never appeared); the
caller then writes the line live, which is the older fallback.
"""

import asyncio
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Optional

from app.db import SessionLocal
from app.models.db_models import Call
from app.services import language_switch, relay
from app.services.languages import get_language
from app.services.voice_agent import AgentContext, agent_turn, call_context
from app.services.voice_service import voice_service

logger = logging.getLogger(__name__)

# Long enough for a phone to ring out, short enough that nothing lingers.
TTL_SECONDS = 900
# The ringing, not a webhook, is what waits for this one, so it may take its time.
SYNTHESIS_TIMEOUT = 25.0
# How long an answered call waits for the natural voice once the line exists.
AUDIO_WAIT_SECONDS = 1.0
MAX_ENTRIES = 200
# The transaction that dialled may not have committed when this task starts.
_ROW_ATTEMPTS = 10
_ROW_WAIT_SECONDS = 0.5


@dataclass
class Opening:
    """One call's opening, filled in as it is prepared."""

    expires: float
    turn: Optional[dict[str, Any]] = None      # the model's line, once written
    fallback: Optional[dict[str, Any]] = None  # a plain greeting, ready as soon as the context is
    audio_id: Optional[str] = None
    text_ready: asyncio.Event = field(default_factory=asyncio.Event)
    audio_ready: asyncio.Event = field(default_factory=asyncio.Event)


_prepared: dict[str, Opening] = {}


def plain_greeting(ctx: AgentContext) -> dict[str, Any]:
    """The opening to use when the written one is not ready in time."""
    recorded = " This call may be recorded for quality." if ctx.recorded else ""
    return {"reply": (f"Hello, this is {ctx.agent_name}, an AI assistant calling on behalf of "
                      f"{ctx.company_name}.{recorded} Is now a good time?"),
            "language": language_switch.english_for(ctx.language),  # English words need an English voice
            "intent": "continue", "is_objection": False, "callback_at": None, "meeting_at": None}


async def _context_for(call_id: str):
    """The agent's context, waiting for the dialling transaction to commit."""
    for _ in range(_ROW_ATTEMPTS):
        async with SessionLocal() as db:
            call = await db.get(Call, call_id)
            if call:
                return await call_context(db, call), call.language
        await asyncio.sleep(_ROW_WAIT_SECONDS)
    logger.info("Call %s never appeared; opening line not prepared", call_id)
    return None, None


async def prepare(call_id: str) -> None:
    """Write and voice the opening line for a call that is being dialled.

    Never raises: a prospect picking up to a plain greeting is a weaker call,
    while an exception escaping into the dialling path is a lost one.
    """
    _evict()
    entry = Opening(expires=time.monotonic() + TTL_SECONDS)
    _prepared[call_id] = entry
    try:
        ctx, language = await _context_for(call_id)
        if not ctx:
            _prepared.pop(call_id, None)
            return
        entry.fallback = plain_greeting(ctx)
        entry.turn = await agent_turn(ctx, [], "opening")
        entry.text_ready.set()  # usable from here on, with or without the voice
        lang = get_language(entry.turn.get("language") or language)
        configured, _ = voice_service.is_configured()
        # Conversation Relay speaks in Twilio's own voices, so there is no audio to make for it.
        if configured and lang["sarvam"] and not relay.enabled_for(language):
            entry.audio_id = await voice_service.synthesize_cached(entry.turn["reply"], lang["sarvam"],
                                                                   SYNTHESIS_TIMEOUT)
    except Exception:
        logger.exception("Could not prepare the opening line for call %s", call_id)
    finally:
        # Nobody waits on a preparation that has ended, whichever way it ended.
        entry.text_ready.set()
        entry.audio_ready.set()


async def _wait(event: asyncio.Event, seconds: float) -> None:
    if event.is_set() or seconds <= 0:
        return
    try:
        await asyncio.wait_for(event.wait(), seconds)
    except (TimeoutError, asyncio.TimeoutError):
        pass


async def take(call_id: str, wait: float = 0.0) -> Optional[dict[str, Any]]:
    """The prepared opening, used once, waiting at most `wait` seconds for it.

    Returns {"turn", "audio_id"}; `audio_id` is None when the voice was not ready,
    and the line is then spoken in the telephony provider's voice. Returns None
    only when nothing was prepared for this call here.
    """
    entry = _prepared.pop(call_id, None)
    if not entry or entry.expires < time.monotonic():
        return None
    started = time.monotonic()
    await _wait(entry.text_ready, wait)
    if entry.turn:
        left = wait - (time.monotonic() - started)
        await _wait(entry.audio_ready, min(AUDIO_WAIT_SECONDS, left))
        return {"turn": entry.turn, "audio_id": entry.audio_id}
    if entry.fallback:
        return {"turn": entry.fallback, "audio_id": None}
    return None


def _evict() -> None:
    now = time.monotonic()
    for key in [k for k, entry in _prepared.items() if entry.expires < now]:
        _prepared.pop(key, None)
    while len(_prepared) >= MAX_ENTRIES:
        _prepared.pop(next(iter(_prepared)))
