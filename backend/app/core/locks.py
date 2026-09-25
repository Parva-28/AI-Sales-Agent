"""
Leased locks for background jobs, and the per-call claim a live call's turn takes.

The campaign engine and continuous discovery must not run twice at the same
moment: two instances would dial the same prospect twice. APScheduler's
max_instances only guards one process, so the lease lives in the database and
every instance competes for it. A holder that crashes blocks nothing — the
lease expires and the next tick takes over.

Works identically on SQLite and PostgreSQL (a conditional UPDATE, not a
dialect-specific advisory lock).
"""

import logging
import os
import socket
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
from datetime import timedelta
from uuid import uuid4

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionLocal
from app.models.db_models import Call, JobLock, utcnow

logger = logging.getLogger(__name__)

# Identifies this process in the lock row, so a stolen or stale lease is traceable.
HOLDER = f"{socket.gethostname()}:{os.getpid()}:{uuid4().hex[:6]}"


async def acquire(name: str, ttl_seconds: int) -> bool:
    now = utcnow()
    expires = now + timedelta(seconds=ttl_seconds)
    async with SessionLocal() as db:
        # Free or expired lease: take it. Nobody else can match the same row.
        taken = await db.execute(update(JobLock).where(JobLock.name == name, JobLock.expires_at <= now)
                                 .values(holder=HOLDER, acquired_at=now, expires_at=expires))
        if taken.rowcount == 1:
            await db.commit()
            return True
        if await db.get(JobLock, name) is not None:
            return False  # Held by a live instance.
        try:
            db.add(JobLock(name=name, holder=HOLDER, acquired_at=now, expires_at=expires))
            await db.commit()
            return True
        except IntegrityError:
            await db.rollback()  # Another instance inserted the row first.
            return False


async def release(name: str) -> None:
    async with SessionLocal() as db:
        await db.execute(update(JobLock).where(JobLock.name == name, JobLock.holder == HOLDER)
                         .values(expires_at=utcnow()))
        await db.commit()


async def claim_call_turn(db: AsyncSession, call: Call) -> bool:
    """Take `call` for one conversational turn; False if another turn got there first.

    A turn reads the call, answers it, and saves the whole transcript back. Two
    requests for the same call at once — a webhook retry arriving while the first
    attempt is still running, a double submit — would each save what they loaded,
    and the later save would erase the other's turn, its language and its side
    effects. So before writing anything, a turn updates the call's row on
    condition that it is still as it was loaded. The row then stays locked until
    the turn commits (PostgreSQL holds the row lock; SQLite its write lock), so a
    second request for the same call waits, finds the row has moved on, and gets
    False. Other calls are not held up on PostgreSQL.

    Must be the session's first write: an earlier flush of the call would be
    compared against itself.
    """
    result = await db.execute(update(Call).where(Call.id == call.id, Call.turn_count == call.turn_count)
                              .values(turn_count=call.turn_count)
                              .execution_options(synchronize_session=False))
    return result.rowcount == 1


@asynccontextmanager
async def job_lock(name: str, ttl_seconds: int) -> AsyncIterator[bool]:
    """Yield True when this instance may run `name`, False when another one is.

    ttl_seconds must comfortably exceed the job's normal runtime: an overrun
    lets another instance start the job while this one is still working.
    """
    held = await acquire(name, ttl_seconds)
    try:
        yield held
    finally:
        if held:
            try:
                await release(name)
            except Exception:  # Releasing is an optimisation; the lease expires anyway.
                logger.warning("Could not release job lock %s; it expires on its own", name)
