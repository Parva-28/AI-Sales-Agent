"""
Full-flow check: boots the real backend in-process and walks every major flow with real AI and
real public sources — company, discovery, browser call, campaigns, workspace, billing, integrations,
the talent marketplace, account deletion, the call allow-list and the admin console.
Prints one line per request and exits non-zero on any failure.

Run it against a THROWAWAY, EMPTY database (it refuses to touch one that already has users):

    cd backend
    # SQLite (Git Bash / macOS / Linux; in cmd use `set NAME=value` on separate lines)
    SMOKE_DB=sqlite+aiosqlite:///./smoke.db PYTHONPATH=. .venv/Scripts/python scripts/smoke_flow.py
    # PostgreSQL
    SMOKE_DB=postgresql://user:pass@host:5432/empty_db PYTHONPATH=. .venv/Scripts/python scripts/smoke_flow.py

AI keys are read from backend/.env as usual. A run takes 2-3 minutes and uses a few dozen AI requests.
"""
import asyncio
import os
import sys
import time
from datetime import datetime, timedelta, timezone

SMOKE_DB = os.environ.get("SMOKE_DB", "")
if not SMOKE_DB:
    sys.exit("Set SMOKE_DB to a throwaway database URL (see the docstring).")
os.environ.update({
    "DATABASE_URL": SMOKE_DB, "DEBUG": "false", "JWT_SECRET": "smoke-flow-" + "x" * 40, "RUN_SCHEDULER": "false",
    # Discovery runs as durable job chunks. With no scheduler they only advance when work
    # starts in this process, so without this the discovery check waits ten minutes on a
    # run that never moves.
    "IN_PROCESS_WORK": "true",
    "PLATFORM_ADMIN_EMAILS": "admin.khoj.smoke@gmail.com",
})

import httpx  # noqa: E402

from app.db import init_db, engine  # noqa: E402
from app.main import app  # noqa: E402

FAILS: list[str] = []


async def call(c, label, method, url, expect=(200, 201, 202, 204), **kw):
    t0 = time.time()
    r = await c.request(method, url, **kw)
    ok = r.status_code in expect
    if not ok:
        FAILS.append(f"{label}: {r.status_code} {r.text[:300]}")
    print(f"  {'ok  ' if ok else 'FAIL'} {r.status_code} {label:<38} {time.time() - t0:5.1f}s"
          + ("" if ok else f"  -> {r.text[:200]}"), flush=True)
    return r


async def main():
    await init_db()
    print(f"dialect: {engine.dialect.name}")
    from sqlalchemy import func as _count, select as _select
    from app.db import SessionLocal as _Session
    from app.models.db_models import User as _User
    async with _Session() as db:
        if (await db.execute(_select(_count.count(_User.id)))).scalar_one():
            await engine.dispose()
            sys.exit("SMOKE_DB already has users. Point it at an empty, throwaway database.")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("198.51.100.20", 5000)),
                                 base_url="http://t/api/v1", timeout=600) as c:
        await call(c, "health", "GET", "/health")

        print("\nCOMPANY")
        r = await call(c, "register company", "POST", "/auth/register", json={
            "name": "Riya Mehta", "email": "riya.company.smoke@gmail.com", "password": "Passw0rd!x",
            "accountType": "business", "companyName": "Northwind Analytics"})
        B = {"Authorization": f"Bearer {r.json()['token']}"}
        await call(c, "login", "POST", "/auth/login", json={"email": "riya.company.smoke@gmail.com", "password": "Passw0rd!x"})
        await call(c, "me", "GET", "/auth/me", headers=B)
        await call(c, "analyze business (AI)", "POST", "/business/analyze", headers=B, data={
            "website": "", "description": "Northwind Analytics builds Power BI dashboards and data warehouses on Azure "
                                         "for mid-size retailers and manufacturers in India and the UK."})
        await call(c, "business profile", "GET", "/business/profile", headers=B)
        r = await call(c, "create lead", "POST", "/leads", headers=B, json={
            "prospectName": "Arjun Rao", "companyName": "Kirana Mart", "phone": "+919876543210",
            "email": "arjun@example.com", "requirementText": "Need a Power BI sales dashboard for 40 stores."})
        lead_id = r.json().get("id")
        await call(c, "list leads", "GET", "/leads", headers=B)
        await call(c, "patch lead", "PATCH", f"/leads/{lead_id}", headers=B, json={"status": "reviewed"})
        await call(c, "rescore lead (AI)", "POST", f"/leads/{lead_id}/rescore", headers=B)
        await call(c, "approach (AI)", "POST", f"/leads/{lead_id}/approach", headers=B)
        await call(c, "export csv", "GET", "/leads/export.csv", headers=B)
        csv = b"name,company,phone,requirement\nNeha Shah,Shah Textiles,+919812345678,Want sales reporting in Power BI\n"
        await call(c, "import preview", "POST", "/leads/import/preview", headers=B, files={"file": ("l.csv", csv, "text/csv")})
        await call(c, "import", "POST", "/leads/import", headers=B, files={"file": ("l.csv", csv, "text/csv")})

        print("\nDISCOVERY (real public sources)")
        await call(c, "sources", "GET", "/discovery/sources", headers=B)
        r = await call(c, "start run", "POST", "/discovery/run", headers=B,
                       json={"sources": ["hackernews", "remotive"], "minFit": 40, "globalSearch": True})
        run_id = r.json().get("id")
        for _ in range(120):
            await asyncio.sleep(5)
            run = (await c.get(f"/discovery/runs/{run_id}", headers=B)).json()
            if run.get("status") != "running":
                break
        print(f"  run status={run.get('status')} scanned={run.get("recordsScanned")} created={run.get("leadsCreated")} error={run.get('error')}")
        if run.get("status") not in ("completed", "done", "succeeded"):
            FAILS.append(f"discovery run ended {run.get('status')}: {run.get('error')}")
        await call(c, "list runs", "GET", "/discovery/runs", headers=B)
        await call(c, "leads oppType=job", "GET", "/leads?oppType=job&sort=posted", headers=B)

        print("\nTEST CALL (browser)")
        r = await call(c, "start test call", "POST", "/voice/sessions", headers=B, json={"leadId": lead_id, "language": "en"})
        call_id = r.json().get("callId") or r.json().get("id") or (r.json().get("call") or {}).get("id")
        await call(c, "turn 1 (AI)", "POST", f"/voice/sessions/{call_id}/turn", headers=B,
                   data={"text": "Yes, we need dashboards for all 40 stores by next month. Budget is around 3 lakh."})
        await call(c, "end + analyze (AI)", "POST", f"/voice/sessions/{call_id}/end", headers=B)
        await call(c, "calls list", "GET", "/calls", headers=B)
        await call(c, "call detail", "GET", f"/calls/{call_id}", headers=B)

        print("\nCAMPAIGN / WORKSPACE / BILLING / INTEGRATIONS")
        start = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        r = await call(c, "create campaign", "POST", "/campaigns", headers=B, json={
            "name": "Retail BI", "leadIds": [lead_id], "startAt": start, "defaultTimezone": "Asia/Kolkata"})
        camp = r.json().get("id")
        await call(c, "campaign detail", "GET", f"/campaigns/{camp}", headers=B)
        await call(c, "patch campaign", "PATCH", f"/campaigns/{camp}", headers=B, json={"maxAttempts": 2})
        await call(c, "delete campaign", "DELETE", f"/campaigns/{camp}", headers=B)
        await call(c, "dnc add", "POST", "/workspace/dnc", headers=B, json={"phone": "+919800000001"})
        await call(c, "dnc list", "GET", "/workspace/dnc", headers=B)
        await call(c, "members", "GET", "/workspace/members", headers=B)
        await call(c, "telephony", "GET", "/workspace/telephony", headers=B)
        await call(c, "analytics", "GET", "/analytics/overview", headers=B)
        await call(c, "notifications", "GET", "/notifications", headers=B)
        await call(c, "plans", "GET", "/billing/plans", headers=B)
        await call(c, "subscription", "GET", "/billing/subscription", headers=B)
        await call(c, "integrations", "GET", "/integrations", headers=B)
        await call(c, "api key", "POST", "/integrations/api-key", headers=B)

        print("\nINDIVIDUAL + MARKETPLACE")
        r = await call(c, "register individual", "POST", "/auth/register", json={
            "name": "Kabir Sen", "email": "kabir.sen.smoke@gmail.com", "password": "Passw0rd!x", "accountType": "individual"})
        P = {"Authorization": f"Bearer {r.json()['token']}"}
        await call(c, "analyze CV (AI)", "POST", "/business/analyze", headers=P, data={"website": "", "description":
            "Power BI developer, 6 years. DAX, Power Query, Azure Synapse, SQL Server. Built retail sales dashboards "
            "for 3 chains. Freelance, 20 hours a week, remote from Kolkata."})
        await call(c, "talent me", "GET", "/talent/me", headers=P)
        await call(c, "publish profile", "PUT", "/talent/me", headers=P, json={"published": True, "availability": "open"})
        r = await call(c, "company search (AI rank)", "POST", "/talent/search", headers=B, json={
            "roleTitle": "Power BI developer", "roleDescription": "Retail dashboards, part-time, remote", "rank": True})
        items = r.json().get("items", [])
        print(f"  found {len(items)} / pool {r.json().get('poolSize')}")
        talent_tenant = items[0]["talentTenantId"] if items else None
        if not talent_tenant:
            FAILS.append("search found nobody")
            return
        r = await call(c, "create match", "POST", "/matches", headers=B, json={
            "talentTenantId": talent_tenant, "roleTitle": "Power BI developer", "roleDescription": "Retail dashboards"})
        match_id = r.json().get("id")
        r = await call(c, "agent session", "POST", f"/matches/{match_id}/sessions", headers=B, json={"language": "en"})
        sess = (r.json().get("session") or {}).get("id")
        await call(c, "agent turn (AI)", "POST", f"/matches/{match_id}/sessions/{sess}/turn", headers=B,
                   json={"text": "Is Kabir available for 20 hours a week starting next Monday?"})
        await call(c, "end session (AI summary)", "POST", f"/matches/{match_id}/sessions/{sess}/end", headers=B)
        r = await call(c, "propose meeting", "POST", f"/matches/{match_id}/meetings", headers=B, json={
            "startAt": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(), "timezone": "Asia/Kolkata"})
        meeting = r.json().get("id")
        await call(c, "individual sees matches", "GET", "/matches", headers=P)
        await call(c, "individual accepts", "POST", f"/meetings/{meeting}/decision", headers=P, json={"accept": True})
        await call(c, "meetings (company)", "GET", "/meetings?upcoming=true", headers=B)

        print("\nDELETE ACCOUNT (individual)")
        await call(c, "wrong password -> 401", "DELETE", "/auth/me", headers=P, json={"password": "nope", "confirm": "DELETE"}, expect=(401,))
        await call(c, "no confirm -> 400", "DELETE", "/auth/me", headers=P, json={"password": "Passw0rd!x", "confirm": ""}, expect=(400,))
        r = await call(c, "delete individual", "DELETE", "/auth/me", headers=P, json={"password": "Passw0rd!x", "confirm": "delete"})
        if r.json().get("deleted") != "workspace":
            FAILS.append(f"expected workspace scope, got {r.text}")
        await call(c, "old token -> 401", "GET", "/auth/me", headers=P, expect=(401,))
        await call(c, "login after delete -> 401", "POST", "/auth/login", json={"email": "kabir.sen.smoke@gmail.com", "password": "Passw0rd!x"}, expect=(401,))
        m = (await call(c, "company matches after", "GET", "/matches", headers=B)).json()
        mt = (await call(c, "company meetings after", "GET", "/meetings", headers=B)).json()
        s = (await call(c, "company search after", "POST", "/talent/search", headers=B, json={"roleTitle": "Power BI developer", "rank": False})).json()
        n_m = len(m if isinstance(m, list) else m.get("items", []))
        n_mt = len(mt if isinstance(mt, list) else mt.get("items", []))
        print(f"  company now sees matches={n_m} meetings={n_mt} pool={s.get('poolSize')}")
        if n_m or n_mt or s.get("poolSize"):
            FAILS.append("deleted person still visible to the company")
        from sqlalchemy import func as _f, select as _s
        from app.db import SessionLocal
        from app.models.db_models import AgentSession, AuditLog, Meeting, Match, TalentProfile, Tenant, User
        from app.core.security import hash_password
        async with SessionLocal() as db:
            left = {m.__tablename__: (await db.execute(_s(_f.count()).select_from(m))).scalar_one()
                    for m in (AgentSession, Meeting, Match, TalentProfile)}
            leaks = (await db.execute(_s(_f.count()).select_from(AuditLog).where(AuditLog.actor_email == "kabir.sen.smoke@gmail.com", AuditLog.action != "auth.login_failed"))).scalar_one()
            print(f"  rows left: {left}  audit rows still naming the person: {leaks}")
            if any(left.values()) or leaks:
                FAILS.append(f"leftover rows {left} / audit leaks {leaks}")

        print("\nDELETE ACCOUNT (team rules)")
        async with SessionLocal() as db:
            owner = (await db.execute(_s(User).where(User.email == "riya.company.smoke@gmail.com"))).scalar_one()
            db.add(User(tenant_id=owner.tenant_id, email="teammate.smoke@gmail.com", name="Team Mate",
                        password_hash=hash_password("Passw0rd!x"), role="member"))
            await db.commit()
        await call(c, "owner with teammate -> 409", "DELETE", "/auth/me", headers=B, json={"password": "Passw0rd!x", "confirm": "DELETE"}, expect=(409,))
        r = await call(c, "teammate login", "POST", "/auth/login", json={"email": "teammate.smoke@gmail.com", "password": "Passw0rd!x"})
        T = {"Authorization": f"Bearer {r.json()['token']}"}
        r = await call(c, "teammate deletes self", "DELETE", "/auth/me", headers=T, json={"password": "Passw0rd!x", "confirm": "DELETE"})
        if r.json().get("deleted") != "user":
            FAILS.append(f"expected user scope, got {r.text}")
        await call(c, "company still works", "GET", "/leads", headers=B)

        print("\nCALL ALLOW-LIST")
        from app.config import settings as _settings
        from app.services.telephony import number_allowed
        platform, own = Tenant(telephony_mode="platform"), Tenant(telephony_mode="own")
        _settings.platform_call_allowlist = ""
        checks = [("empty list allows any", number_allowed(platform, "+919876543210"), True)]
        _settings.platform_call_allowlist = "+91 98765 43210, +15550001111"
        checks += [("listed number allowed", number_allowed(platform, "+919876543210"), True),
                   ("unlisted number blocked", number_allowed(platform, "+919800000000"), False),
                   ("own Twilio not limited", number_allowed(own, "+919800000000"), True)]
        _settings.platform_call_allowlist = ""
        for label, got, want in checks:
            print(f"  {'ok  ' if got == want else 'FAIL'} {label}")
            if got != want:
                FAILS.append(f"allow-list: {label}")

        print("\nADMIN")
        r = await call(c, "register admin", "POST", "/auth/register", json={
            "name": "Platform Admin", "email": "admin.khoj.smoke@gmail.com", "password": "Passw0rd!x", "accountType": "business",
            "companyName": "KHOJ Ops"})
        A = {"Authorization": f"Bearer {r.json()['token']}"}
        for label, url in [("overview", "/admin/overview"), ("tenants", "/admin/tenants"), ("approvals", "/admin/approvals"),
                           ("audit", "/admin/audit"), ("fraud", "/admin/fraud")]:
            await call(c, f"admin {label}", "GET", url, headers=A)
        await call(c, "admin self-delete -> 403", "DELETE", "/auth/me", headers=A, json={"password": "Passw0rd!x", "confirm": "DELETE"}, expect=(403,))
        await call(c, "company owner deletes workspace", "DELETE", "/auth/me", headers=B, json={"password": "Passw0rd!x", "confirm": "DELETE"})
        from app.models.db_models import Call as _Call, Lead as _Lead
        async with SessionLocal() as db:
            left = {m.__tablename__: (await db.execute(_s(_f.count()).select_from(m))).scalar_one() for m in (_Lead, _Call)}
            tenants = (await db.execute(_s(_f.count()).select_from(Tenant))).scalar_one()
        print(f"  after company deletion: {left}, tenants left={tenants} (admin only)")
        if any(left.values()) or tenants != 1:
            FAILS.append(f"company data left behind: {left}, tenants={tenants}")

    await engine.dispose()
    print("\n" + (f"ALL GREEN on {engine.dialect.name}" if not FAILS else f"{len(FAILS)} FAILURE(S):\n  " + "\n  ".join(FAILS)))
    sys.exit(1 if FAILS else 0)


asyncio.run(main())
