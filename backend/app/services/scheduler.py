"""
Background jobs: the campaign engine tick and continuous lead discovery.
"""

import logging
from datetime import timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

from app.config import settings
from app.core.entitlements import trial_expired
from app.db import SessionLocal
from app.models.db_models import BusinessProfile, DiscoveryRun, Tenant, utcnow
from app.services import campaign_engine, enrichment
from app.services.discovery import DEFAULT_SOURCES, execute_run

logger = logging.getLogger(__name__)
scheduler = AsyncIOScheduler(timezone="UTC")


async def discovery_tick() -> None:
    """Continuous discovery: re-scan public sources for tenants that opted in."""
    cutoff = utcnow() - timedelta(hours=settings.discovery_interval_hours)
    run_ids: list[str] = []
    async with SessionLocal() as db:
        tenants = (await db.execute(select(Tenant).where(
            Tenant.continuous_discovery.is_(True), Tenant.lead_gen_enabled.is_(True), Tenant.status == "active"))).scalars().all()
        for tenant in tenants:
            if trial_expired(tenant):
                continue
            profile = (await db.execute(select(BusinessProfile).where(BusinessProfile.tenant_id == tenant.id))).scalar_one_or_none()
            if not profile or not profile.analyzed_at or profile.validation_status == "rejected":
                continue
            last = (await db.execute(select(DiscoveryRun).where(DiscoveryRun.tenant_id == tenant.id)
                                     .order_by(DiscoveryRun.started_at.desc()).limit(1))).scalar_one_or_none()
            if last and (last.status == "running" or last.started_at > cutoff):
                continue
            criteria = dict(last.criteria) if last else {"minFit": 50}
            criteria.pop("queries", None)
            run = DiscoveryRun(tenant_id=tenant.id, trigger="scheduled", status="running", criteria=criteria,
                               sources=(last.sources if last else DEFAULT_SOURCES))
            db.add(run)
            await db.flush()
            run_ids.append(run.id)
        await db.commit()
    for run_id in run_ids:
        await execute_run(run_id)


def start() -> None:
    scheduler.add_job(campaign_engine.tick, "interval", seconds=settings.campaign_tick_seconds,
                      id="campaign_tick", max_instances=1, coalesce=True)
    scheduler.add_job(discovery_tick, "interval", minutes=30, id="discovery_tick", max_instances=1, coalesce=True)
    scheduler.add_job(enrichment.tick, "interval", seconds=30, id="enrichment_tick", max_instances=1, coalesce=True)
    scheduler.start()
    logger.info("Scheduler started (campaign tick every %ss, discovery check every 30m)", settings.campaign_tick_seconds)


def shutdown() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
