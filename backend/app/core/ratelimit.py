"""
Shared counters for the limits that are not allowed to drift.

The in-process limiter counts what one instance saw. With several instances the
real limit becomes whatever was configured multiplied by however many happen to
be warm, and every cold start resets it to zero. For a throttle that is fine —
it exists to keep one impatient client from flooding the API, and being a little
generous costs nothing.

It is not fine for the handful of routes where the limit *is* the control: the
ones that spend money on a model or a phone call, and the one that stands
between an attacker and an account. Those count here instead, in a row every
instance can see.

The window is part of the key, so nothing has to be reset or trimmed while it is
in use: a new window is a new row, and the old one is simply never read again.
`session_cleanup` sweeps them up.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionLocal
from app.models.db_models import RateCounter, utcnow

logger = logging.getLogger(__name__)

# Routes where exceeding the limit costs real money or real security, with the
# limit and the window in seconds. Everything not listed keeps the in-process
# throttle alone.
SHARED_LIMITS: dict[str, tuple[int, int]] = {
    # Credential stuffing: the whole point of the limit is that it holds across
    # every instance an attacker's requests might land on.
    "POST /api/v1/auth/login": (10, 60),
    # Each of these starts paid work — an account, a model run, a phone call.
    "POST /api/v1/auth/register": (5, 60),
    "POST /api/v1/business/analyze": (6, 60),
    "POST /api/v1/discovery/run": (6, 60),
    "POST /api/v1/calls/dial": (20, 60),
}


def window_start(window_seconds: int, now: Optional[datetime] = None) -> datetime:
    """The start of the fixed window this instant falls in.

    Fixed windows rather than a sliding log: one row per window per caller is
    cheap, and the worst case — a burst straddling a boundary — is a limit that
    is briefly twice as generous, which is the right way for a spend cap to be
    wrong.
    """
    moment = now or utcnow()
    epoch = int(moment.replace(tzinfo=moment.tzinfo or timezone.utc).timestamp())
    return datetime.fromtimestamp(epoch - (epoch % window_seconds), tz=timezone.utc)


async def hit(db: AsyncSession, bucket: str, limit: int, window_seconds: int,
              now: Optional[datetime] = None) -> tuple[bool, int]:
    """Count one request against a shared bucket. Returns (allowed, count).

    The increment is a single conditional UPDATE returning the new value, so two
    instances arriving together cannot both read the same number and each
    believe they are under the limit.
    """
    start = window_start(window_seconds, now)

    for _ in range(2):
        result = await db.execute(
            update(RateCounter)
            .where(RateCounter.bucket == bucket, RateCounter.window_start == start)
            .values(count=RateCounter.count + 1)
            .returning(RateCounter.count))
        row = result.first()
        if row is not None:
            await db.commit()
            count = int(row[0])
            return count <= limit, count

        # No row for this window yet. Insert it already holding this request.
        db.add(RateCounter(bucket=bucket, window_start=start, count=1))
        try:
            await db.commit()
            return 1 <= limit, 1
        except IntegrityError:
            # Another instance created it first; go round again and update it.
            await db.rollback()

    # Two collisions in a row means heavy contention on this exact bucket, which
    # is itself a reason to refuse rather than to wave the request through.
    logger.warning("Could not settle the shared rate counter for %s", bucket)
    return False, limit + 1


async def check(bucket: str, limit: int, window_seconds: int) -> tuple[bool, int]:
    """`hit` with its own session, for callers that do not have one.

    A database that cannot answer must not take the API down with it: the
    in-process limiter has already run by this point, so failing open here falls
    back to per-instance limiting rather than to no limiting at all.
    """
    try:
        async with SessionLocal() as db:
            return await hit(db, bucket, limit, window_seconds)
    except SQLAlchemyError:
        logger.exception("Shared rate limiting is unavailable; falling back to per-instance")
        return True, 0


async def purge_old(db: AsyncSession, older_than_hours: int = 24) -> int:
    """Drop counters whose window is long gone. Called by the cleanup job."""
    cutoff = utcnow() - timedelta(hours=max(1, older_than_hours))
    result = await db.execute(delete(RateCounter).where(RateCounter.window_start < cutoff))
    return result.rowcount or 0


async def current_count(db: AsyncSession, bucket: str, window_seconds: int) -> int:
    """What a bucket stands at, without counting a request against it."""
    row = (await db.execute(select(RateCounter.count).where(
        RateCounter.bucket == bucket,
        RateCounter.window_start == window_start(window_seconds)))).scalar_one_or_none()
    return int(row or 0)
