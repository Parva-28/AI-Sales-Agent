"""Market-intelligence signals that can be checked, with the page they came from.

The AI can guess a prospect's technology stack from their industry, and the guess
often reads well. It is still a guess, and a sales team acting on it has no way to
tell. Anything observable is therefore observed here first — from the company's own
website and from public job boards — and the language model is left to fill only
the gaps where no free public source exists.

Every observed signal carries the URL it came from, the same rule the rest of the
product follows for contact details (`Lead.field_sources`).
"""
from __future__ import annotations

import asyncio
import logging
import re
from typing import Any, Optional
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from app.config import settings
from app.services.web_fetch import FetchError, fetch_html

logger = logging.getLogger(__name__)

# Markers must be specific enough that ordinary prose cannot trigger them: a page
# describing "our angular approach to design" is not running Angular. Each entry is
# matched against the raw HTML, so script URLs, meta tags and attributes all count.
TECH_MARKERS: dict[str, tuple[str, ...]] = {
    "WordPress": ("/wp-content/", "/wp-includes/", 'content="wordpress'),
    "Drupal": ("/sites/default/files/", 'content="drupal'),
    "Joomla": ('content="joomla',),
    "Shopify": ("cdn.shopify.com", "shopify.theme"),
    "WooCommerce": ("/plugins/woocommerce/", "woocommerce-page"),
    "Magento": ("/static/frontend/magento/", "mage/cookies"),
    "Wix": ("static.parastorage.com", "wix.com/website-builder"),
    "Squarespace": ("static1.squarespace.com", "squarespace.com"),
    "Webflow": ("assets.website-files.com", "webflow.js"),
    "HubSpot": ("js.hs-scripts.com", "js.hsforms.net", "hs-analytics.net"),
    "Salesforce": (".force.com", "salesforce.com/form"),
    "Marketo": ("munchkin.marketo.net",),
    "Pardot": ("pi.pardot.com",),
    "Zoho": ("zohopublic.com", "js.zohocdn.com"),
    "Freshworks": ("freshchat.com", "widget.freshworks.com"),
    "Intercom": ("widget.intercom.io", "js.intercomcdn.com"),
    "Zendesk": ("static.zdassets.com", "zendesk.com/embeddable"),
    "Drift": ("js.driftt.com",),
    "Calendly": ("assets.calendly.com",),
    "Typeform": ("embed.typeform.com",),
    "Mailchimp": ("chimpstatic.com", "list-manage.com"),
    "Stripe": ("js.stripe.com",),
    "PayPal": ("paypalobjects.com",),
    "Google Analytics": ("google-analytics.com/analytics.js", "gtag/js?id=g-", "gtag/js?id=ua-"),
    "Google Tag Manager": ("googletagmanager.com/gtm.js", "googletagmanager.com/ns.html"),
    "Meta Pixel": ("connect.facebook.net/en_us/fbevents.js",),
    "LinkedIn Insight Tag": ("snap.licdn.com/li.lms-analytics",),
    "React": ("data-reactroot", "react.production.min.js"),
    "Next.js": ("/_next/static/", "__next_data__"),
    "Vue.js": ("vue.runtime.min.js", "vue.min.js"),
    "Angular": ("ng-version=",),
    "jQuery": ("jquery.min.js", "jquery-3.", "jquery-2."),
    "Bootstrap": ("bootstrap.min.css", "bootstrap.bundle.min.js"),
    "Tailwind CSS": ("tailwind.min.css", "cdn.tailwindcss.com"),
    "Cloudflare": ("cdnjs.cloudflare.com", "/cdn-cgi/"),
    "Amazon Web Services": (".amazonaws.com",),
    "Microsoft Azure": (".azurewebsites.net", ".azureedge.net", ".blob.core.windows.net"),
    "Microsoft 365": ("sharepoint.com", "officeapps.live.com", "office365.com"),
    "Django": ("csrfmiddlewaretoken",),
    "Ruby on Rails": ('name="csrf-param"',),
    "PHP": ("/index.php", ".php?"),
}

# A link whose text or href says one of these is the company saying it is hiring.
CAREERS_MARKERS = ("career", "careers", "/jobs", "job openings", "join-us", "join our team", "we're hiring",
                   "we are hiring", "work with us", "vacancies", "open positions", "openings")

# Companies routinely host their roles on a hiring platform and link out to it.
ATS_HOSTS = ("greenhouse.io", "lever.co", "workable.com", "ashbyhq.com", "smartrecruiters.com",
             "bamboohr.com", "recruitee.com", "teamtailor.com", "personio.de", "jobvite.com")

MAX_TECHNOLOGIES = 8

# Company-profile directories put "Funding" in the title of every company page
# ("Acme - Company Profile, Team, Funding & Competitors"). A hit there only says the
# company has a profile, not that a round happened, so those hosts never count.
PROFILE_DIRECTORIES = ("tracxn.com", "crunchbase.com", "pitchbook.com", "cbinsights.com", "owler.com",
                       "zoominfo.com", "dealroom.co", "craft.co", "growjo.com", "rocketreach.co",
                       "wellfound.com", "f6s.com", "privco.com", "linkedin.com")

# A headline reports a round when it names one, says money was raised, or says an
# amount of funding was secured. The word "funding" alone is not enough: "Council
# announces funding for parks" and "Acme closes office, cites funding issues" both
# contain it, and neither is the company raising money.
ROUND_NAMED = re.compile(r"\b(?:pre-seed|seed|series\s+[a-e]|funding|investment)\s+round\b|\bseries\s+[a-e]\b", re.I)
MONEY_RAISED = re.compile(r"\brais(?:e|es|ed|ing)\b.{0,60}?(?:[$€£₹]|\b(?:million|billion|crore|lakh)\b)", re.I)
MONEY_SECURED = re.compile(
    r"\b(?:secures?|secured|bags?|bagged|lands?|landed|receives?|received|gets|got|closes?|closed)\b"
    r".{0,40}?(?:[$€£₹]\s?\d|\b\d[\d.,]*\s?(?:million|billion|crore|lakh|mn|bn|m)\b)", re.I)
FUNDING_WORDS = re.compile(r"\b(?:funding|investment|investors?|financing|capital)\b", re.I)


def reports_funding(title: str) -> bool:
    """True when a headline reports money coming into the company."""
    return bool(ROUND_NAMED.search(title) or MONEY_RAISED.search(title)
                or (MONEY_SECURED.search(title) and FUNDING_WORDS.search(title)))


def funding_hits(company_name: str, results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The search results that report a funding round for this company, best first."""
    wanted = company_name.strip().lower()
    hits = []
    for r in results:
        title = r.get("title") or ""
        host = (urlparse(r.get("url") or "").hostname or "").lower()
        if any(host == d or host.endswith("." + d) for d in PROFILE_DIRECTORIES):
            continue
        if wanted in f"{title} {r.get('content') or ''}".lower() and reports_funding(title):
            hits.append(r)
    return hits[:2]


def detect_technologies(html: str) -> list[str]:
    """Technologies whose fingerprints appear in a page's HTML."""
    lowered = html.lower()
    found = [name for name, markers in TECH_MARKERS.items() if any(m in lowered for m in markers)]
    # A framework is more interesting than the CDN serving it, and the list is
    # capped, so keep the order the table declares (platform first, tooling last).
    return found[:MAX_TECHNOLOGIES]


def _label_for(url: str) -> str:
    host = urlparse(url).hostname or url
    return host[4:] if host.startswith("www.") else host


async def observe_tech_stack(website: str) -> Optional[dict[str, Any]]:
    """Fingerprint the prospect's own website. Returns None when nothing is readable."""
    if not website:
        return None
    try:
        final_url, html = await fetch_html(website)
    except (FetchError, httpx.HTTPError, ValueError) as e:
        logger.info("Tech-stack fingerprint skipped for %s: %s", website, e)
        return None
    technologies = detect_technologies(html)
    if not technologies:
        return None
    return {"values": technologies, "sources": [{"label": _label_for(final_url), "url": final_url}]}


async def observe_hiring_from_site(website: str) -> Optional[dict[str, Any]]:
    """A careers link on the company's own homepage is the company saying it is hiring.

    This reads the homepage's own navigation rather than going through `crawl_site`,
    whose page ranking is tuned for understanding what a business sells and does not
    follow careers links.
    """
    if not website:
        return None
    try:
        final_url, html = await fetch_html(website)
    except (FetchError, httpx.HTTPError, ValueError) as e:
        logger.info("Careers-page lookup skipped for %s: %s", website, e)
        return None

    base_host = urlparse(final_url).hostname
    soup = BeautifulSoup(html, "html.parser")
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        text = anchor.get_text(" ", strip=True)
        absolute = urljoin(final_url, href).split("#")[0]
        host = urlparse(absolute).hostname
        # Follow the company's own careers page, and the common case of it living on
        # a hiring platform they link to (greenhouse, lever, workable...).
        external_ats = host and any(ats in host for ats in ATS_HOSTS)
        if host != base_host and not external_ats:
            continue
        haystack = f"{urlparse(absolute).path.lower()} {text.lower()}"
        if any(marker in haystack for marker in CAREERS_MARKERS):
            where = "an external hiring platform" if external_ats else "its own careers page"
            return {"text": f"Publishes open roles on {where} ({_label_for(absolute)}).",
                    "sources": [{"label": text or "Careers", "url": absolute}]}
    return None


async def observe_hiring_from_job_boards(company_name: str) -> Optional[dict[str, Any]]:
    """Open roles this company has posted to a public job board."""
    if not company_name or len(company_name) < 3:
        return None
    from app.services.connectors import remotive

    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True,
                                     headers={"User-Agent": "AISalesAgent/1.0"}) as client:
            posts = await remotive(client, company_name, 10)
    except (httpx.HTTPError, ValueError, KeyError) as e:
        logger.info("Job-board hiring lookup skipped for %s: %s", company_name, e)
        return None

    # A keyword search matches the description too, so keep only posts this company
    # actually published — otherwise a rival's advert is reported as their hiring.
    wanted = company_name.strip().lower()
    mine = [p for p in posts if p.company and wanted in p.company.strip().lower()][:3]
    if not mine:
        return None
    roles = ", ".join(p.title for p in mine if p.title)
    return {"text": f"Currently advertising {len(mine)} open role{'s' if len(mine) > 1 else ''}: {roles}.",
            "sources": [{"label": f"{p.company} — {p.title}", "url": p.url} for p in mine if p.url]}


async def observe_funding(company_name: str) -> Optional[dict[str, Any]]:
    """Recent funding coverage, via web search. Needs a Tavily key; silent without one."""
    if not company_name or not settings.tavily_api_key:
        return None
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post("https://api.tavily.com/search", json={
                "api_key": settings.tavily_api_key,
                "query": f'"{company_name}" funding round investment raised',
                "search_depth": "basic", "topic": "news", "days": 540, "max_results": 4,
            })
            resp.raise_for_status()
            results = resp.json().get("results", [])
    except (httpx.HTTPError, ValueError, KeyError) as e:
        logger.info("Funding lookup skipped for %s: %s", company_name, e)
        return None

    # The search engine happily returns anything containing the words. Require the
    # company's name and a headline that reports an actual round.
    hits = funding_hits(company_name, results)
    if not hits:
        return None
    return {"text": f"Recent funding coverage: {hits[0].get('title', '').strip()}.",
            "sources": [{"label": _label_for(r.get("url", "")), "url": r.get("url", "")} for r in hits]}


async def gather(company_name: str, website: str) -> dict[str, Any]:
    """Every signal that can be checked, gathered in parallel.

    Nothing here is allowed to fail the caller: a prospect's website being down is
    not a reason to refuse to write an approach, so each lookup returns None and the
    language model covers that field instead.
    """
    tech, site_hiring, board_hiring, funding = await asyncio.gather(
        observe_tech_stack(website),
        observe_hiring_from_site(website),
        observe_hiring_from_job_boards(company_name),
        observe_funding(company_name),
        return_exceptions=True,
    )

    def ok(value: Any) -> Optional[dict[str, Any]]:
        if isinstance(value, BaseException):
            logger.info("Market-intelligence lookup failed: %s", value)
            return None
        return value

    tech, site_hiring, board_hiring, funding = ok(tech), ok(site_hiring), ok(board_hiring), ok(funding)

    # A named open role beats "they have a careers page", so prefer the job board.
    hiring = board_hiring or site_hiring
    if board_hiring and site_hiring:
        hiring = {"text": board_hiring["text"],
                  "sources": board_hiring["sources"] + site_hiring["sources"]}

    observed: dict[str, Any] = {}
    if tech:
        observed["techStack"] = tech
    if hiring:
        observed["hiringSignal"] = hiring
    if funding:
        observed["fundingSignal"] = funding
    return observed


def summarise_for_prompt(observed: dict[str, Any]) -> str:
    """What was actually found, phrased for the model so it does not contradict it."""
    if not observed:
        return "(nothing could be verified from public sources — say so rather than inventing signals)"
    lines = []
    if "techStack" in observed:
        lines.append("Technologies detected on their own website: "
                     + ", ".join(observed["techStack"]["values"]))
    if "hiringSignal" in observed:
        lines.append("Hiring: " + observed["hiringSignal"]["text"])
    if "fundingSignal" in observed:
        lines.append("Funding: " + observed["fundingSignal"]["text"])
    return "\n".join(f"- {line}" for line in lines)
