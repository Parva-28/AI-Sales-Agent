"""
Reuse of public lookups: a site's scrape, a web search, a Hunter answer.

Several leads often name the same company, and a retry asks the same question
again. Reading the same website twice in an hour is impolite, and asking Hunter
twice spends a credit twice. Rows expire; an expired row is simply ignored and
overwritten. Failures are never cached, so a site that was down is tried again.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any, Optional

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal
from app.models.db_models import EnrichmentCache, utcnow


async def get(key: str) -> Optional[dict[str, Any]]:
    async with SessionLocal() as db:
        row = (await db.execute(select(EnrichmentCache).where(EnrichmentCache.key == key[:300]))).scalar_one_or_none()
        if row is None or row.expires_at <= utcnow():
            return None
        return {**(row.payload or {}), "_cachedAt": row.created_at.isoformat()}


async def put(key: str, payload: dict[str, Any], ttl: timedelta) -> None:
    key = key[:300]
    async with SessionLocal() as db:
        await db.execute(delete(EnrichmentCache).where(EnrichmentCache.key == key))
        db.add(EnrichmentCache(key=key, payload=payload, created_at=utcnow(), expires_at=utcnow() + ttl))
        try:
            await db.commit()
        except IntegrityError:
            await db.rollback()  # another worker stored the same answer a moment earlier


async def purge_expired() -> int:
    async with SessionLocal() as db:
        result = await db.execute(delete(EnrichmentCache).where(EnrichmentCache.expires_at <= utcnow()))
        await db.commit()
        return result.rowcount or 0
