"""
Background jobs: the campaign engine tick and continuous lead discovery.

Every job takes a leased lock before it runs, so several API instances can be
deployed without dialling a prospect twice or starting a discovery run twice.
APScheduler's max_instances only guards a single process.
"""

import logging
from datetime import timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import delete, or_, select

from app.config import settings
from app.core.entitlements import discovery_interval_hours, trial_expired
from app.core.locks import job_lock
from app.db import SessionLocal
from app.models.db_models import AuthSession, BusinessProfile, DiscoveryRun, Tenant, utcnow
from app.services import campaign_engine, delivery, email_outbox, enrichment, recovery_runner
from app.services.discovery import execute_run

logger = logging.getLogger(__name__)
scheduler = AsyncIOScheduler(timezone="UTC")


async def locked(name: str, ttl_seconds: int, job) -> None:
    """Run `job` only if this instance holds the lease for `name`."""
    async with job_lock(name, ttl_seconds) as held:
        if not held:
            logger.debug("Skipping %s — another instance holds the lease", name)
            return
        await job()


async def campaign_tick() -> None:
    # A tick places calls, so the lease must outlast a slow telephony provider.
    await locked("campaign_tick", max(300, settings.campaign_tick_seconds * 10), campaign_engine.tick)


async def enrichment_tick() -> None:
    # Individual jobs already hold their own five-minute lease; this only stops
    # two instances from claiming the same batch in the same second.
    await locked("enrichment_tick", 300, enrichment.tick)


async def scheduled_discovery() -> None:
    """Continuous discovery: re-scan public sources for tenants that opted in."""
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
            cutoff = utcnow() - timedelta(hours=discovery_interval_hours(tenant.plan))
            if last and (last.status == "running" or last.started_at > cutoff):
                continue
            criteria = dict(last.criteria) if last else {"minFit": 50}
            criteria.pop("queries", None)
            # A run left to the AI resolves its sources again from the channel plan
            # (execute_run), so a re-planned profile takes effect here too. Sources the
            # user picked by hand, or a run from before the flag existed, are kept.
            keep = bool(last and not criteria.get("autoSources"))
            run = DiscoveryRun(tenant_id=tenant.id, trigger="scheduled", status="running", criteria=criteria,
                               sources=list(last.sources) if keep else [])
            db.add(run)
            await db.flush()
            run_ids.append(run.id)
        await db.commit()
    for run_id in run_ids:
        await execute_run(run_id)


async def discovery_tick() -> None:
    # A full discovery sweep across tenants can take many minutes.
    await locked("discovery_tick", 3600, scheduled_discovery)


async def remove_finished_sessions() -> None:
    """Delete sign-in sessions that ended long ago.

    A revoked or expired session stops granting access immediately; this only
    stops the table growing forever, and keeps a month of history for anyone
    reviewing where an account was signed in."""
    cutoff = utcnow() - timedelta(days=30)
    async with SessionLocal() as db:
        result = await db.execute(delete(AuthSession).where(
            or_(AuthSession.revoked_at < cutoff, AuthSession.expires_at < cutoff)))
        await db.commit()
    if result.rowcount:
        logger.info("Removed %s sign-in sessions that ended over 30 days ago", result.rowcount)


async def session_cleanup() -> None:
    await locked("session_cleanup", 600, remove_finished_sessions)


async def delivery_tick() -> None:
    # Each delivery holds its own two-minute lease; this only stops two
    # instances from claiming the same batch at the same moment.
    await locked("delivery_tick", 300, delivery.tick)


async def email_outbox_tick() -> None:
    # Each message holds its own lease, the same as deliveries do.
    await locked("email_outbox_tick", 300, email_outbox.tick)


async def recovery_tick() -> None:
    # Sends recovery follow-ups and closes sequences that ran out of attempts.
    # Nothing here is urgent to the minute, but it must never run twice at once:
    # two instances advancing one workflow would email the prospect twice.
    await locked("recovery_tick", 600, recovery_runner.tick)


def start() -> None:
    scheduler.add_job(campaign_tick, "interval", seconds=settings.campaign_tick_seconds,
                      id="campaign_tick", max_instances=1, coalesce=True)
    scheduler.add_job(discovery_tick, "interval", minutes=30, id="discovery_tick", max_instances=1, coalesce=True)
    scheduler.add_job(enrichment_tick, "interval", seconds=30, id="enrichment_tick", max_instances=1, coalesce=True)
    scheduler.add_job(session_cleanup, "interval", hours=24, id="session_cleanup", max_instances=1, coalesce=True)
    scheduler.add_job(delivery_tick, "interval", seconds=15, id="delivery_tick", max_instances=1, coalesce=True)
    scheduler.add_job(email_outbox_tick, "interval", seconds=20, id="email_outbox_tick", max_instances=1, coalesce=True)
    scheduler.add_job(recovery_tick, "interval", minutes=5, id="recovery_tick", max_instances=1, coalesce=True)
    scheduler.start()
    logger.info("Scheduler started (campaign tick every %ss, discovery check every 30m)", settings.campaign_tick_seconds)


def shutdown() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
