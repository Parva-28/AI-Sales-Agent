from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.activity import audit
from app.core.entitlements import ensure_active
from app.core.security import CurrentUser, client_ip, get_current_user
from app.core.serializers import discovered_contact_out, enrichment_job_out
from app.db import get_db
from app.models.db_models import DiscoveredContact, DoNotCall, EmailSuppression, EnrichmentJob, Lead
from app.routers.lead_segments import LeadFilters
from app.routers.leads import _apply_filters, _get_lead
from app.services import enrichment as enrichment_service
from app.services import hunter
from app.services.enrichment import enqueue_leads, identity_of, missing_fields, originally_missing
from app.services.timezones import resolve_timezone
from app.services.website_finder import clean_website, identity_problem, is_directory

router = APIRouter(prefix="/enrichment", tags=["Enrichment"])


class EnqueueIn(BaseModel):
    leadIds: list[str] | None = Field(default=None, min_length=1, max_length=5000)
    filters: LeadFilters = Field(default_factory=LeadFilters)
    retry: bool = False


def _worker_enabled() -> bool:
    return settings.run_scheduler or settings.runs_work_in_process


@router.post("", status_code=202)
async def enqueue(body: EnqueueIn, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    ensure_active(current.tenant)
    f = body.filters
    query = _apply_filters(select(Lead), current.tenant_id, f.q, f.status, f.origin, f.minFit, f.source,
                           f.hot, f.hasPhone, f.runId, f.oppType,
                           f.location or None, f.industry or None, f.withinDays or None)
    if body.leadIds is not None:
        query = query.where(Lead.id.in_(body.leadIds))
    leads = (await db.execute(query)).scalars().all()
    result = await enqueue_leads(db, current.tenant_id, leads, retry=body.retry)
    audit(db, "enrichment.queued", tenant_id=current.tenant_id, actor_user_id=current.id, detail=result)
    await db.commit()
    if result["queued"]:
        enrichment_service.run_soon()
    return {**result, "workerEnabled": _worker_enabled()}


@router.get("")
async def progress(leadId: str | None = None, limit: int = Query(20, ge=1, le=100),
                   current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    conditions = [EnrichmentJob.tenant_id == current.tenant_id]
    if leadId:
        conditions.append(EnrichmentJob.lead_id == leadId)
    counts = dict((await db.execute(select(EnrichmentJob.status, func.count(EnrichmentJob.id))
                                    .where(*conditions).group_by(EnrichmentJob.status))).all())
    rows = (await db.execute(select(EnrichmentJob, Lead).join(Lead, Lead.id == EnrichmentJob.lead_id)
                             .where(*conditions, Lead.tenant_id == current.tenant_id)
                             .order_by(EnrichmentJob.updated_at.desc()).limit(limit))).all()
    # Contacts written to leads after they were generated, by who found them.
    found = (await db.execute(select(DiscoveredContact.kind, DiscoveredContact.provider, func.count(DiscoveredContact.id))
                              .where(DiscoveredContact.tenant_id == current.tenant_id,
                                     DiscoveredContact.status == "applied")
                              .group_by(DiscoveredContact.kind, DiscoveredContact.provider))).all()
    leads_enriched = (await db.execute(select(func.count(func.distinct(DiscoveredContact.lead_id))).where(
        DiscoveredContact.tenant_id == current.tenant_id, DiscoveredContact.status == "applied"))).scalar_one()
    # Candidates only matter while the lead still lacks that field.
    to_review = (await db.execute(select(func.count(DiscoveredContact.id)).join(
        Lead, Lead.id == DiscoveredContact.lead_id).where(
        DiscoveredContact.tenant_id == current.tenant_id, Lead.tenant_id == current.tenant_id,
        DiscoveredContact.status == "candidate",
        or_(and_(DiscoveredContact.kind == "email", or_(Lead.email.is_(None), Lead.email == "")),
            and_(DiscoveredContact.kind == "phone", or_(Lead.phone.is_(None), Lead.phone == "")))))).scalar_one()
    # Split by tool and by field, so a provider is only ever credited with what it found
    # (Hunter returns emails only; every phone comes from the Website Contact Scraper).
    discovered = {"leadsEnriched": leads_enriched, "emails": 0, "phones": 0, "toReview": to_review, "byProvider": {}}
    for kind, provider, count in found:
        field = "emails" if kind == "email" else "phones"
        discovered[field] += count
        tally = discovered["byProvider"].setdefault(provider, {"emails": 0, "phones": 0})
        tally[field] += count
    return {"counts": counts, "workerEnabled": _worker_enabled(), "discovered": discovered, "items": [
        {"id": job.id, "leadId": lead.id, "name": lead.prospect_name or lead.company_name or "Unnamed lead",
         "status": job.status, "outcome": job.outcome, "attempts": job.attempts, "message": job.message,
         "nextAttemptAt": job.next_attempt_at.isoformat(), "updatedAt": job.updated_at.isoformat()}
        for job, lead in rows]}


async def _view(db: AsyncSession, lead: Lead) -> dict:
    job = (await db.execute(select(EnrichmentJob).where(
        EnrichmentJob.tenant_id == lead.tenant_id, EnrichmentJob.lead_id == lead.id))).scalar_one_or_none()
    contacts = (await db.execute(select(DiscoveredContact).where(
        DiscoveredContact.tenant_id == lead.tenant_id, DiscoveredContact.lead_id == lead.id)
        .order_by(DiscoveredContact.found_at))).scalars().all()
    problem = identity_problem(identity_of(lead))
    phone_blocked = bool(lead.phone) and (await db.execute(select(DoNotCall.id).where(
        DoNotCall.tenant_id == lead.tenant_id, DoNotCall.phone == lead.phone))).first() is not None
    email_blocked = bool(lead.email) and (await db.execute(select(EmailSuppression.id).where(
        EmailSuppression.tenant_id == lead.tenant_id,
        func.lower(EmailSuppression.email) == (lead.email or "").lower()))).first() is not None
    return {
        "leadId": lead.id,
        "leadWebsite": lead.company_website,
        "missingNow": missing_fields(lead),
        # Before any enrichment: from the job when there is one, else the lead as it stands.
        "originalMissing": (job.original_missing if job and job.original_missing else originally_missing(lead)),
        "identity": {"sufficient": problem is None, "reason": problem or ""},
        "job": enrichment_job_out(job) if job else None,
        "contacts": [discovered_contact_out(c, lead) for c in contacts],
        "suppressed": {"phone": phone_blocked, "email": email_blocked},
        "config": {"websiteSearch": bool(settings.tavily_api_key), "hunter": hunter.configured(),
                   "workerEnabled": _worker_enabled()},
    }


@router.get("/leads/{lead_id}")
async def lead_view(lead_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Everything the lead page's Contact Discovery section shows, from persisted state only."""
    return await _view(db, await _get_lead(db, current, lead_id))


class RunIn(BaseModel):
    # A website the user supplies, e.g. when automatic discovery is not configured.
    website: Optional[str] = Field(default=None, max_length=300)


def _clean_website(raw: str) -> str:
    try:
        url = clean_website(raw)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    if is_directory(url):
        raise HTTPException(422, "That is a directory or social profile. Enter the company's own website.")
    return url


# Outcomes after which a typed website may replace the one on the lead: the lead's
# site could not be found, confirmed or read. Otherwise the lead's own value stays.
WEBSITE_PROBLEMS = {"website_not_found", "website_discovery_unconfigured", "website_ambiguous", "website_uncertain",
                    "website_unreachable", "website_js_rendered", "insufficient_identity"}


@router.post("/leads/{lead_id}/run", status_code=202)
async def run_for_lead(lead_id: str, body: RunIn, request: Request, current: CurrentUser = Depends(get_current_user),
                       db: AsyncSession = Depends(get_db)):
    """Find missing contacts for one existing lead ("Find missing contacts" / Retry)."""
    ensure_active(current.tenant)
    lead = await _get_lead(db, current, lead_id)
    if not missing_fields(lead):
        raise HTTPException(409, "This lead already has an email and a phone; nothing is missing.")
    if body.website and body.website.strip():
        website = _clean_website(body.website)
        if website.rstrip("/") != (lead.company_website or "").rstrip("/"):
            job = (await db.execute(select(EnrichmentJob).where(
                EnrichmentJob.tenant_id == current.tenant_id, EnrichmentJob.lead_id == lead.id))).scalar_one_or_none()
            replaceable = (not lead.company_website or is_directory(lead.company_website)
                           or (job is not None and job.outcome in WEBSITE_PROBLEMS))
            if not replaceable:
                raise HTTPException(409, "This lead already has a website. Change it under Contact & company "
                                         "if it is wrong, then search again.")
            lead.company_website = website
            lead.field_sources = {**(lead.field_sources or {}), "company_website": "user"}
    problem = identity_problem(identity_of(lead))
    if problem:
        raise HTTPException(422, f"{problem} Add the company website to search.")
    result = await enqueue_leads(db, current.tenant_id, [lead], retry=True)
    audit(db, "enrichment.requested", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="lead", target_id=lead.id,
          detail={**result, "website": lead.company_website}, ip=client_ip(request))
    await db.commit()
    if result["queued"]:
        enrichment_service.run_soon()
    return await _view(db, lead)


async def _get_contact(db: AsyncSession, current: CurrentUser, contact_id: str) -> DiscoveredContact:
    contact = await db.get(DiscoveredContact, contact_id)
    if not contact or contact.tenant_id != current.tenant_id:
        raise HTTPException(404, "Contact not found")
    return contact


@router.post("/contacts/{contact_id}/accept")
async def accept_contact(contact_id: str, request: Request, current: CurrentUser = Depends(get_current_user),
                         db: AsyncSession = Depends(get_db)):
    """A person confirms a candidate or alternate: it fills the lead's field if that is still empty."""
    contact = await _get_contact(db, current, contact_id)
    lead = await _get_lead(db, current, contact.lead_id)
    current_value = getattr(lead, contact.kind)
    if current_value and current_value.lower() != contact.value.lower():
        raise HTTPException(409, f"This lead already has a {contact.kind}. Clear it first to use this one.")
    if not current_value:
        setattr(lead, contact.kind, contact.value)
        # Hunter answers only email questions, so a phone is always the scraper's.
        src = (f"hunter_api:{contact.value.split('@')[1]}" if contact.provider == "hunter" and contact.kind == "email"
               else f"company_website:{contact.source_url}")
        lead.field_sources = {**(lead.field_sources or {}), contact.kind: src}
        if contact.kind == "phone" and not lead.timezone:
            lead.timezone = resolve_timezone(None, lead.country, lead.location, lead.phone)
    contact.status = "applied"
    contact.review_reason = f"Confirmed by {current.user.email}."
    audit(db, "enrichment.contact_accepted", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="lead", target_id=lead.id,
          detail={"kind": contact.kind, "provider": contact.provider}, ip=client_ip(request))
    await db.commit()
    return await _view(db, lead)


@router.post("/contacts/{contact_id}/dismiss")
async def dismiss_contact(contact_id: str, request: Request, current: CurrentUser = Depends(get_current_user),
                          db: AsyncSession = Depends(get_db)):
    """Reject a found contact. It is kept (so it is not suggested again) but never written to the lead."""
    contact = await _get_contact(db, current, contact_id)
    lead = await _get_lead(db, current, contact.lead_id)
    if contact.status == "applied" and (getattr(lead, contact.kind) or "").lower() == contact.value.lower():
        raise HTTPException(409, f"This {contact.kind} is on the lead. Edit the lead to remove it first.")
    contact.status = "dismissed"
    contact.review_reason = f"Dismissed by {current.user.email}."
    audit(db, "enrichment.contact_dismissed", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="lead", target_id=lead.id,
          detail={"kind": contact.kind, "provider": contact.provider}, ip=client_ip(request))
    await db.commit()
    return await _view(db, lead)
