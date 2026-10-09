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
from app.core import ratelimit
from app.core.locks import job_lock
from app.db import SessionLocal
from app.models.db_models import (AuthSession, BackgroundJob, BusinessProfile, DiscoveryRun,
                                  Tenant, utcnow)
from app.services import (booking, campaign_engine, delivery, email_outbox, enrichment, enrichment_cache, jobs,
                          recovery_runner, sms_outbox)
from app.services.discovery import reclaim_stuck_runs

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
        # A run whose worker was stopped mid-chunk still says "running", which
        # would make this sweep skip that tenant forever. Free those first.
        await reclaim_stuck_runs(db)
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
            # (discovery._chunk_fetch), so a re-planned profile takes effect here too. Sources the
            # user picked by hand, or a run from before the flag existed, are kept.
            keep = bool(last and not criteria.get("autoSources"))
            run = DiscoveryRun(tenant_id=tenant.id, trigger="scheduled", status="running", criteria=criteria,
                               sources=list(last.sources) if keep else [])
            db.add(run)
            await db.flush()
            run_ids.append(run.id)
        await db.commit()
    # Queued, not awaited: a sweep across tenants can take many minutes, and the
    # worker advances each run one bounded chunk at a time so no single
    # invocation has to hold the whole thing.
    async with SessionLocal() as db:
        for run_id in run_ids:
            run = await db.get(DiscoveryRun, run_id)
            await jobs.enqueue(db, "discovery_run", key=run_id,
                               payload={"runId": run_id},
                               tenant_id=run.tenant_id if run else None)
        await db.commit()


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
        # Shared rate-limit windows are keyed by the window they belong to, so an
        # old row is never read again — it just needs sweeping up.
        counters = await ratelimit.purge_old(db)
        # Finished jobs are kept a week: long enough to answer "did that call
        # ever get analysed?", short enough that the table stays small.
        jobs_removed = await db.execute(delete(BackgroundJob).where(
            BackgroundJob.status.in_(("done", "failed")),
            BackgroundJob.finished_at < utcnow() - timedelta(days=7)))
        await db.commit()
    cached = await enrichment_cache.purge_expired()
    if result.rowcount:
        logger.info("Removed %s sign-in sessions that ended over 30 days ago", result.rowcount)
    if cached:
        logger.info("Removed %s expired contact-discovery cache entries", cached)
    if counters or jobs_removed.rowcount:
        logger.info("Removed %s stale rate counters and %s finished jobs",
                    counters, jobs_removed.rowcount)


async def session_cleanup() -> None:
    await locked("session_cleanup", 600, remove_finished_sessions)


async def delivery_tick() -> None:
    # Each delivery holds its own two-minute lease; this only stops two
    # instances from claiming the same batch at the same moment.
    await locked("delivery_tick", 300, delivery.tick)


async def email_outbox_tick() -> None:
    # Each message holds its own lease, the same as deliveries do.
    await locked("email_outbox_tick", 300, email_outbox.tick)


async def work_jobs() -> None:
    # A discovery run whose worker stopped is put back on the queue first, so it
    # carries on within a tick of its lease expiring instead of at the next sweep.
    async with SessionLocal() as db:
        await reclaim_stuck_runs(db)
    await jobs.tick()


async def jobs_tick() -> None:
    # Each job holds its own lease, the same as deliveries and outbox messages;
    # this only stops two instances claiming the same batch in the same second.
    await locked("jobs_tick", 300, work_jobs)


async def recovery_tick() -> None:
    # Sends recovery follow-ups and closes sequences that ran out of attempts.
    # It runs every 15 seconds so the first email reaches someone who just hung
    # up within a minute, and it must never run twice at once: two instances
    # advancing one workflow would email the prospect twice.
    await locked("recovery_tick", 600, recovery_runner.tick)


async def sms_outbox_tick() -> None:
    # Each message holds its own lease, like the email outbox; this only stops
    # two instances claiming the same batch in the same second.
    await locked("sms_outbox_tick", 300, sms_outbox.tick)


async def booking_tick() -> None:
    # Places the follow-up call for a booking link nobody used. Each invite is
    # also claimed under its own lease, so even two holders of this lock could
    # not both ring the same prospect.
    await locked("booking_tick", 600, booking.followup_tick)


def start() -> None:
    scheduler.add_job(campaign_tick, "interval", seconds=settings.campaign_tick_seconds,
                      id="campaign_tick", max_instances=1, coalesce=True)
    scheduler.add_job(discovery_tick, "interval", minutes=30, id="discovery_tick", max_instances=1, coalesce=True)
    scheduler.add_job(enrichment_tick, "interval", seconds=30, id="enrichment_tick", max_instances=1, coalesce=True)
    scheduler.add_job(session_cleanup, "interval", hours=24, id="session_cleanup", max_instances=1, coalesce=True)
    scheduler.add_job(delivery_tick, "interval", seconds=15, id="delivery_tick", max_instances=1, coalesce=True)
    scheduler.add_job(email_outbox_tick, "interval", seconds=10, id="email_outbox_tick", max_instances=1, coalesce=True)
    scheduler.add_job(recovery_tick, "interval", seconds=15, id="recovery_tick", max_instances=1, coalesce=True)
    scheduler.add_job(jobs_tick, "interval", seconds=20, id="jobs_tick", max_instances=1, coalesce=True)
    scheduler.add_job(sms_outbox_tick, "interval", seconds=10, id="sms_outbox_tick", max_instances=1, coalesce=True)
    scheduler.add_job(booking_tick, "interval", seconds=30, id="booking_tick", max_instances=1, coalesce=True)
    scheduler.start()
    logger.info("Scheduler started (campaign tick every %ss, discovery check every 30m)", settings.campaign_tick_seconds)


def shutdown() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
