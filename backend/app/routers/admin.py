"""
Platform administration — tenants, plan/quota control, product-validation
approval queue, audit logs, fraud flags and platform usage. Platform admins only.
"""

from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.activity import audit, notify
from app.core.security import CurrentUser, client_ip, require_platform_admin, revoke_user_sessions
from app.core.serializers import audit_out, fraud_out, profile_out, tenant_out, user_out
from app.db import get_db
from app.models.db_models import (AuditLog, BusinessProfile, Call, Campaign, CampaignLead, EmailMessage,
                                  FraudFlag, Lead, RecoveryWorkflow, Tenant, UsageRecord, User, utcnow)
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


# ───────────────────────── Users, lead quality, voice agents, settings ─────────────────────────
# The brief's Admin section asks to manage users, AI voice agents, leads and platform
# settings, and to monitor lead quality and user activity. These are those views.

@router.get("/users")
async def list_users(q: Optional[str] = None, limit: int = Query(200, le=1000),
                     _: CurrentUser = Depends(require_platform_admin), db: AsyncSession = Depends(get_db)):
    query = select(User, Tenant.name).join(Tenant, Tenant.id == User.tenant_id)
    if q:
        like = f"%{q.lower()}%"
        query = query.where(or_(func.lower(User.email).like(like), func.lower(User.name).like(like)))
    rows = (await db.execute(query.order_by(User.created_at.desc()).limit(limit))).all()
    return [{**user_out(u), "tenantName": tenant_name} for u, tenant_name in rows]


class UserPatch(BaseModel):
    isActive: bool


@router.patch("/users/{user_id}")
async def set_user_active(user_id: str, body: UserPatch, request: Request,
                          current: CurrentUser = Depends(require_platform_admin), db: AsyncSession = Depends(get_db)):
    """Suspend or restore one person's access. Login and every token check already refuse
    an inactive user, and suspending also ends their open sessions, so it takes effect now."""
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(404, "User not found")
    if user.id == current.user.id or user.role == "platform_admin":
        raise HTTPException(400, "Platform administrators cannot be suspended from here.")
    user.is_active = body.isActive
    ended = 0 if body.isActive else await revoke_user_sessions(db, user.id, "suspended by a platform administrator")
    audit(db, "admin.user_activated" if body.isActive else "admin.user_suspended", tenant_id=user.tenant_id,
          actor_user_id=current.id, actor_email=current.user.email, target_type="user", target_id=user.id,
          detail={"sessionsEnded": ended}, ip=client_ip(request))
    await db.commit()
    return user_out(user)


def _share(part: int, whole: int) -> int:
    return round(100 * part / whole) if whole else 0


@router.get("/lead-quality")
async def lead_quality(_: CurrentUser = Depends(require_platform_admin), db: AsyncSession = Depends(get_db)):
    """Whether discovery is producing leads anyone can use, per source and per workspace.

    Each group carries plain-language flags when something is wrong: scores too low,
    posts too old, no way to contact anyone, or one source filling everything.
    """
    stale_before = utcnow() - timedelta(days=30)
    names = {t.id: t.name for t in (await db.execute(select(Tenant))).scalars()}
    rows = (await db.execute(select(Lead.tenant_id, Lead.source_platform, Lead.origin, Lead.fit_total, Lead.phone,
                                    Lead.email, Lead.source_posted_at, Lead.status))).all()

    def summarise(group: list) -> dict:
        total = len(group)
        discovered = [r for r in group if r.origin == "discovered"]
        dated = [r for r in discovered if r.source_posted_at]
        stale = sum(1 for r in dated if r.source_posted_at < stale_before)
        contactable = sum(1 for r in group if r.phone or r.email)
        return {"leads": total, "avgFit": round(sum(r.fit_total for r in group) / total) if total else 0,
                "contactablePct": _share(contactable, total), "stalePct": _share(stale, len(dated)),
                "undatedPct": _share(len(discovered) - len(dated), len(discovered)),
                "interested": sum(1 for r in group if r.status in ("interested", "handed_off"))}

    def flags(s: dict) -> list[str]:
        out = []
        if s["leads"] >= 5 and s["avgFit"] < 40:
            out.append("low fit scores")
        if s["stalePct"] > 50:
            out.append("mostly older than 30 days")
        if s["leads"] >= 5 and s["contactablePct"] < 10:
            out.append("almost no contact details")
        return out

    by_source: dict[str, list] = {}
    by_tenant: dict[str, list] = {}
    for r in rows:
        by_source.setdefault(r.source_platform or "Unknown", []).append(r)
        by_tenant.setdefault(r.tenant_id, []).append(r)

    sources = [{"source": name, **summarise(group), "flags": flags(summarise(group))}
               for name, group in by_source.items()]
    workspaces = []
    for tenant_id, group in by_tenant.items():
        s = summarise(group)
        count, top = max((sum(1 for r in group if r.source_platform == p), p or "Unknown")
                         for p in {r.source_platform for r in group})
        top_pct = _share(count, len(group))
        issues = flags(s) + ([f"{top_pct}% from one source"] if len(group) >= 10 and top_pct > 60 else [])
        workspaces.append({"tenantId": tenant_id, "tenantName": names.get(tenant_id, tenant_id), **s,
                           "topSource": top, "topSourcePct": top_pct, "flags": issues})
    return {"overall": summarise(list(rows)),
            "sources": sorted(sources, key=lambda x: x["leads"], reverse=True),
            "workspaces": sorted(workspaces, key=lambda x: (len(x["flags"]), x["leads"]), reverse=True)}


@router.get("/voice-agents")
async def voice_agents(_: CurrentUser = Depends(require_platform_admin), db: AsyncSession = Depends(get_db)):
    """Every AI calling agent on the platform — one per campaign — and how its calls went."""
    rows = (await db.execute(select(Campaign, Tenant.name).join(Tenant, Tenant.id == Campaign.tenant_id)
                             .order_by(Campaign.created_at.desc()))).all()
    calls = (await db.execute(select(Call.campaign_id, Call.status, Call.duration_seconds, Call.interest_level,
                                     Call.agent_outcome).where(Call.campaign_id.is_not(None)))).all()
    per: dict[str, list] = {}
    for c in calls:
        per.setdefault(c.campaign_id, []).append(c)
    out = []
    for campaign, tenant_name in rows:
        mine = per.get(campaign.id, [])
        talked = [c for c in mine if c.status == "completed"]
        out.append({
            "campaignId": campaign.id, "tenantId": campaign.tenant_id, "tenantName": tenant_name,
            "campaign": campaign.name, "agentName": campaign.agent_name, "language": campaign.language,
            "status": campaign.status, "calls": len(mine), "connected": len(talked),
            "connectRatePct": _share(len(talked), len(mine)),
            "avgSeconds": round(sum(c.duration_seconds or 0 for c in talked) / len(talked)) if talked else 0,
            "hot": sum(1 for c in mine if c.interest_level == "hot"),
            "handoffs": sum(1 for c in mine if c.agent_outcome in ("handoff", "interested")),
            "optOuts": sum(1 for c in mine if c.agent_outcome in ("not_interested", "do_not_call")),
            "voicemails": sum(1 for c in mine if c.status == "voicemail"),
        })
    return out


@router.post("/campaigns/{campaign_id}/pause")
async def pause_any_campaign(campaign_id: str, request: Request, current: CurrentUser = Depends(require_platform_admin),
                             db: AsyncSession = Depends(get_db)):
    """Stop a workspace's agent from dialling — for a campaign calling out of hours, stuck
    retrying, or reported by someone it rang. The workspace is told why it stopped."""
    campaign = await db.get(Campaign, campaign_id)
    if not campaign:
        raise HTTPException(404, "Campaign not found")
    if campaign.status not in ("running", "scheduled"):
        raise HTTPException(409, "Campaign is not running.")
    campaign.status = "paused"
    notify(db, campaign.tenant_id, "campaign.paused_by_admin", f"Campaign '{campaign.name}' was paused",
           "A platform administrator paused this campaign. Contact support to resume it.", f"/campaigns/{campaign.id}")
    audit(db, "admin.campaign_paused", tenant_id=campaign.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="campaign", target_id=campaign.id, ip=client_ip(request))
    await db.commit()
    return {"id": campaign.id, "status": campaign.status}


@router.get("/settings")
async def platform_settings(_: CurrentUser = Depends(require_platform_admin)):
    """How this deployment is configured. Read-only: these come from the environment, so a
    change needs a redeploy rather than a form whose edits would silently not persist."""
    from app.services.gemini_service import gemini_service
    from app.services.voice_service import voice_service

    return {
        "trialDays": settings.trial_days,
        "plans": [{"id": pid, **p} for pid, p in PLANS.items()],
        "billingCurrency": settings.billing_currency,
        "discoveryIntervalHours": settings.discovery_interval_hours,
        "campaignTickSeconds": settings.campaign_tick_seconds,
        "maxConcurrentCallsPerTenant": settings.max_concurrent_calls_per_tenant,
        "callRetryMinutes": settings.call_retry_minutes,
        "callMaxAttempts": settings.call_max_attempts,
        "voiceReplyBudgetSeconds": settings.voice_reply_budget_seconds,
        "callAllowlistNumbers": len(settings.platform_call_allowlist_digits),
        "signupAlertPerIpPerDay": settings.signup_alert_per_ip_per_day,
        "signupBlockPerIpPerDay": settings.signup_block_per_ip_per_day,
        "platformAdmins": len(settings.platform_admin_email_list),
        "aiProvider": settings.ai_provider,
        "aiModel": settings.ai_model or "provider default",
        "integrations": {
            "ai": gemini_service.is_configured(),
            "speech": voice_service.stt_available(),
            "telephony": settings.twilio_configured,
            "payments": bool(settings.stripe_secret_key),
            "webSearch": bool(settings.tavily_api_key),
            "reddit": bool(settings.reddit_client_id and settings.reddit_client_secret),
        },
    }


@router.get("/recovery")
async def recovery_monitoring(days: int = Query(30, ge=1, le=365),
                              _: CurrentUser = Depends(require_platform_admin),
                              db: AsyncSession = Depends(get_db)):
    """Call-drop recovery across every workspace.

    Platform monitoring rather than a second analytics product: the same counts
    the workspace sees on its own funnel, rolled up, plus the two numbers that
    only matter to an operator — drafts nobody has reviewed, and mail the
    provider never accepted.
    """
    since = utcnow() - timedelta(days=days)
    workflows = (await db.execute(select(RecoveryWorkflow)
                                  .where(RecoveryWorkflow.created_at >= since))).scalars().all()
    messages = (await db.execute(select(EmailMessage)
                                 .where(EmailMessage.created_at >= since))).scalars().all()
    names = {t.id: t.name for t in (await db.execute(select(Tenant))).scalars().all()}

    def counts(rows: list, outbound: list) -> dict:
        positive = [w for w in rows if w.reply_intent in
                    ("POSITIVE", "CALLBACK_TIME_PROVIDED", "INTERESTED_BUT_NO_TIME")]
        recovered = len({w.lead_id for w in rows if w.callback_at or w.reply_intent in
                         ("POSITIVE", "CALLBACK_TIME_PROVIDED")})
        return {
            "immediateDrops": len(rows),
            "emailsSent": len([m for m in outbound if m.direction == "outbound"
                               and m.delivery_status in ("sent", "delivered")]),
            "replies": len([m for m in outbound if m.direction == "inbound"]),
            "positiveReplies": len(positive),
            "callbacksScheduled": len([w for w in rows if w.callback_at is not None]),
            "recoveredLeads": recovered,
            "recoveryRate": round(recovered / len(rows) * 100, 1) if rows else 0.0,
            "noResponse": len([w for w in rows if w.status == "no_response"]),
            "optedOut": len([w for w in rows if w.status == "opted_out"]),
            "bounced": len([w for w in rows if w.status == "bounced"]),
            "needsHuman": len([w for w in rows if w.status == "needs_human"]),
            "awaitingApproval": len([w for w in rows if w.status == "awaiting_approval"]),
            "pendingApprovals": len([m for m in outbound if m.direction == "outbound"
                                     and m.approval_status == "pending"]),
            "questionsAnswered": len([m for m in outbound
                                      if m.message_type == "recovery_faq_answer"
                                      and m.delivery_status in ("sent", "delivered")]),
            "failedSends": len([m for m in outbound if m.direction == "outbound"
                                and m.delivery_status == "failed"]),
        }

    by_tenant = []
    for tenant_id in {w.tenant_id for w in workflows} | {m.tenant_id for m in messages}:
        rows = [w for w in workflows if w.tenant_id == tenant_id]
        outbound = [m for m in messages if m.tenant_id == tenant_id]
        if not rows and not outbound:
            continue
        by_tenant.append({"tenantId": tenant_id, "tenantName": names.get(tenant_id, "(removed)"),
                          **counts(rows, outbound)})
    by_tenant.sort(key=lambda r: r["immediateDrops"], reverse=True)

    # The oldest unreviewed draft is the number an operator acts on: a queue that
    # nobody is draining stalls every sequence behind it.
    pending = [m for m in messages if m.direction == "outbound" and m.approval_status == "pending"]
    oldest = min((m.created_at for m in pending), default=None)
    return {
        "days": days,
        "totals": counts(workflows, messages),
        "emailConfigured": settings.email_configured,
        "oldestPendingApprovalAt": oldest,
        "byTenant": by_tenant,
    }
