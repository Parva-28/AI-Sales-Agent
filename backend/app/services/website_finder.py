"""
Finding a lead's official company website, without mistaking a namesake for it.

In order of trust:
1. the website the lead already carries (from its post, an import or a person),
   unless it is a directory or social profile rather than the company's own site;
2. the domain of the lead's own company email address;
3. candidates proposed by Clearbit's free company autocomplete (exact name
   matches only) and, when TAVILY_API_KEY is set, a Tavily web search.

A proposed site is only used after its homepage has been read and checked
against what we know: the company name in its title or site name, the name in
its domain, the lead's location, and above all a phone or email the lead
already has appearing on it. Two sites that fit equally well are an ambiguity
for a person to settle, not a coin toss; a site that fits only loosely is
offered for review, never read for contacts on our own authority.
"""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any, Callable, Optional
from urllib.parse import urlparse

import httpx

from app.config import settings
from app.services import enrichment_cache, safe_fetch
from app.services.contact_extract import FREEMAIL, read_page

logger = logging.getLogger(__name__)
Log = Callable[[str, str, str, Optional[str]], None]

TAVILY = "tavily_search"
CLEARBIT = "clearbit_autocomplete"

# Sites that describe a company without being the company.
DIRECTORY_DOMAINS = {
    "linkedin.com", "facebook.com", "instagram.com", "twitter.com", "x.com", "youtube.com", "justdial.com",
    "indiamart.com", "tradeindia.com", "sulekha.com", "zaubacorp.com", "tofler.in", "thecompanycheck.com",
    "falconebiz.com", "crunchbase.com", "glassdoor.com", "glassdoor.co.in", "ambitionbox.com", "naukri.com",
    "indeed.com", "wikipedia.org", "bloomberg.com", "zoominfo.com", "dnb.com", "apollo.io", "rocketreach.co",
    "owler.com", "google.com", "yelp.com", "clutch.co", "goodfirms.co", "g2.com", "trustpilot.com", "quora.com",
    "reddit.com", "medium.com", "github.com", "freelancer.com", "upwork.com", "fiverr.com", "remotive.com",
    "jobicy.com", "ycombinator.com", "indiatimes.com", "business-standard.com", "moneycontrol.com",
    "instafinancials.com", "opencorporates.com", "mca.gov.in", "blogspot.com", "wordpress.com", "wixsite.com",
    "wellfound.com", "angel.co", "pitchbook.com", "tracxn.com", "mapquest.com", "foursquare.com", "exportersindia.com",
    "yellowpages.in", "asklaila.com", "grotal.com", "craft.co", "comparably.com", "signalhire.com", "lusha.com",
    "contactout.com", "leadiq.com", "ted.europa.eu", "contractsfinder.service.gov.uk", "sam.gov",
}
LEGAL_WORDS = re.compile(r"\b(private|pvt|limited|ltd|llp|llc|inc|incorporated|corp|corporation|co|company|plc|"
                         r"gmbh|opc|the)\b\.?")
GENERIC_NAMES = {"freelancer", "selfemployed", "confidential", "stealthstartup", "stealth", "na", "none", "unknown",
                 "private", "individual", "client", "company", "mycompany", "startup", "anonymous", "various"}


@dataclass
class Identity:
    company_name: str = ""
    website: str = ""
    prospect_name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    country: str = ""
    website_from_user: bool = False

    @property
    def india(self) -> bool:
        where = f"{self.country} {self.location}".lower()
        return "india" in where or self.phone.startswith("+91") or not self.country.strip()


@dataclass
class Candidate:
    url: str
    domain: str
    via: list[str]
    title: str = ""
    score: float = 0.0
    reasons: list[str] = field(default_factory=list)
    contact_match: bool = False
    error: str = ""

    def to_json(self) -> dict[str, Any]:
        return {"url": self.url, "domain": self.domain, "via": self.via, "title": self.title,
                "score": round(self.score, 1), "reasons": self.reasons, "error": self.error}


@dataclass
class WebsiteChoice:
    # found | ambiguous | uncertain | not_found | unconfigured | insufficient | blocked
    status: str
    url: str = ""
    source: str = ""  # lead | user | email_domain | web_search | company_directory
    candidates: list[Candidate] = field(default_factory=list)
    note: str = ""


def compact(name: str) -> str:
    text = LEGAL_WORDS.sub(" ", (name or "").lower().replace("&", " and "))
    return re.sub(r"[^a-z0-9]", "", text)


def name_tokens(name: str) -> list[str]:
    text = LEGAL_WORDS.sub(" ", (name or "").lower().replace("&", " "))
    return [w for w in re.findall(r"[a-z0-9]+", text) if len(w) >= 3]


def clean_website(raw: str) -> str:
    """A typed website as the site's root URL ("acme.co.in/contact" -> "https://acme.co.in/").

    ValueError when it is not a web address at all. Whether the host is public is
    checked when it is fetched (services/safe_fetch.py), not here.
    """
    url = (raw or "").strip()
    if not url.lower().startswith(("http://", "https://")):
        url = "https://" + url
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in ("http", "https") or "." not in host or parsed.username or parsed.password or " " in host:
        raise ValueError("Enter the company's website address, for example acme.co.in.")
    return f"{parsed.scheme}://{parsed.netloc.lower()}/"


def is_directory(url_or_host: str) -> bool:
    host = (urlparse(url_or_host).hostname if "//" in url_or_host else url_or_host) or ""
    domain = safe_fetch.registrable_domain(host)
    return domain in DIRECTORY_DOMAINS or host.lower().removeprefix("www.") in DIRECTORY_DOMAINS


def identity_problem(identity: Identity) -> Optional[str]:
    """Why this lead cannot be searched for, or None when it can."""
    if identity.website and not is_directory(identity.website):
        return None
    if identity.email and "@" in identity.email and identity.email.split("@")[1] not in FREEMAIL:
        return None
    name = compact(identity.company_name)
    if len(name) >= 3 and name not in GENERIC_NAMES:
        return None
    if identity.website:
        return ("The only website on this lead is a directory or social profile, and there is no company "
                "name to search for.")
    return "This lead has no company name, company website or company email address to search with."


def score(identity: Identity, domain: str, title: str, site_names: list[str], text: str,
          values: list[str]) -> tuple[float, list[str], bool]:
    reasons: list[str] = []
    total = 0.0
    name = compact(identity.company_name)
    names = compact(" ".join([title, *site_names]))
    body = compact(text[:8000])
    if len(name) >= 3:
        if name in names:
            total += 3
            reasons.append("its title or site name is the company name")
        elif name in body:
            total += 2
            reasons.append("the company name appears on its homepage")
        elif name_tokens(identity.company_name) and all(t in body for t in name_tokens(identity.company_name)):
            total += 1
            reasons.append("every word of the company name appears on its homepage")
        label = domain.split(".")[0]
        words = name_tokens(identity.company_name)
        initials = "".join(w[0] for w in words) if len(words) >= 3 else ""
        if label == name or (len(label) >= 5 and (label in name or name in label)):
            total += 2
            reasons.append(f"the domain {domain} spells the company name")
        elif initials and label == initials:
            total += 1
            reasons.append(f"the domain {domain} is the company's initials")
    lowered = text.lower()
    places = [p.strip().lower() for p in re.split(r"[,/|]", identity.location or "") if len(p.strip()) >= 4]
    if any(p in lowered for p in places):
        total += 1
        reasons.append("the lead's location appears on the site")
    if identity.india and (domain.endswith(".in") or "india" in lowered):
        total += 0.5
        reasons.append("an Indian site")
    digits = re.sub(r"\D", "", text)
    known_phone = re.sub(r"\D", "", identity.phone or "")[-10:]
    contact = False
    if len(known_phone) == 10 and (known_phone in digits or any(v.endswith(known_phone) for v in values)):
        contact = True
    if identity.email and (identity.email.lower() in lowered or identity.email.lower() in values):
        contact = True
    if contact:
        total += 3
        reasons.append("a phone or email this lead already has appears on the site")
    return total, reasons, contact


async def _clearbit(name: str, log: Log) -> list[Candidate]:
    key = f"clearbit:{compact(name)}"
    data = await enrichment_cache.get(key)
    if data is None:
        try:
            async with httpx.AsyncClient(timeout=8.0, trust_env=False) as client:
                resp = await client.get("https://autocomplete.clearbit.com/v1/companies/suggest", params={"query": name})
            if resp.status_code != 200:
                log(CLEARBIT, "error", f"Company autocomplete unavailable (HTTP {resp.status_code}).", None)
                return []
            data = {"items": [i for i in resp.json() if isinstance(i, dict)][:10]}
            await enrichment_cache.put(key, data, timedelta(days=7))
        except (httpx.HTTPError, ValueError) as exc:
            log(CLEARBIT, "error", f"Company autocomplete unavailable ({type(exc).__name__}).", None)
            return []
    target = compact(name)
    found = [Candidate(url=f"https://{i['domain']}/", domain=safe_fetch.registrable_domain(i["domain"]), via=[CLEARBIT],
                       title=i.get("name") or "")
             for i in data.get("items") or [] if i.get("domain") and compact(i.get("name") or "") == target]
    log(CLEARBIT, "found" if found else "none",
        f"Exact-name matches for “{name}”: {', '.join(c.domain for c in found) or 'none'}.", None)
    return found[:3]


def search_query(identity: Identity) -> str:
    where = (identity.location or "").split(",")[0].strip()
    query = f"\"{identity.company_name.strip()}\" {where} official website".replace("  ", " ")
    if identity.india and "india" not in query.lower():
        query += " India"
    return query


async def _tavily(identity: Identity, log: Log) -> list[Candidate]:
    query = search_query(identity)
    key = f"tavily:{query.lower()}"
    data = await enrichment_cache.get(key)
    if data is None:
        try:
            async with httpx.AsyncClient(timeout=15.0, trust_env=False) as client:
                resp = await client.post("https://api.tavily.com/search", json={
                    "api_key": settings.tavily_api_key, "query": query, "search_depth": "basic",
                    "topic": "general", "max_results": 8})
            if resp.status_code != 200:
                note = "quota exhausted" if resp.status_code in (429, 432, 433) else f"HTTP {resp.status_code}"
                log(TAVILY, "quota" if resp.status_code in (429, 432, 433) else "error",
                    f"Web search failed ({note}).", None)
                return []
            data = {"results": [{"url": r.get("url", ""), "title": r.get("title", "")}
                                for r in resp.json().get("results", []) if isinstance(r, dict)]}
            await enrichment_cache.put(key, data, timedelta(days=7))
        except (httpx.HTTPError, ValueError) as exc:
            log(TAVILY, "error", f"Web search failed ({type(exc).__name__}).", None)
            return []
    found: dict[str, Candidate] = {}
    skipped = 0
    for r in data.get("results") or []:
        url = r.get("url") or ""
        host = urlparse(url).hostname or ""
        if not host or is_directory(url):
            skipped += 1
            continue
        domain = safe_fetch.registrable_domain(host)
        if domain not in found:
            found[domain] = Candidate(url=f"{urlparse(url).scheme}://{host}/", domain=domain, via=[TAVILY],
                                      title=r.get("title") or "")
    log(TAVILY, "found" if found else "none",
        f"Searched “{query}”: {len(found)} candidate site(s)" + (f", {skipped} directory/social result(s) ignored"
                                                              if skipped else "") + ".", None)
    return list(found.values())[:4]


async def _check(identity: Identity, candidate: Candidate, client: httpx.AsyncClient,
                 robots: safe_fetch.Robots) -> Candidate:
    """Read the candidate's homepage and score how well it fits the lead."""
    try:
        allowed, why = await robots.allowed(candidate.url)
        if not allowed:
            candidate.error = why
            return candidate
        page = await safe_fetch.fetch(client, candidate.url)
        domain = safe_fetch.registrable_domain(page.url)
        read = read_page(page.text, page.url, is_home=True, site_domain=domain)
        candidate.url, candidate.domain = page.url, domain
        candidate.title = read.title or candidate.title
        candidate.score, candidate.reasons, candidate.contact_match = score(
            identity, domain, read.title, read.site_names, read.text, [f.value for f in read.findings])
    except safe_fetch.FetchProblem as exc:
        candidate.error = str(exc)
    return candidate


def _email_domain(identity: Identity) -> Optional[str]:
    if identity.email and "@" in identity.email:
        domain = identity.email.split("@", 1)[1].lower()
        if domain not in FREEMAIL and not is_directory(domain):
            return domain
    return None


async def find(identity: Identity, log: Log) -> WebsiteChoice:
    problem = identity_problem(identity)
    if problem:
        return WebsiteChoice("insufficient", note=problem)
    if identity.website:
        if not is_directory(identity.website):
            source = "user" if identity.website_from_user else "lead"
            log("website", "found", f"Using the company website already on this lead: {identity.website}",
                identity.website)
            return WebsiteChoice("found", url=identity.website, source=source)
        log("website", "skipped", f"{identity.website} is a directory or social profile, not the company's own site.",
            identity.website)
    domain = _email_domain(identity)
    if domain:
        log("website", "found", f"Using {domain}, the domain of this lead's company email address.", f"https://{domain}/")
        return WebsiteChoice("found", url=f"https://{domain}/", source="email_domain")

    proposals: list[Candidate] = []
    lookups = [_clearbit(identity.company_name, log)]
    if settings.tavily_api_key:
        lookups.append(_tavily(identity, log))
    else:
        log(TAVILY, "skipped", "Web search is not configured (TAVILY_API_KEY), so only the company directory was asked.",
            None)
    for batch in await asyncio.gather(*lookups):
        for candidate in batch:
            same = next((c for c in proposals if c.domain == candidate.domain), None)
            if same:
                same.via = sorted(set(same.via + candidate.via))
            else:
                proposals.append(candidate)
    if not proposals:
        status = "not_found" if settings.tavily_api_key else "unconfigured"
        return WebsiteChoice(status, note="No candidate website was found for this company name.")

    async with safe_fetch.new_client() as client:
        robots = safe_fetch.Robots(client)
        checked = await asyncio.gather(*(_check(identity, c, client, robots) for c in proposals[:5]))
    for c in checked:
        if c.error:
            log("website", "error", f"Could not check {c.domain}: {c.error}", c.url)
        else:
            log("website", "found" if c.score >= 3 else "none",
                f"{c.domain} scored {c.score:g}: " + ("; ".join(c.reasons) or "nothing ties it to this company"), c.url)
    readable = sorted((c for c in checked if not c.error), key=lambda c: c.score, reverse=True)
    strong = [c for c in readable if c.score >= 5 or (c.contact_match and c.score >= 4)]
    plausible = [c for c in readable if c.score >= 3]
    if strong and (len(strong) == 1 or strong[0].score - strong[1].score >= 2):
        best = strong[0]
        return WebsiteChoice("found", url=best.url, candidates=readable[:4],
                             source="web_search" if TAVILY in best.via else "company_directory")
    if len(strong) >= 2:
        return WebsiteChoice("ambiguous", candidates=plausible[:4],
                             note="Several sites match this company equally well.")
    if plausible:
        return WebsiteChoice("uncertain", candidates=plausible[:4],
                             note="A possible website was found, but not enough ties it to this company.")
    if not readable and any(c.error for c in checked):
        return WebsiteChoice("not_found", candidates=[c for c in checked][:4],
                             note="Candidate websites could not be read.")
    status = "not_found" if settings.tavily_api_key else "unconfigured"
    return WebsiteChoice(status, candidates=readable[:4], note="No candidate website matched this company.")
