"""
Empties one workspace's discovered data so a demo (or a second video take) starts from zero.

It deletes only rows the product itself produced for that tenant — leads, calls, discovery runs,
enrichment jobs, campaign membership, and the notifications and usage counters that referred to
them. The account, its users and its business profile survive, so you can sign in and run a real
discovery on camera. Nothing is written back: this script only removes, it never seeds.

    cd backend
    PYTHONPATH=. .venv/Scripts/python scripts/reset_demo_workspace.py --email you@example.com
    PYTHONPATH=. .venv/Scripts/python scripts/reset_demo_workspace.py --email you@example.com --yes

Without --yes it is a dry run and prints what it would delete. Back the database up first:
it works against whatever DATABASE_URL points at, and a delete cannot be undone.
"""
import argparse
import asyncio
import sys

from sqlalchemy import delete, func, or_, select

from app.db import SessionLocal
from app.models.db_models import (
    Call,
    CampaignLead,
    DiscoveredContact,
    DiscoveryRun,
    EnrichmentJob,
    Lead,
    LeadSegment,
    Notification,
    Tenant,
    UsageRecord,
    User,
)

# Notifications about things this script removes. "validation.approved" and anything else about the
# account itself is left alone — it still describes the workspace accurately after the reset.
STALE_NOTIFICATION_PREFIXES = ("discovery.", "lead.", "call.", "campaign.", "prospect.", "meeting.")
# Usage counted against artifacts that no longer exist. The profile-analysis request (ref biz_…) stays.
STALE_USAGE_KINDS = ("lead_created", "discovery_run", "voice_seconds")
STALE_USAGE_REF_PREFIXES = ("lead_", "call_", "run_")


async def resolve_tenant(db, email: str | None, tenant_id: str | None) -> Tenant:
    if tenant_id:
        tenant = await db.get(Tenant, tenant_id)
        if not tenant:
            sys.exit(f"No tenant with id {tenant_id}.")
        return tenant
    rows = (await db.execute(select(User).where(func.lower(User.email) == email.lower()))).scalars().all()
    if not rows:
        sys.exit(f"No user with email {email}.")
    tenants = {u.tenant_id for u in rows}
    if len(tenants) > 1:
        sys.exit(f"{email} belongs to several tenants ({', '.join(sorted(tenants))}). Pass --tenant-id.")
    tenant = await db.get(Tenant, rows[0].tenant_id)
    if not tenant:
        sys.exit(f"User {email} points at a tenant that no longer exists.")
    return tenant


async def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    who = ap.add_mutually_exclusive_group(required=True)
    who.add_argument("--email", help="any user of the workspace to empty")
    who.add_argument("--tenant-id", help="the workspace id, if you already know it")
    ap.add_argument("--yes", action="store_true", help="actually delete (without this it is a dry run)")
    args = ap.parse_args()

    async with SessionLocal() as db:
        tenant = await resolve_tenant(db, args.email, args.tenant_id)
        t = tenant.id

        stale_notifications = Notification.__table__.c.type.startswith
        plan = [
            ("calls", delete(Call).where(Call.tenant_id == t)),
            ("enrichment jobs", delete(EnrichmentJob).where(EnrichmentJob.tenant_id == t)),
            ("discovered contacts", delete(DiscoveredContact).where(DiscoveredContact.tenant_id == t)),
            ("campaign memberships", delete(CampaignLead).where(CampaignLead.tenant_id == t)),
            ("lead segments", delete(LeadSegment).where(LeadSegment.tenant_id == t)),
            ("leads", delete(Lead).where(Lead.tenant_id == t)),
            ("discovery runs", delete(DiscoveryRun).where(DiscoveryRun.tenant_id == t)),
            ("stale notifications", delete(Notification).where(
                Notification.tenant_id == t,
                or_(*[stale_notifications(p) for p in STALE_NOTIFICATION_PREFIXES]))),
            ("usage records", delete(UsageRecord).where(
                UsageRecord.tenant_id == t,
                or_(UsageRecord.kind.in_(STALE_USAGE_KINDS),
                    *[UsageRecord.ref_id.startswith(p) for p in STALE_USAGE_REF_PREFIXES]))),
        ]

        print(f"Workspace: {tenant.name} ({t})")
        for label, stmt in plan:
            # Same WHERE, counted first, so a dry run reports exactly what --yes would remove.
            count = (await db.execute(
                select(func.count()).select_from(stmt.table).where(stmt.whereclause))).scalar_one()
            if args.yes:
                await db.execute(stmt)
            print(f"  {'deleted' if args.yes else 'would delete'} {count:4} {label}")

        if args.yes:
            await db.commit()
            print("Workspace emptied. Sign in and run a real discovery to fill it.")
        else:
            print("Dry run — nothing was deleted. Re-run with --yes to apply.")


if __name__ == "__main__":
    asyncio.run(main())
