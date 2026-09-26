"""
Fetching third-party web pages without letting them reach inside our network.

`web_fetch.fetch_html` checks the first host only and then lets httpx follow
redirects anywhere. Contact discovery reads sites nobody on our side chose (a
search result, a directory's answer), so here every hop is checked:

- Only http/https on the default ports, no credentials in the URL.
- The host must resolve to public addresses only, checked before each request
  and again against the address the connection actually reached, so a DNS
  answer that changes between the two cannot slip a private address through.
- Redirects are followed by hand, each target checked the same way.
- Bodies are streamed and cut off at MAX_BYTES; slow servers hit the timeout.
- robots.txt is honoured (RFC 9309), and a page behind a login, a CAPTCHA or an
  HTTP 401/403 is reported as blocked, never worked around.
"""

from __future__ import annotations

import asyncio
import ipaddress
import logging
import re
import socket
import time
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx

logger = logging.getLogger(__name__)

ROBOTS_AGENT = "KhojAI-ContactScraper"
USER_AGENT = f"Mozilla/5.0 (compatible; {ROBOTS_AGENT}/1.0; public business contact lookup)"
MAX_BYTES = 1_500_000
MAX_REDIRECTS = 4
# Generous enough for a slow small-business host; the scraper's own deadline bounds the total.
TIMEOUT = httpx.Timeout(15.0, connect=10.0)
ALLOWED_PORTS = {None, 80, 443}

# Signs that a response is a bot check rather than the page. Reading on past one
# would mean defeating it, so the page is reported as blocked instead. Only
# markers of a challenge *page* count on a 200: a contact form protected by
# reCAPTCHA is an ordinary page, and Cloudflare injects its detection script
# into ordinary pages too.
CHALLENGE_PAGE = re.compile(
    r"(_cf_chl_opt|<title>\s*(just a moment|attention required|access denied|security check|"
    r"verify you are human)|captcha-delivery\.com|px-captcha)", re.I)
# On a refusal (4xx/5xx), a CAPTCHA widget in the body means the refusal is a bot check.
CAPTCHA_WIDGET = re.compile(r"(cf-turnstile|g-recaptcha|h-captcha|hcaptcha\.com|_cf_chl_opt|captcha-delivery\.com)", re.I)
LOGIN_PATH = re.compile(r"/(login|log-in|signin|sign-in|sign_in|auth|account/login|wp-login\.php)(/|$|\?)", re.I)


class FetchProblem(Exception):
    """A page could not be read. `code` says why, in words the activity log uses."""

    code = "error"
    transient = False

    def __init__(self, message: str, url: str = ""):
        super().__init__(message)
        self.url = url


class UnsafeTarget(FetchProblem):
    code = "unsafe_target"


class Blocked(FetchProblem):
    """The site said no: robots.txt, HTTP 401/403/451, a login wall or a bot check."""

    code = "blocked"

    def __init__(self, message: str, url: str = "", reason: str = "access"):
        super().__init__(message, url)
        self.reason = reason  # robots | http_401 | http_403 | http_451 | captcha | login


class Unreachable(FetchProblem):
    """Network trouble, a timeout or a server error: worth trying again later."""

    code = "unreachable"
    transient = True


class NotFound(FetchProblem):
    code = "not_found"


class NotHtml(FetchProblem):
    code = "not_html"


@dataclass
class Page:
    url: str
    status: int
    text: str
    content_type: str
    truncated: bool = False
    redirects: list[str] = field(default_factory=list)


def is_public_ip(value: str) -> bool:
    try:
        ip = ipaddress.ip_address(value.split("%", 1)[0])
    except ValueError:
        return False
    if ip.version == 6 and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_global and not ip.is_multicast


async def resolve_public(host: str) -> list[str]:
    """Every address the host resolves to, or UnsafeTarget if any of them is not public."""
    try:
        infos = await asyncio.to_thread(socket.getaddrinfo, host, None, proto=socket.IPPROTO_TCP)
    except (socket.gaierror, UnicodeError):
        raise NotFound(f"The domain {host} does not resolve.")
    addresses = sorted({info[4][0] for info in infos})
    if not addresses:
        raise NotFound(f"The domain {host} does not resolve.")
    for address in addresses:
        if not is_public_ip(address):
            raise UnsafeTarget(f"{host} points at a private or internal address; not fetched.")
    return addresses


def check_url(url: str) -> str:
    """The URL if it is one we may request at all (scheme, port, no credentials)."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise UnsafeTarget(f"Not an http(s) address: {url[:120]}")
    if parsed.username or parsed.password:
        raise UnsafeTarget("Addresses with embedded credentials are not fetched.")
    try:
        port = parsed.port
    except ValueError:
        raise UnsafeTarget("Invalid port in address.")
    if port not in ALLOWED_PORTS:
        raise UnsafeTarget(f"Port {port} is not fetched; only standard web ports are.")
    return url


def _peer_is_public(response: httpx.Response) -> bool:
    """Whether the connection that answered went to a public address.

    httpcore exposes the socket as `network_stream`; a test transport has none,
    and then only the pre-request check applies.
    """
    stream = response.extensions.get("network_stream")
    if stream is None:
        return True
    try:
        peer = stream.get_extra_info("server_addr")
    except Exception:
        return True
    if not peer:
        return True
    return is_public_ip(str(peer[0]))


def new_client() -> httpx.AsyncClient:
    # trust_env=False: an environment proxy would make the peer check meaningless.
    return httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=False, trust_env=False,
                             headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.5",
                                      "Accept-Language": "en-IN,en;q=0.9"})


async def fetch(client: httpx.AsyncClient, url: str, *, want: str = "html") -> Page:
    """GET a public page, following redirects one checked hop at a time.

    `want` is "html" (a web page) or "text" (robots.txt, sitemap).
    """
    redirects: list[str] = []
    current = url
    for _ in range(MAX_REDIRECTS + 1):
        check_url(current)
        await resolve_public(urlparse(current).hostname or "")
        try:
            async with client.stream("GET", current) as response:
                if not _peer_is_public(response):
                    raise UnsafeTarget("The connection reached a private address; response discarded.", current)
                if response.status_code in (301, 302, 303, 307, 308):
                    location = response.headers.get("location")
                    if not location:
                        raise Unreachable(f"Redirect without a destination from {current}", current)
                    redirects.append(current)
                    current = urljoin(current, location)
                    continue
                status = response.status_code
                content_type = response.headers.get("content-type", "").lower()
                chunks, size, truncated = [], 0, False
                async for chunk in response.aiter_bytes():
                    chunks.append(chunk)
                    size += len(chunk)
                    if size >= MAX_BYTES:
                        truncated = True
                        break
                raw = b"".join(chunks)[:MAX_BYTES]
                encoding = response.charset_encoding or "utf-8"
                headers = response.headers
        except httpx.TimeoutException:
            raise Unreachable(f"{urlparse(current).hostname} did not answer in time.", current)
        except httpx.HTTPError as exc:
            raise Unreachable(f"Could not connect to {urlparse(current).hostname}: {type(exc).__name__}", current)
        try:
            text = raw.decode(encoding, errors="replace")
        except LookupError:
            text = raw.decode("utf-8", errors="replace")
        _raise_for_status(status, current, text, headers)
        if want == "html" and "html" not in content_type and "text/plain" not in content_type and content_type:
            raise NotHtml(f"{current} is not a web page ({content_type.split(';')[0]}).", current)
        if want == "html" and (CHALLENGE_PAGE.search(text[:20000]) or headers.get("cf-mitigated") == "challenge"):
            raise Blocked(f"{urlparse(current).hostname} answered with a bot check (CAPTCHA); not bypassed.",
                          current, reason="captcha")
        if want == "html" and LOGIN_PATH.search(urlparse(current).path + "?"):
            raise Blocked(f"{current} is a sign-in page; not read.", current, reason="login")
        return Page(url=current, status=status, text=text, content_type=content_type,
                    truncated=truncated, redirects=redirects)
    raise Unreachable(f"Too many redirects from {url}", url)


def _raise_for_status(status: int, url: str, text: str, headers: httpx.Headers) -> None:
    host = urlparse(url).hostname or url
    if status < 400:
        return
    if status in (401, 403, 451):
        if CAPTCHA_WIDGET.search(text[:20000]) or headers.get("cf-mitigated") == "challenge":
            raise Blocked(f"{host} answered with a bot check (CAPTCHA); not bypassed.", url, reason="captcha")
        raise Blocked(f"{host} refused access (HTTP {status}); not bypassed.", url, reason=f"http_{status}")
    if status == 429:
        raise Unreachable(f"{host} asked us to slow down (HTTP 429).", url)
    if status in (404, 410):
        raise NotFound(f"{url} does not exist (HTTP {status}).", url)
    if status >= 500:
        if CAPTCHA_WIDGET.search(text[:20000]) or headers.get("cf-mitigated") == "challenge":
            raise Blocked(f"{host} answered with a bot check (CAPTCHA); not bypassed.", url, reason="captcha")
        raise Unreachable(f"{host} had a server error (HTTP {status}).", url)
    raise NotFound(f"{url} answered HTTP {status}.", url)


class Robots:
    """robots.txt for the hosts one run touches, read once per host.

    RFC 9309: a missing file (4xx) allows everything; a server error or a file
    that cannot be fetched means assume everything is disallowed *for now*. A
    timeout or server error is therefore raised as Unreachable, which retries the
    job later, and is never reported as the site refusing automated reading.
    """

    def __init__(self, client: httpx.AsyncClient):
        self.client = client
        self._parsers: dict[str, Optional[RobotFileParser]] = {}
        self._unreadable: dict[str, str] = {}
        self._unreachable: dict[str, str] = {}

    async def _load(self, origin: str) -> None:
        if origin in self._parsers or origin in self._unreadable or origin in self._unreachable:
            return
        for attempt in (1, 2):
            try:
                page = await fetch(self.client, origin + "/robots.txt", want="text")
                parser = RobotFileParser()
                parser.parse(page.text.splitlines())
                self._parsers[origin] = parser
            except (NotFound, NotHtml):
                self._parsers[origin] = None  # no robots.txt: nothing is disallowed
            except Blocked as exc:
                if exc.reason.startswith("http_4"):
                    self._parsers[origin] = None  # RFC 9309 2.3.1.3: 4xx means unavailable, crawl allowed
                else:
                    self._unreadable[origin] = str(exc)
            except Unreachable as exc:
                if attempt == 1:
                    continue  # one quick second try: a slow answer is usually a one-off
                self._unreachable[origin] = str(exc)
            except FetchProblem as exc:
                self._unreadable[origin] = str(exc)
            return

    async def allowed(self, url: str) -> tuple[bool, str]:
        """(allowed, why not). Raises Unreachable when robots.txt could not be fetched this time."""
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        await self._load(origin)
        if origin in self._unreachable:
            raise Unreachable(f"robots.txt on {parsed.hostname} could not be fetched ({self._unreachable[origin]}), "
                              "so the site was not read this time", url)
        if origin in self._unreadable:
            return False, f"robots.txt could not be read ({self._unreadable[origin]}); treated as disallowed"
        parser = self._parsers.get(origin)
        if parser is None:
            return True, ""
        if parser.can_fetch(ROBOTS_AGENT, url):
            return True, ""
        return False, f"robots.txt disallows {parsed.path or '/'} for automated readers"

    def delay(self, url: str) -> float:
        parsed = urlparse(url)
        parser = self._parsers.get(f"{parsed.scheme}://{parsed.netloc}")
        try:
            wanted = parser.crawl_delay(ROBOTS_AGENT) if parser else None
        except Exception:
            wanted = None
        # Honour a crawl delay up to a few seconds; a longer one limits how many pages we read.
        return min(float(wanted or 0.3), 5.0)


def registrable_domain(host_or_url: str) -> str:
    """acme.co.in for www.sales.acme.co.in; good enough to compare a site with an email.

    No public-suffix list is bundled, so second-level suffixes common in India and
    elsewhere are listed; anything else keeps its last two labels.
    """
    host = urlparse(host_or_url).hostname if "//" in host_or_url else host_or_url
    host = (host or "").lower().strip(".")
    if host.startswith("www."):
        host = host[4:]
    labels = host.split(".")
    if len(labels) >= 3 and ".".join(labels[-2:]) in SECOND_LEVEL_SUFFIXES:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


SECOND_LEVEL_SUFFIXES = {
    "co.in", "net.in", "org.in", "firm.in", "gen.in", "ind.in", "ac.in", "edu.in", "res.in", "gov.in", "nic.in",
    "co.uk", "org.uk", "ac.uk", "gov.uk", "com.au", "net.au", "org.au", "co.nz", "com.sg", "com.my", "co.za",
    "com.br", "com.mx", "co.jp", "com.cn", "com.hk", "ae.org", "co.ae", "com.sa", "com.bd", "com.pk", "com.np",
    "com.lk",
}


def monotonic() -> float:
    return time.monotonic()
