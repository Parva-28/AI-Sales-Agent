"""
Platform administration — tenants, plan/quota control, product-validation
approval queue, audit logs, fraud flags and platform usage. Platform admins only.
"""

from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.activity import audit, notify
from app.core.security import CurrentUser, client_ip, require_platform_admin
from app.core.serializers import audit_out, fraud_out, profile_out, tenant_out
from app.db import get_db
from app.models.db_models import (AuditLog, BusinessProfile, Call, Campaign, CampaignLead, FraudFlag, Lead, Tenant,
                                  UsageRecord, User, utcnow)
from app.routers.billing import PLANS, apply_plan

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/overview")
async def overview(_: CurrentUser = Depends(require_platform_admin), db: AsyncSession = Depends(get_db)):
    month_start = utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    tenants = (await db.execute(select(Tenant))).scalars().all()
    usage = dict((await db.execute(select(UsageRecord.kind, func.sum(UsageRecord.quantity))
                                   .where(UsageRecord.created_at >= month_start).group_by(UsageRecord.kind))).all())
    return {
        "tenants": len(tenants),
        "activeTrials": sum(1 for t in tenants if t.plan == "trial" and t.status == "active"),
        "paying": sum(1 for t in tenants if t.plan != "trial" and t.status == "active"),
        "suspended": sum(1 for t in tenants if t.status == "suspended"),
        "mrr": sum(PLANS.get(t.plan, PLANS["trial"])["priceMonthly"] for t in tenants if t.status == "active"),
        "users": (await db.execute(select(func.count(User.id)))).scalar_one(),
        "leadsTotal": (await db.execute(select(func.count(Lead.id)))).scalar_one(),
        "callsThisMonth": (await db.execute(select(func.count(Call.id)).where(Call.created_at >= month_start))).scalar_one(),
        "voiceMinutesThisMonth": round(float(usage.get("voice_seconds") or 0) / 60, 1),
        "aiRequestsThisMonth": int(usage.get("ai_request") or 0),
        "pendingApprovals": (await db.execute(select(func.count(BusinessProfile.id))
                                              .where(BusinessProfile.validation_status == "needs_review"))).scalar_one(),
        "openFraudFlags": (await db.execute(select(func.count(FraudFlag.id)).where(FraudFlag.resolved.is_(False)))).scalar_one(),
        "campaignsTotal": (await db.execute(select(func.count(Campaign.id)))).scalar_one(),
        "campaignsRunning": (await db.execute(select(func.count(Campaign.id))
                                              .where(Campaign.status.in_(("running", "scheduled"))))).scalar_one(),
    }


@router.get("/campaigns")
async def campaigns(status: Optional[str] = None, limit: int = Query(50, le=200),
                    _: CurrentUser = Depends(require_platform_admin), db: AsyncSession = Depends(get_db)):
    """Every tenant's calling campaigns, newest first.

    Campaigns are what actually dial people, so an administrator needs to see them
    across the platform — a workspace quietly running calls out of hours, or a
    campaign stuck retrying, is invisible from the per-tenant views.
    """
    query = select(Campaign, Tenant.name).join(Tenant, Tenant.id == Campaign.tenant_id)
    if status:
        query = query.where(Campaign.status == status)
    rows = (await db.execute(query.order_by(Campaign.created_at.desc()).limit(limit))).all()

    enrolled = dict((await db.execute(
        select(CampaignLead.campaign_id, func.count(CampaignLead.id)).group_by(CampaignLead.campaign_id))).all())
    calls = dict((await db.execute(
        select(Call.campaign_id, func.count(Call.id)).where(Call.campaign_id.is_not(None))
        .group_by(Call.campaign_id))).all())

    return {"items": [{
        "id": c.id,
        "tenantId": c.tenant_id,
        "tenantName": tenant_name,
        "name": c.name,
        "status": c.status,
        "mode": c.mode,
        "language": c.language,
        "window": f"{c.window_start}-{c.window_end}",
        "timezone": "lead" if c.respect_lead_timezone else c.default_timezone,
        "maxAttempts": c.max_attempts,
        "recurrence": c.recurrence,
        "runCount": c.run_count,
        "enrolled": enrolled.get(c.id, 0),
        "callsPlaced": calls.get(c.id, 0),
        "nextRunAt": c.next_run_at.isoformat() if c.next_run_at else None,
        "createdAt": c.created_at.isoformat() if c.created_at else None,
    } for c, tenant_name in rows]}


@router.get("/tenants")
async def tenants(_: CurrentUser = Depends(require_platform_admin), db: AsyncSession = Depends(get_db)):
    month_start = utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    rows = (await db.execute(select(Tenant).order_by(Tenant.created_at.desc()))).scalars().all()
    usage = (await db.execute(select(UsageRecord.tenant_id, UsageRecord.kind, func.sum(UsageRecord.quantity))
                              .where(UsageRecord.created_at >= month_start)
                              .group_by(UsageRecord.tenant_id, UsageRecord.kind))).all()
    by_tenant: dict[str, dict] = {}
    for tid, kind, qty in usage:
        by_tenant.setdefault(tid, {})[kind] = float(qty or 0)
    owners = {u.tenant_id: u.email for u in (await db.execute(select(User).where(User.role.in_(("owner", "platform_admin"))))).scalars()}
    profiles = {p.tenant_id: p.validation_status for p in (await db.execute(select(BusinessProfile))).scalars()}
    return [{
        **tenant_out(t),
        "ownerEmail": owners.get(t.id),
        "validationStatus": profiles.get(t.id, "pending"),
        "usage": {"leads": int(by_tenant.get(t.id, {}).get("lead_created", 0)),
                  "voiceMinutes": round(by_tenant.get(t.id, {}).get("voice_seconds", 0) / 60, 1),
                  "aiRequests": int(by_tenant.get(t.id, {}).get("ai_request", 0))},
    } for t in rows]


class TenantPatch(BaseModel):
    plan: Optional[str] = None
    status: Optional[str] = None
    leadQuota: Optional[int] = None
    voiceMinutesQuota: Optional[int] = None
    extendTrialDays: Optional[int] = None


@router.patch("/tenants/{tenant_id}")
async def update_tenant(tenant_id: str, body: TenantPatch, request: Request,
                        current: CurrentUser = Depends(require_platform_admin), db: AsyncSession = Depends(get_db)):
    t = await db.get(Tenant, tenant_id)
    if not t:
        raise HTTPException(404, "Tenant not found")
    if body.plan:
        if body.plan not in PLANS:
            raise HTTPException(400, "Unknown plan")
        apply_plan(t, body.plan)
    if body.status:
        if body.status not in ("active", "suspended"):
            raise HTTPException(400, "Status must be active or suspended")
        t.status = body.status
        notify(db, t.id, "account.status", f"Workspace {body.status}",
               "Contact support if you have questions." if body.status == "suspended" else "Your workspace is active again.")
    if body.leadQuota is not None:
        t.lead_quota = body.leadQuota
    if body.voiceMinutesQuota is not None:
        t.voice_minutes_quota = body.voiceMinutesQuota
    if body.extendTrialDays:
        t.trial_ends_at = max(t.trial_ends_at or utcnow(), utcnow()) + timedelta(days=body.extendTrialDays)
    audit(db, "admin.tenant_updated", tenant_id=t.id, actor_user_id=current.id, actor_email=current.user.email,
          target_type="tenant", target_id=t.id, detail=body.model_dump(exclude_none=True), ip=client_ip(request))
    await db.commit()
    return tenant_out(t)


@router.get("/approvals")
async def approvals(status: str = "needs_review", _: CurrentUser = Depends(require_platform_admin),
                    db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(BusinessProfile, Tenant).join(Tenant, Tenant.id == BusinessProfile.tenant_id)
                             .where(BusinessProfile.validation_status == status)
                             .order_by(BusinessProfile.updated_at.desc()))).all()
    return [{**profile_out(p), "tenant": tenant_out(t)} for p, t in rows]


class Decision(BaseModel):
    decision: str  # approve | reject
    note: str = ""


@router.post("/approvals/{tenant_id}")
async def decide(tenant_id: str, body: Decision, request: Request, current: CurrentUser = Depends(require_platform_admin),
                 db: AsyncSession = Depends(get_db)):
    if body.decision not in ("approve", "reject"):
        raise HTTPException(400, "Decision must be approve or reject")
    p = (await db.execute(select(BusinessProfile).where(BusinessProfile.tenant_id == tenant_id))).scalar_one_or_none()
    if not p:
        raise HTTPException(404, "Profile not found")
    p.validation_status = "approved" if body.decision == "approve" else "rejected"
    if body.note:
        p.validation_reason = body.note
    p.reviewed_by, p.reviewed_at = current.user.email, utcnow()
    notify(db, tenant_id, f"validation.{p.validation_status}",
           "Your offering was approved for AI selling" if body.decision == "approve" else "Your offering was not approved",
           body.note or ("You can now launch AI calling campaigns." if body.decision == "approve" else ""), "/campaigns")
    audit(db, f"admin.validation_{p.validation_status}", tenant_id=tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="business_profile", target_id=p.id, detail={"note": body.note},
          ip=client_ip(request))
    await db.commit()
    return profile_out(p)


@router.get("/audit")
async def audit_logs(tenantId: Optional[str] = None, action: Optional[str] = None, limit: int = Query(200, le=1000),
                     _: CurrentUser = Depends(require_platform_admin), db: AsyncSession = Depends(get_db)):
    q = select(AuditLog)
    if tenantId:
        q = q.where(AuditLog.tenant_id == tenantId)
    if action:
        q = q.where(AuditLog.action.like(f"{action}%"))
    rows = (await db.execute(q.order_by(AuditLog.created_at.desc()).limit(limit))).scalars().all()
    return [audit_out(a) for a in rows]


@router.get("/fraud")
async def fraud_flags(includeResolved: bool = False, _: CurrentUser = Depends(require_platform_admin),
                      db: AsyncSession = Depends(get_db)):
    q = select(FraudFlag)
    if not includeResolved:
        q = q.where(FraudFlag.resolved.is_(False))
    rows = (await db.execute(q.order_by(FraudFlag.created_at.desc()).limit(200))).scalars().all()
    return [fraud_out(f) for f in rows]


@router.post("/fraud/{flag_id}/resolve")
async def resolve_flag(flag_id: str, request: Request, current: CurrentUser = Depends(require_platform_admin),
                       db: AsyncSession = Depends(get_db)):
    f = await db.get(FraudFlag, flag_id)
    if not f:
        raise HTTPException(404, "Flag not found")
    f.resolved = True
    audit(db, "admin.fraud_resolved", tenant_id=f.tenant_id, actor_user_id=current.id, actor_email=current.user.email,
          target_type="fraud_flag", target_id=f.id, ip=client_ip(request))
    await db.commit()
    return fraud_out(f)
