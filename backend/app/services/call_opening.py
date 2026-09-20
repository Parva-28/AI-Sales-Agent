"""The agent's first line, made ready while the phone is still ringing.

Twilio asks what to say the moment the prospect answers, and hangs up if that
answer is slow — about five seconds on a trial account, measured on 20 Sep 2026
against a live call. Writing the opening line takes a couple of seconds and
synthesising a natural Indian voice for it takes about five more, so answering
from scratch loses the call before the agent says a word.

Dialling gives us the ringing time for free, so the opening line and its audio
are prepared then and the webhook only hands over the result. If it is not ready
(the prospect answered on the first ring, or a second worker took the webhook),
`take` returns None and the caller falls back to generating the line live.
"""

import asyncio
import logging
import time
from typing import Any, Optional

from app.db import SessionLocal
from app.models.db_models import Call
from app.services.languages import get_language
from app.services.voice_agent import agent_turn, build_context
from app.services.voice_service import voice_service

logger = logging.getLogger(__name__)

# Long enough for a phone to ring out, short enough that nothing lingers.
TTL_SECONDS = 900
# The ringing, not a webhook, is what waits for this one, so it may take its time.
SYNTHESIS_TIMEOUT = 25.0
MAX_ENTRIES = 200
# The transaction that dialled may not have committed when this task starts.
_ROW_ATTEMPTS = 10
_ROW_WAIT_SECONDS = 0.5

_prepared: dict[str, tuple[float, dict[str, Any]]] = {}


async def _context_for(call_id: str):
    """The agent's context, waiting for the dialling transaction to commit."""
    for _ in range(_ROW_ATTEMPTS):
        async with SessionLocal() as db:
            call = await db.get(Call, call_id)
            if call:
                return await build_context(db, call), call.language
        await asyncio.sleep(_ROW_WAIT_SECONDS)
    logger.info("Call %s never appeared; opening line not prepared", call_id)
    return None, None


async def prepare(call_id: str) -> None:
    """Write and voice the opening line for a call that is being dialled.

    Never raises: a prospect picking up to a live-generated greeting is a slower
    call, while an exception escaping into the dialling path is a lost one.
    """
    try:
        ctx, language = await _context_for(call_id)
        if not ctx:
            return
        turn = await agent_turn(ctx, [], "opening")
        lang = get_language(language)
        configured, _ = voice_service.is_configured()
        audio_id = (await voice_service.synthesize_cached(turn["reply"], lang["sarvam"], SYNTHESIS_TIMEOUT)
                    if configured and lang["sarvam"] else None)
        _evict()
        _prepared[call_id] = (time.monotonic() + TTL_SECONDS, {"turn": turn, "audio_id": audio_id})
    except Exception:
        logger.exception("Could not prepare the opening line for call %s", call_id)


def take(call_id: str) -> Optional[dict[str, Any]]:
    """The prepared opening, used once; None when there is none to use."""
    entry = _prepared.pop(call_id, None)
    if not entry or entry[0] < time.monotonic():
        return None
    return entry[1]


def _evict() -> None:
    now = time.monotonic()
    for key in [k for k, (expires, _) in _prepared.items() if expires < now]:
        _prepared.pop(key, None)
    while len(_prepared) >= MAX_ENTRIES:
        _prepared.pop(next(iter(_prepared)))
