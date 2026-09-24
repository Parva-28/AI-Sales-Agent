from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.activity import audit
from app.core.entitlements import ensure_active
from app.core.security import CurrentUser, get_current_user
from app.db import get_db
from app.models.db_models import EnrichmentJob, Lead
from app.routers.lead_segments import LeadFilters
from app.routers.leads import _apply_filters
from app.services.enrichment import enqueue_leads

router = APIRouter(prefix="/enrichment", tags=["Enrichment"])


class EnqueueIn(BaseModel):
    leadIds: list[str] | None = Field(default=None, min_length=1, max_length=5000)
    filters: LeadFilters = Field(default_factory=LeadFilters)
    retry: bool = False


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
    return {**result, "workerEnabled": settings.run_scheduler}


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
    return {"counts": counts, "workerEnabled": settings.run_scheduler, "items": [
        {"id": job.id, "leadId": lead.id, "name": lead.prospect_name or lead.company_name or "Unnamed lead",
         "status": job.status, "attempts": job.attempts, "message": job.message,
         "nextAttemptAt": job.next_attempt_at.isoformat(), "updatedAt": job.updated_at.isoformat()}
        for job, lead in rows]}
