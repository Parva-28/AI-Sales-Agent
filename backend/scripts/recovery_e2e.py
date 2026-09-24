"""
One real call-drop recovery, end to end, against the live Resend account.

Nothing here is simulated. The email is composed by the real model, sent through
the real provider to a real mailbox, and the reply is the one a person actually
types — this script only watches the database until the running API's webhook has
processed it. That is the point: a green unit suite proves the state machine, and
this proves the wiring.

    cd backend
    .venv/Scripts/python scripts/recovery_e2e.py --to you@example.com
    .venv/Scripts/python scripts/recovery_e2e.py --to you@example.com --scenario negative
    .venv/Scripts/python scripts/recovery_e2e.py --stage check   # preflight only

Scenarios, which differ only in what you are asked to reply:
  positive     reply with a time      -> callback booked, follow-ups cancelled
  negative     reply declining        -> sequence closed, address suppressed
  unsubscribe  reply "remove me"      -> opted out on every channel
  question     reply asking something -> answered from your profile, or handed over
  none         reply with nothing     -> the no-response path, after the timer

Preflight refuses to run when the account cannot actually receive a reply. With
no verified domain in Resend, `onboarding@resend.dev` can only deliver to the
account owner and inbound mail is discarded, so the reply half can never arrive.
Pass --allow-sandbox to run the outbound half anyway and say so in the report.
"""

from __future__ import annotations

import argparse
import asyncio
import socket
import sys
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx
from sqlalchemy import select

from app.config import settings
from app.db import SessionLocal
from app.models.db_models import (BusinessProfile, Call, Campaign, EmailMessage, EmailReplyAnalysis,
                                  Lead, RecoveryWorkflow, Tenant, User, utcnow)
from app.services import email_outbox, recovery, recovery_runner
from app.services.campaign_engine import handle_status

WEBHOOK_PATH = "/api/v1/webhooks/email/inbound"
REPLY_TEXT = {
    "positive": 'something like "Sure — call me tomorrow at 3pm."',
    "negative": 'something like "Not interested, thanks."',
    "unsubscribe": 'something like "Please remove me from your list."',
    "question": 'a question about what the company does, e.g. "What exactly do you do?"',
    "none": "nothing at all — leave it unanswered",
}


def say(step: str, detail: str = "", ok: bool | None = None) -> None:
    mark = " " if ok is None else ("PASS" if ok else "FAIL")
    print(f"[{mark:>4}] {step}" + (f"  {detail}" if detail else ""), flush=True)


# ── Preflight ────────────────────────────────────────────────────────────────

async def preflight(allow_sandbox: bool) -> bool:
    """Everything that must be true before a real reply can ever come back."""
    ok = True

    say("email provider configured", settings.resend_from_email, settings.email_configured)
    ok &= settings.email_configured

    headers = {"Authorization": f"Bearer {settings.resend_api_key}"}
    domains: list[dict] = []
    hooks: list[dict] = []
    async with httpx.AsyncClient(timeout=20) as client:
        for path, sink in (("domains", domains), ("webhooks", hooks)):
            try:
                response = await client.get(f"https://api.resend.com/{path}", headers=headers)
                payload = response.json() if response.status_code < 300 else {}
                sink.extend(payload.get("data") if isinstance(payload, dict) else payload or [])
            except Exception as exc:
                say(f"resend /{path}", f"unreachable: {type(exc).__name__}", False)
                ok = False

    verified = [d for d in domains if str(d.get("status", "")).lower() == "verified"]
    say("verified sending domain", ", ".join(d.get("name", "?") for d in verified) or
        "none — onboarding@resend.dev can only reach the account owner, and "
        "inbound replies are discarded", bool(verified))

    inbound_possible = bool(verified)
    if not inbound_possible and not allow_sandbox:
        say("inbound reply is possible", "add and verify a domain with Resend's inbound MX "
            "records, or pass --allow-sandbox for the outbound half only", False)
        return False

    base = settings.public_base_url.rstrip("/")
    host = urlparse(base).hostname or ""
    try:
        socket.getaddrinfo(host, None)
        resolves = True
    except socket.gaierror:
        resolves = False
    say("PUBLIC_BASE_URL resolves", base, resolves)
    ok &= resolves

    if resolves:
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                health = await client.get(f"{base}/api/v1/health")
            reachable = health.status_code == 200
            say("API reachable on that URL", f"{health.status_code}", reachable)
            ok &= reachable
        except Exception as exc:
            say("API reachable on that URL", type(exc).__name__, False)
            ok = False

    wanted = f"{base}{WEBHOOK_PATH}"
    matching = [h for h in hooks if str(h.get("endpoint", "")).rstrip("/") == wanted
                and "email.received" in (h.get("events") or [])]
    say("email.received webhook points here", wanted if matching else
        f"registered endpoints: {[h.get('endpoint') for h in hooks] or 'none'}", bool(matching))
    ok &= bool(matching)

    say("webhook signing secret set", "", bool(settings.resend_webhook_secret))
    ok &= bool(settings.resend_webhook_secret)
    if not settings.debug:
        say("DEBUG=false", "unsigned webhooks will be rejected, which is correct for a real test", True)
    return bool(ok)


# ── The run ──────────────────────────────────────────────────────────────────

async def prepare(db, to_email: str) -> tuple[Lead, Campaign]:
    """A real workspace and a real lead pointing at the operator's own mailbox."""
    tenant = (await db.execute(select(Tenant).where(Tenant.name == "Recovery E2E"))).scalar_one_or_none()
    if not tenant:
        tenant = Tenant(name="Recovery E2E", status="active")
        db.add(tenant)
        await db.flush()
        db.add(User(tenant_id=tenant.id, name="E2E operator", email=f"e2e+{uuid4().hex[:6]}@khoj.test",
                    password_hash="unused", role="owner"))
    profile = (await db.execute(select(BusinessProfile).where(
        BusinessProfile.tenant_id == tenant.id))).scalar_one_or_none()
    if not profile:
        # Only what a tenant would genuinely have stored; the FAQ path answers
        # from this and nothing else.
        db.add(BusinessProfile(
            tenant_id=tenant.id, company_name="KHOJ.AI", validation_status="approved",
            description="We find live buying requirements and call the people behind them.",
            website="https://khoj.ai",
            faqs=[{"question": "What exactly do you do?",
                   "answer": "We watch public sources for buying requirements and get in touch "
                             "about the ones that match what you sell."}],
            services=[{"name": "Lead discovery", "description": "Public requirements, matched to you."}]))

    campaign = (await db.execute(select(Campaign).where(
        Campaign.tenant_id == tenant.id, Campaign.name == "Recovery E2E"))).scalar_one_or_none()
    if not campaign:
        campaign = Campaign(tenant_id=tenant.id, name="Recovery E2E", status="running",
                            recovery_initial_delay_minutes=0)
        db.add(campaign)
        await db.flush()

    # A fresh lead every run: one recovery sequence is allowed per lead, ever.
    lead = Lead(tenant_id=tenant.id, status="contacted", email=to_email,
                prospect_name="E2E Tester", company_name="E2E",
                requirement_title="a live test of the recovery flow",
                phone="+10000000000", dedupe_key=uuid4().hex,
                field_sources={"email": "manual_e2e_test"})
    db.add(lead)
    await db.flush()
    await db.commit()
    return lead, campaign


async def run(to_email: str, scenario: str, wait_minutes: int, allow_sandbox: bool) -> int:
    async with SessionLocal() as db:
        lead, campaign = await prepare(db, to_email)
        say("test lead created", f"{lead.id} -> {to_email}", True)

        # A real immediate disconnect: connected, nothing said, gone in 4 seconds.
        call = Call(tenant_id=lead.tenant_id, lead_id=lead.id, campaign_id=campaign.id,
                    status="in_progress", channel="phone", direction="outbound",
                    started_at=utcnow() - timedelta(seconds=4),
                    transcript=[{"speaker": "agent", "text": "Hello, I'm an AI assistant calling..."}])
        db.add(call)
        await db.flush()
        await handle_status(db, call, "completed", 4, None)
        await db.commit()

        workflow = (await db.execute(select(RecoveryWorkflow).where(
            RecoveryWorkflow.lead_id == lead.id))).scalars().first()
        say("drop classified and recovery started",
            f"outcome={call.outcome_class} workflow={workflow.id if workflow else 'none'}",
            workflow is not None)
        if not workflow:
            say("stopping", "the drop did not qualify; check the audit log for recovery.skipped")
            return 1

        workflow.next_followup_at = utcnow() - timedelta(seconds=1)
        await db.commit()
        await recovery_runner.tick()          # composes with the real model
        await email_outbox.tick()             # sends through the real provider

        message = (await db.execute(select(EmailMessage).where(
            EmailMessage.workflow_id == workflow.id,
            EmailMessage.message_type == "recovery_initial"))).scalars().first()
        if message:
            await db.refresh(message)
        sent = bool(message and message.delivery_status in ("sent", "delivered"))
        say("recovery email sent for real",
            f"{message.delivery_status} id={message.provider_message_id or '-'}"
            f" err={message.last_error or '-'}" if message else "no message row", sent)
        if not sent:
            return 1
        print(f"\n    Subject: {message.subject}\n")
        print("    " + "\n    ".join(message.body_text.splitlines()[:12]) + "\n")

        if not allow_sandbox:
            say("NOW REPLY", f"from {to_email}, {REPLY_TEXT[scenario]}")
        else:
            say("sandbox mode", "no verified domain, so no reply can arrive; stopping here", None)
            return 0
        if scenario == "none":
            say("no-response path", "leave it unanswered; the runner closes it after the "
                f"follow-up window ({campaign.recovery_followup_hours or 'default'}h x max followups)")
            return 0

    return await watch(workflow.id, wait_minutes)


async def watch(workflow_id: str, wait_minutes: int) -> int:
    """Poll until the running API has processed the reply, or time runs out."""
    deadline = utcnow() + timedelta(minutes=wait_minutes)
    while utcnow() < deadline:
        async with SessionLocal() as db:
            workflow = await db.get(RecoveryWorkflow, workflow_id)
            inbound = (await db.execute(select(EmailMessage).where(
                EmailMessage.workflow_id == workflow_id,
                EmailMessage.direction == "inbound"))).scalars().first()
            if inbound:
                analysis = (await db.execute(select(EmailReplyAnalysis).where(
                    EmailReplyAnalysis.email_message_id == inbound.id))).scalar_one_or_none()
                say("reply received through email.received", f"from {inbound.from_email}", True)
                say("mapped to the right lead and workflow",
                    f"lead={inbound.lead_id} workflow={inbound.workflow_id}",
                    inbound.workflow_id == workflow_id)
                say("intent classified",
                    f"{analysis.intent} confidence={analysis.confidence:.2f}" if analysis else "none",
                    analysis is not None)
                say("pending follow-up cancelled", f"next_followup_at={workflow.next_followup_at}",
                    workflow.next_followup_at is None)
                if workflow.callback_at:
                    say("callback scheduled",
                        f"{workflow.callback_at:%Y-%m-%d %H:%M} UTC ({workflow.callback_timezone})", True)
                if workflow.status == "opted_out":
                    suppressed = await recovery.is_suppressed(db, workflow.tenant_id, inbound.from_email)
                    say("opted out and address suppressed", f"status={workflow.status}", suppressed)
                answer = (await db.execute(select(EmailMessage).where(
                    EmailMessage.workflow_id == workflow_id,
                    EmailMessage.message_type == "recovery_faq_answer"))).scalars().first()
                if answer:
                    say("question answered from stored knowledge only",
                        f"sources={answer.answer_sources} approval={answer.approval_status}", True)
                say("final workflow state", f"{workflow.status} handover={workflow.handover_reason or '-'}")
                return 0
        await asyncio.sleep(10)

    say("no reply arrived in time", f"waited {wait_minutes} minutes; the workflow is still open "
        "and will accept the reply whenever it lands", False)
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--to", help="a mailbox you control; with no verified domain it must be "
                                     "the Resend account owner")
    parser.add_argument("--scenario", default="positive", choices=sorted(REPLY_TEXT))
    parser.add_argument("--stage", default="full", choices=("check", "full"))
    parser.add_argument("--wait", type=int, default=15, help="minutes to wait for the reply")
    parser.add_argument("--allow-sandbox", action="store_true",
                        help="run the outbound half without a verified domain")
    args = parser.parse_args()

    ready = asyncio.run(preflight(args.allow_sandbox))
    if args.stage == "check":
        return 0 if ready else 1
    if not ready:
        say("preflight failed", "fix the above before claiming a real end-to-end result", False)
        return 1
    if not args.to:
        say("--to is required for a full run", "", False)
        return 1
    return asyncio.run(run(args.to, args.scenario, args.wait, args.allow_sandbox))


if __name__ == "__main__":
    raise SystemExit(main())
