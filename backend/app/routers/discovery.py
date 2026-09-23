"""
Discovery router — start discovery runs over public sources and track them.
"""

import asyncio

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.activity import audit
from app.core.entitlements import ensure_lead_gen, remaining_lead_quota
from app.core.security import CurrentUser, client_ip, get_current_user
from app.core.serializers import run_out
from app.db import get_db
from app.models.db_models import BusinessProfile, DiscoveryRun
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


def start_background_run(run_id: str) -> None:
    task = asyncio.create_task(execute_run(run_id))
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)


@router.get("/sources")
async def sources(current: CurrentUser = Depends(get_current_user)):
    return list_sources()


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

    requested = [s for s in body.sources if s in SOURCES] or default_sources_for(current.tenant.account_type)
    chosen = [s for s in requested if source_available(s)]
    if not chosen:
        raise HTTPException(400, "None of the selected sources are available.")

    run = DiscoveryRun(
        tenant_id=current.tenant_id,
        trigger="manual",
        status="running",
        criteria={"keywords": body.keywords, "industries": body.industries,
                  "locations": [] if body.globalSearch else body.locations, "minFit": body.minFit},
        sources=chosen,
    )
    db.add(run)
    await db.flush()
    audit(db, "discovery.started", tenant_id=current.tenant_id, actor_user_id=current.id, actor_email=current.user.email,
          target_type="discovery_run", target_id=run.id, detail={"sources": chosen}, ip=client_ip(request))
    await db.commit()
    start_background_run(run.id)
    return run_out(run)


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
