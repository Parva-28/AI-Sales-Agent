"""Sign-in sessions: revocation, refresh-token rotation and theft detection.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
No calls, payments or AI requests occur; everything uses the temporary database.
"""
import unittest
from datetime import timedelta
from unittest.mock import patch

import httpx
import jwt
import test_billing_campaign_safety as fixtures
from sqlalchemy import func, select

from app.config import settings
from app.core.security import create_access_token, start_session
from app.main import app
from app.models.db_models import AuthSession, Tenant, User, utcnow
from app.routers.auth import _erase_workspace


class SessionTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    def anonymous(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test/api/v1")

    def as_token(self, token: str) -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test/api/v1",
                                 headers={"Authorization": f"Bearer {token}"})

    async def current_session(self) -> AuthSession:
        payload = jwt.decode(self.tokens["token"], settings.jwt_secret, algorithms=["HS256"])
        return await self.db.get(AuthSession, payload["sid"])

    async def second_device(self) -> dict:
        tokens = await start_session(self.db, self.user)
        await self.db.commit()
        return tokens

    # ── Signing out actually ends access ──

    async def test_signing_out_stops_the_token_working(self):
        self.assertEqual((await self.client.get("/auth/me")).status_code, 200)
        self.assertEqual((await self.client.post("/auth/logout")).status_code, 200)
        self.db.expire_all()
        result = await self.client.get("/auth/me")
        self.assertEqual(result.status_code, 401, "a signed-out token must stop working at once")
        self.assertIn("session has ended", result.json()["detail"])

    async def test_signing_out_does_not_affect_other_devices(self):
        other = await self.second_device()
        await self.client.post("/auth/logout")
        self.db.expire_all()
        async with self.as_token(other["token"]) as client:
            self.assertEqual((await client.get("/auth/me")).status_code, 200)

    async def test_revoking_others_keeps_this_device_signed_in(self):
        await self.second_device()
        await self.second_device()
        result = await self.client.post("/auth/sessions/revoke-others")
        self.assertEqual(result.json()["ended"], 2)
        self.db.expire_all()
        self.assertEqual((await self.client.get("/auth/me")).status_code, 200)
        self.assertEqual(len((await self.client.get("/auth/sessions")).json()["sessions"]), 1)

    async def test_a_lost_device_can_be_signed_out_by_id(self):
        lost = await self.second_device()
        listed = (await self.client.get("/auth/sessions")).json()["sessions"]
        target = next(s for s in listed if not s["current"])
        self.assertEqual((await self.client.delete(f"/auth/sessions/{target['id']}")).status_code, 200)
        self.db.expire_all()
        async with self.as_token(lost["token"]) as client:
            self.assertEqual((await client.get("/auth/me")).status_code, 401)

    async def test_one_user_cannot_end_another_users_session(self):
        other_tenant = Tenant(name="Other")
        self.db.add(other_tenant)
        await self.db.flush()
        stranger = User(tenant_id=other_tenant.id, name="Stranger", email="stranger@example.invalid",
                        password_hash="unused")
        self.db.add(stranger)
        await self.db.commit()
        await start_session(self.db, stranger)
        await self.db.commit()
        theirs = (await self.db.execute(select(AuthSession).where(AuthSession.user_id == stranger.id))).scalar_one()
        self.assertEqual((await self.client.delete(f"/auth/sessions/{theirs.id}")).status_code, 404)
        await self.db.refresh(theirs)
        self.assertIsNone(theirs.revoked_at)

    # ── Refresh ──

    async def test_refresh_issues_a_new_token_and_replaces_the_refresh_token(self):
        async with self.anonymous() as client:
            result = await client.post("/auth/refresh", json={"refreshToken": self.tokens["refreshToken"]})
            self.assertEqual(result.status_code, 200)
            renewed = result.json()
            self.assertNotEqual(renewed["refreshToken"], self.tokens["refreshToken"], "the token must rotate")
            # The new refresh token works in its turn, so a session can go on being renewed.
            again = await client.post("/auth/refresh", json={"refreshToken": renewed["refreshToken"]})
            self.assertEqual(again.status_code, 200)
        async with self.as_token(renewed["token"]) as client:
            self.assertEqual((await client.get("/auth/me")).status_code, 200)

    async def test_a_replayed_refresh_token_ends_the_session(self):
        """A token that was already exchanged coming back means someone holds a copy."""
        async with self.anonymous() as client:
            renewed = (await client.post("/auth/refresh",
                                         json={"refreshToken": self.tokens["refreshToken"]})).json()
            replay = await client.post("/auth/refresh", json={"refreshToken": self.tokens["refreshToken"]})
            self.assertEqual(replay.status_code, 401)
        session = await self.current_session()
        await self.db.refresh(session)
        self.assertEqual(session.revoked_reason, "token_reused")
        async with self.as_token(renewed["token"]) as client:
            self.assertEqual((await client.get("/auth/me")).status_code, 401,
                             "the thief's stolen token must stop working too")

    async def test_refresh_is_refused_after_signing_out(self):
        await self.client.post("/auth/logout")
        async with self.anonymous() as client:
            result = await client.post("/auth/refresh", json={"refreshToken": self.tokens["refreshToken"]})
        self.assertEqual(result.status_code, 401)

    async def test_an_unknown_refresh_token_is_refused(self):
        async with self.anonymous() as client:
            self.assertEqual((await client.post("/auth/refresh",
                                                json={"refreshToken": "not-a-real-token"})).status_code, 401)

    # ── Expiry ──

    async def test_an_expired_access_token_is_refused(self):
        with patch.object(settings, "access_token_minutes", -1):
            session = await self.current_session()
            expired = create_access_token(self.user, session.id)
        async with self.as_token(expired) as client:
            self.assertEqual((await client.get("/auth/me")).status_code, 401)

    async def test_an_expired_session_ends_even_with_a_valid_token(self):
        session = await self.current_session()
        session.expires_at = utcnow() - timedelta(seconds=1)
        await self.db.commit()
        self.assertEqual((await self.client.get("/auth/me")).status_code, 401)

    async def test_a_long_idle_session_ends(self):
        session = await self.current_session()
        session.last_used_at = utcnow() - timedelta(days=settings.session_idle_days + 1)
        await self.db.commit()
        self.assertEqual((await self.client.get("/auth/me")).status_code, 401)

    async def test_access_tokens_are_short_lived(self):
        payload = jwt.decode(self.tokens["token"], settings.jwt_secret, algorithms=["HS256"])
        lifetime = payload["exp"] - payload["iat"]
        self.assertLessEqual(lifetime, 24 * 3600, "an access token must not outlive a day")
        self.assertEqual(lifetime, settings.access_token_minutes * 60)

    async def test_a_token_without_a_session_is_refused(self):
        """Tokens from the release before sessions existed cannot be revoked, so they are rejected."""
        legacy = jwt.encode({"sub": self.user.id, "tid": self.tenant.id, "role": "owner",
                             "iat": utcnow(), "exp": utcnow() + timedelta(hours=72)},
                            settings.jwt_secret, algorithm="HS256")
        async with self.as_token(legacy) as client:
            self.assertEqual((await client.get("/auth/me")).status_code, 401)

    async def test_a_token_naming_someone_elses_session_is_refused(self):
        other_tenant = Tenant(name="Other")
        self.db.add(other_tenant)
        await self.db.flush()
        stranger = User(tenant_id=other_tenant.id, name="Stranger", email="swap@example.invalid",
                        password_hash="unused")
        self.db.add(stranger)
        await self.db.commit()
        await start_session(self.db, stranger)
        await self.db.commit()
        theirs = (await self.db.execute(select(AuthSession).where(AuthSession.user_id == stranger.id))).scalar_one()
        forged = create_access_token(self.user, theirs.id)
        async with self.as_token(forged) as client:
            self.assertEqual((await client.get("/auth/me")).status_code, 401)

    # ── Sign-in and account changes ──

    async def test_signing_in_returns_tokens_and_records_the_device(self):
        from app.core.security import hash_password

        signing_in = User(tenant_id=self.tenant.id, name="Sign-in test", email="signin@example.com",
                          password_hash=hash_password("correct-horse"), role="member")
        self.db.add(signing_in)
        await self.db.commit()
        async with self.anonymous() as client:
            result = await client.post("/auth/login", json={"email": signing_in.email, "password": "correct-horse"},
                                       headers={"User-Agent": "KHOJ-Test/1.0"})
        self.assertEqual(result.status_code, 200)
        body = result.json()
        self.assertIn("token", body)
        self.assertIn("refreshToken", body)
        newest = (await self.db.execute(select(AuthSession).where(AuthSession.user_id == signing_in.id)
                                        .order_by(AuthSession.created_at.desc()).limit(1))).scalar_one()
        self.assertEqual(newest.user_agent, "KHOJ-Test/1.0")

    async def test_the_refresh_token_is_never_stored_in_readable_form(self):
        session = await self.current_session()
        self.assertNotIn(self.tokens["refreshToken"], session.refresh_hash)
        self.assertEqual(len(session.refresh_hash), 64)

    async def test_changing_the_password_signs_out_other_devices(self):
        from app.core.security import hash_password

        other = await self.second_device()
        self.user.password_hash = hash_password("old-password-1")
        await self.db.commit()
        result = await self.client.patch("/workspace/me", json={"currentPassword": "old-password-1",
                                                               "newPassword": "new-password-2"})
        self.assertEqual(result.status_code, 200)
        self.db.expire_all()
        async with self.as_token(other["token"]) as client:
            self.assertEqual((await client.get("/auth/me")).status_code, 401,
                             "a password change must end sessions on other devices")
        self.assertEqual((await self.client.get("/auth/me")).status_code, 200,
                         "the device that changed the password stays signed in")

    async def test_deleting_a_workspace_removes_its_sessions(self):
        await self.second_device()
        await _erase_workspace(self.db, self.tenant.id)
        await self.db.commit()
        remaining = (await self.db.execute(select(func.count()).select_from(AuthSession))).scalar_one()
        self.assertEqual(remaining, 0)


if __name__ == "__main__":
    unittest.main()
