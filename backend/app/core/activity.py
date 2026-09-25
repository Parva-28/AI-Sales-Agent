"""
Cross-cutting activity helpers: audit log, notifications and usage metering.
They add rows to the caller's session; the caller commits.
"""

from typing import Any, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import AuditLog, Notification, UsageRecord, utcnow


def audit(
    db: AsyncSession,
    action: str,
    *,
    tenant_id: Optional[str] = None,
    actor_user_id: Optional[str] = None,
    actor_email: str = "system",
    target_type: Optional[str] = None,
    target_id: Optional[str] = None,
    detail: Optional[dict[str, Any]] = None,
    ip: Optional[str] = None,
) -> None:
    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_user_id=actor_user_id,
            actor_email=actor_email,
            action=action,
            target_type=target_type,
            target_id=target_id,
            detail=detail or {},
            ip=ip,
        )
    )


def notify(db: AsyncSession, tenant_id: str, type_: str, title: str, body: str = "", link: Optional[str] = None) -> None:
    db.add(Notification(tenant_id=tenant_id, type=type_, title=title, body=body, link=link))


def record_usage(db: AsyncSession, tenant_id: str, kind: str, quantity: float = 1, ref_id: Optional[str] = None) -> None:
    db.add(UsageRecord(tenant_id=tenant_id, kind=kind, quantity=quantity, ref_id=ref_id))


async def usage_by_kind_this_month(db: AsyncSession, tenant_id: str, kinds: tuple[str, ...]) -> dict[str, float]:
    """This month's usage for several kinds in one round trip; a kind with none is 0."""
    now = utcnow()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    rows = (await db.execute(
        select(UsageRecord.kind, func.coalesce(func.sum(UsageRecord.quantity), 0)).where(
            UsageRecord.tenant_id == tenant_id,
            UsageRecord.kind.in_(kinds),
            UsageRecord.created_at >= month_start,
        ).group_by(UsageRecord.kind)
    )).all()
    totals = {kind: float(total) for kind, total in rows}
    return {kind: totals.get(kind, 0.0) for kind in kinds}


async def usage_this_month(db: AsyncSession, tenant_id: str, kind: str) -> float:
    now = utcnow()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    result = await db.execute(
        select(func.coalesce(func.sum(UsageRecord.quantity), 0)).where(
            UsageRecord.tenant_id == tenant_id,
            UsageRecord.kind == kind,
            UsageRecord.created_at >= month_start,
        )
    )
    return float(result.scalar_one())
