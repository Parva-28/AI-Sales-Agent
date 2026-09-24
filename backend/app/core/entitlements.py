"""
Subscription entitlements: trial expiry, product access and monthly quotas.
"""

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.activity import usage_this_month
from app.models.db_models import Tenant, utcnow


# Journey step 8: every plan discovers continuously; a bigger plan re-scans more often.
# Growth uses the operator's DISCOVERY_INTERVAL_HOURS.
DISCOVERY_EVERY_HOURS = {"trial": 24, "starter": 12, "enterprise": 2}


def discovery_interval_hours(plan: str) -> int:
    return DISCOVERY_EVERY_HOURS.get(plan, settings.discovery_interval_hours)


def trial_expired(tenant: Tenant) -> bool:
    return tenant.plan == "trial" and tenant.trial_ends_at is not None and tenant.trial_ends_at < utcnow()


def ensure_active(tenant: Tenant) -> None:
    if tenant.status == "suspended":
        raise HTTPException(403, "This workspace is suspended.")
    if trial_expired(tenant):
        raise HTTPException(402, "Your free trial has ended. Choose a plan to continue.")


def ensure_lead_gen(tenant: Tenant) -> None:
    ensure_active(tenant)
    if not tenant.lead_gen_enabled:
        raise HTTPException(403, "Lead Generation is not part of your subscription. Enable it under Plans.")


def ensure_calling(tenant: Tenant) -> None:
    ensure_active(tenant)
    if not tenant.calling_enabled:
        raise HTTPException(403, "AI Calling is not part of your subscription. Enable it under Plans.")


async def remaining_lead_quota(db: AsyncSession, tenant: Tenant) -> int:
    used = await usage_this_month(db, tenant.id, "lead_created")
    return max(0, tenant.lead_quota - int(used))


async def remaining_voice_seconds(db: AsyncSession, tenant: Tenant) -> int:
    used = await usage_this_month(db, tenant.id, "voice_seconds")
    return max(0, tenant.voice_minutes_quota * 60 - int(used))
