"""
Tavily web search on several keys, used in turn.

TAVILY_API_KEY takes one key or several, comma-separated. Each free key has its own
monthly search allowance, so a key that has used its plan up (432, or 433 for a
pay-as-you-go cap), is rate-limited (429) or is refused (401/403) rests while the
next key answers.
"""

import logging
from typing import Any, List, Optional

import httpx

from app.config import settings, split_keys
from app.services.key_pool import REST_RATE_LIMITED, REST_REJECTED, KeyPool

logger = logging.getLogger(__name__)

SEARCH_URL = "https://api.tavily.com/search"
# A used-up plan comes back at the next billing month; asking again every few hours
# costs nothing (a refused search is not counted) and notices an upgrade the same day.
REST_PLAN_USED_UP = 6 * 3600
_keys = KeyPool("tavily")


def keys() -> List[str]:
    return split_keys(settings.tavily_api_key)


def configured() -> bool:
    return bool(keys())


def _rest_for(status: int) -> float:
    if status in (432, 433):
        return REST_PLAN_USED_UP
    if status in (401, 403):
        return REST_REJECTED
    if status == 429:
        return REST_RATE_LIMITED
    return 0


async def search(client: httpx.AsyncClient, payload: dict[str, Any]) -> httpx.Response:
    """POST one search with each key in turn until one is not used up, rate-limited or refused.

    Returns the last response (successful or not) for the caller to judge.
    """
    resp: Optional[httpx.Response] = None
    for key in _keys.order(keys()):
        resp = await client.post(SEARCH_URL, json={**payload, "api_key": key})
        rest = _rest_for(resp.status_code)
        if not rest:
            return resp
        _keys.rest(key, rest)
        logger.warning("Tavily key …%s refused (%d); trying the next key", key[-4:], resp.status_code)
    if resp is None:
        raise RuntimeError("TAVILY_API_KEY is not configured.")
    return resp
