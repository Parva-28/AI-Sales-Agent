"""Persistent public-website enrichment queue; no fabricated or verified-contact claims."""
import asyncio
import logging
from datetime import timedelta

from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError

from app.core.activity import audit
from app.core.entitlements import trial_expired
from app.db import SessionLocal
from app.models.db_models import EnrichmentJob, Lead, Tenant, utcnow

logger = logging.getLogger(__name__)
MAX_ATTEMPTS = 3
BATCH_SIZE = 4


async def enqueue_leads(db, tenant_id, leads, retry=False):
    result = {"queued": 0, "alreadyPending": 0, "skipped": 0}
    for lead in leads:
        if lead.tenant_id != tenant_id or not (lead.company_website or lead.company_name):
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
        job.status, job.attempts, job.lease_until = "queued", 0, None
        job.next_attempt_at = utcnow()
        job.message = "Waiting to read the public company website."
        result["queued"] += 1
    return result


async def process_job(job_id, tenant_id):
    from app.services.discovery import enrich_lead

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
            ).values(status="failed", lease_until=None,
                     message="Enrichment was interrupted three times. Check the website and retry."))
            await db.commit()
            return
        claim = await db.execute(update(EnrichmentJob).where(
            EnrichmentJob.id == job_id, EnrichmentJob.tenant_id == tenant_id,
            or_((EnrichmentJob.status.in_(("queued", "retrying"))) & (EnrichmentJob.next_attempt_at <= now),
                (EnrichmentJob.status == "running") & (EnrichmentJob.lease_until <= now)),
        ).values(status="running", attempts=EnrichmentJob.attempts + 1,
                 lease_until=now + timedelta(minutes=5), message="Reading the public company website."))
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
        source_identity = (lead.company_name, lead.company_website)
        draft = Lead(company_name=lead.company_name, company_website=lead.company_website,
                     email=lead.email, phone=lead.phone, country=lead.country, location=lead.location,
                     timezone=lead.timezone, field_sources=dict(lead.field_sources or {}))
        try:
            if job.attempts > MAX_ATTEMPTS:
                raise RuntimeError("Interrupted too many times")
            read_site = await asyncio.wait_for(enrich_lead(draft, strict=True), timeout=90)
            # Fetching may take time. Respect contact edits made while this job ran.
            await db.refresh(lead)
            if (lead.company_name, lead.company_website) != source_identity:
                raise RuntimeError("Company details changed during enrichment")
            sources = dict(lead.field_sources or {})
            added = []
            for field in ("email", "phone", "company_website"):
                if not getattr(lead, field) and getattr(draft, field):
                    setattr(lead, field, getattr(draft, field))
                    sources[field] = draft.field_sources[field]
                    if field != "company_website":
                        added.append(field)
            lead.field_sources = sources
            if not lead.timezone:
                lead.timezone = draft.timezone
            if draft.enriched_at:
                lead.enriched_at = draft.enriched_at
            job.status = "completed" if added else "no_contacts"
            job.message = (f"Added published {' and '.join(added)}. These contacts are not independently verified."
                           if added else "No new public contacts found." if read_site else
                           "No matching company website found. Add a website and retry.")
        except Exception:
            logger.warning("Enrichment attempt failed for job %s", job.id)
            job.status = "retrying" if job.attempts < MAX_ATTEMPTS else "failed"
            job.next_attempt_at = utcnow() + timedelta(minutes=2 ** job.attempts)
            job.message = ("Could not read the public website; retry scheduled." if job.status == "retrying" else
                           "Could not read the public website after three attempts. Check the website and retry.")
        job.lease_until = None
        audit(db, "lead.enrichment", tenant_id=tenant_id, target_type="lead", target_id=lead.id,
              detail={"status": job.status, "attempts": job.attempts})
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
