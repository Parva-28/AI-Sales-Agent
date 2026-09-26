"""Persistent contact-discovery queue; no fabricated or verified-contact claims.

One EnrichmentJob per lead (unique), claimed under a lease so two workers never
run it twice, retried at most MAX_ATTEMPTS times when the website cannot be
reached. The work itself is services/contact_discovery.py; this module queues
it, runs it, and writes back only what was missing.
"""
import asyncio
import logging
from datetime import timedelta
from typing import Any

from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError

from app.config import settings
from app.core.activity import audit
from app.core.entitlements import trial_expired
from app.db import SessionLocal
from app.models.db_models import DiscoveredContact, EnrichmentJob, Lead, Tenant, utcnow
from app.services import contact_discovery
from app.services.timezones import resolve_timezone
from app.services.website_finder import Identity, identity_problem

logger = logging.getLogger(__name__)
MAX_ATTEMPTS = 3
BATCH_SIZE = 4
RUN_TIMEOUT_SECONDS = 150
CONTACT_FIELDS = ("email", "phone")
# field_sources values written by enrichment, so the original state survives a re-run.
ENRICHED_PREFIXES = ("company_website:", "hunter_api:")
WEBSITE_PROVENANCE = {"web_search": "web_search:tavily", "company_directory": "company_directory_lookup",
                      "email_domain": "email_domain"}

# Tasks started by run_soon, kept so the event loop does not drop them half-way.
_running: set[asyncio.Task] = set()


def identity_of(lead: Lead) -> Identity:
    return Identity(company_name=lead.company_name or "", website=lead.company_website or "",
                    prospect_name=lead.prospect_name or "", email=lead.email or "", phone=lead.phone or "",
                    location=lead.location or "", country=lead.country or "",
                    website_from_user=(lead.field_sources or {}).get("company_website") == "user")


def missing_fields(lead: Lead) -> list[str]:
    return [f for f in CONTACT_FIELDS if not getattr(lead, f)]


def originally_missing(lead: Lead) -> list[str]:
    """Missing now, or filled by an earlier enrichment rather than by the lead's own source."""
    sources = lead.field_sources or {}
    return [f for f in CONTACT_FIELDS
            if not getattr(lead, f) or str(sources.get(f) or "").startswith(ENRICHED_PREFIXES)]


def _event(message: str, status: str = "queued") -> dict[str, Any]:
    return {"at": utcnow().isoformat(), "tool": "system", "status": status, "message": message, "url": None}


def run_soon() -> None:
    """Start queued jobs now in this process instead of at the next tick.

    Only where this process stays alive to finish them (settings.runs_work_in_process).
    Jobs are claimed under the same lease as the worker, so none runs twice.
    Call it after the commit that queued the jobs.
    """
    if not settings.runs_work_in_process:
        return
    task = asyncio.create_task(tick())
    _running.add(task)
    task.add_done_callback(_running.discard)


async def enqueue_leads(db, tenant_id, leads, retry=False):
    result = {"queued": 0, "alreadyPending": 0, "skipped": 0}
    for lead in leads:
        if lead.tenant_id != tenant_id or identity_problem(identity_of(lead)):
            result["skipped"] += 1
            continue
        if lead.email and lead.phone:
            result["skipped"] += 1
            continue
        job = (await db.execute(select(EnrichmentJob).where(
            EnrichmentJob.tenant_id == tenant_id, EnrichmentJob.lead_id == lead.id))).scalar_one_or_none()
        if job and job.status in ("queued", "running", "retrying"):
            result["alreadyPending"] += 1
            continue
        if job and not retry:
            result["skipped"] += 1
            continue
        if not job:
            try:
                async with db.begin_nested():
                    job = EnrichmentJob(tenant_id=tenant_id, lead_id=lead.id)
                    db.add(job)
                    await db.flush()
            except IntegrityError:
                result["alreadyPending"] += 1
                continue
        missing = missing_fields(lead)
        job.status, job.attempts, job.lease_until = "queued", 0, None
        job.next_attempt_at = utcnow()
        job.original_missing = job.original_missing or originally_missing(lead)
        job.outcome, job.finished_at, job.website_candidates, job.flags = None, None, None, None
        job.message = "Waiting to look for the missing contact details."
        job.events = [_event(f"Queued: looking for the missing {' and '.join(missing)}.")]
        result["queued"] += 1
    return result


def enqueue_new_leads(db, tenant_id: str, leads: list[Lead]) -> int:
    """Queue discovery for leads just created (flushed, so they have ids) that lack an email or phone.

    A new lead cannot have a job yet, so there is nothing to look up: one row per
    lead is added to the caller's session, which keeps a 5,000-row import to a
    single insert batch. The caller commits, then calls run_soon().
    """
    if not settings.contact_discovery_on_save:
        return 0
    queued = 0
    for lead in leads:
        if lead.tenant_id != tenant_id or (lead.email and lead.phone) or identity_problem(identity_of(lead)):
            continue
        missing = missing_fields(lead)
        db.add(EnrichmentJob(
            tenant_id=tenant_id, lead_id=lead.id, status="queued", next_attempt_at=utcnow(),
            original_missing=missing, message="Waiting to look for the missing contact details.",
            events=[_event(f"Lead saved without {' or '.join(missing)}: contact discovery queued automatically.")]))
        queued += 1
    return queued


async def _save_progress(job_id: str, tenant_id: str, message: str, events: list[dict[str, Any]]) -> None:
    """What the running job is doing, written as it goes so the lead page shows real progress."""
    async with SessionLocal() as db:
        await db.execute(update(EnrichmentJob).where(
            EnrichmentJob.id == job_id, EnrichmentJob.tenant_id == tenant_id, EnrichmentJob.status == "running",
        ).values(message=message[:500], events=list(events)))
        await db.commit()


def _merge_evidence(old: list[dict[str, Any]], new: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen = {(e.get("provider"), e.get("sourceUrl"), e.get("extraction")) for e in old or []}
    merged = list(old or [])
    for entry in new:
        key = (entry.get("provider"), entry.get("sourceUrl"), entry.get("extraction"))
        if key not in seen:
            seen.add(key)
            merged.append(entry)
    return merged[:10]


def _provenance(p: contact_discovery.Proposed, domain: str) -> str:
    return f"company_website:{p.source_url}" if p.provider == "website_contact_scraper" else f"hunter_api:{domain}"


async def apply_result(db, job: EnrichmentJob, lead: Lead, result: contact_discovery.DiscoveryResult) -> list[str]:
    """Store every contact found with its evidence; fill only fields still empty. Returns fields filled."""
    now = utcnow()
    rows = {(c.kind, c.value): c for c in (await db.execute(select(DiscoveredContact).where(
        DiscoveredContact.tenant_id == job.tenant_id, DiscoveredContact.lead_id == lead.id))).scalars()}
    dismissed = {key for key, row in rows.items() if row.status == "dismissed"}

    # A contact a person already dismissed is never written back; the next best one is.
    for kind in CONTACT_FIELDS:
        usable = sorted((p for p in result.contacts if p.kind == kind and p.status in ("applied", "alternate")
                         and (kind, p.value) not in dismissed), key=lambda p: (p.status != "applied", p.rank))
        for i, p in enumerate(usable):
            p.status = "applied" if i == 0 else "alternate"
        for p in result.contacts:
            if p.kind == kind and (kind, p.value) in dismissed:
                p.status = "dismissed"

    sources = dict(lead.field_sources or {})
    filled: list[str] = []
    for p in result.contacts:
        if p.kind == "phone" and p.provider != "website_contact_scraper":
            continue  # only the scraper finds phones; Hunter is never credited with one
        row = rows.get((p.kind, p.value))
        if row is None:
            row = DiscoveredContact(
                tenant_id=job.tenant_id, lead_id=lead.id, job_id=job.id, kind=p.kind, value=p.value,
                display_value=(p.display or p.value)[:120], scope=p.scope, person_name=p.person_name, role=p.role,
                method=p.method, provider=p.provider, source_url=p.source_url, evidence=p.evidence,
                confidence=p.confidence, verification_status=p.verification_status,
                verification_note=p.verification_note[:300], status=p.status, review_reason=p.review_reason[:300],
                found_at=p.found_at)
            db.add(row)
            rows[(p.kind, p.value)] = row
        else:
            row.evidence = _merge_evidence(row.evidence, p.evidence)
            row.job_id = job.id
            if row.status == "dismissed":
                continue
            row.scope, row.person_name, row.role = p.scope, p.person_name, p.role
            row.confidence, row.review_reason = p.confidence, p.review_reason[:300]
            if p.verification_status != "not_verified" or row.verification_status == "not_verified":
                row.verification_status, row.verification_note = p.verification_status, p.verification_note[:300]
            row.status = p.status if row.status != "applied" else row.status
        if p.status != "applied":
            continue
        current = getattr(lead, p.kind)
        if not current:
            setattr(lead, p.kind, p.value)
            sources[p.kind] = _provenance(p, result.domain)
            row.status = "applied"
            filled.append(p.kind)
        elif current.lower() == p.value.lower():
            row.status = "applied"
        else:
            # Edited while the job ran: the person's value stays.
            row.status = "alternate"
            row.review_reason = f"The lead already had a different {p.kind} when this was found."

    if not lead.company_website and result.website and result.website_source in WEBSITE_PROVENANCE:
        lead.company_website = result.website
        sources["company_website"] = WEBSITE_PROVENANCE[result.website_source]
    if filled:
        lead.enriched_at = now
        if "phone" in filled and not lead.timezone:
            lead.timezone = resolve_timezone(None, lead.country, lead.location, lead.phone)
    lead.field_sources = sources

    outcome = result.outcome
    if outcome in ("enriched", "partially_enriched", "needs_review", "no_public_contact", "website_js_rendered"):
        # What was actually written decides the headline, not what the run hoped to write.
        now_applied = {r.kind for r in rows.values() if r.status == "applied" and r.kind in result.missing}
        if now_applied >= set(result.missing):
            outcome = "enriched"
        elif now_applied:
            outcome = "partially_enriched"
        elif any(r.status == "candidate" for r in rows.values()):
            outcome = "needs_review"
        elif "js_rendered" in result.flags:
            outcome = "website_js_rendered"
        else:
            outcome = "no_public_contact"
        applied = {k for k in now_applied}
        result.message = contact_discovery.summary(outcome, result.missing, applied, result.flags, result.blocked)
    job.outcome = outcome
    job.status = contact_discovery.OUTCOMES.get(outcome, "completed")
    job.message = result.message[:500]
    job.events = list(result.events)
    job.website = (result.website or None) and result.website[:500]
    job.website_source = result.website_source or None
    job.website_candidates = result.website_candidates or None
    job.flags = sorted(result.flags) or None
    job.finished_at = now
    return filled


async def process_job(job_id, tenant_id):
    async with SessionLocal() as db:
        job = (await db.execute(select(EnrichmentJob).where(
            EnrichmentJob.id == job_id, EnrichmentJob.tenant_id == tenant_id))).scalar_one_or_none()
        if not job:
            return
        tenant = await db.get(Tenant, tenant_id)
        if not tenant or tenant.status != "active" or trial_expired(tenant):
            return
        now = utcnow()
        if job.status == "running" and job.lease_until and job.lease_until <= now and job.attempts >= MAX_ATTEMPTS:
            await db.execute(update(EnrichmentJob).where(
                EnrichmentJob.id == job_id, EnrichmentJob.tenant_id == tenant_id,
                EnrichmentJob.status == "running", EnrichmentJob.lease_until <= now,
            ).values(status="failed", lease_until=None, outcome="website_unreachable", finished_at=now,
                     message="Contact discovery was interrupted three times. Check the website and retry."))
            await db.commit()
            return
        claim = await db.execute(update(EnrichmentJob).where(
            EnrichmentJob.id == job_id, EnrichmentJob.tenant_id == tenant_id,
            or_((EnrichmentJob.status.in_(("queued", "retrying"))) & (EnrichmentJob.next_attempt_at <= now),
                (EnrichmentJob.status == "running") & (EnrichmentJob.lease_until <= now)),
        ).values(status="running", attempts=EnrichmentJob.attempts + 1,
                 lease_until=now + timedelta(minutes=5), message="Finding the company website."))
        if not claim.rowcount:
            return
        await db.commit()
        await db.refresh(job)
        lead = (await db.execute(select(Lead).where(Lead.tenant_id == tenant_id,
                                                   Lead.id == job.lead_id))).scalar_one_or_none()
        if not lead:
            await db.delete(job)
            await db.commit()
            return
        if not job.original_missing:
            job.original_missing = originally_missing(lead)
        missing = missing_fields(lead)
        previous = list(job.events or [])
        if not missing:
            job.status, job.outcome, job.finished_at = "completed", "already_complete", utcnow()
            job.message = contact_discovery.summary("already_complete", [], set(), set())
            job.events = [*previous, _event(job.message, "done")]
            job.lease_until = None
            await db.commit()
            return
        source_identity = (lead.company_name, lead.company_website)

        async def progress(message: str, events: list[dict[str, Any]]) -> None:
            await _save_progress(job_id, tenant_id, message, [*previous, *events])

        filled: list[str] = []
        try:
            if job.attempts > MAX_ATTEMPTS:
                raise RuntimeError("Interrupted too many times")
            result = await asyncio.wait_for(
                contact_discovery.discover(identity_of(lead), missing, progress), timeout=RUN_TIMEOUT_SECONDS)
            result.events = [*previous, *result.events]
            # Fetching takes time. Respect contact edits made while this job ran.
            await db.refresh(lead)
            if (lead.company_name, lead.company_website) != source_identity:
                raise RuntimeError("Company details changed during enrichment")
            filled = await apply_result(db, job, lead, result)
        except contact_discovery.TransientDiscoveryError as exc:
            logger.warning("Contact discovery could not reach the website for job %s", job.id)
            final = job.attempts >= MAX_ATTEMPTS
            job.status = "failed" if final else "retrying"
            job.next_attempt_at = utcnow() + timedelta(minutes=2 ** job.attempts)
            job.outcome = "website_unreachable" if final else None
            job.finished_at = utcnow() if final else None
            job.website = (exc.result.website or None) and exc.result.website[:500]
            job.website_source = exc.result.website_source or None
            job.flags = sorted(exc.result.flags) or None
            job.message = ("Could not reach the company website; retry scheduled." if not final else
                           "Could not reach the company website after three attempts. Check the website and retry.")
            job.events = [*previous, *exc.result.events, _event(job.message, "error" if final else "retrying")]
        except Exception:
            logger.warning("Enrichment attempt failed for job %s", job.id, exc_info=True)
            final = job.attempts >= MAX_ATTEMPTS
            job.status = "failed" if final else "retrying"
            job.next_attempt_at = utcnow() + timedelta(minutes=2 ** job.attempts)
            job.outcome = "website_unreachable" if final else None
            job.finished_at = utcnow() if final else None
            job.message = ("Could not read the public website; retry scheduled." if not final else
                           "Could not read the public website after three attempts. Check the website and retry.")
            job.events = [*(job.events or previous), _event(job.message, "error" if final else "retrying")]
        job.lease_until = None
        audit(db, "lead.enrichment", tenant_id=tenant_id, target_type="lead", target_id=lead.id,
              detail={"status": job.status, "outcome": job.outcome, "attempts": job.attempts, "filled": filled})
        await db.commit()


async def tick():
    now = utcnow()
    async with SessionLocal() as db:
        rows = (await db.execute(select(EnrichmentJob.id, EnrichmentJob.tenant_id).join(
            Tenant, Tenant.id == EnrichmentJob.tenant_id).where(
            Tenant.status == "active",
            or_(Tenant.plan != "trial", Tenant.trial_ends_at.is_(None), Tenant.trial_ends_at > now),
            or_((EnrichmentJob.status.in_(("queued", "retrying"))) & (EnrichmentJob.next_attempt_at <= now),
                (EnrichmentJob.status == "running") & (EnrichmentJob.lease_until <= now)),
        ).order_by(EnrichmentJob.next_attempt_at).limit(BATCH_SIZE))).all()
    results = await asyncio.gather(*(process_job(job_id, tenant_id) for job_id, tenant_id in rows), return_exceptions=True)
    for result in results:
        if isinstance(result, Exception):
            logger.error("Enrichment worker failed; its lease will expire: %s", type(result).__name__)
