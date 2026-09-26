"""
Website Contact Scraper: reads a company's own public pages for its contacts.

Lightweight on purpose — plain HTTP and HTML parsing (httpx + BeautifulSoup,
already dependencies), no browser. It reads the homepage, then a handful of the
pages most likely to list contacts (contact, team, about, linked from the page
or its footer), each one allowed by robots.txt, one at a time with a polite
delay, and stops at `contact_scrape_max_pages` or DEADLINE_SECONDS.

A page built entirely in the browser shows no text to a plain HTTP reader; that
is reported as such rather than worked around, because no JavaScript renderer
is installed on this server.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any, Callable, Optional
from urllib.parse import urlparse

import httpx

from app.config import settings
from app.models.db_models import utcnow
from app.services import enrichment_cache, safe_fetch
from app.services.contact_extract import FRAME_ANCHOR, Finding, PageRead, link_priority, page_kind, read_page

logger = logging.getLogger(__name__)

PROVIDER = "website_contact_scraper"
LABEL = "Website Contact Scraper"
DEADLINE_SECONDS = 45
PROBE_PATHS = ("/contact-us", "/contact")

Log = Callable[[str, str, str, Optional[str]], None]  # (tool, status, message, url)


@dataclass
class ScrapeResult:
    site: str                          # the homepage as finally reached
    domain: str                        # its registrable domain
    findings: list[Finding] = field(default_factory=list)
    pages: list[dict[str, Any]] = field(default_factory=list)
    title: str = ""
    site_names: list[str] = field(default_factory=list)
    home_text: str = ""
    js_rendered: bool = False
    protected_emails: int = 0
    fetched_at: str = ""
    cached: bool = False

    def to_json(self) -> dict[str, Any]:
        return {"site": self.site, "domain": self.domain, "findings": [f.to_json() for f in self.findings],
                "pages": self.pages, "title": self.title, "siteNames": self.site_names,
                "homeText": self.home_text[:8000], "jsRendered": self.js_rendered,
                "protectedEmails": self.protected_emails, "fetchedAt": self.fetched_at}

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "ScrapeResult":
        return cls(site=data["site"], domain=data["domain"],
                   findings=[Finding.from_json(f) for f in data.get("findings") or []],
                   pages=list(data.get("pages") or []), title=data.get("title") or "",
                   site_names=list(data.get("siteNames") or []), home_text=data.get("homeText") or "",
                   js_rendered=bool(data.get("jsRendered")), protected_emails=int(data.get("protectedEmails") or 0),
                   fetched_at=data.get("fetchedAt") or "", cached=True)


def homepage_url(website: str) -> str:
    website = (website or "").strip()
    if not website.lower().startswith(("http://", "https://")):
        website = "https://" + website
    parsed = urlparse(website)
    return f"{parsed.scheme}://{parsed.netloc}/"


async def read_homepage(client: httpx.AsyncClient, robots: safe_fetch.Robots, url: str,
                        log: Log) -> tuple[safe_fetch.Page, PageRead]:
    """The homepage, trying plain http once if https cannot connect (common on small Indian sites)."""
    candidates = [url]
    if url.startswith("https://"):
        candidates.append("http://" + url[len("https://"):])
    last: Optional[safe_fetch.FetchProblem] = None
    for candidate in candidates:
        try:
            # A robots.txt that times out raises Unreachable here: try again later, not "blocked".
            allowed, why = await robots.allowed(candidate)
            if not allowed:
                raise safe_fetch.Blocked(f"{urlparse(candidate).hostname}: {why}. Not read.", candidate,
                                         reason="robots")
            page = await safe_fetch.fetch(client, candidate)
            domain = safe_fetch.registrable_domain(page.url)
            return page, read_page(page.text, page.url, is_home=True, site_domain=domain)
        except safe_fetch.Unreachable as exc:
            last = exc
            log(PROVIDER, "error", str(exc), candidate)
    assert last is not None
    raise last


async def scrape(website: str, log: Log, *, max_pages: Optional[int] = None,
                 client: Optional[httpx.AsyncClient] = None) -> ScrapeResult:
    """Read the site's contact-bearing pages. Raises safe_fetch problems for the homepage only."""
    start = homepage_url(website)
    host = urlparse(start).hostname or ""
    cache_key = f"site:{host.removeprefix('www.')}"
    cached = await enrichment_cache.get(cache_key)
    if cached:
        result = ScrapeResult.from_json(cached)
        log(PROVIDER, "cached", f"Reused this site's reading from {cached.get('fetchedAt', '')[:16].replace('T', ' ')} UTC "
            f"({len(result.pages)} pages; kept {settings.contact_scrape_cache_hours} h).", result.site)
        return result

    limit = max(1, max_pages or settings.contact_scrape_max_pages)
    own = client is None
    client = client or safe_fetch.new_client()
    began = safe_fetch.monotonic()
    try:
        robots = safe_fetch.Robots(client)
        log(PROVIDER, "running", f"Reading the homepage {start}", start)
        page, home = await read_homepage(client, robots, start, log)
        domain = safe_fetch.registrable_domain(page.url)
        result = ScrapeResult(site=page.url, domain=domain, title=home.title, site_names=home.site_names,
                              home_text=home.text, js_rendered=home.js_rendered,
                              protected_emails=home.protected_emails, fetched_at=utcnow().isoformat())
        result.findings.extend(home.findings)
        result.pages.append({"url": page.url, "kind": "home", "status": "read", "found": len(home.findings),
                             "truncated": page.truncated})
        # Pages built in the browser, and pages that served real text. The site counts as
        # uninspectable only if it has the first and none of the second.
        js_pages = [page.url] if home.js_rendered else []
        readable_pages = [page.url] if _readable(home) else []
        if home.js_rendered and not home.findings:
            log(PROVIDER, "unreadable", f"Homepage could not be inspected: it is built by JavaScript and serves only "
                f"{len(home.text)} characters of text to a plain HTTP reader.", page.url)
        else:
            log(PROVIDER, "found" if home.findings else "none", f"Homepage read: {_count(home.findings)}", page.url)

        queue: list[tuple[int, str, str]] = []
        seen = {_key(page.url), _key(start)}
        for url, anchor in home.links:
            parsed = urlparse(url)
            if parsed.scheme not in ("http", "https") or safe_fetch.registrable_domain(url) != domain:
                continue
            priority = link_priority(url, anchor)
            key = _key(url)
            if priority is None or key in seen:
                continue
            seen.add(key)
            queue.append((priority, url, "frame" if anchor == FRAME_ANCHOR else "link"))
        if not any(p == 0 for p, _, _ in queue):
            origin = f"{urlparse(page.url).scheme}://{urlparse(page.url).netloc}"
            for path in PROBE_PATHS:
                if _key(origin + path) not in seen:
                    queue.append((0, origin + path, "probe"))
                    seen.add(_key(origin + path))
        queue.sort(key=lambda item: item[0])

        found_contact_page = False
        for _, url, how in queue:
            if len(result.pages) >= limit:
                break
            if how == "probe" and found_contact_page:
                continue
            if safe_fetch.monotonic() - began > DEADLINE_SECONDS:
                log(PROVIDER, "skipped", "Stopped reading more pages: time budget for this site used up.", None)
                break
            try:
                allowed, why = await robots.allowed(url)
            except safe_fetch.Unreachable as exc:
                result.pages.append({"url": url, "kind": page_kind(url), "status": "failed", "note": str(exc)})
                log(PROVIDER, "error", f"Skipped {url}: {exc}.", url)
                continue
            if not allowed:
                result.pages.append({"url": url, "kind": page_kind(url), "status": "blocked", "note": why})
                log(PROVIDER, "blocked", f"Skipped {urlparse(url).path}: {why}.", url)
                continue
            await asyncio.sleep(robots.delay(url))
            try:
                sub = await safe_fetch.fetch(client, url)
            except safe_fetch.NotFound as exc:
                if how != "probe":
                    result.pages.append({"url": url, "kind": page_kind(url), "status": "missing", "note": str(exc)})
                    log(PROVIDER, "none", str(exc), url)
                continue
            except safe_fetch.FetchProblem as exc:
                status = "blocked" if isinstance(exc, safe_fetch.Blocked) else "failed"
                result.pages.append({"url": url, "kind": page_kind(url), "status": status, "note": str(exc)})
                log(PROVIDER, status if status == "blocked" else "error", str(exc), url)
                continue
            if safe_fetch.registrable_domain(sub.url) != domain:
                log(PROVIDER, "skipped", f"{url} redirected off the company's site to {sub.url}; not used.", url)
                continue
            if sub.url.rstrip("/") == page.url.rstrip("/"):
                continue  # an unknown path sent back to the homepage, already read
            read = read_page(sub.text, sub.url, site_domain=domain)
            kind = page_kind(sub.url)
            if read.js_rendered:
                js_pages.append(sub.url)
            if _readable(read):
                readable_pages.append(sub.url)
            found_contact_page = found_contact_page or kind == "contact"
            result.findings.extend(read.findings)
            result.protected_emails += read.protected_emails
            result.pages.append({"url": sub.url, "kind": kind, "status": "read", "found": len(read.findings),
                                 "truncated": sub.truncated})
            if read.js_rendered and not read.findings:
                log(PROVIDER, "unreadable", f"{kind.title()} page could not be inspected: it is built by JavaScript.",
                    sub.url)
            else:
                log(PROVIDER, "found" if read.findings else "none",
                    f"{kind.title()} page read: {_count(read.findings)}", sub.url)
        result.js_rendered = bool(js_pages) and not readable_pages
        if result.protected_emails:
            log(PROVIDER, "skipped", f"{result.protected_emails} email address(es) are hidden by the site's email "
                "protection; they were not decoded.", None)
        await enrichment_cache.put(cache_key, result.to_json(),
                                   timedelta(hours=max(1, settings.contact_scrape_cache_hours)))
        return result
    finally:
        if own:
            await client.aclose()


def _readable(read: PageRead) -> bool:
    """A page that served enough text to have been genuinely inspected."""
    return not read.js_rendered and len(read.text) >= 200


def _key(url: str) -> str:
    """One page whether linked over http or https, with or without www or a trailing slash."""
    parsed = urlparse(url)
    return parsed.netloc.lower().removeprefix("www.") + parsed.path.rstrip("/") + ("?" + parsed.query if parsed.query else "")


def _count(findings: list[Finding]) -> str:
    emails = len({f.value for f in findings if f.kind == "email"})
    phones = len({f.value for f in findings if f.kind == "phone"})
    if not emails and not phones:
        return "no public email or phone"
    parts = []
    if emails:
        parts.append(f"{emails} email{'s' if emails != 1 else ''}")
    if phones:
        parts.append(f"{phones} phone{'s' if phones != 1 else ''}")
    return " and ".join(parts) + " found"
