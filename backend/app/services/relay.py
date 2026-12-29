"""
Twilio Conversation Relay: the TwiML that starts a session and the messages in it.

Twilio listens and speaks; we receive the caller's words as text over a WebSocket
and send back what to say. Formats follow Twilio's documentation as read on
29 Dec 2026:
https://www.twilio.com/docs/voice/conversationrelay/websocket-messages
https://www.twilio.com/docs/voice/twiml/connect/conversationrelay

The conversation itself is in routers/voice_relay.py, and the rules it follows in
services/call_turns.py.
"""

from __future__ import annotations

import json
from typing import Any, Optional

from twilio.twiml.voice_response import Connect, VoiceResponse

from app.config import settings
from app.models.db_models import Call
from app.services.languages import get_language, phone_switching
from app.services.telephony import webhook_url

# The languages a relay call is held in. Twilio lists a default voice and recognizer
# for a few more; these are the ones its single multilingual recognizer hears together,
# so a caller can move between them. Every other language keeps the <Gather> path.
LANGUAGES = ("en", "en-IN", "en-GB", "hi")

# What we ask our own /voice/relay/ended webhook to do once a session is over.
GATHER, TRANSFER, VOICEMAIL, HANG_UP = "gather", "transfer", "voicemail", "hang_up"
_STEPS = {GATHER, TRANSFER, VOICEMAIL, HANG_UP}
MAX_HEARD_CHARS = 500

# Twilio does not document a "finished speaking" message, so the time a line takes is
# estimated, on the slow side: a pause that is a second too long is better than talking
# over the caller or cutting off a goodbye.
SPOKEN_CHARS_PER_SECOND = 12.0
SPEECH_START_SECONDS = 1.0


def enabled_for(language: Optional[str]) -> bool:
    """Whether a call in `language` is held over Conversation Relay. Twilio connects to wss:// only."""
    return (settings.conversation_relay_enabled and settings.public_base_url.startswith("https://")
            and (language or "en") in LANGUAGES)


def socket_url(call_id: str) -> str:
    # The call is named in the path: Twilio refuses query strings on <Stream> URLs, and does
    # not say whether it allows them here.
    return webhook_url(f"/voice/relay/{call_id}").replace("https://", "wss://", 1)


def signed_urls(call_id: str) -> list[str]:
    """The addresses Twilio may have signed for this socket.

    Its documentation does not say which scheme it signs for a WebSocket. Both are our
    own address, and each still needs a valid HMAC with our token.
    """
    return [socket_url(call_id), webhook_url(f"/voice/relay/{call_id}")]


def recognition(language: str) -> str:
    """The transcriptionLanguage for a call: "multi" hears a caller change language."""
    return "multi" if phone_switching(language) == "automatic" else get_language(language)["bcp47"]


def connect(call: Call) -> VoiceResponse:
    """TwiML that hands the call to our WebSocket, and says where to return afterwards."""
    vr = VoiceResponse()
    session = Connect(action=webhook_url("/voice/relay/ended", call_id=call.id), method="POST")
    relay = session.conversation_relay(
        url=socket_url(call.id),
        tts_language=get_language(call.language)["bcp47"],
        transcription_language=recognition(call.language),
        # Named because "multi" needs it, and older Twilio accounts default to Google.
        transcription_provider="Deepgram",
    )
    # Declared up front, so changing to one of them mid-call needs no new settings. Voices
    # are Twilio's own defaults for each language.
    for code in LANGUAGES:
        relay.language(code=get_language(code)["bcp47"])
    vr.append(session)
    return vr


def text_message(token: str, language: str, last: bool, interruptible: bool) -> dict[str, Any]:
    return {"type": "text", "token": token, "last": last, "lang": get_language(language)["bcp47"],
            "interruptible": interruptible}


def language_message(language: str) -> dict[str, Any]:
    """Tell Twilio the call has changed language.

    The multilingual recognizer goes on hearing both, so it is only told about the voice.
    """
    code = get_language(language)["bcp47"]
    message = {"type": "language", "ttsLanguage": code}
    return message if recognition(language) == "multi" else {**message, "transcriptionLanguage": code}


def end_message(step: str, heard: str = "") -> dict[str, Any]:
    """End the session. Twilio brings `handoffData` back to /voice/relay/ended."""
    return {"type": "end", "handoffData": json.dumps({"next": step, "heard": heard[:MAX_HEARD_CHARS]})}


def next_step(handoff_data: Optional[str]) -> tuple[str, str]:
    """(what to do next, the voicemail greeting heard) from a session's handoffData; ("", "") for none."""
    try:
        data = json.loads(handoff_data or "")
    except ValueError:
        return "", ""
    step = data.get("next") if isinstance(data, dict) else None
    if not isinstance(step, str) or step not in _STEPS:
        return "", ""
    return step, str(data.get("heard") or "")[:MAX_HEARD_CHARS]


def heard_part(line: str, heard: str) -> str:
    """The part of `line` a caller heard before cutting in, given Twilio's utteranceUntilInterrupt.

    Twilio does not say whether that is counted from the start of the reply or from the
    sentence being spoken, so it is looked up in the line and everything before it kept.
    Speech is not always word for word what was written ("8 TB", "eight terabytes"); then
    as many words are kept as were heard.
    """
    line, heard = " ".join(line.split()), " ".join(heard.split())
    if not heard:
        return ""
    at = line.lower().find(heard.lower())
    if at >= 0:
        return line[:at + len(heard)]
    return " ".join(line.split()[:len(heard.split())])


def speaking_seconds(text: str) -> float:
    """About how long Twilio takes to say `text`, from the moment it is sent."""
    return SPEECH_START_SECONDS + len(text) / SPOKEN_CHARS_PER_SECOND
