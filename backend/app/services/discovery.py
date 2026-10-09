"""
Discovery pipeline (journey steps 3, 7, 8): search public sources with queries
derived from the business profile, let the LLM qualify each post against the
ICP, enrich leads from their public company website, and store them with full
source transparency.
"""

import asyncio
import json
import logging
import re
from datetime import datetime, timedelta
from typing import Any, Optional

import httpx
from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.activity import audit, notify, record_usage
from app.core.entitlements import remaining_lead_quota
from app.core.serializers import lead_out
from app.db import SessionLocal
from app.services import jobs
from app.services.delivery import queue
from app.models.db_models import BackgroundJob, BusinessProfile, DiscoveryRun, Lead, Tenant, utcnow
from app.services.buyer_channels import planned_sites, planned_sources, refresh_channels
from app.services.connectors import SOURCES, RawPost, source_available
from app.services.persona import qualify_intro, qualify_signals
from app.services.post_dates import resolve_dates
from app.services.gemini_service import ensure_str_list, gemini_service
from app.services.scoring import clamp, fit_label, freshness_score, weighted_total
from app.services.languages import resolve_language
from app.services.targeting import lead_on_target
from app.services.timezones import resolve_timezone
from app.services.web_fetch import FetchError, crawl_site, extract_contacts, normalize_url

logger = logging.getLogger(__name__)

# Wide enough that the free sources alone give the AI a full batch to judge: at 10 posts
# and 6 queries a run with the paid web search unavailable found 2 leads (9 Oct 2026).
POSTS_PER_QUERY = 20
MAX_KEYWORD_QUERIES = 10
MAX_PHRASE_QUERIES = 5
LLM_BATCH_SIZE = 8
# Posts sent to the AI per run, best-matching and newest first. Free LLM tiers allow a
# few thousand tokens a minute; sending every post that passed the keyword filter
# (134 in one measured run) failed most batches, and a failed batch drops its posts.
MAX_POSTS_TO_QUALIFY = 64
POST_CHARS_FOR_AI = 1200
# A failed batch waits for the provider's per-minute budget to refill, then retries.
BATCH_RETRY_WAITS = (20, 45)

# How old a post may be and still count as an opportunity. Freshness used to be only
# a scoring factor, and an unknown date scored half marks, so stale posts reached the
# list anyway. Somebody who asked for this last year is not a lead.
MAX_POST_AGE_DAYS = 30
# No single source may fill the page. Whichever source returns most volume otherwise
# becomes the whole result set regardless of how good the others are.
MAX_SHARE_PER_SOURCE = 0.4

# Which sources suit which kind of seller. A company selling a service wants
# organisations describing a need; an independent professional wants projects and
# contracts they can personally win, which is exactly what the freelance marketplaces
# and job boards carry (see services/persona.py). One shared list served neither well:
# it buried companies under bid requests and was the reason nearly every run came back
# as Freelancer.com.
BUSINESS_SOURCES = ["ted", "ukcf", "hackernews", "reddit", "social", "web"]
INDIVIDUAL_SOURCES = ["freelancer", "remotive", "jobicy", "hackernews", "reddit", "social", "web"]
# Without a web-search key a company is left with two regional tender feeds, which is
# not enough to fill a page. The marketplaces then stand in: a weaker fit for a
# company, but real posted requirements, and better than showing nothing.
BUSINESS_WITHOUT_SEARCH = BUSINESS_SOURCES + ["freelancer", "remotive"]
DEFAULT_SOURCES = BUSINESS_SOURCES


# Fewest sources a run searches. The AI may pick only one or two for a narrow
# seller; the persona defaults then widen it so a run is never a single feed.
MIN_SOURCES = 3


def persona_sources(account_type: Optional[str]) -> list[str]:
    from app.services.persona import is_individual

    if is_individual(account_type):
        return list(INDIVIDUAL_SOURCES)
    searchable = any(source_available(s) for s in ("social", "web", "reddit"))
    return list(BUSINESS_SOURCES if searchable else BUSINESS_WITHOUT_SEARCH)


def default_sources_for(account_type: Optional[str], profile: Optional[BusinessProfile] = None) -> list[str]:
    """Where to search when the user has not picked sources: the channels the AI chose
    for this business (journey step 3), else the defaults for the seller's persona."""
    chosen = planned_sources(profile)
    if planned_sites(profile) and source_available("sites"):
        chosen.append("sites")
    if not chosen:
        return persona_sources(account_type)
    for sid in persona_sources(account_type):
        if len(chosen) >= MIN_SOURCES:
            break
        if sid not in chosen and source_available(sid):
            chosen.append(sid)
    return chosen

# Words that match almost any post — useless as search terms or relevance evidence on their own.
GENERIC_TERMS = {
    "setup", "set up", "migration", "data migration", "compliance", "business process", "business processes",
    "app development", "application development", "custom applications", "development", "consulting", "consultancy",
    "services", "service", "support", "automation", "integration", "implementation", "software", "solutions",
    "management", "training", "design", "marketing", "strategy", "cloud", "data", "security", "it services",
    "web development", "website", "technology", "digital transformation", "optimization", "analytics", "microsoft",
    "governance", "maintenance", "outsourcing", "managed services", "project management", "it support",
}


# Role words stripped from a keyword to get the underlying skill ("React developer" -> "React").
ROLE_WORDS = {"developer", "developers", "engineer", "engineers", "consultant", "consultants", "expert", "experts",
              "specialist", "specialists", "freelancer", "freelance", "contractor", "programmer", "architect"}


def dedupe_key_for_url(url: str) -> str:
    return "url:" + re.sub(r"[?#].*$", "", url.strip().lower())[:280]


def _distinctive(terms: list[str]) -> list[str]:
    seen, out = set(), []
    for t in terms:
        key = t.strip().lower()
        if len(key) < 3 or key in GENERIC_TERMS or key in seen:
            continue
        seen.add(key)
        out.append(t.strip())
    return out


def build_queries(profile: BusinessProfile, criteria: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Returns (keyword queries for word-matching APIs, buyer-intent phrases for semantic web search)."""
    user = [k for k in ensure_str_list(criteria.get("keywords")) if k.strip()]
    if user:
        return user[:MAX_KEYWORD_QUERIES], user[:MAX_PHRASE_QUERIES]
    candidates = list((profile.icp or {}).get("keywords") or [])
    for service in profile.services or []:
        candidates.extend(service.get("keywords") or [])
    keywords = _distinctive(candidates)
    if not keywords:
        # A profile the AI could not fill in leaves no keywords. Fall back to what the
        # seller DOES, never to who they ARE: searching job boards for the seller's own
        # brand name returns their own listings and competitors, every one of which
        # qualification then rejects — a run that scans plenty and creates nothing.
        fallback = [s.get("name") or "" for s in profile.services or []]
        fallback += list((profile.icp or {}).get("target_industries") or [])
        keywords = _distinctive(fallback)
    # Short product/brand terms match job boards and tender search far better than long phrases.
    keywords.sort(key=lambda k: len(k.split()))
    keywords = keywords[:MAX_KEYWORD_QUERIES]
    phrases = list(profile.search_queries or [])[:MAX_PHRASE_QUERIES] or keywords[:MAX_PHRASE_QUERIES]
    return keywords, phrases


# Paid APIs that refuse because the account is out of credits or the key is wrong.
# Said once, in words, and the provider is not asked again in the same fetch: every
# further query would fail the same way and only delay the sources that work.
PROVIDER_NAMES = {"api.tavily.com": "Tavily", "api.x.com": "X API", "api.twitter.com": "X API", "api.sam.gov": "SAM.gov"}
# Some providers take the key in the query string (SAM.gov's api_key). A connector error
# is shown to the workspace on the run, so it must never carry a URL's parameters.
_SECRET_PARAM = re.compile(r"([?&](?:api_key|apikey|key|token|access_token|client_secret)=)[^&\s'\"]+", re.I)


def connector_error_text(exc: Exception) -> str:
    """What a failed connector request is shown as: the status and host, never the URL's query."""
    if isinstance(exc, httpx.HTTPStatusError):
        return f"HTTP {exc.response.status_code} from {exc.request.url.host}"
    return _SECRET_PARAM.sub(r"\1<hidden>", f"{type(exc).__name__}: {str(exc)[:120]}")
REFUSALS = {401: "API key rejected", 403: "API key not allowed", 402: "needs paid API credits",
            429: "rate limit or credits used up", 432: "search credits used up", 433: "search credits used up"}


def provider_refusal(exc: Exception) -> Optional[tuple[str, str]]:
    """(host, plain message) when a paid provider turned the request down for its account."""
    if not isinstance(exc, httpx.HTTPStatusError):
        return None
    host, code = exc.request.url.host, exc.response.status_code
    if host not in PROVIDER_NAMES or code not in REFUSALS:
        return None
    return host, f"{PROVIDER_NAMES[host]}: {REFUSALS[code]} (HTTP {code})"


async def fetch_posts(sources: list[str], keywords: list[str], phrases: list[str],
                      sites: Optional[list[str]] = None) -> tuple[list[RawPost], dict[str, dict[str, Any]]]:
    sources = [s for s in sources if sites or not SOURCES[s].get("needs_sites")]
    stats: dict[str, dict[str, Any]] = {s: {"fetched": 0, "errors": []} for s in sources}
    sem = asyncio.Semaphore(6)
    refused: dict[str, str] = {}  # provider host -> why it said no
    host_of: dict[str, str] = {}  # source -> the provider host it was refused by

    async with httpx.AsyncClient(timeout=25.0, follow_redirects=True, headers={"User-Agent": "AISalesAgent/1.0"}) as client:
        async def run(source: str, query: str) -> list[RawPost]:
            async with sem:
                if host_of.get(source) in refused:
                    return []
                try:
                    if SOURCES[source].get("needs_sites"):
                        posts = await SOURCES[source]["fn"](client, query, POSTS_PER_QUERY, domains=sites)
                    else:
                        posts = await SOURCES[source]["fn"](client, query, POSTS_PER_QUERY)
                    for post in posts:
                        post.extra = {**post.extra, "source_id": source}
                    stats[source]["fetched"] += len(posts)
                    return posts
                except Exception as e:  # one failing source must never kill the run
                    logger.warning("Connector %s failed for %r: %s", source, query, connector_error_text(e))
                    refusal = provider_refusal(e)
                    if refusal:
                        refused[refusal[0]], host_of[source] = refusal[1], refusal[0]
                    msg = refusal[1] if refusal else connector_error_text(e)
                    if msg not in stats[source]["errors"]:
                        stats[source]["errors"].append(msg)
                    return []

        jobs = [run(s, q) for s in sources for q in (phrases if SOURCES[s].get("style") == "phrase" else keywords)]
        results = await asyncio.gather(*jobs)

    seen, posts = set(), []
    for batch in results:
        for p in batch:
            key = dedupe_key_for_url(p.url) if p.url else None
            if key and key not in seen and (p.text or p.title):
                seen.add(key)
                posts.append(p)
    return posts, stats


def relevance_terms(profile: BusinessProfile, criteria: dict[str, Any], keywords: list[str]) -> list[str]:
    terms = list(keywords)
    for s in profile.services or []:
        terms.extend(s.get("keywords") or [])
    terms.extend((profile.icp or {}).get("keywords") or [])
    terms.extend(ensure_str_list(criteria.get("keywords")))
    # A post that says "React" is evidence for "React developer": also match the skill without the role word.
    terms.extend(" ".join(w for w in t.split() if w.lower() not in ROLE_WORDS) for t in list(terms))
    return sorted({t.lower() for t in _distinctive(terms)})


# Sources that limit recency in the request itself. Tavily is asked for the last
# month (time_range) but often reports no published date, so an absent date from
# these means the provider did not give one, not that the post is old.
RECENT_BY_QUERY = {"social", "web", "reddit", "sites"}


def drop_stale(posts: list[RawPost], max_age_days: int = MAX_POST_AGE_DAYS) -> list[RawPost]:
    """Keep only posts that are recent, or that came from a search already limited to
    the same window. A requirement posted two years ago is not an opportunity, and a
    post that will not say when it was written must not be presented as fresh."""
    cutoff = utcnow() - timedelta(days=max_age_days)
    kept = []
    for post in posts:
        if post.posted_at:
            if post.posted_at >= cutoff:
                kept.append(post)
        elif post.extra.get("source_id") in RECENT_BY_QUERY:
            kept.append(post)
    return kept


def cap_per_source(leads: list[Lead], target: int) -> list[Lead]:
    """Stop one source filling the page.

    Leads arrive best-first, so taking them in order and skipping a source once it has
    had its share keeps the strongest few of each rather than the strongest overall —
    which is what made every run look like one website.
    """
    cap = max(2, round(max(target, 1) * MAX_SHARE_PER_SOURCE))
    counts: dict[str, int] = {}
    kept = []
    for lead in leads:
        key = lead.source_platform or "unknown"
        if counts.get(key, 0) >= cap:
            continue
        counts[key] = counts.get(key, 0) + 1
        kept.append(lead)
    return kept


# A post written by somebody with a need, and a page written by somebody selling.
# Open web search for "SharePoint migration partner" returns mostly the latter:
# vendor pages mention every keyword, so ranking on keywords alone put them first
# and the AI's budget went on rejecting them (24 of 24 in one measured run).
NEED_VOICE = re.compile(
    r"\b(looking for|we need|i need|need (a|an|some|help|someone)|seeking|hiring|anyone (know|recommend|used|tried)"
    r"|any recommendations|can (anyone|someone) recommend|request for (proposal|quotation|information)|rfp|rfq|rfi"
    r"|tender|invitation to bid|help (me|us)|struggling|stuck|how (do|can|should) (i|we)|advice (on|for|needed))\b")
VENDOR_VOICE = re.compile(
    r"(our (services|team of|experts|consultants|clients|portfolio)|we offer|we provide|we specialise|we specialize"
    r"|why choose us|contact us today|get a (free )?quote|book a (free )?(demo|consultation|call)|trusted by \d"
    r"|years of experience in)")
# Sources whose posts are written by the person with the need.
AUTHORED_SOURCES = {"social", "reddit", "hackernews", "freelancer", "remotive", "jobicy", "ted", "ukcf", "samgov", "x"}


def _intent_rank(post: RawPost, hits: int) -> tuple[int, float]:
    text = f"{post.title} {post.text}".lower()
    need, vendor = bool(NEED_VOICE.search(text)), len(VENDOR_VOICE.findall(text))
    score = min(hits, 3) + (3 if need else 0) - (3 if vendor and not need else 0)
    score += 2 if post.extra.get("source_id") in AUTHORED_SOURCES else 0
    return score, post.posted_at.timestamp() if post.posted_at else 0.0


def is_vendor_page(post: RawPost) -> bool:
    text = f"{post.title} {post.text}".lower()
    return len(VENDOR_VOICE.findall(text)) >= 2 and not NEED_VOICE.search(text)


# Undated candidates whose date is looked up at the source before they become leads.
MAX_DATE_LOOKUPS = 40


async def date_undated(leads: list[Lead], max_age_days: int, weights: Optional[dict] = None) -> tuple[list[Lead], int]:
    """Find when undated candidates were posted, drop the stale ones, and score the
    rest on their real age. Returns (kept, dropped). A lead whose source states no
    date is kept as undated, as before."""
    undated = [lead for lead in leads if not lead.source_posted_at and lead.source_url][:MAX_DATE_LOOKUPS]
    if not undated:
        return leads, 0
    dates = await resolve_dates([lead.source_url for lead in undated])
    cutoff = utcnow() - timedelta(days=max_age_days)
    kept = []
    for lead in leads:
        posted = None if lead.source_posted_at else dates.get(lead.source_url)
        if posted:
            if posted < cutoff:
                continue
            lead.source_posted_at = posted
            lead.field_sources = {**(lead.field_sources or {}), "source_posted_at": "source_page"}
            lead.fit_freshness = freshness_score(posted)
            lead.fit_total = weighted_total(lead.fit_intent, lead.fit_icp, lead.fit_urgency, lead.fit_freshness, weights)
            lead.fit_label = fit_label(lead.fit_total)
        kept.append(lead)
    return kept, len(leads) - len(kept)


def keyword_prefilter(posts: list[RawPost], terms: list[str]) -> list[RawPost]:
    """Cheap precision boost before the LLM: keep posts that mention at least one
    distinctive offering term and do not read as a vendor's own marketing, with
    posts in a buyer's voice from authored sources first, then the newest."""
    patterns = [re.compile(rf"(?<![a-z0-9]){re.escape(t)}(?![a-z0-9])") for t in terms]
    scored = []
    for p in posts:
        if is_vendor_page(p):
            continue
        text = f"{p.title} {p.text}".lower()
        hits = sum(1 for pt in patterns if pt.search(text)) if patterns else 1
        if hits:
            scored.append((_intent_rank(p, hits), p))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [p for _, p in scored]


def _format_posts(posts: list[RawPost]) -> str:
    lines = []
    for i, p in enumerate(posts):
        header = f"[{i}] {p.platform} | {p.posted_at.date() if p.posted_at else 'date unknown'} | {p.url}"
        if p.company:
            header += f" | company: {p.company}"
        if p.location:
            header += f" | location: {p.location}"
        lines.append(f"{header}\nTITLE: {p.title}\nTEXT: {p.text[:POST_CHARS_FOR_AI]}")
    return "\n\n".join(lines)


async def qualify_posts(profile: BusinessProfile, criteria: dict[str, Any], posts: list[RawPost],
                        account_type: str = "business", failures: Optional[list[str]] = None) -> list[tuple[RawPost, dict]]:
    template = gemini_service.load_prompt("lead_extraction_prompt.txt")
    services = "; ".join(f"{s.get('name')}: {s.get('description', '')}" for s in profile.services or []) or profile.description
    qualified: list[tuple[RawPost, dict]] = []

    async def run_batch(batch: list[RawPost]):
        prompt = template.format(
            qualify_intro=qualify_intro(account_type),
            qualify_signals=qualify_signals(account_type),
            company_name=profile.company_name,
            services=services,
            value_props="; ".join(profile.value_propositions or []),
            icp=json.dumps(profile.icp or {}),
            industries=", ".join(ensure_str_list(criteria.get("industries"))) or "any",
            locations=", ".join(ensure_str_list(criteria.get("locations"))) or "global",
            keywords=", ".join(ensure_str_list(criteria.get("keywords"))) or "from profile",
            posts=_format_posts(batch),
        )
        raw = None
        for wait in (*BATCH_RETRY_WAITS, None):
            try:
                raw = await gemini_service.generate_json(prompt)
                break
            except Exception as e:
                if wait is None:
                    logger.warning("Lead qualification batch failed: %s", e)
                    if failures is not None:
                        failures.append(f"{len(batch)} posts not checked: {type(e).__name__}: {str(e)[:100]}")
                    return []
                logger.info("Lead qualification batch failed (%s); retrying in %ss", e, wait)
                await asyncio.sleep(wait)
        results = raw.get("results") if isinstance(raw, dict) else raw
        out = []
        for r in results if isinstance(results, list) else []:
            if not isinstance(r, dict) or not r.get("relevant"):
                continue
            idx = r.get("index")
            if isinstance(idx, int) and 0 <= idx < len(batch):
                out.append((batch[idx], r))
        return out

    batches = [posts[i:i + LLM_BATCH_SIZE] for i in range(0, len(posts), LLM_BATCH_SIZE)]
    sem = asyncio.Semaphore(3)

    async def guarded(b):
        async with sem:
            return await run_batch(b)

    for chunk in await asyncio.gather(*(guarded(b) for b in batches)):
        qualified.extend(chunk)
    return qualified


def _explicit(value: Any, text: str) -> Optional[str]:
    """Keep an extracted contact value only if it literally appears in the source text."""
    if not value or not isinstance(value, str):
        return None
    v = value.strip()
    return v if v and v.lower() in text.lower() else None


_FIRST_PERSON = re.compile(r"\b(i|i'm|im|me|my|we|we're|our|us|am|you|your)\b", re.I)


def plausible_job_title(value: Optional[str]) -> Optional[str]:
    """A job title is a short role ("CTO", "Head of IT"), not a sentence from the post.
    The model sometimes copies a line of the post into this field ("I am done with
    this ..."), which then shows on the lead and in the CRM as the person's title."""
    if not value:
        return None
    v = value.strip()
    if len(v) > 60 or len(v.split()) > 7 or _FIRST_PERSON.search(v) or v.endswith(("!", "?", ".")):
        return None
    return v


def build_lead(tenant_id: str, run_id: str, post: RawPost, r: dict, weights: Optional[dict] = None) -> Lead:
    source_text = f"{post.title}\n{post.text}\n{post.company or ''}\n{post.location or ''}"
    intent, icp, urgency = clamp(r.get("buying_intent")), clamp(r.get("icp_match")), clamp(r.get("urgency"))
    freshness = freshness_score(post.posted_at)
    total = weighted_total(intent, icp, urgency, freshness, weights)

    field_sources: dict[str, str] = {}
    values: dict[str, Optional[str]] = {}
    for key in ("prospect_name", "company_name", "company_website", "email", "phone", "location", "country", "title"):
        val = _explicit(r.get(key), source_text)
        if key == "company_name" and not val and post.company:
            val = post.company
        if key == "location" and not val and post.location:
            val = post.location
        if key == "title":
            val = plausible_job_title(val)
        values[key] = val
        if val:
            field_sources[key] = "source_post"

    snippets = [s for s in ensure_str_list(r.get("evidence_snippets")) if s.lower()[:40] in source_text.lower()][:3]
    tz = resolve_timezone(r.get("timezone"), values["country"], values["location"], values["phone"])
    if tz:
        field_sources["timezone"] = "inferred_from_location"
    lang = resolve_language(values["country"], values["location"], values["phone"])
    if lang:
        field_sources["preferred_language"] = "inferred_from_location"

    return Lead(
        tenant_id=tenant_id,
        origin="discovered",
        discovery_run_id=run_id,
        dedupe_key=dedupe_key_for_url(post.url),
        prospect_name=values["prospect_name"] or (post.author if post.extra.get("kind") == "social" else None),
        title=values["title"],
        company_name=values["company_name"],
        company_website=normalize_url(values["company_website"]) if values["company_website"] else None,
        company_industry=(r.get("company_industry") or None),
        company_size=(r.get("company_size") or None),
        location=values["location"],
        country=values["country"],
        timezone=tz,
        preferred_language=lang,
        email=values["email"],
        phone=values["phone"],
        source_platform=post.platform,
        source_url=post.url,
        source_posted_at=post.posted_at,
        requirement_title=(r.get("requirement_title") or post.title or "")[:490],
        requirement_text=post.text[:4000] or post.title,
        evidence_snippets=snippets,
        field_sources=field_sources,
        fit_intent=intent,
        fit_icp=icp,
        fit_urgency=urgency,
        fit_freshness=freshness,
        fit_total=total,
        fit_label=fit_label(total),
        fit_reasoning=(r.get("reasoning") or "").strip(),
        data_confidence=r.get("data_confidence") if r.get("data_confidence") in ("high", "medium", "low") else "medium",
    )


_COMPANY_SUFFIXES = re.compile(r"\b(ltd|limited|inc|llc|plc|gmbh|pvt|private|corp|corporation|co|company|llp|sa|ag|bv)\b\.?")


def _norm_company(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", _COMPANY_SUFFIXES.sub("", name.lower()))


async def lookup_company_domain(name: str, strict: bool = False) -> Optional[str]:
    """Resolve a company's public website from its name (exact name matches only, to avoid wrong companies)."""
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get("https://autocomplete.clearbit.com/v1/companies/suggest", params={"query": name})
        if resp.status_code != 200:
            if strict:
                raise FetchError("Company website lookup unavailable")
            return None
        target = _norm_company(name)
        for item in resp.json():
            if target and _norm_company(item.get("name") or "") == target and item.get("domain"):
                return item["domain"]
    except (httpx.HTTPError, ValueError):
        if strict:
            raise FetchError("Company website lookup unavailable")
        return None
    return None


async def enrich_lead(lead: Lead, strict: bool = False) -> bool:
    """Public-website enrichment: find the company site, then add published emails/phones with provenance."""
    if not lead.company_website and lead.company_name:
        domain = await lookup_company_domain(lead.company_name, strict=strict)
        if domain:
            lead.company_website = f"https://{domain}"
            lead.field_sources = {**(lead.field_sources or {}), "company_website": "company_directory_lookup"}
    if not lead.company_website:
        return False
    try:
        crawl = await crawl_site(lead.company_website, max_pages=3, max_chars=15000, include_page_text=True)
    except FetchError:
        if strict:
            raise
        return False
    if not crawl["pages"]:
        if strict and crawl.get("errors"):
            raise FetchError("Could not read the public company website")
        return False
    sources = dict(lead.field_sources or {})
    for page in crawl["pages"]:
        contacts = extract_contacts(page.get("text", ""))
        if not lead.email and contacts["emails"]:
            lead.email = contacts["emails"][0]
            sources["email"] = f"company_website:{page['url']}"
        if not lead.phone and contacts["phones"]:
            lead.phone = contacts["phones"][0]
            sources["phone"] = f"company_website:{page['url']}"
    lead.field_sources = sources
    lead.enriched_at = utcnow()
    if not lead.timezone:
        lead.timezone = resolve_timezone(None, lead.country, lead.location, lead.phone)
    return True

# ── Running a discovery in bounded chunks ────────────────────────────────────
#
# A full sweep fetches from every source and then puts every surviving post
# through a model. That takes minutes, which is fine on a host that lets a task
# run to completion and impossible on one that stops the process at a fixed
# deadline.
#
# So a run is executed a piece at a time. Each invocation claims the run with a
# lease, does one bounded chunk, writes what it achieved to the run row, and
# leaves. What is carried between chunks is the work in progress itself —
# `staged` holds the fetched posts and then the qualified ones — so nothing has
# to be fetched or judged twice.
#
# The outcome is the same as running it in one go: the same posts are fetched,
# the same ones qualified, the same leads created. Only the number of processes
# that touch it changes.

# How much one invocation may take on. Sized so a chunk finishes well inside a
# serverless deadline even when a source is slow or a model batch retries.
CHUNK_SOURCES = 2
# Two model batches per chunk, qualified side by side (qualify_posts runs up to
# three at once): the same posts in the same batches of eight, in half the chunks.
# Kept small because with BATCH_RETRY_WAITS a failing batch can take over a
# minute, and a chunk must finish well inside its lease and a host's deadline.
CHUNK_QUALIFY_POSTS = LLM_BATCH_SIZE * 2
# Long enough for a chunk, short enough that a killed worker's run is picked up
# again quickly rather than looking alive for a quarter of an hour.
RUN_LEASE_SECONDS = 240
# A run that has been claimed this many times without finishing is not making
# progress; failing it is better than occupying the tenant's slot forever.
MAX_RUN_ATTEMPTS = 25
# A stopped run is normally picked up within a lease and a tick. One stuck far longer
# (left over from before stuck runs were requeued) would qualify posts staged long
# ago, so it is ended instead of carried on; that still frees the workspace.
STALE_RUN_HOURS = 2

PHASE_FETCHING = "fetching"
PHASE_QUALIFYING = "qualifying"
PHASE_FINALISING = "finalising"


def _post_to_json(post: RawPost) -> dict[str, Any]:
    """A RawPost as plain JSON, so it can wait in the database between chunks."""
    return {
        "platform": post.platform, "url": post.url, "title": post.title, "text": post.text,
        "author": post.author, "company": post.company, "location": post.location,
        "posted_at": post.posted_at.isoformat() if post.posted_at else None,
        "extra": post.extra or {},
    }


def _post_from_json(data: dict[str, Any]) -> RawPost:
    posted = data.get("posted_at")
    parsed = None
    if isinstance(posted, str) and posted:
        try:
            parsed = datetime.fromisoformat(posted)
        except ValueError:
            parsed = None
    return RawPost(
        platform=str(data.get("platform") or ""), url=str(data.get("url") or ""),
        title=str(data.get("title") or ""), text=str(data.get("text") or ""),
        author=data.get("author"), company=data.get("company"), location=data.get("location"),
        posted_at=parsed, extra=dict(data.get("extra") or {}),
    )


async def claim_run(db: AsyncSession, run_id: str) -> Optional[DiscoveryRun]:
    """Take the run's lease, or return None if another worker holds it.

    The UPDATE is what decides the winner, so two workers that read the same row
    at the same moment cannot both proceed.
    """
    now = utcnow()
    taken = await db.execute(update(DiscoveryRun).where(
        DiscoveryRun.id == run_id,
        DiscoveryRun.status == "running",
        or_(DiscoveryRun.lease_until.is_(None), DiscoveryRun.lease_until <= now),
    ).values(lease_until=now + timedelta(seconds=RUN_LEASE_SECONDS),
             attempts=DiscoveryRun.attempts + 1))
    await db.commit()
    if taken.rowcount != 1:
        return None
    run = await db.get(DiscoveryRun, run_id)
    if run is not None:
        await db.refresh(run)
    return run


async def reclaim_stuck_runs(db: AsyncSession) -> int:
    """Free runs whose worker died, and fail the ones that never get anywhere.

    Without this a run sits at "running" forever: the tenant's next scheduled
    discovery is skipped because one is apparently already in flight, and the
    workspace sees a spinner that never resolves.

    A freed run also gets its job back when it has none pending. A run started
    from the screen is advanced by a task in the process that started it; the job
    worker, finding the run leased by that task, closes its own row. When that
    process stops (a deploy, a crash), nothing was left to carry the run on, and
    every new run was refused as "already in progress" (seen 9 Oct 2026).
    """
    now = utcnow()
    stuck = (await db.execute(select(DiscoveryRun).where(
        DiscoveryRun.status == "running",
        or_(DiscoveryRun.lease_until.is_(None), DiscoveryRun.lease_until <= now),
    ))).scalars().all()
    if not stuck:
        return 0
    queued = set((await db.execute(select(BackgroundJob.key).where(
        BackgroundJob.kind == "discovery_run", BackgroundJob.status == "pending",
        BackgroundJob.key.in_([run.id for run in stuck])))).scalars())

    reclaimed = 0
    for run in stuck:
        if run.lease_until is None and run.id in queued:
            continue  # not started yet, or between chunks: its job will claim it
        if run.attempts >= MAX_RUN_ATTEMPTS:
            run.status = "failed"
            run.error = (f"Stopped after {run.attempts} attempts without finishing "
                         f"(last phase: {run.phase})")
            run.finished_at = now
            run.lease_until = None
            logger.warning("Discovery run %s failed after %s attempts", run.id, run.attempts)
            continue
        if run.id not in queued and run.started_at and run.started_at < now - timedelta(hours=STALE_RUN_HOURS):
            run.status = "failed"
            run.error = "Interrupted when the server restarted, too long ago to carry on. Start a new run."
            run.finished_at = now
            run.lease_until = None
            logger.warning("Discovery run %s was interrupted and is too old to resume", run.id)
            continue
        # The lease is simply dropped: whatever the dead worker had written is
        # already in `staged`, so the next chunk carries on from there.
        run.lease_until = None
        if run.id not in queued:
            await jobs.revive(db, "discovery_run", run.id, payload={"runId": run.id}, tenant_id=run.tenant_id)
        reclaimed += 1
    await db.commit()
    return reclaimed


async def advance_run(run_id: str) -> bool:
    """Do one chunk of a run. Returns True when there is more still to do.

    Never raises for an ordinary failure: the run is marked failed and the
    caller is told there is nothing more to do, exactly as a whole-run failure
    behaved before.
    """
    async with SessionLocal() as db:
        run = await claim_run(db, run_id)
        if run is None:
            return False  # finished, failed, or held by another worker
        tenant = await db.get(Tenant, run.tenant_id)
        profile = (await db.execute(select(BusinessProfile).where(
            BusinessProfile.tenant_id == run.tenant_id))).scalar_one_or_none()
        if tenant is None or profile is None:
            run.status, run.error = "failed", "The workspace or its profile no longer exists"
            run.finished_at, run.lease_until = utcnow(), None
            await db.commit()
            return False

        try:
            if run.phase == PHASE_FETCHING:
                more = await _chunk_fetch(db, run, tenant, profile)
            elif run.phase == PHASE_QUALIFYING:
                more = await _chunk_qualify(db, run, tenant, profile)
            else:
                more = await _chunk_finalise(db, run, tenant, profile)
            run.lease_until = None
            await db.commit()
            if run.status == "completed":
                from app.services import enrichment
                enrichment.run_soon()  # start contact discovery for the new leads now
            return more
        except Exception as e:
            logger.exception("Discovery run %s failed during %s", run_id, run.phase)
            await db.rollback()
            run = await db.get(DiscoveryRun, run_id)
            if run is not None and run.status == "running":
                run.status = "failed"
                run.error = f"{type(e).__name__}: {str(e)[:300]}"
                run.finished_at, run.lease_until = utcnow(), None
                await db.commit()
            return False


async def _chunk_fetch(db: AsyncSession, run: DiscoveryRun, tenant: Tenant,
                       profile: BusinessProfile) -> bool:
    """Fetch from the next few sources. Moves on to qualifying when all are done."""
    criteria = run.criteria or {}
    if not run.sources:
        # The user left source choice to the AI. A profile made before channel planning
        # existed, or through manual setup, is planned now, once.
        if profile.buyer_channels is None and await refresh_channels(profile, tenant.account_type):
            record_usage(db, tenant.id, "ai_request", 1, profile.id)
        run.sources = default_sources_for(tenant.account_type, profile)
    sources = [s for s in run.sources if source_available(s)]
    if not sources:
        raise ValueError("None of the chosen sources are available on this server.")
    keywords, phrases = build_queries(profile, criteria)
    if not keywords and not phrases:
        raise ValueError(
            "This workspace has nothing to search for yet. Add what you sell under Settings "
            "→ Business profile (services or keywords), or type keywords into the discovery form."
        )
    if "queries" not in criteria:
        run.criteria = {**criteria, "queries": list(dict.fromkeys(keywords + phrases))}

    cursor = dict(run.cursor or {})
    done: list[str] = list(cursor.get("sourcesDone") or [])
    remaining = [s for s in sources if s not in done]
    batch, rest = remaining[:CHUNK_SOURCES], remaining[CHUNK_SOURCES:]

    if batch:
        posts, stats = await fetch_posts(batch, keywords, phrases, planned_sites(profile))
        staged = dict(run.staged or {})
        # Reassign rather than mutate: SQLAlchemy does not track changes made
        # inside a JSON value.
        staged["posts"] = list(staged.get("posts") or []) + [_post_to_json(p) for p in posts]
        run.staged = staged
        run.source_stats = {**(run.source_stats or {}), **stats}
        cursor["sourcesDone"] = done + batch
        run.cursor = cursor
        run.records_scanned = len(staged["posts"])

    if rest:
        return True  # more sources to fetch on the next chunk

    # Everything fetched. The rest of this phase is local work on what we have,
    # so it is cheap enough to finish here rather than spend another invocation.
    staged = dict(run.staged or {})
    posts = [_post_from_json(p) for p in (staged.get("posts") or [])]
    recent = drop_stale(posts, clamp(criteria.get("maxAgeDays", MAX_POST_AGE_DAYS), 1, 365))

    existing = set((await db.execute(select(Lead.dedupe_key).where(
        Lead.tenant_id == tenant.id))).scalars().all())
    fresh_posts = [p for p in recent if dedupe_key_for_url(p.url) not in existing]
    run.duplicates_skipped = len(recent) - len(fresh_posts)
    fresh_posts = keyword_prefilter(fresh_posts, relevance_terms(profile, criteria, keywords))
    run.source_stats = {
        **(run.source_stats or {}),
        "_recency": {"fetched": len(recent), "dropped": len(posts) - len(recent), "errors": []},
        "_prefilter": {"fetched": len(fresh_posts), "errors": []},
    }
    # The prefilter ranks best-matching and newest first, so the cap keeps the
    # posts most worth the model's limited budget.
    to_check = fresh_posts[:MAX_POSTS_TO_QUALIFY]
    run.source_stats = {**run.source_stats,
                        "_qualify": {"fetched": len(to_check), "dropped": len(fresh_posts) - len(to_check),
                                     "errors": []}}
    run.staged = {"posts": [_post_to_json(p) for p in to_check], "qualified": []}
    run.cursor = {**cursor, "qualifyIndex": 0}
    run.phase = PHASE_QUALIFYING
    return True


async def _chunk_qualify(db: AsyncSession, run: DiscoveryRun, tenant: Tenant,
                         profile: BusinessProfile) -> bool:
    """Put the next few posts through the model, remembering how far we got."""
    criteria = run.criteria or {}
    staged = dict(run.staged or {})
    posts = [_post_from_json(p) for p in (staged.get("posts") or [])]
    cursor = dict(run.cursor or {})
    index = int(cursor.get("qualifyIndex") or 0)

    batch = posts[index:index + CHUNK_QUALIFY_POSTS]
    if batch:
        failures: list[str] = []
        results = await qualify_posts(profile, criteria, batch, tenant.account_type, failures)
        if failures:
            stats = dict(run.source_stats or {})
            qualify = dict(stats.get("_qualify") or {"fetched": len(posts), "dropped": 0, "errors": []})
            qualify["errors"] = [*(qualify.get("errors") or []), *failures]
            run.source_stats = {**stats, "_qualify": qualify}
        # The post is carried with its verdict so finalising needs neither the
        # model nor the original ordering.
        staged["qualified"] = list(staged.get("qualified") or []) + [
            {"post": _post_to_json(p), "result": r} for p, r in results]
        run.staged = staged
        record_usage(db, tenant.id, "ai_request",
                     max(1, (len(batch) + LLM_BATCH_SIZE - 1) // LLM_BATCH_SIZE), run.id)

    index += len(batch)
    cursor["qualifyIndex"] = index
    run.cursor = cursor
    run.relevant_found = len(staged.get("qualified") or [])

    if index < len(posts):
        return True
    run.phase = PHASE_FINALISING
    return True


async def _chunk_finalise(db: AsyncSession, run: DiscoveryRun, tenant: Tenant,
                          profile: BusinessProfile) -> bool:
    """Score what survived, create the leads, and close the run."""
    criteria = run.criteria or {}
    staged = dict(run.staged or {})
    qualified = [(_post_from_json(entry["post"]), entry["result"])
                 for entry in (staged.get("qualified") or [])]

    min_fit = clamp(criteria.get("minFit", 50))
    built = [build_lead(tenant.id, run.id, p, r, tenant.scoring_weights) for p, r in qualified]
    targeted = [lead for lead in built if lead_on_target(
        lead, ensure_str_list(criteria.get("industries")), ensure_str_list(criteria.get("locations")))]
    run.source_stats = {**(run.source_stats or {}),
                        "_targeting": {"fetched": len(targeted),
                                       "dropped": len(built) - len(targeted), "errors": []}}
    candidates = sorted(targeted, key=lambda l: l.fit_total, reverse=True)
    candidates, stale = await date_undated(candidates, clamp(criteria.get("maxAgeDays", MAX_POST_AGE_DAYS), 1, 365),
                                           tenant.scoring_weights)
    run.source_stats = {**(run.source_stats or {}),
                        "_dated": {"fetched": len(candidates), "dropped": stale, "errors": []}}
    candidates = sorted((l for l in candidates if l.fit_total >= min_fit), key=lambda l: l.fit_total, reverse=True)
    run.relevant_found = len(qualified)

    quota = await remaining_lead_quota(db, tenant)
    candidates = cap_per_source(candidates, min(len(candidates), quota))
    to_create = candidates[:quota]

    # A lead this run already created is skipped: finalising can be reached a
    # second time if a worker died between creating the leads and committing the
    # status, and the prospect must not be duplicated.
    existing = set((await db.execute(select(Lead.dedupe_key).where(
        Lead.tenant_id == tenant.id))).scalars().all())
    to_create = [lead for lead in to_create if lead.dedupe_key not in existing]

    for lead in to_create:
        db.add(lead)
        record_usage(db, tenant.id, "lead_created", 1, lead.id)
    await db.flush()
    from app.services.enrichment import enqueue_new_leads
    # Contact discovery runs later in its own worker, so this run finishes now.
    enqueue_new_leads(db, tenant.id, to_create)
    run.leads_created = len(to_create)
    run.status = "completed"
    run.phase = PHASE_FINALISING
    run.finished_at = utcnow()
    # The staged posts have done their job and can be large.
    run.staged = {}

    high = sum(1 for l in to_create if l.fit_total >= 80)
    record_usage(db, tenant.id, "discovery_run", 1, run.id)
    audit(db, "discovery.completed", tenant_id=tenant.id, target_type="discovery_run", target_id=run.id,
          detail={"scanned": run.records_scanned, "created": run.leads_created, "trigger": run.trigger})
    if to_create:
        notify(db, tenant.id, "discovery.completed", f"{len(to_create)} new opportunities discovered",
               f"{high} high-intent (fit ≥ 80). Scanned {run.records_scanned} public posts.",
               "/leads?origin=discovered")
    elif len(candidates) > quota:
        notify(db, tenant.id, "quota.leads", "Monthly lead quota reached",
               "Upgrade your plan to keep discovering.", "/plans")
    return False


async def execute_run(run_id: str) -> None:
    """Run a discovery to completion, chunk by chunk.

    Used where a process can be relied on to stay alive for the whole run. On a
    host where it cannot, the same chunks are driven one per invocation by the
    background job worker — the work and its outcome are identical either way.
    """
    while await advance_run(run_id):
        pass
