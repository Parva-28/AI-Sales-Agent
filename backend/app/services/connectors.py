"""
Public-source discovery connectors. Each connector searches one public source
for posts where organisations express a need, and returns RawPost records that
always carry the original URL (source transparency). Connectors that need an
API key are only offered when the key is configured.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Awaitable, Callable, Optional
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from app.config import settings

logger = logging.getLogger(__name__)
UA = "AISalesAgent/1.0 (lead discovery; contact: support@example.com)"


@dataclass
class RawPost:
    platform: str
    url: str
    title: str
    text: str
    author: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    posted_at: Optional[datetime] = None
    extra: dict[str, Any] = field(default_factory=dict)


def _strip_html(html: str) -> str:
    return " ".join(BeautifulSoup(html or "", "html.parser").get_text(" ").split())


def _parse_dt(value: Any) -> Optional[datetime]:
    if value is None or value == "":
        return None
    try:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(float(value), tz=timezone.utc)
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


# ───────────────────────────── Connectors ─────────────────────────────

async def remotive(client: httpx.AsyncClient, query: str, limit: int) -> list[RawPost]:
    resp = await client.get("https://remotive.com/api/remote-jobs", params={"search": query, "limit": limit})
    resp.raise_for_status()
    posts = []
    for job in resp.json().get("jobs", [])[:limit]:
        posts.append(RawPost(
            platform="Remotive (job board)",
            url=job.get("url", ""),
            title=job.get("title", ""),
            text=_strip_html(job.get("description", ""))[:4000],
            company=job.get("company_name"),
            location=job.get("candidate_required_location"),
            posted_at=_parse_dt(job.get("publication_date")),
            extra={"kind": "job_post", "job_type": job.get("job_type")},
        ))
    return posts


def _first_text(value: Any) -> str:
    """TED returns multilingual fields as {"eng": "..."} or {"eng": ["..."]}; prefer English."""
    if isinstance(value, dict):
        value = value.get("eng") or next(iter(value.values()), "")
    if isinstance(value, list):
        value = value[0] if value else ""
    return str(value or "").strip()


async def ted_tenders(client: httpx.AsyncClient, query: str, limit: int) -> list[RawPost]:
    """EU public procurement notices (Tenders Electronic Daily) — anonymous search API."""
    since = (datetime.now(timezone.utc) - timedelta(days=90)).strftime("%Y%m%d")
    term = query.replace('"', "")
    resp = await client.post(
        "https://api.ted.europa.eu/v3/notices/search",
        json={
            "query": f'FT~("{term}") AND PD>={since}',
            "fields": ["publication-number", "notice-title", "buyer-name", "buyer-country", "publication-date",
                       "deadline-receipt-tender-date-lot", "notice-type"],
            "limit": limit,
        },
    )
    resp.raise_for_status()
    posts = []
    for n in resp.json().get("notices", [])[:limit]:
        number = n.get("publication-number", "")
        title = _first_text(n.get("notice-title"))
        buyer = _first_text(n.get("buyer-name"))
        country = _first_text(n.get("buyer-country"))
        deadline = _first_text(n.get("deadline-receipt-tender-date-lot"))
        posts.append(RawPost(
            platform="TED — EU public tender",
            url=f"https://ted.europa.eu/en/notice/-/detail/{number}",
            title=title,
            text=f"{title}. Contracting authority: {buyer}. Notice type: {n.get('notice-type', '')}. "
                 f"Tender deadline: {deadline or 'not stated'}.",
            company=buyer or None,
            location=country or None,
            posted_at=_parse_dt(str(n.get("publication-date", ""))[:10]),
            extra={"kind": "tender"},
        ))
    return posts


async def contracts_finder(client: httpx.AsyncClient, query: str, limit: int) -> list[RawPost]:
    """UK government Contracts Finder — open tenders, anonymous search API."""
    resp = await client.post(
        "https://www.contractsfinder.service.gov.uk/api/rest/2/search_notices/json",
        json={"searchCriteria": {"keyword": query, "statuses": ["Open"]}, "size": limit},
    )
    resp.raise_for_status()
    posts = []
    for hit in resp.json().get("noticeList", [])[:limit]:
        item = hit.get("item") or {}
        deadline = item.get("deadlineDate") or "not stated"
        posts.append(RawPost(
            platform="UK Contracts Finder (tender)",
            url=f"https://www.contractsfinder.service.gov.uk/Notice/{item.get('id', '')}",
            title=_strip_html(item.get("title", "")),
            text=f"{_strip_html(item.get('description', ''))[:3500]} Buyer: {item.get('organisationName', '')}. "
                 f"Deadline: {deadline}.",
            company=item.get("organisationName"),
            location=item.get("regionText") or item.get("region") or "United Kingdom",
            posted_at=_parse_dt(item.get("publishedDate")),
            extra={"kind": "tender"},
        ))
    return posts


async def jobicy(client: httpx.AsyncClient, query: str, limit: int) -> list[RawPost]:
    resp = await client.get("https://jobicy.com/api/v2/remote-jobs", params={"count": limit, "tag": query.lower()})
    resp.raise_for_status()
    posts = []
    for job in resp.json().get("jobs", [])[:limit]:
        posts.append(RawPost(
            platform="Jobicy (job board)",
            url=job.get("url", ""),
            title=job.get("jobTitle", ""),
            text=_strip_html(job.get("jobDescription") or job.get("jobExcerpt") or "")[:4000],
            company=job.get("companyName"),
            location=job.get("jobGeo"),
            posted_at=_parse_dt(job.get("pubDate")),
            extra={"kind": "job_post"},
        ))
    return posts


async def hacker_news(client: httpx.AsyncClient, query: str, limit: int) -> list[RawPost]:
    since = int((datetime.now(timezone.utc) - timedelta(days=60)).timestamp())
    resp = await client.get(
        "https://hn.algolia.com/api/v1/search_by_date",
        params={"query": query, "tags": "(story,comment)", "numericFilters": f"created_at_i>{since}", "hitsPerPage": limit},
    )
    resp.raise_for_status()
    posts = []
    for hit in resp.json().get("hits", [])[:limit]:
        text = _strip_html(hit.get("comment_text") or hit.get("story_text") or "")
        title = hit.get("title") or hit.get("story_title") or ""
        if not text and not title:
            continue
        posts.append(RawPost(
            platform="Hacker News",
            url=f"https://news.ycombinator.com/item?id={hit.get('objectID')}",
            title=title,
            text=text[:4000] or title,
            author=hit.get("author"),
            posted_at=_parse_dt(hit.get("created_at")),
            extra={"kind": "forum"},
        ))
    return posts


_reddit_token: dict[str, Any] = {"value": None, "expires": 0.0}


async def _get_reddit_token(client: httpx.AsyncClient) -> str:
    # Reddit blocks unauthenticated API access; app-only OAuth (client credentials) is required.
    now = datetime.now(timezone.utc).timestamp()
    if _reddit_token["value"] and _reddit_token["expires"] > now + 60:
        return _reddit_token["value"]
    resp = await client.post(
        "https://www.reddit.com/api/v1/access_token",
        data={"grant_type": "client_credentials"},
        auth=(settings.reddit_client_id, settings.reddit_client_secret),
        headers={"User-Agent": UA},
    )
    resp.raise_for_status()
    body = resp.json()
    _reddit_token.update(value=body["access_token"], expires=now + float(body.get("expires_in", 3600)))
    return body["access_token"]


async def reddit(client: httpx.AsyncClient, query: str, limit: int) -> list[RawPost]:
    token = await _get_reddit_token(client)
    resp = await client.get(
        "https://oauth.reddit.com/search",
        params={"q": query, "sort": "new", "t": "month", "limit": limit, "raw_json": 1},
        headers={"User-Agent": UA, "Authorization": f"Bearer {token}"},
    )
    resp.raise_for_status()
    posts = []
    for child in resp.json().get("data", {}).get("children", [])[:limit]:
        d = child.get("data", {})
        posts.append(RawPost(
            platform=f"Reddit r/{d.get('subreddit', '')}",
            url=f"https://www.reddit.com{d.get('permalink', '')}",
            title=d.get("title", ""),
            text=(d.get("selftext") or d.get("title") or "")[:4000],
            author=d.get("author"),
            posted_at=_parse_dt(d.get("created_utc")),
            extra={"kind": "forum"},
        ))
    return posts


async def freelancer(client: httpx.AsyncClient, query: str, limit: int) -> list[RawPost]:
    resp = await client.get(
        "https://www.freelancer.com/api/projects/0.1/projects/active/",
        params={"query": query, "limit": limit, "full_description": "true", "job_details": "true"},
    )
    resp.raise_for_status()
    posts = []
    for p in resp.json().get("result", {}).get("projects", [])[:limit]:
        budget = p.get("budget") or {}
        currency = (p.get("currency") or {}).get("code", "")
        budget_str = f" Budget: {budget.get('minimum')}-{budget.get('maximum')} {currency}." if budget else ""
        posts.append(RawPost(
            platform="Freelancer.com (bidding)",
            url=f"https://www.freelancer.com/projects/{p.get('seo_url', p.get('id'))}",
            title=p.get("title", ""),
            text=((p.get("description") or p.get("preview_description") or "") + budget_str)[:4000],
            posted_at=_parse_dt(p.get("time_submitted")),
            extra={"kind": "bid_request"},
        ))
    return posts


def _host_of(url: str) -> str:
    return (urlparse(url).hostname or "").replace("www.", "")


def _on_domain(url: str, domains: list[str]) -> bool:
    host = _host_of(url)
    return any(host == d or host.endswith(f".{d}") for d in domains)


async def tavily_web(client: httpx.AsyncClient, query: str, limit: int, domains: Optional[list[str]] = None) -> list[RawPost]:
    payload = {"api_key": settings.tavily_api_key, "query": query, "search_depth": "basic",
               "topic": "general", "days": 30}
    if domains:
        payload["include_domains"] = domains
        # Tavily ranks these domains first but still returns others, so ask for
        # more and enforce the restriction here — otherwise a source promising
        # LinkedIn and X posts quietly returns YouTube and blog pages.
        payload["max_results"] = min(20, limit * 4)
    else:
        payload["max_results"] = limit
    resp = await client.post("https://api.tavily.com/search", json=payload)
    resp.raise_for_status()
    results = resp.json().get("results", [])
    if domains:
        results = [r for r in results if _on_domain(r.get("url", ""), domains)]
    posts = []
    for r in results[:limit]:
        host = _host_of(r.get("url", ""))
        # Match regional hosts too (ie.linkedin.com is still LinkedIn).
        platform = next((label for domain, label in (
            ("linkedin.com", "LinkedIn (public post)"), ("x.com", "X / Twitter"), ("twitter.com", "X / Twitter"),
        ) if host == domain or host.endswith(f".{domain}")), f"Web ({host})")
        posts.append(RawPost(
            platform=platform,
            url=r.get("url", ""),
            title=r.get("title", ""),
            text=(r.get("content") or "")[:4000],
            posted_at=_parse_dt(r.get("published_date")),
            extra={"kind": "web"},
        ))
    return posts


# Only these paths are things somebody actually posted. Everything else on these
# domains is the platform itself: /pulse/ articles (vendor marketing), /learning/
# courses, /products/ and /company/ pages, or a bare profile or login screen.
SOCIAL_POST_PATHS = ("/posts/", "/feed/update/", "/jobs/view/", "/status/")


def _is_social_post(url: str) -> bool:
    return any(part in url for part in SOCIAL_POST_PATHS)


async def tavily_social(client: httpx.AsyncClient, query: str, limit: int) -> list[RawPost]:
    """Public posts on LinkedIn and X.

    This source exists to find someone describing a need, so it keeps only real
    posts, updates and job adverts — not articles, courses or company pages.
    """
    posts = await tavily_web(client, query, limit * 4, domains=["linkedin.com", "x.com", "twitter.com"])
    return [p for p in posts if _is_social_post(p.url)][:limit]


async def x_recent(client: httpx.AsyncClient, query: str, limit: int) -> list[RawPost]:
    resp = await client.get(
        "https://api.x.com/2/tweets/search/recent",
        params={"query": f"{query} -is:retweet", "max_results": max(10, min(limit, 100)),
                "tweet.fields": "created_at,author_id", "expansions": "author_id", "user.fields": "username,name,location"},
        headers={"Authorization": f"Bearer {settings.x_bearer_token}"},
    )
    resp.raise_for_status()
    data = resp.json()
    users = {u["id"]: u for u in data.get("includes", {}).get("users", [])}
    posts = []
    for t in data.get("data", [])[:limit]:
        u = users.get(t.get("author_id"), {})
        posts.append(RawPost(
            platform="X / Twitter",
            url=f"https://x.com/{u.get('username', 'i')}/status/{t['id']}",
            title=t.get("text", "")[:120],
            text=t.get("text", ""),
            author=u.get("name"),
            location=u.get("location"),
            posted_at=_parse_dt(t.get("created_at")),
            extra={"kind": "social", "handle": u.get("username")},
        ))
    return posts


async def sam_gov(client: httpx.AsyncClient, query: str, limit: int) -> list[RawPost]:
    today = datetime.now(timezone.utc)
    resp = await client.get(
        "https://api.sam.gov/opportunities/v2/search",
        params={"api_key": settings.sam_gov_api_key, "title": query, "limit": limit,
                "postedFrom": (today - timedelta(days=60)).strftime("%m/%d/%Y"), "postedTo": today.strftime("%m/%d/%Y")},
    )
    resp.raise_for_status()
    posts = []
    for o in resp.json().get("opportunitiesData", [])[:limit]:
        place = (o.get("placeOfPerformance") or {}).get("state", {}) or {}
        posts.append(RawPost(
            platform="SAM.gov (US government tender)",
            url=o.get("uiLink") or f"https://sam.gov/opp/{o.get('noticeId')}/view",
            title=o.get("title", ""),
            text=f"{o.get('title', '')}. Agency: {o.get('fullParentPathName', '')}. Type: {o.get('type', '')}. "
                 f"Response deadline: {o.get('responseDeadLine', '')}.",
            company=(o.get("fullParentPathName") or "").split(".")[0] or None,
            location=place.get("name"),
            posted_at=_parse_dt(o.get("postedDate")),
            extra={"kind": "tender"},
        ))
    return posts


# ───────────────────────────── Registry ─────────────────────────────

Connector = Callable[[httpx.AsyncClient, str, int], Awaitable[list[RawPost]]]

# style "keyword": the source's search matches words, so send short distinctive product terms.
# style "phrase":  semantic web search, so send buyer-intent phrases ("looking for a SharePoint partner").
SOURCES: dict[str, dict[str, Any]] = {
    "ted": {"name": "EU public tenders (TED)", "category": "Government tenders & bids", "fn": ted_tenders, "key": None, "style": "keyword"},
    "ukcf": {"name": "UK Contracts Finder tenders", "category": "Government tenders & bids", "fn": contracts_finder, "key": None, "style": "keyword"},
    "freelancer": {"name": "Freelancer.com projects", "category": "Freelance & bidding platforms", "fn": freelancer, "key": None, "style": "keyword"},
    "remotive": {"name": "Remotive job board", "category": "Job & requirement platforms", "fn": remotive, "key": None, "style": "keyword"},
    "jobicy": {"name": "Jobicy job board", "category": "Job & requirement platforms", "fn": jobicy, "key": None, "style": "keyword"},
    "hackernews": {"name": "Hacker News", "category": "Tech communities", "fn": hacker_news, "key": None, "style": "keyword"},
    "reddit": {"name": "Reddit", "category": "Communities & forums", "fn": reddit, "key": "reddit_client_id", "style": "keyword"},
    "social": {"name": "LinkedIn & X public posts (via web search)", "category": "Social", "fn": tavily_social, "key": "tavily_api_key", "style": "phrase"},
    "web": {"name": "Company websites & public directories (web search)", "category": "Web", "fn": tavily_web, "key": "tavily_api_key", "style": "phrase"},
    "x": {"name": "X / Twitter official API", "category": "Social", "fn": x_recent, "key": "x_bearer_token", "style": "keyword"},
    "samgov": {"name": "SAM.gov tenders", "category": "Government tenders & bids", "fn": sam_gov, "key": "sam_gov_api_key", "style": "keyword"},
}


def source_available(source_id: str) -> bool:
    meta = SOURCES.get(source_id)
    return bool(meta) and (meta["key"] is None or bool(getattr(settings, meta["key"], "")))


def list_sources() -> list[dict[str, Any]]:
    return [
        {"id": sid, "name": m["name"], "category": m["category"], "available": source_available(sid),
         "requires": None if m["key"] is None else m["key"].upper()}
        for sid, m in SOURCES.items()
    ]
