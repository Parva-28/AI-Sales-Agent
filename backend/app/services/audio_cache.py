"""
Short-lived in-memory store for synthesized speech that Twilio fetches via
<Play>. IDs are random and unguessable; entries expire after a few minutes.
"""

import base64
import time
from uuid import uuid4

TTL_SECONDS = 600
MAX_ENTRIES = 500
_store: dict[str, tuple[float, bytes]] = {}


def put_base64_wav(b64: str) -> str:
    _evict()
    audio_id = uuid4().hex
    _store[audio_id] = (time.monotonic() + TTL_SECONDS, base64.b64decode(b64))
    return audio_id


def get(audio_id: str) -> bytes | None:
    entry = _store.get(audio_id)
    if not entry or entry[0] < time.monotonic():
        _store.pop(audio_id, None)
        return None
    return entry[1]


def _evict() -> None:
    now = time.monotonic()
    for key in [k for k, (exp, _) in _store.items() if exp < now]:
        _store.pop(key, None)
    while len(_store) >= MAX_ENTRIES:
        _store.pop(next(iter(_store)))
