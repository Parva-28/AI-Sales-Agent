"""
Contact discovery: finding a lead's missing email and phone after it was generated.

One run, for one lead:
1. find the official company website (services/website_finder.py);
2. read its public contact pages with the Website Contact Scraper
   (services/contact_scraper.py);
3. decide, for each contact found, whether it is the company's, the lead's own
   person's, or somebody else's — from what the page shows, never from a hunch;
4. if the email is still missing, ask Hunter (optional, services/hunter.py);
5. say plainly what happened (OUTCOMES), with every step in the activity log.

Only missing fields are ever filled. A contact is written to the lead only when
the evidence ties it to this company (or this person); anything less stays a
candidate for a person to accept or dismiss. Nothing here sends a message or
places a call, and nothing claims a contact is verified when it is not: a
listed email is not a deliverable one, and a well-formed number is not a
reachable one.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Awaitable, Callable, Optional

from app.config import settings
from app.models.db_models import utcnow
from app.services import contact_scraper, enrichment_cache, hunter, safe_fetch, website_finder
from app.services.contact_extract import EXTRACTION_RANK, FREEMAIL, Finding
from app.services.website_finder import Identity

logger = logging.getLogger(__name__)

TOOL_LABELS = {
    "website_contact_scraper": "Website Contact Scraper",
    "hunter": "Hunter API",
    "tavily_search": "Tavily web search",
    "clearbit_autocomplete": "Clearbit company autocomplete",
    "website": "Website check",
    "system": "Contact discovery",
}
METHODS = {"website_contact_scraper": "website_scraping", "hunter": "provider_api"}

# outcome -> job status
OUTCOMES = {
    "enriched": "completed",
    "partially_enriched": "completed",
    "needs_review": "needs_review",
    "website_ambiguous": "needs_review",
    "website_uncertain": "needs_review",
    "no_public_contact": "no_contacts",
    "website_blocked": "blocked",
    "website_unreachable": "failed",
    "website_not_found": "needs_input",
    "website_discovery_unconfigured": "needs_input",
    "insufficient_identity": "needs_input",
    "already_complete": "completed",
    # Nothing could be read, which is not the same as "no contact published".
    "website_js_rendered": "unreadable",
}
JS_RENDERED_MESSAGE = ("Could not inspect this JavaScript-rendered website. Its pages are built in the browser, and "
                       "the Website Contact Scraper reads only the HTML the server sends, so this does not show "
                       "whether the company publishes an email or phone.")
MAX_EVENTS = 80
PAGE_RANK = {"contact": 0, "home": 1, "about": 2, "team": 3, "other": 4}
ROLE_RANK = {"sales": 0, "enquiries": 0, "general": 1, "support": 2, "marketing": 3, "accounts": 4, "hr": 5}
Progress = Callable[[str, list[dict[str, Any]]], Awaitable[None]]


class EventLog:
    """The activity log a run writes as it goes; shown to the user as is."""

    def __init__(self) -> None:
        self.items: list[dict[str, Any]] = []

    def __call__(self, tool: str, status: str, message: str, url: Optional[str] = None) -> None:
        self.items.append({"at": utcnow().isoformat(), "tool": tool, "status": status,
                           "message": message[:400], "url": url})
        if len(self.items) > MAX_EVENTS:
            self.items = self.items[:5] + self.items[-(MAX_EVENTS - 5):]


@dataclass
class Proposed:
    kind: str
    value: str
    display: str
    scope: str                      # company | person
    person_name: Optional[str]
    role: Optional[str]
    provider: str                   # website_contact_scraper | hunter
    source_url: Optional[str]
    evidence: list[dict[str, Any]]
    confidence: str
    verification_status: str
    verification_note: str
    status: str                     # applied | alternate | candidate
    review_reason: str = ""
    found_at: datetime = field(default_factory=utcnow)
    rank: tuple = ()

    @property
    def method(self) -> str:
        return METHODS[self.provider]


@dataclass
class DiscoveryResult:
    missing: list[str]
    events: list[dict[str, Any]]
    outcome: str = ""
    message: str = ""
    website: str = ""
    website_source: str = ""
    website_candidates: list[dict[str, Any]] = field(default_factory=list)
    domain: str = ""
    contacts: list[Proposed] = field(default_factory=list)
    flags: set[str] = field(default_factory=set)
    blocked: str = ""


class TransientDiscoveryError(Exception):
    """The website could not be reached this time; the job should be retried later."""

    def __init__(self, message: str, result: DiscoveryResult):
        super().__init__(message)
        self.result = result


# ── Who a contact belongs to ─────────────────────────────────────────────────

def _words(name: Optional[str]) -> list[str]:
    return [w for w in re.findall(r"[a-z]+", (name or "").lower()) if len(w) >= 2]


def _same_person(a: Optional[str], b: Optional[str]) -> bool:
    pa, pb = _words(a), _words(b)
    return len(pa) >= 2 and len(pb) >= 2 and pa[0] == pb[0] and pa[-1] == pb[-1]


def _name_in(name: Optional[str], text: str) -> bool:
    parts = _words(name)
    if len(parts) < 2:
        return False
    return re.search(r"\b" + r"[\s.]+".join(map(re.escape, parts)) + r"\b", text.lower()) is not None


def _local_part_match(email: str, name: Optional[str]) -> str:
    """'full' when the address spells the person's name, 'first' for just the first name, else ''."""
    parts = _words(name)
    if len(parts) < 2:
        return ""
    first, last = parts[0], parts[-1]
    local = re.sub(r"[^a-z]", "", email.split("@", 1)[0].lower())
    if local in {first + last, last + first, first[0] + last, first + last[0], last + first[0]}:
        return "full"
    return "first" if local == first and len(first) >= 4 else ""


def _person_reason(finds: list[Finding], name: Optional[str], kind: str) -> str:
    """Why this contact is the lead's own person's, or '' when nothing on the page says so."""
    if not name:
        return ""
    for f in finds:
        if f.person_name and _same_person(f.person_name, name):
            return f"the page lists it for {f.person_name}"
    # Shown in one place only, beside the person's name. A number that also sits in
    # the header or footer, or on other pages, is the company's line, whoever it is near.
    if len({f.page_url for f in finds}) == 1 and not any(f.section in ("header", "footer") for f in finds):
        for f in finds:
            around = f.context if f.extraction in ("tel", "mailto", "structured_data") else f.snippet
            if _name_in(name, around):
                return f"it is listed next to {name} on {f.page_url}"
    return ""


def _merge(findings: list[Finding]) -> dict[tuple[str, str], list[Finding]]:
    grouped: dict[tuple[str, str], list[Finding]] = {}
    for f in findings:
        grouped.setdefault((f.kind, f.value), []).append(f)
    return grouped


def _evidence(finds: list[Finding], at: str) -> list[dict[str, Any]]:
    seen, out = set(), []
    for f in sorted(finds, key=lambda f: (PAGE_RANK.get(f.page_kind, 4), EXTRACTION_RANK[f.extraction])):
        key = (f.page_url, f.extraction)
        if key not in seen:
            seen.add(key)
            out.append({**f.evidence(), "at": at})
    return out[:6]


def _found_at(at: str) -> datetime:
    try:
        return datetime.fromisoformat(at)
    except (TypeError, ValueError):
        return utcnow()


def classify(identity: Identity, missing: list[str], findings: list[Finding], domain: str,
             fetched_at: str) -> list[Proposed]:
    """Decide, per contact found on the site, whether it may fill the lead's missing field."""
    proposals: list[Proposed] = []
    company_words = [w for w in website_finder.name_tokens(identity.company_name) if len(w) >= 4]
    for (kind, value), finds in _merge(findings).items():
        if kind not in missing:
            continue
        best = min(finds, key=lambda f: (EXTRACTION_RANK[f.extraction], PAGE_RANK.get(f.page_kind, 4)))
        evidence = _evidence(finds, fetched_at)
        named = next((f.person_name for f in finds if f.person_name is not None), None)
        person = _person_reason(finds, identity.prospect_name, kind)
        pages = len({f.page_url for f in finds})
        best_ext = min(EXTRACTION_RANK[f.extraction] for f in finds)
        best_page = min(PAGE_RANK.get(f.page_kind, 4) for f in finds)
        role = next((f.role for f in finds if f.role), None)
        common = dict(kind=kind, value=value, display=best.display, provider=contact_scraper.PROVIDER,
                      source_url=best.page_url, evidence=evidence, found_at=_found_at(fetched_at))
        if kind == "phone":
            toll_free = any(f.toll_free for f in finds)
            indian = value.startswith("+91")
            note = ("India toll-free number (callable only from inside India). Ownership is not verified." if toll_free
                    else "Valid Indian number format (+91). Ownership and reachability are not verified." if indian
                    else "Plausible international number format. Ownership and reachability are not verified.")
            footer = any(f.section == "footer" for f in finds)  # the site-wide contact block
            p = Proposed(**common, scope="company", person_name=None, role=role, confidence="high" if best_ext <= 1 else "medium",
                         verification_status="format_checked", verification_note=note, status="alternate",
                         rank=(0 if person else 1, toll_free, identity.india and not indian, best_ext, not footer,
                               best_page, -pages))
            if person:
                p.scope, p.person_name, p.status = "person", identity.prospect_name, "applied"
                p.review_reason = f"Direct contact: {person}."
            elif named is not None:
                p.scope, p.person_name, p.status, p.confidence = "person", named or None, "candidate", "low"
                p.review_reason = (f"Listed for {named}, who is not this lead's contact." if named
                                   else "Listed for an unnamed person on the site.")
            proposals.append(p)
            continue

        # Emails.
        email_domain = value.split("@", 1)[1]
        relation = ("own" if email_domain == domain or email_domain.endswith("." + domain)
                    else "freemail" if email_domain in FREEMAIL else "other")
        local = re.sub(r"[^a-z]", "", value.split("@", 1)[0])
        company_like = bool(role) or any(w in local for w in company_words)
        note = "Publicly listed on the company website. Deliverability is not verified."
        p = Proposed(**common, scope="company", person_name=None, role=role,
                     confidence="high" if relation == "own" and best_ext <= 1 else "medium",
                     verification_status="not_verified", verification_note=note, status="alternate",
                     rank=(0, ROLE_RANK.get(role or "", 6), relation != "own", best_ext, best_page, -pages))
        name_match = _local_part_match(value, identity.prospect_name) if relation != "other" else ""
        if relation == "other":
            p.status, p.confidence = "candidate", "low"
            p.review_reason = f"Uses a different domain ({email_domain}) from the company website ({domain})."
        elif person or name_match == "full":
            p.scope, p.person_name, p.status = "person", identity.prospect_name, "applied"
            p.review_reason = f"Direct contact: {person or 'the address spells ' + identity.prospect_name + chr(39) + 's name'}."
            p.rank = (-1,) + p.rank[1:]
        elif name_match == "first":
            p.scope, p.person_name, p.status, p.confidence = "person", identity.prospect_name, "candidate", "low"
            p.review_reason = f"The address uses {identity.prospect_name.split()[0]}'s first name only; confirm it is theirs."
        elif named is not None:
            p.scope, p.person_name, p.status, p.confidence = "person", named or None, "candidate", "low"
            p.review_reason = (f"Listed for {named}, who is not this lead's contact." if named
                               else "Listed for an unnamed person on the site.")
        elif not company_like:
            p.status, p.confidence = "candidate", "low"
            p.review_reason = ("Not clearly a company-wide address (it names neither a role nor the company); "
                               "not confirmed for this lead.")
        proposals.append(p)

    # One contact per missing field is written to the lead: the person's own if the
    # page ties one to them, else the company's best. The rest stay as alternates.
    for kind in ("email", "phone"):
        usable = sorted((p for p in proposals if p.kind == kind and p.status in ("applied", "alternate")),
                        key=lambda p: p.rank)
        for i, p in enumerate(usable):
            p.status = "applied" if i == 0 else "alternate"
    return proposals


# ── Hunter fallback ──────────────────────────────────────────────────────────

def _hunter_verification(entry: dict[str, Any]) -> tuple[str, str]:
    status = (entry.get("verification") or {}).get("status")
    date = (entry.get("verification") or {}).get("date") or "an unstated date"
    if status == "valid":
        return "provider_reported_valid", f"Hunter reported this address as valid on {date}. Not verified by us."
    if status == "accept_all":
        return ("provider_reported_accept_all",
                "Hunter: the mail server accepts every address, so this one could not be confirmed.")
    return "not_verified", "Hunter has not verified this address. Deliverability is not verified."


async def _hunter(identity: Identity, domain: str, result: DiscoveryResult, log: EventLog) -> None:
    if not hunter.configured():
        result.flags.add("hunter_not_configured")
        log("hunter", "skipped", "Hunter fallback not configured (HUNTER_API_KEY is not set). Website scraping ran without it.")
        return
    if not domain:
        log("hunter", "skipped", "Hunter fallback skipped: no confirmed company domain to ask about.")
        return
    person = identity.prospect_name if len(_words(identity.prospect_name)) >= 2 else ""
    key = f"hunter:{domain}:{website_finder.compact(person) or '-'}"
    cached = await enrichment_cache.get(key)
    if cached:
        answer = hunter.HunterAnswer(cached["status"], cached.get("emails") or [], endpoint=cached.get("endpoint", ""))
        log("hunter", "cached", f"Reused Hunter's answer for {domain} from {cached['_cachedAt'][:16].replace('T', ' ')} UTC "
            "(no credit spent).")
    else:
        log("hunter", "running", f"Email still missing: asking Hunter ({'Email Finder for ' + person if person else 'Domain Search'}"
            f" at {domain}).")
        answer = await hunter.find(domain, person or None)
        if answer.status in ("ok", "none"):
            await enrichment_cache.put(key, {"status": answer.status, "emails": answer.emails, "endpoint": answer.endpoint},
                                       timedelta(days=30 if answer.status == "ok" else 3))
    if answer.status == "quota_exhausted":
        result.flags.add("hunter_quota_exhausted")
        log("hunter", "quota", f"Hunter's free credits are used up for this month; not called. {answer.detail}".strip())
        return
    if answer.status in ("rate_limited", "auth_failed", "unavailable", "not_configured"):
        result.flags.add("hunter_error")
        log("hunter", "error", f"Hunter fallback unavailable: {answer.detail}")
        return
    if answer.status == "none" or not answer.emails:
        log("hunter", "none", f"Hunter has no email for {domain}.")
        return

    minimum = settings.hunter_min_score
    now = utcnow()
    added = []
    for entry in answer.emails:
        email = (entry.get("email") or "").lower()
        if not email or "@" not in email:
            continue
        verification, note = _hunter_verification(entry)
        if (entry.get("verification") or {}).get("status") == "invalid":
            log("hunter", "none", f"Hunter returned {email} but reports it invalid; not used.")
            continue
        uris = [s["uri"] for s in entry.get("sources") or [] if s.get("uri")]
        endpoint = "Email Finder" if entry.get("type") == "personal" else "Domain Search"
        evidence = {"provider": "hunter", "method": "provider_api", "sourceUrl": uris[0] if uris else None,
                    "pageKind": "provider", "section": "", "extraction": "hunter_" + endpoint.lower().replace(" ", "_"),
                    "snippet": (f"Hunter {endpoint}: score {entry.get('score')}"
                                + (f"; Hunter says it was seen on {len(uris)} public page(s)" if uris else "")),
                    "hunterSources": uris[:3], "at": now.isoformat()}
        score = entry.get("score") if isinstance(entry.get("score"), (int, float)) else 0
        same_domain = email.endswith("@" + domain) or email.endswith("." + domain)
        existing = next((p for p in result.contacts if p.kind == "email" and p.value == email), None)
        personal = entry.get("type") == "personal" and bool(person)
        if existing:
            existing.evidence = [*existing.evidence, evidence]
            if personal and score >= minimum and existing.status == "candidate":
                existing.scope, existing.person_name, existing.status = "person", person, "applied"
                existing.review_reason = f"Direct contact per Hunter's Email Finder (score {score})."
            if verification != "not_verified":
                existing.verification_status, existing.verification_note = verification, note
            added.append(existing)
            continue
        p = Proposed(kind="email", value=email, display=email, scope="person" if personal else "company",
                     person_name=person if personal else entry.get("name"), role=None, provider="hunter",
                     source_url=uris[0] if uris else None, evidence=[evidence],
                     confidence="high" if score >= 90 else "medium" if score >= minimum else "low",
                     verification_status=verification, verification_note=note, status="alternate", found_at=now,
                     rank=(0 if personal else 1, -score))
        if not same_domain:
            p.status, p.review_reason = "candidate", f"Hunter's address is not on the company domain {domain}."
        elif score < minimum:
            p.status, p.review_reason = "candidate", f"Hunter's confidence ({score}) is below {minimum}."
        elif personal:
            p.review_reason = f"Direct contact per Hunter's Email Finder (score {score})."
        result.contacts.append(p)
        added.append(p)
    usable = sorted((p for p in added if p.provider == "hunter" and p.status in ("applied", "alternate")),
                    key=lambda p: p.rank)
    if not any(p.kind == "email" and p.status == "applied" for p in result.contacts):
        for i, p in enumerate(usable):
            p.status = "applied" if i == 0 else "alternate"
    applied = next((p for p in result.contacts if p.kind == "email" and p.status == "applied"), None)
    log("hunter", "found" if applied else "none",
        f"Hunter returned {len(answer.emails)} address(es)" + (f"; using {applied.value}." if applied else
                                                              "; none confident enough to use without review."))


# ── One run ──────────────────────────────────────────────────────────────────

WEBSITE_OUTCOMES = {"ambiguous": "website_ambiguous", "uncertain": "website_uncertain", "not_found": "website_not_found",
                    "unconfigured": "website_discovery_unconfigured", "insufficient": "insufficient_identity"}


async def discover(identity: Identity, missing: list[str], progress: Optional[Progress] = None) -> DiscoveryResult:
    log = EventLog()
    result = DiscoveryResult(missing=list(missing), events=log.items)

    async def step(message: str) -> None:
        result.events = log.items
        if progress:
            await progress(message, log.items)

    log("system", "running", f"Missing in the original lead: {' and '.join(missing)}. Existing contact details are kept.")
    await step("Finding the company website.")
    choice = await website_finder.find(identity, log)
    result.website_source = choice.source
    result.website_candidates = [c.to_json() for c in choice.candidates]
    if choice.status != "found":
        log("website", "none" if choice.status != "insufficient" else "skipped", choice.note or "No website to read.")
        return _finish(result, WEBSITE_OUTCOMES[choice.status], log)

    result.website = choice.url
    result.domain = safe_fetch.registrable_domain(choice.url)
    await step(f"Reading public pages on {result.domain}.")
    scrape: Optional[contact_scraper.ScrapeResult] = None
    try:
        scrape = await contact_scraper.scrape(choice.url, log)
    except safe_fetch.Blocked as exc:
        result.blocked = str(exc)
        result.flags.add("website_blocked")
        log(contact_scraper.PROVIDER, "blocked", f"{exc} The site was not read.", exc.url or choice.url)
    except safe_fetch.Unreachable as exc:
        log(contact_scraper.PROVIDER, "error", str(exc), exc.url or choice.url)
        result.events = log.items
        raise TransientDiscoveryError(str(exc), result)
    except safe_fetch.FetchProblem as exc:
        result.flags.add("website_unreadable")
        log(contact_scraper.PROVIDER, "error", f"{exc}", exc.url or choice.url)

    if scrape is not None:
        result.website, result.domain = scrape.site, scrape.domain
        if scrape.js_rendered:
            result.flags.add("js_rendered")
        if scrape.protected_emails:
            result.flags.add("protected_emails")
        result.contacts = classify(identity, missing, scrape.findings, scrape.domain, scrape.fetched_at)
        found = [p for p in result.contacts if p.status == "applied"]
        log(contact_scraper.PROVIDER, "found" if found else "none",
            f"Read {sum(1 for p in scrape.pages if p.get('status') == 'read')} page(s): "
            + (", ".join(f"{p.kind} {p.value}" for p in found) + " usable for this lead." if found
               else "nothing usable for this lead's missing fields."))

    if "email" in missing and not any(p.kind == "email" and p.status == "applied" for p in result.contacts):
        await step("Trying the Hunter API email fallback.")
        await _hunter(identity, result.domain, result, log)

    applied = {p.kind for p in result.contacts if p.status == "applied"}
    if applied >= set(missing):
        outcome = "enriched"
    elif applied:
        outcome = "partially_enriched"
    elif any(p.status == "candidate" for p in result.contacts):
        outcome = "needs_review"
    elif result.blocked:
        outcome = "website_blocked"
    elif "website_unreadable" in result.flags:
        outcome = "website_unreachable"
    elif "js_rendered" in result.flags:
        # The scraper saw an empty shell, so it cannot say the company publishes nothing.
        outcome = "website_js_rendered"
    else:
        outcome = "no_public_contact"
    return _finish(result, outcome, log)


def _finish(result: DiscoveryResult, outcome: str, log: EventLog) -> DiscoveryResult:
    result.outcome = outcome
    result.message = summary(outcome, result.missing, {p.kind for p in result.contacts if p.status == "applied"},
                             result.flags, result.blocked)
    log("system", "done", result.message)
    result.events = log.items
    return result


def _and(words: list[str]) -> str:
    return " and ".join(words)


def summary(outcome: str, missing: list[str], applied: set[str], flags: set[str], blocked: str = "") -> str:
    found = [k for k in ("email", "phone") if k in applied]
    still = [k for k in missing if k not in applied]
    hunter_note = (" Hunter's free credits are used up this month." if "hunter_quota_exhausted" in flags else "")
    if outcome == "enriched":
        return f"Contact enriched: {_and(found)} discovered after lead generation."
    js_note = (" The website is JavaScript-rendered, so it could not be fully inspected."
               if "js_rendered" in flags else "")
    if outcome == "partially_enriched":
        return f"Contact partially enriched: {_and(found)} found; {_and(still)} still missing.{js_note}{hunter_note}"
    if outcome == "needs_review":
        return "Possible contacts found, but none is confirmed for this lead yet. Review them below." + hunter_note
    if outcome == "no_public_contact":
        return f"No public {' or '.join(missing)} found on the company website.{hunter_note}"
    if outcome == "website_js_rendered":
        return JS_RENDERED_MESSAGE + hunter_note
    if outcome == "website_blocked":
        return f"The company website does not allow automated reading; nothing was bypassed. {blocked}".strip() + hunter_note
    if outcome == "website_unreachable":
        return "The company website could not be read. Check the address and retry."
    if outcome == "website_not_found":
        return "No official website could be confirmed for this company. Add it to continue."
    if outcome == "website_discovery_unconfigured":
        return ("Automatic website discovery needs configuration (TAVILY_API_KEY), and the free company directory had "
                "no exact match. Add the company website to continue.")
    if outcome == "website_ambiguous":
        return "Several websites could belong to this company. Choose the right one to continue."
    if outcome == "website_uncertain":
        return "A possible website was found, but nothing confirms it is this company's. Confirm it to continue."
    if outcome == "insufficient_identity":
        return "Not enough identity to search: add a company name, company website or company email."
    if outcome == "already_complete":
        return "Nothing to find: the lead already has an email and a phone."
    return outcome
