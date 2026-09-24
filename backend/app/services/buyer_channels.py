"""
Where buyers post (journey step 3). The AI reads the business profile and picks the
sources this seller's buyers actually use, plus specific public websites for its
market — a Gujarat manufacturer's buyers post on GeM, not on the EU tender feed.
Discovery then searches there instead of a fixed list chosen by account type.
"""

import asyncio
import json
import logging
import re
from typing import Any, Optional

import httpx

from app.models.db_models import BusinessProfile, utcnow
from app.services.connectors import SOURCES, source_available
from app.services.gemini_service import gemini_service
from app.services.persona import analysis_context

logger = logging.getLogger(__name__)

MAX_SITES = 6
# Asked for a few more than are kept: some suggestions fail the existence check.
MAX_SITE_CANDIDATES = 8

# What each source carries, in words the model can match against a seller.
SOURCE_CONTENT = {
    "ted": "European Union public tenders (EU government bodies buying services and goods)",
    "ukcf": "UK government tenders (Contracts Finder)",
    "samgov": "US federal government contract opportunities",
    "freelancer": "Freelancer.com projects: small fixed-price and hourly jobs posted for bidding",
    "remotive": "remote job adverts, mostly software, data, marketing and support roles",
    "jobicy": "remote job adverts across tech and business roles",
    "hackernews": "Hacker News: startup founders and engineers, 'who is hiring' threads, asks for tools and contractors",
    "reddit": "Reddit communities: people asking for recommendations, help and vendors in every field",
    "social": "public LinkedIn and X posts: people announcing they need a partner, vendor, consultant or hire",
    "web": "open web search across forums, company sites and requirement boards",
    "x": "X / Twitter posts via the official API",
}

# Buyers never post their needs here; a model that suggests them is naming the seller's competitors.
BLOCKED_SITES = {
    "clutch.co", "goodfirms.co", "g2.com", "capterra.com", "justdial.com", "indiamart.com", "sulekha.com",
    "trustpilot.com", "glassdoor.com", "wikipedia.org", "youtube.com", "medium.com", "facebook.com",
    "instagram.com", "linkedin.com", "x.com", "twitter.com", "reddit.com", "freelancer.com",
    "news.ycombinator.com", "remotive.com", "jobicy.com",
}
_DOMAIN = re.compile(r"^(?=.{4,253}$)([a-z0-9-]{1,63}\.)+[a-z]{2,24}$")


def clean_domain(value: Any, own_site: str = "") -> Optional[str]:
    if not isinstance(value, str):
        return None
    d = re.sub(r"^[a-z]+://", "", value.strip().lower()).split("/")[0].split("?")[0]
    d = d.removeprefix("www.")
    if not _DOMAIN.match(d):
        return None
    if any(d == b or d.endswith(f".{b}") for b in BLOCKED_SITES):
        return None
    own = re.sub(r"^[a-z]+://", "", (own_site or "").lower()).split("/")[0].removeprefix("www.")
    if own and (d == own or d.endswith(f".{own}")):
        return None
    return d


def _services(profile: BusinessProfile) -> str:
    lines = [f"- {s.get('name', '')}: {s.get('description', '')}".rstrip(": ")
             for s in profile.services or [] if isinstance(s, dict)]
    return "\n".join(lines) or "(none listed)"


def catalogue() -> dict[str, str]:
    """The sources this server can actually search right now."""
    return {sid: text for sid, text in SOURCE_CONTENT.items() if sid in SOURCES and source_available(sid)}


def clean_plan(raw: Any, own_site: str = "") -> dict[str, Any]:
    raw = raw if isinstance(raw, dict) else {}
    usable = catalogue()
    sources, seen = [], set()
    for item in raw.get("sources") if isinstance(raw.get("sources"), list) else []:
        sid = (item.get("id") if isinstance(item, dict) else item) or ""
        sid = str(sid).strip().lower()
        if sid in usable and sid not in seen:
            seen.add(sid)
            sources.append({"id": sid, "reason": str((item.get("reason") if isinstance(item, dict) else "") or "").strip()})
    sites, seen = [], set()
    for item in raw.get("sites") if isinstance(raw.get("sites"), list) else []:
        domain = clean_domain(item.get("domain") if isinstance(item, dict) else item, own_site)
        if domain and domain not in seen:
            seen.add(domain)
            sites.append({"domain": domain, "reason": str((item.get("reason") if isinstance(item, dict) else "") or "").strip()})
    return {"sources": sources[:6], "sites": sites[:MAX_SITE_CANDIDATES], "plannedAt": utcnow().isoformat()}


async def _answers(client: httpx.AsyncClient, domain: str) -> bool:
    for url in (f"https://{domain}", f"https://www.{domain}"):
        try:
            await client.get(url)
            return True  # any HTTP answer, even 403 from a bot wall, means the site exists
        except httpx.HTTPError:
            continue
    return False


async def keep_real_sites(sites: list[dict[str, str]]) -> list[dict[str, str]]:
    """Drop suggested sites that do not exist. A model asked for niche portals will
    sometimes name a plausible domain that was never registered (measured: three of
    six for a Pune SharePoint consultancy), and searching it only wastes the run."""
    if not sites:
        return []
    async with httpx.AsyncClient(timeout=8.0, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as client:
        alive = await asyncio.gather(*(_answers(client, s["domain"]) for s in sites))
    dropped = [s["domain"] for s, ok in zip(sites, alive) if not ok]
    if dropped:
        logger.info("Dropped suggested buyer sites that did not answer: %s", ", ".join(dropped))
    return [s for s, ok in zip(sites, alive) if ok][:MAX_SITES]


async def plan_channels(profile: BusinessProfile, account_type: str = "business") -> dict[str, Any]:
    """Ask the AI where this seller's buyers post. Raises if the model call fails."""
    usable = catalogue()
    prompt = gemini_service.load_prompt("buyer_channels_prompt.txt").format(
        seller_context=analysis_context(account_type),
        company_name=profile.company_name or "(not given)",
        location=profile.location or "(not stated)",
        description=profile.description or "(none)",
        services=_services(profile),
        icp=json.dumps(profile.icp or {}),
        catalogue="\n".join(f"- {sid}: {text}" for sid, text in usable.items()) or "(none)",
    )
    plan = clean_plan(await gemini_service.generate_object(prompt), profile.website or "")
    plan["sites"] = await keep_real_sites(plan["sites"])
    return plan


async def refresh_channels(profile: BusinessProfile, account_type: str = "business") -> bool:
    """Plan channels and store them on the profile; a failure leaves the old plan in place."""
    if not gemini_service.is_configured():
        return False
    try:
        profile.buyer_channels = await plan_channels(profile, account_type)
        return True
    except Exception as e:  # discovery still works from the persona defaults
        logger.warning("Buyer channel planning failed for %s: %s", profile.tenant_id, e)
        return False


def planned_sources(profile: Optional[BusinessProfile]) -> list[str]:
    plan = (profile.buyer_channels if profile else None) or {}
    ids = [s.get("id") for s in plan.get("sources") or [] if isinstance(s, dict)]
    return [sid for sid in ids if sid in SOURCES and source_available(sid)]


def planned_sites(profile: Optional[BusinessProfile]) -> list[str]:
    plan = (profile.buyer_channels if profile else None) or {}
    return [s["domain"] for s in plan.get("sites") or [] if isinstance(s, dict) and s.get("domain")]
