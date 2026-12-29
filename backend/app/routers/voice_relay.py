"""
Twilio Conversation Relay — the live phone conversation over one WebSocket.

Twilio turns the caller's speech into text and ours into speech. Next to the
<Gather> loop in twilio_webhooks.py this lets the caller interrupt, and has no
webhook deadline to answer within. What the agent may say and do is decided by the
same rules (services/call_turns.py); this file only carries the conversation.

One task reads what Twilio sends and never waits for anything else; a second one
answers, one turn at a time. A session that cannot go on is ended with an
instruction for /voice/relay/ended, which carries the same call on over <Gather>.
"""

from __future__ import annotations

import asyncio
import hmac
import json
import logging
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.locks import claim_call_turn
from app.db import SessionLocal
from app.models.db_models import Call, Tenant
from app.services import call_opening, call_turns, claim_guard, relay, sms_outbox
from app.services.telephony import valid_signature
from app.services.voice_agent import MAX_TURNS, agent_turn, call_context, sounds_like_voicemail

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/twilio", tags=["Telephony webhooks"])

# Twilio sends nothing while the caller is quiet, so we count: this long after the agent
# has finished speaking, the silence is a turn of its own.
SILENCE_SECONDS = 8.0
# After an interruption the caller is known to be talking, and their words arrive only
# once they stop.
CUT_IN_SECONDS = 12.0
# Words that arrive this soon after a line was sent were said before it could be heard: a
# "hello?" is answered by the greeting, and a "yes" is not a yes to that line's question.
OVERLAP_SECONDS = 2.5
# How long a socket may take to say which call it is for.
SETUP_SECONDS = 10.0
# Twilio is refused only when something is set up wrong. More than this is a flood, and is turned
# away before it costs a database query or a log line; calls then go on over <Gather>.
MAX_REFUSALS_PER_MINUTE = 60
_refused: deque[float] = deque()
# How long the model may take over one line. No webhook is waiting, but a caller is.
MODEL_SECONDS = 8.0
# One sentence can arrive in pieces; the answer is started again for this many, then given.
MAX_PIECES = 3

SPEECH, INTERRUPT, SILENCE = "speech", "interrupt", "silence"

# What people say on picking up. The greeting answers it; anything more gets its own answer.
_HELLO = frozenset("hello hi hey hallo yes yeah haan ha ji namaste speaking who whos who's is this there "
                   "हैलो हेलो हलो हाँ हां जी नमस्ते नमस्कार कौन बोल रहा रही है".split())


class MoreSpeech(Exception):
    """The caller went on talking before the answer was given: answer all of it instead."""


@dataclass(frozen=True)
class Event:
    kind: str
    words: str = ""
    line: int = 0  # how many of our lines had been sent when it arrived
    at: float = field(default_factory=time.monotonic)


@router.websocket("/voice/relay/{call_id}")
async def voice_relay(socket: WebSocket, call_id: str):
    call = None
    if not _flooded():
        call = await _admitted(socket, call_id)
        if call is None:
            _refused.append(time.monotonic())
    if call is None:
        # Closed before it is accepted, which Twilio sees as HTTP 403. It then asks
        # /voice/relay/ended what to do, and the call goes on over <Gather>.
        await socket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    await socket.accept()
    await RelaySession(socket, call).run()


def _flooded() -> bool:
    """Whether this process has refused too many sockets in the last minute to look at another.

    The HTTP rate limiter (core/middleware.py) does not see WebSockets.
    """
    while _refused and time.monotonic() - _refused[0] > 60:
        _refused.popleft()
    return len(_refused) >= MAX_REFUSALS_PER_MINUTE


async def _admitted(socket: WebSocket, call_id: str) -> Optional[Call]:
    """The live call this socket is for, or None when it must be refused."""
    signature = socket.headers.get("x-twilio-signature", "")
    if not settings.conversation_relay_enabled or not (signature or settings.debug):
        logger.warning("Refused a relay socket for %r: %s", call_id[:80],
                       "no signature" if settings.conversation_relay_enabled else "CONVERSATION_RELAY_ENABLED is off")
        return None
    async with SessionLocal() as db:
        found = await call_turns.find_call(db, call_id)
    if not found:
        logger.warning("Refused a relay socket for an unknown call")
        return None
    call, tenant = found
    urls = relay.signed_urls(call.id)
    if not signature:
        logger.warning("Accepting an unsigned relay socket in DEBUG mode for call %s", call.id)
    elif not any(valid_signature(tenant, url, {}, signature) for url in urls):
        logger.warning("Refused a relay socket for call %s: signature mismatch. Signed URL tried: %s", call.id, urls)
        return None
    if not _live(call) or call.channel != "phone" or not call.provider_call_sid:
        logger.warning("Refused a relay socket for call %s: it is not a live phone call", call.id)
        return None
    return call


def _live(call: Call) -> bool:
    return call.status == "in_progress" and not call.ended_at


def _last_agent_line(call: Call) -> Optional[str]:
    """When the agent last spoke on this call, which tells whose line it was."""
    return next((line.get("at") for line in reversed(call.transcript or []) if line.get("speaker") == "agent"), None)


def _only_hello(words: str) -> bool:
    return all(word.strip(".,!?।").lower() in _HELLO for word in words.split())


class RelaySession:
    """One call's conversation, from Twilio's `setup` message until the socket closes."""

    def __init__(self, socket: WebSocket, call: Call):
        self.socket = socket
        self.call_id = call.id
        self.call_sid = call.provider_call_sid
        self.language = call.language or "en"  # the one Twilio was last told to speak
        self.knowledge = ""                    # what the business approved, for the claim guard
        self.inbox: deque[Event] = deque()
        self.news = asyncio.Event()            # something is in the inbox, or the socket closed
        self.more_speech = asyncio.Event()     # the caller has said something not yet taken up
        self.closed = asyncio.Event()
        self.over = False                      # we have told Twilio to end the session
        self.settled = False                   # this answer is given even if the caller says more
        self.lines_sent = 0
        self.sent_at = float("-inf")           # when the last of them was sent
        self.greeted_at = float("-inf")
        self.last_line: Optional[str] = None   # our last line on the transcript (_last_agent_line)
        self.quiet_from = time.monotonic()     # when the agent should have finished speaking
        self.silence_due = self.quiet_from + SILENCE_SECONDS

    # ───────────────────────────── Reading ─────────────────────────────

    async def run(self) -> None:
        try:
            setup = await asyncio.wait_for(self._receive(), SETUP_SECONDS)
        except TimeoutError:
            setup = {}
        if setup is None:
            return
        if setup.get("type") != "setup" or not hmac.compare_digest(str(setup.get("callSid") or "").encode(),
                                                                   self.call_sid.encode()):
            logger.warning("Closed a relay socket for call %s: its setup message is not for this call", self.call_id)
            await self.socket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
        conversation = asyncio.create_task(self._converse())
        try:
            while (message := await self._receive()) is not None:
                self._hear(message)
        finally:
            # Words already said still count: someone who says "never call me again" and
            # hangs up has said it. So the turn in hand is finished and recorded.
            self.closed.set()
            self.news.set()
            await conversation

    async def _receive(self) -> Optional[dict[str, Any]]:
        """The next message, {} for one that cannot be read, None once the socket is closed."""
        event = await self.socket.receive()
        if event["type"] == "websocket.disconnect":
            return None
        try:
            message = json.loads(event.get("text") or "")
        except ValueError:
            message = None
        if isinstance(message, dict):
            return message
        logger.info("Call %s: ignored a relay message that is not a JSON object", self.call_id)
        return {}

    def _hear(self, message: dict[str, Any]) -> None:
        kind = message.get("type")
        if kind == "prompt":
            words = str(message.get("voicePrompt") or "").strip()
            if words:
                self._note(Event(SPEECH, words, self.lines_sent))
                self.more_speech.set()
        elif kind == "interrupt":
            self._note(Event(INTERRUPT, str(message.get("utteranceUntilInterrupt") or ""), self.lines_sent))
        elif kind == "error":
            logger.warning("Call %s: Conversation Relay reported an error: %s", self.call_id,
                           str(message.get("description") or "no description")[:300])

    def _note(self, event: Event) -> None:
        self.inbox.append(event)
        self.news.set()

    # ───────────────────────────── Answering ─────────────────────────────

    async def _converse(self) -> None:
        try:
            await self._greet()
            while not self.over and (event := await self._next()) is not None:
                if event.kind == INTERRUPT:
                    await self._cut_off(event)
                elif event.kind == SILENCE:
                    await self._take_turn([])
                elif not self._answered_by_greeting(event):
                    await self._take_turn([event])
        except Exception:
            logger.exception("Call %s: a relay turn failed; the call goes on over <Gather>", self.call_id)
            await self._end(relay.GATHER)

    async def _next(self) -> Optional[Event]:
        """What happened next, silence included. None once the caller has gone and all is answered."""
        while not self.inbox:
            if self.closed.is_set():
                return None
            self.news.clear()
            try:
                await asyncio.wait_for(self.news.wait(), max(0.0, self.silence_due - time.monotonic()))
            except TimeoutError:
                return Event(SILENCE)
        return self.inbox.popleft()

    def _answered_by_greeting(self, event: Event) -> bool:
        return event.at < self.greeted_at + OVERLAP_SECONDS and _only_hello(event.words)

    async def _open(self, db: AsyncSession) -> tuple[Call, Tenant]:
        """The call, claimed for one turn. The caller's session must not have written anything yet."""
        found = await call_turns.find_call(db, self.call_id)
        if not found:
            raise RuntimeError("the call no longer exists")
        if not await claim_call_turn(db, found[0]):
            raise RuntimeError("another request is answering this call")
        if self.last_line and _last_agent_line(found[0]) != self.last_line:
            # Twilio gave up on this socket without closing it, and the call went on over <Gather>.
            raise RuntimeError("the call has gone on without this session")
        return found

    async def _greet(self) -> None:
        """The agent's first line, written while the phone rang or, failing that, now."""
        prepared = await call_opening.take(self.call_id, wait=MODEL_SECONDS)
        async with SessionLocal() as db:
            call, tenant = await self._open(db)
            ctx = await call_context(db, call, tenant)
            self.knowledge = claim_guard.approved_knowledge(ctx.company_name, ctx.company_description, ctx.services,
                                                            ctx.value_props, ctx.faqs)
            if any(line.get("speaker") == "agent" for line in call.transcript or []):
                self.last_line = _last_agent_line(call)
                self._expect_reply_after(0.0)  # this call has been greeted already
                return
            mode = "inbound" if call.direction == "inbound" else "opening"
            turn = prepared["turn"] if prepared else await call_turns.model_turn(
                db, call, tenant, mode, agent=agent_turn, deadline=lambda: MODEL_SECONDS)
            machine = next((e.words for e in self.inbox if e.kind == SPEECH and sounds_like_voicemail(e.words)), "")
            if machine:
                await self._end(relay.VOICEMAIL, machine)
                return
            # Not to be talked over: it says that this is an AI, and that the call is recorded.
            await self._speak(db, call, turn, interruptible=False)
            self.greeted_at = self.sent_at

    async def _take_turn(self, pieces: list[Event]) -> None:
        """Answer the caller, or their silence. If they go on talking first, answer all of it once."""
        while True:
            pieces = [*pieces, *await self._take_speech()]
            self.settled = len(pieces) >= MAX_PIECES
            try:
                await self._answer(" ".join(piece.words for piece in pieces),
                                   all(piece.at >= self.sent_at + OVERLAP_SECONDS for piece in pieces))
                return
            except MoreSpeech:
                logger.info("Call %s: the caller went on talking; answering again", self.call_id)

    async def _take_speech(self) -> list[Event]:
        """What the caller has said since, once anything they cut off has been noted."""
        events, self.inbox = self.inbox, deque()
        self.more_speech.clear()
        for event in events:
            if event.kind == INTERRUPT:
                await self._cut_off(event)
        return [event for event in events if event.kind == SPEECH]

    async def _answer(self, words: str, heard_question: bool) -> None:
        # Leaving this block without a commit undoes the turn: that is how one is started again.
        async with SessionLocal() as db:
            call, tenant = await self._open(db)
            if not words and not _live(call):
                self.over = True  # silent because it has ended, and Twilio has not closed the socket
                return
            outcome = await call_turns.take_turn(db, call, tenant, words, agent=self._agent_unless_more_speech,
                                                 deadline=lambda: MODEL_SECONDS, heard_question=heard_question)
            if self.more_speech.is_set() and not self.settled:
                raise MoreSpeech
            if outcome.turn is None:
                await self._end(relay.VOICEMAIL, outcome.heard)
                return
            await self._speak(db, call, outcome.turn)

    async def _agent_unless_more_speech(self, *args: Any, **kwargs: Any) -> call_turns.Turn:
        """The model's line, given up on as soon as the caller says more."""
        if self.settled:
            return await agent_turn(*args, **kwargs)
        writing = asyncio.create_task(agent_turn(*args, **kwargs))
        listening = asyncio.create_task(self.more_speech.wait())
        try:
            await asyncio.wait({writing, listening}, return_when=asyncio.FIRST_COMPLETED)
            if writing.done():
                return writing.result()
            raise MoreSpeech
        finally:
            writing.cancel()
            listening.cancel()
            await asyncio.gather(writing, listening, return_exceptions=True)

    async def _cut_off(self, event: Event) -> None:
        """The caller spoke over the agent: what they did not hear was not said."""
        if event.line != self.lines_sent:
            return  # about an older line than the last one on the transcript
        self.quiet_from = time.monotonic()
        self.silence_due = self.quiet_from + CUT_IN_SECONDS
        async with SessionLocal() as db:
            call, _ = await self._open(db)
            if call.turn_count < MAX_TURNS:
                # Talking is not silence, even before the words arrive. Past the turn limit it
                # no longer counts, so that noise on the line cannot hold a call open.
                call.silence_count = 0
            call_turns.keep_heard(call, event.words)
            await db.commit()

    # ───────────────────────────── Speaking ─────────────────────────────

    async def _speak(self, db: AsyncSession, call: Call, turn: call_turns.Turn, interruptible: bool = True) -> None:
        """Check one agent turn, record it, say it, and do what it decided."""
        sentences, spoken, blocked = claim_guard.guard_sentences(
            turn["reply"], turn.get("language") or call.language, self.knowledge)
        turn = {**turn, "reply": " ".join(sentences), "language": spoken,
                "blocked": [*(turn.get("blocked") or []), *blocked]}
        then = await call_turns.record_reply(db, call, turn)
        await db.commit()
        self.last_line = _last_agent_line(call)
        # Only once the invite and its message are committed: a send can never run
        # ahead of the record of the consent it rests on.
        for sms_id in turn.get("sms_ids") or []:
            sms_outbox.send_soon(sms_id)
        if not {spoken, call.language} <= set(relay.LANGUAGES):
            # Twilio cannot hold this call in the language it has moved to. The line is on
            # the transcript, and is spoken from there once the call is back on <Gather>.
            await self._end(relay.GATHER)
            return
        await self._say(sentences, spoken, call.language, interruptible and then == call_turns.LISTEN)
        if then == call_turns.LISTEN:
            return
        if then == call_turns.HANG_UP and self.more_speech.is_set():
            return  # said before the goodbye was heard, so it is answered: "and never call me again"
        await self._finish_speaking()
        await self._end(relay.TRANSFER if then == call_turns.TRANSFER else relay.HANG_UP)

    async def _say(self, sentences: list[str], spoken: str, language: str, interruptible: bool) -> None:
        self.lines_sent += 1
        if language != self.language:
            self.language = language
            await self._send(relay.language_message(language))
        for sentence in sentences[:-1]:
            await self._send(relay.text_message(sentence + " ", spoken, last=False, interruptible=interruptible))
        await self._send(relay.text_message(sentences[-1], spoken, last=True, interruptible=interruptible))
        self.sent_at = time.monotonic()
        self._expect_reply_after(relay.speaking_seconds(" ".join(sentences)))

    def _expect_reply_after(self, seconds: float) -> None:
        # A line sent while another is being spoken is spoken after it.
        self.quiet_from = max(self.quiet_from, time.monotonic()) + seconds
        self.silence_due = self.quiet_from + SILENCE_SECONDS

    async def _finish_speaking(self) -> None:
        """Wait for the last line to be heard. Twilio does not say that ending a session lets it finish."""
        try:
            await asyncio.wait_for(self.closed.wait(), max(0.0, self.quiet_from - time.monotonic()))
        except TimeoutError:
            pass

    async def _end(self, step: str, heard: str = "") -> None:
        self.over = True
        await self._send(relay.end_message(step, heard))

    async def _send(self, message: dict[str, Any]) -> None:
        if self.closed.is_set():
            return
        try:
            await self.socket.send_json(message)
        except (WebSocketDisconnect, RuntimeError, OSError):
            logger.info("Call %s: the caller had gone before %s could be sent", self.call_id, message["type"])
            self.closed.set()
