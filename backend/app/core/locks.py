"""
Leased locks for background jobs.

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

from app.db import SessionLocal
from app.models.db_models import JobLock, utcnow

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
