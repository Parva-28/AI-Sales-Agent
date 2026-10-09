"""
Deferred work that survives the process it was created in.

`asyncio.create_task` works on a host that keeps its process running: the task
outlives the response that started it. On a host that stops the process once the
response is sent, the task is simply killed — usually part-way through, with no
record that it was ever meant to happen. Losing a call analysis that way strands
a lead nobody will look at again.

So the intent is written down first and a worker claims it later, which is what
`deliveries` and the email outbox already do. This is the same design with a
handler registry in front, so a new kind of deferred work is a function and a
line in HANDLERS rather than another table.

Two properties matter more than anything else here:

Enqueueing is idempotent. `(kind, key)` is unique, so a provider webhook that
retries, or two instances handling the same event, produce one row and therefore
one execution — not two analyses racing to write the same call.

Nothing is lost by a crash. A claimed job holds a lease, not a flag; if the
worker dies the lease expires and the next tick picks the job up again. That is
why every handler must be safe to run twice — each one either checks whether the
work is already done or is naturally idempotent.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import Any, Awaitable, Callable, Optional

from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionLocal
from app.models.db_models import BackgroundJob, utcnow

logger = logging.getLogger(__name__)

# Tasks started by run_soon, kept so the event loop does not drop them half-way.
_running: set[asyncio.Task] = set()


def run_soon() -> None:
    """Work through due jobs now, in this process, instead of at the next tick.

    Only where this process stays alive to finish (settings.runs_work_in_process).
    It claims jobs under the same lease as the worker, so it cannot run one twice.
    Call it after the commit that queued the job.
    """
    from app.config import settings

    if not settings.runs_work_in_process:
        return
    task = asyncio.create_task(tick())
    _running.add(task)
    task.add_done_callback(_running.discard)

# Waits after the 1st, 2nd, … failed attempt. Deferred work is not urgent to the
# second, and a provider or model that is briefly down should not burn attempts.
BACKOFF_SECONDS = (30, 120, 600, 1800, 7200)
MAX_ATTEMPTS = len(BACKOFF_SECONDS) + 1
# Comfortably longer than any handler's normal runtime, so a slow job is not
# picked up a second time while it is still working.
LEASE_SECONDS = 300
BATCH_SIZE = 5

# A handler returns True when it did a chunk of work and more remains, so the
# job should be put back rather than closed. Anything falsy means finished.
Handler = Callable[[dict[str, Any]], Awaitable[Optional[bool]]]


async def _run_call_analysis(payload: dict[str, Any]) -> Optional[bool]:
    """Analyse a finished call. Safe to run twice — it returns early if done."""
    from app.services.call_analysis import analyze_call_background

    call_id = str(payload.get("callId") or "")
    if call_id:
        await analyze_call_background(call_id)
    return False


async def _run_discovery(payload: dict[str, Any]) -> Optional[bool]:
    """Advance one discovery run by one bounded chunk.

    Returns True while the run has more to do, which puts the job back for the
    next invocation. That is what keeps a sweep that takes minutes inside a host
    that allows seconds.
    """
    from app.services.discovery import advance_run

    run_id = str(payload.get("runId") or "")
    if not run_id:
        return False
    return await advance_run(run_id)


HANDLERS: dict[str, Handler] = {
    "call_analysis": _run_call_analysis,
    "discovery_run": _run_discovery,
}


async def enqueue(db: AsyncSession, kind: str, key: str, *, payload: Optional[dict[str, Any]] = None,
                  tenant_id: Optional[str] = None, delay_seconds: int = 0) -> Optional[BackgroundJob]:
    """Record work to be done. The caller commits.

    Returns the existing row when this work is already queued, so enqueueing
    twice is not an error and does not produce a second execution. A job that
    already ran and finished is *not* revived: finishing is what "done" means.
    """
    if kind not in HANDLERS:
        raise ValueError(f"Unknown job kind '{kind}'")

    existing = (await db.execute(select(BackgroundJob).where(
        BackgroundJob.kind == kind, BackgroundJob.key == key))).scalar_one_or_none()
    if existing is not None:
        return existing

    job = BackgroundJob(kind=kind, key=key, payload=payload or {}, tenant_id=tenant_id,
                        next_attempt_at=utcnow() + timedelta(seconds=max(0, delay_seconds)))
    db.add(job)
    try:
        await db.flush()
    except IntegrityError:
        # Another instance enqueued the same work between the read and the write.
        await db.rollback()
        return (await db.execute(select(BackgroundJob).where(
            BackgroundJob.kind == kind, BackgroundJob.key == key))).scalar_one_or_none()
    return job


async def revive(db: AsyncSession, kind: str, key: str, *, payload: Optional[dict[str, Any]] = None,
                 tenant_id: Optional[str] = None) -> Optional[BackgroundJob]:
    """Queue work again whose job row was closed although the work itself is unfinished.

    `enqueue` never does this, on purpose. It is for work whose own record is the
    better judge of whether it is done — a discovery run still marked running after
    the process driving it stopped. The caller commits.
    """
    job = (await db.execute(select(BackgroundJob).where(
        BackgroundJob.kind == kind, BackgroundJob.key == key))).scalar_one_or_none()
    if job is None:
        return await enqueue(db, kind, key, payload=payload, tenant_id=tenant_id)
    if job.status != "pending":
        job.status, job.attempts, job.finished_at, job.last_error = "pending", 0, None, ""
        job.next_attempt_at, job.lease_until = utcnow(), None
    return job


async def process(job_id: str) -> None:
    """Run one claimed job and record what happened."""
    async with SessionLocal() as db:
        job = await db.get(BackgroundJob, job_id)
        if job is None or job.status != "pending":
            return
        handler = HANDLERS.get(job.kind)
        if handler is None:
            # The build no longer knows this kind. Failing it is better than
            # retrying forever against a handler that will never exist.
            job.status, job.last_error = "failed", f"No handler for '{job.kind}'"
            job.finished_at = utcnow()
            await db.commit()
            return
        job.attempts += 1
        payload = dict(job.payload or {})
        await db.commit()

    failure, more = "", False
    try:
        more = bool(await handler(payload))
    except asyncio.CancelledError:
        # The platform stopped the invocation. Leave the row pending: the lease
        # expires and the next tick runs it again from the top, which is safe
        # because every handler tolerates being run twice.
        logger.warning("Background job %s was cancelled; it will be retried", job_id)
        raise
    except Exception as exc:
        logger.exception("Background job %s (%s) failed", job_id, payload)
        failure = f"{type(exc).__name__}: {exc}"[:300]

    async with SessionLocal() as db:
        job = await db.get(BackgroundJob, job_id)
        if job is None or job.status != "pending":
            return
        job.lease_until = None
        if not failure:
            job.last_error = ""
            if more:
                # The chunk succeeded and there is more to do, so this is not an
                # attempt spent: put it straight back without eating into the
                # retry budget that exists for genuine failures.
                job.attempts = max(0, job.attempts - 1)
                job.next_attempt_at = utcnow()
            else:
                job.status, job.finished_at = "done", utcnow()
            await db.commit()
            if more:
                # Start the next chunk now rather than at the next tick: a discovery
                # run is a dozen chunks, and waiting a tick between each was most of
                # its running time. The same claim and lease apply either way.
                run_soon()
            return
        job.last_error = failure
        if job.attempts >= MAX_ATTEMPTS:
            job.status, job.finished_at = "failed", utcnow()
            logger.warning("Background job %s gave up after %s attempts: %s",
                           job_id, job.attempts, failure)
        else:
            job.next_attempt_at = utcnow() + timedelta(seconds=BACKOFF_SECONDS[job.attempts - 1])
        await db.commit()


async def tick() -> None:
    """Claim the jobs that are due and run them."""
    now = utcnow()
    async with SessionLocal() as db:
        due = (await db.execute(select(BackgroundJob.id).where(
            BackgroundJob.status == "pending",
            BackgroundJob.next_attempt_at <= now,
            or_(BackgroundJob.lease_until.is_(None), BackgroundJob.lease_until <= now),
        ).order_by(BackgroundJob.next_attempt_at).limit(BATCH_SIZE))).scalars().all()
        if not due:
            return
        claimed: list[str] = []
        for job_id in due:
            # The UPDATE decides the winner, not the read: a second instance
            # matching the same row finds the lease already taken.
            taken = await db.execute(update(BackgroundJob).where(
                BackgroundJob.id == job_id, BackgroundJob.status == "pending",
                or_(BackgroundJob.lease_until.is_(None), BackgroundJob.lease_until <= now),
            ).values(lease_until=now + timedelta(seconds=LEASE_SECONDS)))
            if taken.rowcount == 1:
                claimed.append(job_id)
        await db.commit()

    for result in await asyncio.gather(*(process(job_id) for job_id in claimed), return_exceptions=True):
        if isinstance(result, Exception):
            logger.error("Background worker failed; the lease will expire: %s", type(result).__name__)
