"""
Safe outbound web fetching + text extraction, shared by business analysis and
lead enrichment. Blocks private/loopback targets (SSRF protection).
"""

import asyncio
import ipaddress
import logging
import re
import socket
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

USER_AGENT = "Mozilla/5.0 (compatible; AISalesAgentBot/1.0; +https://example.com/bot)"
MAX_BYTES = 2_000_000
INTERESTING_PATH_HINTS = (
    "about", "service", "product", "solution", "offer", "industr", "what-we-do", "pricing", "faq", "contact", "platform",
)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+\d{1,3}[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?){2,4}\d{3,4}")


class FetchError(Exception):
    pass


def normalize_url(url: str) -> str:
    url = (url or "").strip()
    if not url:
        return ""
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    return url


async def _assert_public_host(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise FetchError(f"Unsupported URL: {url}")
    try:
        infos = await asyncio.to_thread(socket.getaddrinfo, parsed.hostname, None)
    except socket.gaierror:
        raise FetchError(f"Could not resolve host {parsed.hostname}")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise FetchError("Refusing to fetch a private or internal address")


async def fetch_html(url: str, client: httpx.AsyncClient | None = None) -> tuple[str, str]:
    """Returns (final_url, html)."""
    url = normalize_url(url)
    await _assert_public_host(url)
    own_client = client is None
    client = client or httpx.AsyncClient(timeout=15.0, follow_redirects=True, headers={"User-Agent": USER_AGENT})
    try:
        resp = await client.get(url)
        if resp.status_code >= 400:
            raise FetchError(f"{url} returned HTTP {resp.status_code}")
        ctype = resp.headers.get("content-type", "")
        if "html" not in ctype and "text" not in ctype:
            raise FetchError(f"{url} is not an HTML page ({ctype})")
        return str(resp.url), resp.text[:MAX_BYTES]
    except httpx.HTTPError as e:
        raise FetchError(f"Could not fetch {url}: {e}") from e
    finally:
        if own_client:
            await client.aclose()


def html_to_text(html: str) -> tuple[str, str, list[str]]:
    """Returns (title, visible_text, links)."""
    soup = BeautifulSoup(html, "html.parser")
    title = (soup.title.string or "").strip() if soup.title and soup.title.string else ""
    meta = soup.find("meta", attrs={"name": "description"})
    meta_desc = meta.get("content", "").strip() if meta else ""
    links = [a.get("href", "") for a in soup.find_all("a", href=True)]
    for tag in soup(["script", "style", "noscript", "svg", "iframe", "form"]):
        tag.decompose()
    text = soup.get_text(separator=" ")
    text = re.sub(r"\s+", " ", text).strip()
    if meta_desc:
        text = f"{meta_desc}. {text}"
    return title, text, links


async def crawl_site(start_url: str, max_pages: int = 6, max_chars: int = 20000, include_page_text: bool = False) -> dict:
    """Fetch the homepage plus the most relevant same-domain pages."""
    start_url = normalize_url(start_url)
    pages: list[dict] = []
    errors: list[str] = []
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True, headers={"User-Agent": USER_AGENT}) as client:
        try:
            final_url, html = await fetch_html(start_url, client)
        except FetchError as e:
            return {"pages": [], "errors": [str(e)], "text": ""}
        title, text, links = html_to_text(html)
        pages.append({"url": final_url, "title": title, "text": text})

        base_host = urlparse(final_url).hostname
        candidates: list[str] = []
        for href in links:
            absolute = urljoin(final_url, href).split("#")[0]
            parsed = urlparse(absolute)
            if parsed.hostname != base_host or absolute in candidates or absolute == final_url:
                continue
            if any(h in parsed.path.lower() for h in INTERESTING_PATH_HINTS):
                candidates.append(absolute)

        async def grab(url: str):
            try:
                u, h = await fetch_html(url, client)
                t, txt, _ = html_to_text(h)
                return {"url": u, "title": t, "text": txt}
            except FetchError as e:
                errors.append(str(e))
                return None

        results = await asyncio.gather(*(grab(u) for u in candidates[: max_pages - 1]))
        pages.extend(p for p in results if p)

    combined, used = [], 0
    for p in pages:
        chunk = f"[PAGE {p['url']}] {p['title']}\n{p['text'][:6000]}"
        if used + len(chunk) > max_chars:
            chunk = chunk[: max(0, max_chars - used)]
        combined.append(chunk)
        used += len(chunk)
        if used >= max_chars:
            break
    return {"pages": [p if include_page_text else {"url": p["url"], "title": p["title"]} for p in pages], "errors": errors, "text": "\n\n".join(combined)}


def extract_contacts(text: str) -> dict[str, list[str]]:
    emails = sorted({e for e in EMAIL_RE.findall(text) if not e.lower().endswith((".png", ".jpg", ".svg", ".webp"))})
    phones = []
    for m in PHONE_RE.findall(text):
        digits = re.sub(r"\D", "", m)
        if 8 <= len(digits) <= 15 and m.strip() not in phones:
            phones.append(m.strip())
    return {"emails": emails[:5], "phones": phones[:5]}
