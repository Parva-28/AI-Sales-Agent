"""
Key chaining: several API keys for one provider, used in turn.

Free tiers limit each key (and each model on a key) separately, so spreading
requests across keys multiplies what can be asked at once, and one key's rate
limit no longer stops the work: that key rests and the next one answers.

A key rests for a reason-dependent time — a rate limit for about a minute, a
rejected key (revoked, out of credit) for half an hour — and is tried again
afterwards. If every key is resting the request still goes out on the one that
comes back soonest, rather than failing without asking anyone.
"""

import time
from typing import Dict, List, Optional, Tuple

# How long a key (or a model on it) is left alone after each kind of failure, in seconds.
REST_RATE_LIMITED = 60
REST_OVERLOADED = 30   # the provider says the model is busy for everyone ("high demand")
REST_REJECTED = 1800   # the key itself was refused: revoked, wrong, or out of credit
REST_MISSING = 86400   # the model is gone (retired, or not offered to this account)


class KeyPool:
    def __init__(self, name: str):
        self.name = name
        self._turn = 0
        # (key, model) -> monotonic time it may be used again; model "" means the whole key
        self._resting: Dict[Tuple[str, str], float] = {}

    def _until(self, key: str, model: str) -> float:
        return max(self._resting.get((key, ""), 0.0), self._resting.get((key, model), 0.0) if model else 0.0)

    def order(self, keys: List[str], model: str = "") -> List[str]:
        """The keys to try for one request, starting with the next one in turn.

        Keys that are resting go to the back, soonest-back first, so they are only
        reached when nothing else is left.
        """
        if not keys:
            return []
        start = self._turn % len(keys)
        self._turn += 1
        turn = keys[start:] + keys[:start]
        now = time.monotonic()
        ready = [k for k in turn if self._until(k, model) <= now]
        resting = sorted((k for k in turn if self._until(k, model) > now), key=lambda k: self._until(k, model))
        return ready + resting

    def rest(self, key: str, seconds: float, model: str = "") -> None:
        """Leave `key` (or only `model` on it) alone for `seconds`."""
        until = time.monotonic() + seconds
        self._resting[(key, model)] = max(self._resting.get((key, model), 0.0), until)

    def resting(self, key: str, model: str = "") -> bool:
        return self._until(key, model) > time.monotonic()


class ModelRest:
    """Models a provider has said are busy or gone for everyone, whatever the key."""

    def __init__(self):
        self._resting: Dict[str, float] = {}

    def rest(self, model: str, seconds: float) -> None:
        self._resting[model] = max(self._resting.get(model, 0.0), time.monotonic() + seconds)

    def order(self, models: List[str]) -> List[str]:
        """Models in their order, the resting ones moved to the back (soonest-back first)."""
        now = time.monotonic()
        ready = [m for m in models if self._resting.get(m, 0.0) <= now]
        resting = sorted((m for m in models if self._resting.get(m, 0.0) > now), key=lambda m: self._resting[m])
        return ready + resting


def rest_for(status: Optional[int], text: str = "") -> Tuple[float, bool]:
    """How long to rest after a failed request, and whether the whole model (not just the key) is affected."""
    lowered = text.lower()
    if status == 404 or "no longer available" in lowered or (status == 400 and "not found" in lowered):
        return REST_MISSING, True
    if status in (401, 402, 403):
        return REST_REJECTED, False
    if status == 503 or "high demand" in lowered or "overloaded" in lowered:
        return REST_OVERLOADED, True
    if status == 429 or "quota" in lowered or "rate" in lowered:
        return REST_RATE_LIMITED, False
    return REST_OVERLOADED, False
