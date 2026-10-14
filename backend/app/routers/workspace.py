"""
Workspace router — calling infrastructure (platform vs. own Twilio), team
members, Do-Not-Call list and personal account settings.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.activity import audit
from app.core.security import (
    CurrentUser, client_ip, encrypt_secret, get_current_user, hash_password, require_owner,
    revoke_user_sessions, verify_password,
)
from app.core.serializers import iso, tenant_out, user_out
from app.db import get_db
from app.models.db_models import DoNotCall, Lead, User
from app.routers.billing import PLANS
from app.services import handoff
from app.services.phones import normalize_phone
from app.services.scoring import WEIGHTS, fit_label, normalize_weights, weighted_total
from app.services.telephony import TelephonyError, telephony_status, verify_credentials

router = APIRouter(prefix="/workspace", tags=["Workspace"])


# ───────────────────────────── Calling infrastructure ─────────────────────────────

@router.get("/telephony")
async def get_telephony(current: CurrentUser = Depends(get_current_user)):
    return {**telephony_status(current.tenant), "platformAvailable": settings.twilio_configured,
            "fromNumber": current.tenant.twilio_from_number if current.tenant.telephony_mode == "own" else settings.twilio_phone_number,
            "handoffNumber": current.tenant.handoff_number,
            "handoff": handoff.settings_out(current.tenant),
            "inboundWebhook": f"{settings.public_base_url.rstrip('/')}/api/v1/twilio/voice/inbound",
            "statusWebhook": f"{settings.public_base_url.rstrip('/')}/api/v1/twilio/voice/status"}


class HandoffHours(BaseModel):
    start: str
    end: str
    timezone: Optional[str] = None
    weekdaysOnly: bool = False


class TelephonyConfig(BaseModel):
    mode: str = Field(pattern="^(platform|own)$")
    accountSid: Optional[str] = None
    authToken: Optional[str] = None
    fromNumber: Optional[str] = None
    # Where to transfer a prospect who asks for a person. "" clears it, and the agent
    # goes back to promising a follow-up rather than putting anyone through.
    handoffNumber: Optional[str] = None
    # Who answers it, whether they are taking transfers, and when. Each is left
    # unchanged when omitted. handoffHours null means "at any hour".
    handoffName: Optional[str] = Field(default=None, max_length=80)
    handoffAvailable: Optional[bool] = None
    handoffHours: Optional[HandoffHours] = None
    handoffAnyTime: Optional[bool] = None


def _apply_handoff(tenant, body: "TelephonyConfig") -> None:
    if body.handoffName is not None:
        tenant.handoff_name = body.handoffName.strip() or None
    if body.handoffAvailable is not None:
        tenant.handoff_available = body.handoffAvailable
    if body.handoffAnyTime:
        tenant.handoff_hours = None
    elif body.handoffHours is not None:
        try:
            tenant.handoff_hours = handoff.clean_hours(body.handoffHours.model_dump())
        except ValueError as exc:
            raise HTTPException(400, str(exc))


@router.put("/telephony")
async def set_telephony(body: TelephonyConfig, request: Request, current: CurrentUser = Depends(require_owner),
                        db: AsyncSession = Depends(get_db)):
    tenant = current.tenant
    if body.mode == "own":
        plan = PLANS.get(tenant.plan, PLANS["trial"])
        if not plan["ownTelephony"]:
            raise HTTPException(403, "Bringing your own calling infrastructure needs the Growth plan or above.")
        number = normalize_phone(body.fromNumber)
        if not (body.accountSid and body.authToken and number):
            raise HTTPException(400, "Account SID, auth token and a phone number are required.")
        try:
            await verify_credentials(body.accountSid.strip(), body.authToken.strip(), number)
        except TelephonyError as e:
            raise HTTPException(400, str(e))
        tenant.twilio_account_sid_enc = encrypt_secret(body.accountSid.strip())
        tenant.twilio_auth_token_enc = encrypt_secret(body.authToken.strip())
        tenant.twilio_from_number = number
    tenant.telephony_mode = body.mode
    if body.handoffNumber is not None:
        if body.handoffNumber.strip():
            handoff_number = normalize_phone(body.handoffNumber)
            if not handoff_number:
                raise HTTPException(400, "The handoff number must be a valid phone number, e.g. +919876543210.")
            tenant.handoff_number = handoff_number
        else:
            tenant.handoff_number = None
    _apply_handoff(tenant, body)
    audit(db, "telephony.configured", tenant_id=tenant.id, actor_user_id=current.id, actor_email=current.user.email,
          target_type="tenant", target_id=tenant.id,
          detail={"mode": body.mode, "handoff": bool(tenant.handoff_number),
                  "handoffAvailable": bool(tenant.handoff_available), "handoffHours": tenant.handoff_hours},
          ip=client_ip(request))
    await db.commit()
    return {**tenant_out(tenant), "telephony": telephony_status(tenant)}


class AvailabilityBody(BaseModel):
    available: bool


@router.put("/handoff/availability")
async def set_handoff_availability(body: AvailabilityBody, request: Request,
                                   current: CurrentUser = Depends(require_owner),
                                   db: AsyncSession = Depends(get_db)):
    """The one-tap "I'm taking live transfers" switch. Off, the agent promises a call back instead."""
    tenant = current.tenant
    if body.available and not tenant.handoff_number:
        raise HTTPException(400, "Add the number to transfer calls to first (Settings → Calling).")
    tenant.handoff_available = body.available
    audit(db, "handoff.availability", tenant_id=tenant.id, actor_user_id=current.id, actor_email=current.user.email,
          target_type="tenant", target_id=tenant.id, detail={"available": body.available}, ip=client_ip(request))
    await db.commit()
    return {**tenant_out(tenant), "handoff": handoff.settings_out(tenant)}


# ───────────────────────────── Lead scoring ─────────────────────────────

def _scoring_out(tenant) -> dict:
    return {"weights": normalize_weights(tenant.scoring_weights), "custom": bool(tenant.scoring_weights),
            "defaults": dict(WEIGHTS)}


@router.get("/scoring")
async def get_scoring(current: CurrentUser = Depends(get_current_user)):
    return _scoring_out(current.tenant)


class ScoringWeights(BaseModel):
    intent: float = Field(ge=0, le=100)
    icp: float = Field(ge=0, le=100)
    urgency: float = Field(ge=0, le=100)
    freshness: float = Field(ge=0, le=100)


async def _rescore_all(db: AsyncSession, tenant_id: str, weights: Optional[dict]) -> int:
    # Every lead keeps its four factor scores, so a new weighting is arithmetic on what
    # is stored: no model call, and the whole list is consistent at once.
    leads = (await db.execute(select(Lead).where(Lead.tenant_id == tenant_id))).scalars().all()
    for lead in leads:
        lead.fit_total = weighted_total(lead.fit_intent, lead.fit_icp, lead.fit_urgency, lead.fit_freshness, weights)
        lead.fit_label = fit_label(lead.fit_total)
    return len(leads)


@router.put("/scoring")
async def set_scoring(body: ScoringWeights, request: Request, current: CurrentUser = Depends(require_owner),
                      db: AsyncSession = Depends(get_db)):
    raw = body.model_dump()
    if sum(raw.values()) <= 0:
        raise HTTPException(400, "At least one factor needs a weight above zero.")
    tenant = current.tenant
    tenant.scoring_weights = normalize_weights(raw)
    rescored = await _rescore_all(db, tenant.id, tenant.scoring_weights)
    audit(db, "scoring.weights_changed", tenant_id=tenant.id, actor_user_id=current.id, actor_email=current.user.email,
          target_type="tenant", target_id=tenant.id, detail={"weights": tenant.scoring_weights, "rescored": rescored},
          ip=client_ip(request))
    await db.commit()
    return {**_scoring_out(tenant), "rescored": rescored}


@router.delete("/scoring")
async def reset_scoring(request: Request, current: CurrentUser = Depends(require_owner),
                        db: AsyncSession = Depends(get_db)):
    tenant = current.tenant
    tenant.scoring_weights = None
    rescored = await _rescore_all(db, tenant.id, None)
    audit(db, "scoring.weights_reset", tenant_id=tenant.id, actor_user_id=current.id, actor_email=current.user.email,
          target_type="tenant", target_id=tenant.id, detail={"rescored": rescored}, ip=client_ip(request))
    await db.commit()
    return {**_scoring_out(tenant), "rescored": rescored}


# ───────────────────────────── Team ─────────────────────────────

@router.get("/members")
async def members(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(User).where(User.tenant_id == current.tenant_id).order_by(User.created_at))).scalars().all()
    return [user_out(u) for u in rows]


class MemberIn(BaseModel):
    name: str = Field(min_length=2)
    email: EmailStr
    password: str = Field(min_length=8)


@router.post("/members")
async def add_member(body: MemberIn, request: Request, current: CurrentUser = Depends(require_owner),
                     db: AsyncSession = Depends(get_db)):
    seats = PLANS.get(current.tenant.plan, PLANS["trial"])["seats"]
    used = (await db.execute(select(func.count(User.id)).where(User.tenant_id == current.tenant_id))).scalar_one()
    if used >= seats:
        raise HTTPException(402, f"Your plan includes {seats} seat(s). Upgrade to add more team members.")
    email = body.email.lower()
    if (await db.execute(select(User.id).where(User.email == email))).first():
        raise HTTPException(409, "A user with this email already exists.")
    user = User(tenant_id=current.tenant_id, email=email, name=body.name, password_hash=hash_password(body.password), role="member")
    db.add(user)
    audit(db, "team.member_added", tenant_id=current.tenant_id, actor_user_id=current.id, actor_email=current.user.email,
          target_type="user", detail={"email": email}, ip=client_ip(request))
    await db.commit()
    return user_out(user)


@router.delete("/members/{user_id}", status_code=204)
async def remove_member(user_id: str, request: Request, current: CurrentUser = Depends(require_owner),
                        db: AsyncSession = Depends(get_db)):
    user = await db.get(User, user_id)
    if not user or user.tenant_id != current.tenant_id:
        raise HTTPException(404, "Member not found")
    if user.id == current.id:
        raise HTTPException(400, "You can't remove yourself.")
    user.is_active = False
    audit(db, "team.member_removed", tenant_id=current.tenant_id, actor_user_id=current.id, actor_email=current.user.email,
          target_type="user", target_id=user_id, ip=client_ip(request))
    await db.commit()


# ───────────────────────────── Do-Not-Call ─────────────────────────────

@router.get("/dnc")
async def dnc_list(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(DoNotCall).where(DoNotCall.tenant_id == current.tenant_id)
                             .order_by(DoNotCall.created_at.desc()))).scalars().all()
    return [{"id": r.id, "phone": r.phone, "reason": r.reason, "createdAt": iso(r.created_at)} for r in rows]


class DncIn(BaseModel):
    phone: str
    reason: str = ""


@router.post("/dnc")
async def dnc_add(body: DncIn, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    phone = normalize_phone(body.phone)
    if not phone:
        raise HTTPException(400, "Enter the number in international format, e.g. +919876543210")
    if not (await db.execute(select(DoNotCall.id).where(DoNotCall.tenant_id == current.tenant_id, DoNotCall.phone == phone))).first():
        db.add(DoNotCall(tenant_id=current.tenant_id, phone=phone, reason=body.reason or "Added manually"))
        await db.commit()
    return {"phone": phone}


@router.delete("/dnc/{dnc_id}", status_code=204)
async def dnc_remove(dnc_id: str, current: CurrentUser = Depends(require_owner), db: AsyncSession = Depends(get_db)):
    row = await db.get(DoNotCall, dnc_id)
    if row and row.tenant_id == current.tenant_id:
        await db.delete(row)
        await db.commit()


# ───────────────────────────── Account ─────────────────────────────

class AccountUpdate(BaseModel):
    name: Optional[str] = None
    preferredLanguage: Optional[str] = None
    currentPassword: Optional[str] = None
    newPassword: Optional[str] = Field(default=None, min_length=8)


@router.patch("/me")
async def update_me(body: AccountUpdate, request: Request, current: CurrentUser = Depends(get_current_user),
                    db: AsyncSession = Depends(get_db)):
    user = current.user
    if body.name:
        user.name = body.name.strip()
    if body.preferredLanguage:
        user.preferred_language = body.preferredLanguage[:10]
    if body.newPassword:
        if not body.currentPassword or not verify_password(body.currentPassword, user.password_hash):
            raise HTTPException(400, "Current password is incorrect.")
        user.password_hash = hash_password(body.newPassword)
        # Changing a password is how someone reacts to a device being lost, so
        # every other session ends here. This one keeps working.
        ended = await revoke_user_sessions(db, user.id, "password_changed",
                                           keep=current.session.id if current.session else None)
        audit(db, "auth.password_changed", tenant_id=current.tenant_id, actor_user_id=user.id, actor_email=user.email,
              detail={"otherSessionsEnded": ended}, ip=client_ip(request))
    await db.commit()
    return user_out(user)
