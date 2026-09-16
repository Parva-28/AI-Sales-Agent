"""
Auth router — registration (starts a free trial workspace), login, current user.
"""

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.activity import audit
from app.core.fraud import check_signup
from app.core.security import CurrentUser, client_ip, create_access_token, get_current_user, hash_password, verify_password
from app.core.serializers import tenant_out, user_out
from app.db import get_db
from app.models.db_models import BusinessProfile, Tenant, User, utcnow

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


def _session_payload(user: User, tenant: Tenant) -> dict:
    return {"token": create_access_token(user), "user": user_out(user), "tenant": tenant_out(tenant)}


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
    await db.commit()
    return _session_payload(user, tenant)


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
    await db.commit()
    return _session_payload(user, tenant)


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
