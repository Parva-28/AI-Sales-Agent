"""
Discovery router — start discovery runs over public sources and track them.
"""

import asyncio
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.activity import audit
from app.core.entitlements import discovery_interval_hours, ensure_lead_gen, remaining_lead_quota, trial_expired
from app.core.security import CurrentUser, client_ip, get_current_user
from app.core.serializers import iso, run_out
from app.config import settings
from app.db import get_db
from app.services import jobs
from app.models.db_models import BusinessProfile, DiscoveryRun, utcnow
from app.services.connectors import SOURCES, list_sources, source_available
from app.services.discovery import default_sources_for, execute_run
from app.services.gemini_service import gemini_service

router = APIRouter(prefix="/discovery", tags=["Discovery"])
_background_tasks: set[asyncio.Task] = set()


class RunRequest(BaseModel):
    keywords: list[str] = Field(default_factory=list)
    industries: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    minFit: int = Field(default=50, ge=0, le=100)
    globalSearch: bool = False
    # The first run, started from onboarding so the customer sees real opportunities
    # before choosing a plan (journey step 4).
    onboarding: bool = False


def start_background_run(run_id: str) -> None:
    """Begin a run that has already been queued as a background job.

    The job row is what guarantees the run happens; this only starts on it
    straight away rather than waiting for the next worker tick, which is what
    keeps the screen responsive on a host that can hold a task. Both paths claim
    the same lease, so starting here and the worker starting later cannot
    advance the run twice.
    """
    task = asyncio.create_task(execute_run(run_id))
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)


@router.get("/sources")
async def sources(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Every source, marked with whether the AI recommends it for this business and why."""
    profile = (await db.execute(select(BusinessProfile).where(BusinessProfile.tenant_id == current.tenant_id))).scalar_one_or_none()
    recommended = set(default_sources_for(current.tenant.account_type, profile))
    reasons = {s.get("id"): s.get("reason") for s in ((profile.buyer_channels if profile else None) or {}).get("sources") or []
               if isinstance(s, dict)}
    return [{**s, "recommended": s["id"] in recommended, "reason": reasons.get(s["id"]) or None} for s in list_sources()]


@router.post("/run", status_code=202)
async def run_discovery(
    body: RunRequest,
    request: Request,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ensure_lead_gen(current.tenant)
    if not gemini_service.is_configured():
        raise HTTPException(503, "No AI provider is configured on the server.")
    profile = (await db.execute(select(BusinessProfile).where(BusinessProfile.tenant_id == current.tenant_id))).scalar_one_or_none()
    if not profile or not profile.analyzed_at:
        raise HTTPException(409, "Complete business onboarding first so the AI knows what you sell.")
    if profile.validation_status == "rejected":
        raise HTTPException(403, "Your offering was not approved for AI selling. Request a manual review.")
    if await remaining_lead_quota(db, current.tenant) <= 0:
        raise HTTPException(402, "Monthly lead quota reached. Upgrade your plan to discover more leads.")
    running = (await db.execute(select(DiscoveryRun.id).where(
        DiscoveryRun.tenant_id == current.tenant_id, DiscoveryRun.status == "running"))).first()
    if running:
        raise HTTPException(409, "A discovery run is already in progress.")

    picked = [s for s in body.sources if s in SOURCES]
    if picked:
        chosen = [s for s in picked if source_available(s)]
        if not chosen:
            raise HTTPException(400, "None of the selected sources are available.")
    else:
        # Left to the AI: its channel plan for this business. Without a plan yet the run
        # makes one before searching (services/discovery._execute), so this stays fast.
        chosen = default_sources_for(current.tenant.account_type, profile) if profile.buyer_channels else []

    run = DiscoveryRun(
        tenant_id=current.tenant_id,
        trigger="onboarding" if body.onboarding else "manual",
        status="running",
        criteria={"keywords": body.keywords, "industries": body.industries,
                  "locations": [] if body.globalSearch else body.locations, "minFit": body.minFit,
                  "autoSources": not picked},
        sources=chosen,
    )
    db.add(run)
    await db.flush()
    audit(db, "discovery.started", tenant_id=current.tenant_id, actor_user_id=current.id, actor_email=current.user.email,
          target_type="discovery_run", target_id=run.id, detail={"sources": chosen}, ip=client_ip(request))
    # Queue it first: the row is what survives this process ending, and it is
    # what a worker on any instance picks the run up from.
    await jobs.enqueue(db, "discovery_run", key=run.id,
                       payload={"runId": run.id}, tenant_id=current.tenant_id)
    await db.commit()
    if settings.runs_work_in_process:
        start_background_run(run.id)
    return run_out(run)


@router.get("/schedule")
async def schedule(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Journey step 8, made visible: whether discovery re-scans on its own, and when next.

    Mirrors the scheduler's own rules (scheduler.scheduled_discovery), which checks
    every 30 minutes, so the next time is approximate. `pausedReason` says why a
    workspace that asked for continuous discovery is not getting it.
    """
    tenant = current.tenant
    hours = discovery_interval_hours(tenant.plan)
    profile = (await db.execute(select(BusinessProfile).where(BusinessProfile.tenant_id == tenant.id))).scalar_one_or_none()
    last = (await db.execute(select(DiscoveryRun).where(DiscoveryRun.tenant_id == tenant.id)
                             .order_by(DiscoveryRun.started_at.desc()).limit(1))).scalar_one_or_none()
    paused = None
    if not tenant.lead_gen_enabled:
        paused = "Lead Generation is not part of your subscription."
    elif tenant.status != "active":
        paused = "This workspace is suspended."
    elif trial_expired(tenant):
        paused = "Your free trial has ended."
    elif not profile or not profile.analyzed_at:
        paused = "Finish your business profile first."
    elif profile.validation_status == "rejected":
        paused = "Your offering was not approved."
    enabled = bool(tenant.continuous_discovery)
    next_at = None
    if enabled and not paused:
        next_at = max(utcnow(), last.started_at + timedelta(hours=hours)) if last else utcnow()
    return {"enabled": enabled, "intervalHours": hours, "pausedReason": paused if enabled else None,
            "lastRunAt": iso(last.started_at) if last else None, "lastTrigger": last.trigger if last else None,
            "running": bool(last and last.status == "running"), "nextRunAt": iso(next_at)}


@router.get("/runs")
async def list_runs(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(
        select(DiscoveryRun).where(DiscoveryRun.tenant_id == current.tenant_id)
        .order_by(DiscoveryRun.started_at.desc()).limit(20)
    )).scalars().all()
    return [run_out(r) for r in rows]


@router.get("/runs/{run_id}")
async def get_run(run_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    run = await db.get(DiscoveryRun, run_id)
    if not run or run.tenant_id != current.tenant_id:
        raise HTTPException(404, "Run not found")
    return run_out(run)
