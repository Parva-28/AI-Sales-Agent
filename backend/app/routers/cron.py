"""
Cron triggers for the background jobs.

On an always-on host the jobs are driven by the in-process scheduler. On a
serverless host there is no process between requests, so the same jobs are
driven by an external scheduler calling these endpoints instead.

Only the trigger changes. Each endpoint calls the identical function the
scheduler calls, so the database lease, the batch size, the idempotency keys
and the retry behaviour are the ones already in production — there is no second
code path that could dial a prospect twice or email them again.

That also makes the endpoints safe to call carelessly, which matters because
cron delivery is at-least-once: two overlapping invocations of the same job do
not both run it, because `JobLock` lets exactly one hold the lease and the other
returns `skipped`.

Authentication is a shared secret, not a session: the caller is a scheduler, not
a user. With no secret configured the endpoints refuse every request, so leaving
them mounted on a host that does not need them exposes nothing.
"""

import asyncio
import hmac
import logging
import time
from typing import Any, Callable, Coroutine

from fastapi import APIRouter, Header, HTTPException, Request

from app.config import settings
from app.services import scheduler

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/cron", tags=["cron"])

# A job that overruns this is not failed — its own lease still protects it — but
# the response says so, which is how a too-slow job gets noticed.
SOFT_BUDGET_SECONDS = 50

JOBS: dict[str, Callable[[], Coroutine[Any, Any, None]]] = {
    "campaign": scheduler.campaign_tick,
    "delivery": scheduler.delivery_tick,
    "email-outbox": scheduler.email_outbox_tick,
    "recovery": scheduler.recovery_tick,
    "jobs": scheduler.jobs_tick,
    "enrichment": scheduler.enrichment_tick,
    "discovery": scheduler.discovery_tick,
    "session-cleanup": scheduler.session_cleanup,
}


def _authorise(request: Request, authorization: str | None) -> None:
    """Accept only a caller that knows the shared secret.

    Compared in constant time, and the same 401 is returned whether the secret
    was wrong or absent — a scheduler needs no more detail than that, and an
    attacker probing the endpoint learns nothing from the difference.
    """
    if not settings.cron_secret:
        raise HTTPException(404, "Not found")

    presented = ""
    if authorization and authorization.lower().startswith("bearer "):
        presented = authorization[7:].strip()
    if not presented:
        # Some schedulers can only set a query string or a custom header.
        presented = (request.headers.get("x-cron-secret")
                     or request.query_params.get("secret") or "").strip()
    if not presented or not hmac.compare_digest(presented, settings.cron_secret):
        logger.warning("Rejected an unauthenticated cron request for %s", request.url.path)
        raise HTTPException(401, "Unauthorized")


@router.get("/{job}")
@router.post("/{job}")
async def run_job(job: str, request: Request,
                  authorization: str | None = Header(default=None)) -> dict[str, Any]:
    """Run one background job, if this instance can take its lease.

    Answers 200 for both "ran" and "another instance already holds it", because
    a skipped tick is normal and a scheduler should not retry it.
    """
    _authorise(request, authorization)
    runner = JOBS.get(job)
    if runner is None:
        raise HTTPException(404, f"Unknown job. Known jobs: {', '.join(sorted(JOBS))}")

    started = time.monotonic()
    try:
        await runner()
    except asyncio.CancelledError:
        # The platform stopped the invocation. The lease expires on its own and
        # the next tick resumes; nothing is lost because the work is claimed in
        # the database rather than held in memory.
        logger.warning("Cron job %s was cancelled by the platform", job)
        raise
    except Exception:
        logger.exception("Cron job %s failed", job)
        raise HTTPException(500, "The job failed. See the server logs.")

    elapsed = round(time.monotonic() - started, 2)
    if elapsed > SOFT_BUDGET_SECONDS:
        logger.warning("Cron job %s took %ss, which is close to a serverless limit", job, elapsed)
    return {"job": job, "ok": True, "seconds": elapsed, "overBudget": elapsed > SOFT_BUDGET_SECONDS}


@router.get("")
async def list_jobs(request: Request,
                    authorization: str | None = Header(default=None)) -> dict[str, Any]:
    """The jobs this build can run, for wiring a scheduler up against."""
    _authorise(request, authorization)
    return {"jobs": sorted(JOBS), "schedulerInProcess": settings.run_scheduler}
