"""
Authentication, authorization and secret encryption.
"""

import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt
from cryptography.fernet import Fernet, InvalidToken
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_db
from app.models.db_models import AuthSession, Tenant, User, utcnow

_bearer = HTTPBearer(auto_error=False)
_fernet = Fernet(settings.fernet_key)

SESSION_ENDED = "Your session has ended. Please sign in again."


# ── Passwords ──

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:
        return False


# ── Secret encryption (tenant-provided telephony credentials) ──

def encrypt_secret(value: str) -> str:
    return _fernet.encrypt(value.encode()).decode()


def decrypt_secret(value: str | None) -> str:
    if not value:
        return ""
    try:
        return _fernet.decrypt(value.encode()).decode()
    except InvalidToken:
        return ""


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else ""


# ── Sessions and access tokens ──
#
# An access token is a short-lived JWT naming the session that issued it. Every
# request loads that session, so signing out — here or from another device —
# takes effect on the next request rather than whenever the token would expire.
# The refresh token is an opaque random string, stored only as a hash.

def create_access_token(user: User, session_id: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user.id,
        "tid": user.tenant_id,
        "role": user.role,
        "sid": session_id,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def _hash_refresh(token: str) -> str:
    # A random 384-bit token cannot be guessed, so it needs no salt or stretching.
    return hashlib.sha256(token.encode()).hexdigest()


def _describe(request: Optional[Request]) -> tuple[str, str]:
    if request is None:
        return "", ""
    return request.headers.get("user-agent", "")[:300], client_ip(request)


def _tokens(user: User, session_id: str, refresh: str) -> dict[str, str | int]:
    return {"token": create_access_token(user, session_id), "refreshToken": refresh,
            "expiresInSeconds": settings.access_token_minutes * 60}


async def start_session(db: AsyncSession, user: User, request: Optional[Request] = None) -> dict[str, str | int]:
    """Begin a signed-in session and issue the first pair of tokens."""
    refresh = secrets.token_urlsafe(48)
    agent, ip = _describe(request)
    session = AuthSession(user_id=user.id, tenant_id=user.tenant_id, refresh_hash=_hash_refresh(refresh),
                          expires_at=utcnow() + timedelta(days=settings.session_days),
                          user_agent=agent, ip=ip)
    db.add(session)
    await db.flush()
    return _tokens(user, session.id, refresh)


def session_live(session: AuthSession, now: Optional[datetime] = None) -> bool:
    now = now or utcnow()
    return (session.revoked_at is None
            and session.expires_at > now
            and session.last_used_at > now - timedelta(days=settings.session_idle_days))


async def rotate_session(db: AsyncSession, refresh_token: str,
                         request: Optional[Request] = None) -> dict[str, str | int]:
    """Exchange a refresh token for a new pair, or end the session."""
    presented = _hash_refresh(refresh_token)
    session = (await db.execute(select(AuthSession).where(
        AuthSession.refresh_hash == presented))).scalar_one_or_none()
    if session is None:
        replayed = (await db.execute(select(AuthSession).where(
            AuthSession.previous_refresh_hash == presented, AuthSession.revoked_at.is_(None)))).scalar_one_or_none()
        if replayed is not None:
            # The token this session already replaced has come back. Someone holds
            # a copy: end the session instead of issuing more tokens.
            replayed.revoked_at, replayed.revoked_reason = utcnow(), "token_reused"
            await db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, SESSION_ENDED)
    if not session_live(session):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, SESSION_ENDED)
    user = await db.get(User, session.user_id)
    if not user or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found or disabled")
    refresh = secrets.token_urlsafe(48)
    session.previous_refresh_hash, session.refresh_hash = session.refresh_hash, _hash_refresh(refresh)
    session.last_used_at = utcnow()
    agent, ip = _describe(request)
    session.user_agent, session.ip = agent or session.user_agent, ip or session.ip
    return _tokens(user, session.id, refresh)


def revoke_session(session: AuthSession, reason: str) -> None:
    if session.revoked_at is None:
        session.revoked_at, session.revoked_reason = utcnow(), reason


async def revoke_user_sessions(db: AsyncSession, user_id: str, reason: str, keep: Optional[str] = None) -> int:
    """End every session for a user, optionally keeping the one making the request."""
    query = update(AuthSession).where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
    if keep:
        query = query.where(AuthSession.id != keep)
    return (await db.execute(query.values(revoked_at=utcnow(), revoked_reason=reason))).rowcount


@dataclass
class CurrentUser:
    user: User
    tenant: Tenant
    session: Optional[AuthSession] = None

    @property
    def id(self) -> str:
        return self.user.id

    @property
    def tenant_id(self) -> str:
        return self.tenant.id

    @property
    def is_platform_admin(self) -> bool:
        return self.user.role == "platform_admin"


async def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: AsyncSession = Depends(get_db),
) -> CurrentUser:
    if not creds:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    try:
        payload = jwt.decode(creds.credentials, settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")

    # A token naming no session could not be revoked, so it is not accepted.
    # Tokens issued before sessions existed land here and ask for a fresh sign-in.
    # The session, its user and their workspace in one round trip: this runs before
    # every authenticated request, and each separate query to a distant database
    # costs a third of a second (measured 26 Sep 2026: 3 queries, 1.1 s).
    row = (await db.execute(
        select(AuthSession, User, Tenant)
        .outerjoin(User, User.id == AuthSession.user_id)
        .outerjoin(Tenant, Tenant.id == User.tenant_id)
        .where(AuthSession.id == payload["sid"])
    )).first() if payload.get("sid") else None
    session, user, tenant = row if row else (None, None, None)
    if session is None or session.user_id != payload.get("sub") or not session_live(session):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, SESSION_ENDED)

    if not user or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found or disabled")
    if not tenant:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Workspace not found")
    if tenant.status == "suspended" and user.role != "platform_admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This workspace is suspended. Contact support.")
    return CurrentUser(user=user, tenant=tenant, session=session)


def require_roles(*roles: str):
    async def checker(current: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if current.user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You do not have permission for this action")
        return current

    return checker


require_platform_admin = require_roles("platform_admin")
require_owner = require_roles("owner", "platform_admin")
