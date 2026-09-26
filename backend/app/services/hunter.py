"""
Hunter.io as an optional email fallback (https://hunter.io/api-documentation/v2).

Used only after the company's own website yielded no email. What it returns is
Hunter's data — collected by Hunter, scored by Hunter, verified (or not) by
Hunter — and is labelled that way everywhere; it is never presented as
something our scraper read.

Credits: the free plan has 50 a month and a Domain Search or Email Finder costs
one credit per email returned (nothing when nothing is found). So:
- GET /v2/account, which is free, is asked first, and nothing is spent when the
  allowance is gone;
- a domain search asks for at most `hunter_domain_search_limit` generic emails;
- answers are cached (services/enrichment_cache.py) so the same question is
  never paid for twice.
HTTP 429 means the usage limit is reached, 403 the rate limit (Hunter's docs).
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any, Optional

import httpx

from app.config import settings

logger = logging.getLogger(__name__)
API = "https://api.hunter.io/v2"
TIMEOUT = httpx.Timeout(20.0, connect=5.0)
_account: dict[str, Any] = {"at": 0.0, "remaining": None}


@dataclass
class HunterAnswer:
    # ok | none | quota_exhausted | rate_limited | auth_failed | unavailable | not_configured
    status: str
    emails: list[dict[str, Any]] = field(default_factory=list)
    detail: str = ""
    endpoint: str = ""
    remaining: Optional[int] = None


def configured() -> bool:
    return bool(settings.hunter_api_key)


def _error(resp: httpx.Response) -> tuple[str, str]:
    try:
        errors = resp.json().get("errors") or []
        first = errors[0] if errors else {}
        detail = f"{first.get('id', '')}: {first.get('details', '')}".strip(": ")
    except (ValueError, AttributeError):
        detail = ""
    if resp.status_code == 429:
        return "quota_exhausted", detail or "Hunter usage limit reached for this month."
    if resp.status_code == 403:
        return "rate_limited", detail or "Hunter rate limit reached."
    if resp.status_code == 401:
        return "auth_failed", detail or "Hunter rejected the API key."
    if resp.status_code == 451:
        return "none", detail or "Hunter will not process this address (the person asked it to stop)."
    if resp.status_code == 400:
        return "none", detail or "Hunter could not use this domain."
    return "unavailable", detail or f"Hunter answered HTTP {resp.status_code}."


async def remaining_credits(client: httpx.AsyncClient) -> tuple[Optional[int], str]:
    """Searches/credits left this month from GET /account (free), cached for five minutes."""
    if time.monotonic() - _account["at"] < 300 and _account["remaining"] is not None:
        return _account["remaining"], ""
    resp = await client.get(f"{API}/account", headers={"X-API-KEY": settings.hunter_api_key})
    if resp.status_code != 200:
        status, detail = _error(resp)
        return (0 if status == "quota_exhausted" else None), detail
    data = (resp.json() or {}).get("data") or {}
    requests = data.get("requests") or {}
    left = None
    for meter in ("credits", "searches"):
        counts = requests.get(meter) or {}
        if isinstance(counts.get("available"), (int, float)) and counts.get("available"):
            left = int(counts["available"]) - int(counts.get("used") or 0)
            break
    _account.update(at=time.monotonic(), remaining=left)
    return left, ""


def _email_entry(raw: dict[str, Any], *, kind: str) -> dict[str, Any]:
    verification = raw.get("verification") or {}
    sources = [{"uri": s.get("uri"), "extractedOn": s.get("extracted_on"), "lastSeenOn": s.get("last_seen_on"),
                "stillOnPage": s.get("still_on_page")} for s in (raw.get("sources") or [])[:5] if isinstance(s, dict)]
    first, last = raw.get("first_name") or "", raw.get("last_name") or ""
    return {
        "email": (raw.get("email") or raw.get("value") or "").lower(),
        "type": raw.get("type") or kind,
        "score": raw.get("score") if raw.get("score") is not None else raw.get("confidence"),
        "position": raw.get("position"),
        "name": f"{first} {last}".strip() or None,
        "verification": {"status": verification.get("status"), "date": verification.get("date")},
        "sources": sources,
    }


async def find(domain: str, full_name: Optional[str], client: Optional[httpx.AsyncClient] = None) -> HunterAnswer:
    """Email Finder for a named person at the domain, else a small generic Domain Search."""
    if not configured():
        return HunterAnswer("not_configured", detail="HUNTER_API_KEY is not set on the backend.")
    own = client is None
    client = client or httpx.AsyncClient(timeout=TIMEOUT, trust_env=False)
    try:
        left, detail = await remaining_credits(client)
        if left is not None and left <= 0:
            return HunterAnswer("quota_exhausted", detail=detail or "No Hunter credits left this month.",
                                endpoint="account", remaining=0)
        headers = {"X-API-KEY": settings.hunter_api_key}
        parts = (full_name or "").split()
        if len(parts) >= 2:
            resp = await client.get(f"{API}/email-finder", headers=headers,
                                    params={"domain": domain, "full_name": " ".join(parts[:4]), "max_duration": 10})
            endpoint = "email-finder"
            if resp.status_code == 200:
                data = (resp.json() or {}).get("data") or {}
                if data.get("email"):
                    _spent()
                    return HunterAnswer("ok", [_email_entry(data, kind="personal")], endpoint=endpoint, remaining=left)
                # No address for the person: fall through to the company's generic ones.
            elif resp.status_code != 404:
                status, detail = _error(resp)
                if status != "none":
                    return HunterAnswer(status, detail=detail, endpoint=endpoint, remaining=left)
        resp = await client.get(f"{API}/domain-search", headers=headers, params={
            "domain": domain, "type": "generic", "limit": max(1, min(10, settings.hunter_domain_search_limit))})
        if resp.status_code != 200:
            status, detail = _error(resp)
            return HunterAnswer(status, detail=detail, endpoint="domain-search", remaining=left)
        emails = [_email_entry(e, kind="generic") for e in ((resp.json() or {}).get("data") or {}).get("emails") or []
                  if isinstance(e, dict) and e.get("value")]
        if emails:
            _spent(len(emails))
        return HunterAnswer("ok" if emails else "none", emails, endpoint="domain-search", remaining=left)
    except httpx.HTTPError as exc:
        return HunterAnswer("unavailable", detail=f"Could not reach Hunter: {type(exc).__name__}")
    finally:
        if own:
            await client.aclose()


def _spent(n: int = 1) -> None:
    if _account["remaining"] is not None:
        _account["remaining"] = max(0, _account["remaining"] - n)
