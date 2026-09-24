"""
When was an undated post written? Web-search results often come back without a
date, and a search limited to the last month still returned 2020 Stack Exchange
threads (measured 24 Sep 2026). Before such a post becomes a lead, its date is read
from the source itself: the Stack Exchange API for that network (its pages refuse
bots), otherwise the page's own published-date markup. A date that cannot be found
stays unknown; nothing is guessed.
"""

import asyncio
import logging
import re
from collections import defaultdict
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse

import httpx

from app.services.web_fetch import FetchError, fetch_html

logger = logging.getLogger(__name__)

SE_SITES = {"stackoverflow.com": "stackoverflow", "superuser.com": "superuser", "serverfault.com": "serverfault",
            "askubuntu.com": "askubuntu", "mathoverflow.net": "mathoverflow"}
_SE_POST = re.compile(r"/(questions|q|a|answers)/(\d+)")
_DATE_MARKUP = [
    re.compile(r'"(?:datePublished|dateCreated|uploadDate)"\s*:\s*"([^"]{8,40})"'),
    re.compile(r'(?:property|name)=["\'](?:article:published_time|og:published_time|pubdate|publish-date|date)["\']'
               r'\s+content=["\']([^"\']{8,40})["\']', re.I),
    re.compile(r'content=["\']([^"\']{8,40})["\']\s+(?:property|name)=["\']article:published_time["\']', re.I),
    re.compile(r'itemprop=["\'](?:datePublished|dateCreated)["\'][^>]*?(?:content|datetime)=["\']([^"\']{8,40})["\']', re.I),
    re.compile(r'<time[^>]+datetime=["\']([^"\']{8,40})["\']', re.I),
]


def _parse(value: str) -> Optional[datetime]:
    value = value.strip().replace("Z", "+00:00")
    for candidate in (value, value[:19], value[:10]):
        try:
            dt = datetime.fromisoformat(candidate)
        except ValueError:
            continue
        dt = dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        if datetime(2000, 1, 1, tzinfo=timezone.utc) <= dt <= datetime.now(timezone.utc):
            return dt
    return None


def date_from_markup(html: str) -> Optional[datetime]:
    """The earliest publication date the page declares: on a thread, the question."""
    found = [dt for pattern in _DATE_MARKUP for raw in pattern.findall(html[:400_000]) if (dt := _parse(raw))]
    return min(found) if found else None


def stack_exchange_ref(url: str) -> Optional[tuple[str, str, str]]:
    """(api site, "questions" | "answers", id) for a Stack Exchange network URL."""
    parsed = urlparse(url)
    host = (parsed.hostname or "").removeprefix("www.")
    site = SE_SITES.get(host) or (host.removesuffix(".stackexchange.com") if host.endswith(".stackexchange.com") else None)
    match = _SE_POST.search(parsed.path)
    if not site or not match:
        return None
    return site, ("answers" if match.group(1) in ("a", "answers") else "questions"), match.group(2)


async def _stack_exchange_dates(client: httpx.AsyncClient, refs: dict[str, tuple[str, str, str]]) -> dict[str, datetime]:
    groups: dict[tuple[str, str], list[tuple[str, str]]] = defaultdict(list)
    for url, (site, kind, post_id) in refs.items():
        groups[(site, kind)].append((url, post_id))
    out: dict[str, datetime] = {}
    for (site, kind), items in groups.items():
        ids = ";".join(sorted({post_id for _, post_id in items}))
        try:
            resp = await client.get(f"https://api.stackexchange.com/2.3/{kind}/{ids}", params={"site": site})
            resp.raise_for_status()
        except httpx.HTTPError as e:
            logger.info("Stack Exchange date lookup failed for %s: %s", site, e)
            continue
        by_id = {str(item.get(f"{kind[:-1]}_id")): item.get("creation_date") for item in resp.json().get("items", [])}
        for url, post_id in items:
            if by_id.get(post_id):
                out[url] = datetime.fromtimestamp(by_id[post_id], tz=timezone.utc)
    return out


async def resolve_dates(urls: list[str]) -> dict[str, datetime]:
    """Publication dates for the URLs whose source states one."""
    se = {u: ref for u in urls if (ref := stack_exchange_ref(u))}
    rest = [u for u in urls if u not in se]
    sem = asyncio.Semaphore(6)

    async with httpx.AsyncClient(timeout=10.0, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as client:
        async def from_page(url: str) -> tuple[str, Optional[datetime]]:
            async with sem:
                try:
                    _, html = await fetch_html(url, client)
                except FetchError:
                    return url, None
                return url, date_from_markup(html)

        se_dates, pages = await asyncio.gather(_stack_exchange_dates(client, se),
                                               asyncio.gather(*(from_page(u) for u in rest)))
    return {**se_dates, **{u: dt for u, dt in pages if dt}}
