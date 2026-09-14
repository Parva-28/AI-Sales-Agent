"""
Rule-based fraud detection. Each rule raises a FraudFlag for platform admins to
review; high-severity flags on signup also block the action.
"""

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import Call, FraudFlag, User, utcnow

DISPOSABLE_EMAIL_DOMAINS = {
    "mailinator.com", "guerrillamail.com", "10minutemail.com", "tempmail.com", "temp-mail.org",
    "yopmail.com", "trashmail.com", "getnada.com", "dispostable.com", "sharklasers.com",
    "maildrop.cc", "throwawaymail.com", "fakeinbox.com", "mintemail.com", "emailondeck.com",
}

MAX_SIGNUPS_PER_IP_PER_DAY = 3
MAX_CALLS_PER_TENANT_PER_HOUR = 120


def _flag(db: AsyncSession, rule: str, severity: str, detail: str, tenant_id=None, user_id=None) -> FraudFlag:
    flag = FraudFlag(rule=rule, severity=severity, detail=detail, tenant_id=tenant_id, user_id=user_id)
    db.add(flag)
    return flag


async def check_signup(db: AsyncSession, email: str, ip: str) -> list[FraudFlag]:
    """Returns flags raised for this signup attempt. A 'high' flag means block."""
    flags: list[FraudFlag] = []
    domain = email.split("@")[-1].lower()
    if domain in DISPOSABLE_EMAIL_DOMAINS:
        flags.append(_flag(db, "disposable_email", "high", f"Signup attempt with disposable email domain {domain}"))

    if ip:
        since = utcnow() - timedelta(days=1)
        count = (
            await db.execute(select(func.count(User.id)).where(User.signup_ip == ip, User.created_at >= since))
        ).scalar_one()
        if count >= MAX_SIGNUPS_PER_IP_PER_DAY:
            flags.append(_flag(db, "signup_velocity", "high", f"{count} signups from IP {ip} in the last 24h"))
    return flags


async def check_call_velocity(db: AsyncSession, tenant_id: str) -> bool:
    """True if the tenant is within safe call volume; raises a flag otherwise."""
    since = utcnow() - timedelta(hours=1)
    count = (
        await db.execute(select(func.count(Call.id)).where(Call.tenant_id == tenant_id, Call.created_at >= since))
    ).scalar_one()
    if count >= MAX_CALLS_PER_TENANT_PER_HOUR:
        existing = (
            await db.execute(
                select(FraudFlag.id).where(
                    FraudFlag.tenant_id == tenant_id,
                    FraudFlag.rule == "call_velocity",
                    FraudFlag.created_at >= since,
                )
            )
        ).first()
        if not existing:
            _flag(db, "call_velocity", "high", f"{count} calls placed in the last hour", tenant_id=tenant_id)
        return False
    return True
