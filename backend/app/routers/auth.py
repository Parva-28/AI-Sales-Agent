"""
Auth router — registration (starts a free trial workspace), login, current user.
"""

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.activity import audit
from app.core.fraud import check_signup
from app.core.security import (
    CurrentUser, client_ip, get_current_user, hash_password, revoke_session, revoke_user_sessions,
    rotate_session, session_live, start_session, verify_password,
)
from app.core.serializers import tenant_out, user_out
from app.db import get_db
from app.services.telephony import delete_recordings
from app.models.db_models import (
    AgentSession, AuditLog, AuthSession, BusinessProfile, Call, Campaign, CampaignLead, Delivery, DiscoveryRun, DoNotCall,
    FraudFlag, Lead, Match, Meeting, Notification, TalentProfile, Tenant, UsageRecord, User, EnrichmentJob,
    LeadSegment, BookingInvite, SmsMessage, CrmConnection, DiscoveredContact, utcnow,
)

router = APIRouter(prefix="/auth", tags=["Auth"])


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    company_name: str = Field(default="", max_length=200, alias="companyName")
    account_type: str = Field(default="business", alias="accountType", pattern="^(individual|business)$")

    model_config = {"populate_by_name": True}


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


async def _session_payload(db: AsyncSession, user: User, tenant: Tenant, request: Request) -> dict:
    tokens = await start_session(db, user, request)
    return {**tokens, "user": user_out(user), "tenant": tenant_out(tenant)}


@router.post("/register")
async def register(body: RegisterRequest, request: Request, db: AsyncSession = Depends(get_db)):
    email = body.email.lower()
    if (await db.execute(select(User.id).where(User.email == email))).first():
        raise HTTPException(409, "An account with this email already exists")

    workspace_name = body.company_name.strip()
    if len(workspace_name) < 2:
        if body.account_type != "individual":
            raise HTTPException(422, "Company name is required for business accounts.")
        workspace_name = body.name.strip()  # individuals without a brand sell under their own name

    ip = client_ip(request)
    flags = await check_signup(db, email, ip)
    if any(f.severity == "high" for f in flags):
        await db.commit()  # persist the fraud flags for admin review
        raise HTTPException(403, "Signup could not be completed. Please use a business email or contact support.")

    tenant = Tenant(
        name=workspace_name,
        account_type=body.account_type,
        plan="trial",
        trial_ends_at=utcnow() + timedelta(days=settings.trial_days),
        lead_quota=100,
        voice_minutes_quota=30,
    )
    db.add(tenant)
    await db.flush()

    role = "platform_admin" if email in settings.platform_admin_email_list else "owner"
    user = User(
        tenant_id=tenant.id,
        email=email,
        name=body.name.strip(),
        password_hash=hash_password(body.password),
        role=role,
        signup_ip=ip,
        last_login_at=utcnow(),
    )
    db.add(user)
    db.add(BusinessProfile(tenant_id=tenant.id, company_name=tenant.name))
    await db.flush()
    audit(db, "auth.register", tenant_id=tenant.id, actor_user_id=user.id, actor_email=email,
          target_type="tenant", target_id=tenant.id, detail={"plan": "trial"}, ip=ip)
    payload = await _session_payload(db, user, tenant, request)
    await db.commit()
    return payload


@router.post("/login")
async def login(body: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    email = body.email.lower()
    user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    ip = client_ip(request)
    if not user or not verify_password(body.password, user.password_hash):
        audit(db, "auth.login_failed", actor_email=email, ip=ip)
        await db.commit()
        raise HTTPException(401, "Invalid email or password")
    if not user.is_active:
        raise HTTPException(403, "This account is disabled")
    tenant = await db.get(Tenant, user.tenant_id)
    if tenant.status == "suspended" and user.role != "platform_admin":
        raise HTTPException(403, "This workspace is suspended. Contact support.")
    user.last_login_at = utcnow()
    audit(db, "auth.login", tenant_id=tenant.id, actor_user_id=user.id, actor_email=email, ip=ip)
    payload = await _session_payload(db, user, tenant, request)
    await db.commit()
    return payload


@router.get("/me")
async def me(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    profile = (
        await db.execute(select(BusinessProfile).where(BusinessProfile.tenant_id == current.tenant_id))
    ).scalar_one_or_none()
    return {
        "user": user_out(current.user),
        "tenant": tenant_out(current.tenant),
        "onboardingComplete": bool(profile and profile.analyzed_at),
        "validationStatus": profile.validation_status if profile else "pending",
    }


class DeleteAccountRequest(BaseModel):
    password: str
    confirm: str = ""


async def _erase_workspace(db: AsyncSession, tenant_id: str) -> None:
    """Hard-deletes everything a workspace owns. Explicit deletes (children first) so it behaves the
    same on SQLite, which does not enforce ON DELETE CASCADE, and on Postgres."""
    both_sides = lambda model: or_(model.company_tenant_id == tenant_id, model.talent_tenant_id == tenant_id)  # noqa: E731
    for stmt in (
        delete(AuthSession).where(AuthSession.tenant_id == tenant_id),
        delete(Delivery).where(Delivery.tenant_id == tenant_id),
        delete(CrmConnection).where(CrmConnection.tenant_id == tenant_id),
        delete(AgentSession).where(both_sides(AgentSession)),
        delete(Meeting).where(both_sides(Meeting)),
        delete(Match).where(both_sides(Match)),
        delete(SmsMessage).where(SmsMessage.tenant_id == tenant_id),
        delete(BookingInvite).where(BookingInvite.tenant_id == tenant_id),
        delete(CampaignLead).where(CampaignLead.tenant_id == tenant_id),
        delete(Call).where(Call.tenant_id == tenant_id),
        delete(Campaign).where(Campaign.tenant_id == tenant_id),
        delete(EnrichmentJob).where(EnrichmentJob.tenant_id == tenant_id),
        delete(DiscoveredContact).where(DiscoveredContact.tenant_id == tenant_id),
        delete(LeadSegment).where(LeadSegment.tenant_id == tenant_id),
        delete(Lead).where(Lead.tenant_id == tenant_id),
        delete(DiscoveryRun).where(DiscoveryRun.tenant_id == tenant_id),
        delete(DoNotCall).where(DoNotCall.tenant_id == tenant_id),
        delete(Notification).where(Notification.tenant_id == tenant_id),
        delete(TalentProfile).where(TalentProfile.tenant_id == tenant_id),
        delete(BusinessProfile).where(BusinessProfile.tenant_id == tenant_id),
        delete(UsageRecord).where(UsageRecord.tenant_id == tenant_id),
        delete(FraudFlag).where(FraudFlag.tenant_id == tenant_id),
        delete(User).where(User.tenant_id == tenant_id),
        delete(Tenant).where(Tenant.id == tenant_id),
    ):
        await db.execute(stmt)


@router.delete("/me")
async def delete_account(
    body: DeleteAccountRequest,
    request: Request,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Permanently deletes the caller's account. A workspace owner takes the whole workspace with them
    (CV text, profile, leads, calls, matches, meetings); a team member removes only their own login."""
    user = current.user
    if body.confirm.strip().upper() != "DELETE":
        raise HTTPException(400, 'Type DELETE to confirm.')
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Password is incorrect.")
    if user.role == "platform_admin":
        raise HTTPException(403, "Platform admin accounts are removed by the developer, not from the app.")

    tenant_id, email = current.tenant_id, user.email
    teammates = (await db.execute(
        select(func.count(User.id)).where(User.tenant_id == tenant_id, User.id != user.id)
    )).scalar_one()
    scope = "user" if user.role != "owner" else "workspace"
    if scope == "workspace" and teammates:
        raise HTTPException(409, "Remove your team members in Settings first, then delete the workspace.")

    if scope == "workspace":
        recordings = (await db.execute(select(Call.recording_url).where(
            Call.tenant_id == tenant_id, Call.recording_url.is_not(None)))).scalars().all()
        await delete_recordings(current.tenant, list(recordings))
        await _erase_workspace(db, tenant_id)
    else:
        await db.execute(delete(FraudFlag).where(FraudFlag.user_id == user.id))
        await db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
        await db.execute(delete(User).where(User.id == user.id))

    # The audit trail keeps what happened, but no longer who it was.
    scrub = or_(AuditLog.actor_user_id == user.id, AuditLog.actor_email == email)
    if scope == "workspace":
        scrub = or_(scrub, AuditLog.tenant_id == tenant_id)
    await db.execute(update(AuditLog).where(scrub).values(actor_email="deleted-user", ip=None, detail={}))
    audit(db, "account.deleted", tenant_id=tenant_id, actor_email="deleted-user", detail={"scope": scope},
          ip=None)
    await db.commit()
    return {"deleted": scope}


# ───────────────────────────── Sessions ─────────────────────────────

class RefreshRequest(BaseModel):
    refreshToken: str


def _session_out(session: AuthSession, current_id: str | None) -> dict:
    return {
        "id": session.id,
        "current": session.id == current_id,
        "createdAt": session.created_at.isoformat(),
        "lastUsedAt": session.last_used_at.isoformat(),
        "expiresAt": session.expires_at.isoformat(),
        "userAgent": session.user_agent,
        "ip": session.ip,
    }


@router.post("/refresh")
async def refresh(body: RefreshRequest, request: Request, db: AsyncSession = Depends(get_db)):
    """Trade a refresh token for a new access token. The refresh token is replaced each time."""
    tokens = await rotate_session(db, body.refreshToken, request)
    await db.commit()
    return tokens


@router.post("/logout")
async def logout(request: Request, current: CurrentUser = Depends(get_current_user),
                 db: AsyncSession = Depends(get_db)):
    """End this session on the server, so its tokens stop working everywhere."""
    if current.session:
        revoke_session(current.session, "signed_out")
    audit(db, "auth.logout", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, ip=client_ip(request))
    await db.commit()
    return {"signedOut": True}


@router.get("/sessions")
async def list_sessions(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Every device currently signed in as this user."""
    rows = (await db.execute(select(AuthSession).where(
        AuthSession.user_id == current.id, AuthSession.revoked_at.is_(None),
    ).order_by(AuthSession.last_used_at.desc()))).scalars().all()
    live = [s for s in rows if session_live(s)]
    return {"sessions": [_session_out(s, current.session.id if current.session else None) for s in live]}


@router.delete("/sessions/{session_id}")
async def end_session(session_id: str, request: Request, current: CurrentUser = Depends(get_current_user),
                      db: AsyncSession = Depends(get_db)):
    """Sign a chosen device out. Only the owner of a session can end it."""
    session = await db.get(AuthSession, session_id)
    if not session or session.user_id != current.id:
        raise HTTPException(404, "Session not found")
    revoke_session(session, "signed_out")
    audit(db, "auth.session_revoked", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="session", target_id=session_id, ip=client_ip(request))
    await db.commit()
    return {"signedOut": True, "current": session.id == (current.session.id if current.session else None)}


@router.post("/sessions/revoke-others")
async def end_other_sessions(request: Request, current: CurrentUser = Depends(get_current_user),
                             db: AsyncSession = Depends(get_db)):
    """Sign out every other device — what to use if a laptop or phone is lost."""
    ended = await revoke_user_sessions(db, current.id, "signed_out_everywhere",
                                       keep=current.session.id if current.session else None)
    audit(db, "auth.sessions_revoked", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, detail={"ended": ended}, ip=client_ip(request))
    await db.commit()
    return {"ended": ended}
