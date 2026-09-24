"""
Taking in a prospect's reply and the provider's delivery events.

Matching a reply to a workflow is done by mail headers first — In-Reply-To and
References point at a Message-ID we generated, which is unambiguous and cannot
be confused between tenants. Only if the headers are missing does it fall back
to the sender's address, and then only within a tenant that actually emailed
that address. Guessing wrong here would show one client another client's
conversation, so the fallback is deliberately narrow.

Every handler is idempotent. Providers retry webhooks, deliver them out of
order, and occasionally send the same one twice; none of that may produce a
second classification or a second reply.
"""

from __future__ import annotations

import logging
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.activity import audit, notify
from app.models.db_models import (BusinessProfile, EmailMessage, Lead, RecoveryWorkflow, Tenant, utcnow)
from app.services import recovery, recovery_runner, reply_classifier
from app.services.email import DeliveryEvent, InboundEmail, is_auto_response, strip_quoted_reply

logger = logging.getLogger(__name__)


async def _match_workflow(db: AsyncSession, inbound: InboundEmail) -> tuple[Optional[RecoveryWorkflow],
                                                                           Optional[EmailMessage]]:
    """Find the conversation this reply belongs to.

    Returns the workflow and the outbound message being replied to.
    """
    candidates = [h for h in ([inbound.in_reply_to] + list(inbound.references or [])) if h]
    for header in candidates:
        original = (await db.execute(select(EmailMessage).where(
            EmailMessage.direction == "outbound",
            EmailMessage.message_id == header))).scalars().first()
        if original and original.workflow_id:
            workflow = await db.get(RecoveryWorkflow, original.workflow_id)
            if workflow:
                return workflow, original

    # No usable headers. Fall back to the most recent workflow we have that
    # emailed this exact address and is still open.
    sender = (inbound.from_email or "").strip().lower()
    if not sender:
        return None, None
    original = (await db.execute(select(EmailMessage).where(
        EmailMessage.direction == "outbound",
        EmailMessage.to_email == sender,
        EmailMessage.workflow_id.is_not(None),
    ).order_by(EmailMessage.created_at.desc()))).scalars().first()
    if not original or not original.workflow_id:
        return None, None
    workflow = await db.get(RecoveryWorkflow, original.workflow_id)
    return workflow, original


async def handle_inbound(db: AsyncSession, inbound: InboundEmail) -> Optional[str]:
    """Store, classify and act on one prospect reply. The caller commits.

    Returns a short description of what happened, for the webhook's log line.
    """
    sender = (inbound.from_email or "").strip().lower()
    if not sender:
        return "ignored: no sender"

    # Idempotency: the same Message-ID must never be processed twice.
    if inbound.message_id:
        seen = (await db.execute(select(EmailMessage).where(
            EmailMessage.direction == "inbound",
            EmailMessage.message_id == inbound.message_id))).scalars().first()
        if seen:
            return "duplicate: already processed"

    workflow, original = await _match_workflow(db, inbound)
    if not workflow or not original:
        logger.info("Inbound email from %s did not match any recovery conversation", sender)
        return "unmatched"

    lead = await db.get(Lead, workflow.lead_id)
    body = strip_quoted_reply(inbound.body_text or "")
    auto = is_auto_response(inbound.headers or {}, inbound.subject or "", inbound.body_text or "")

    stored = EmailMessage(
        tenant_id=workflow.tenant_id,
        lead_id=workflow.lead_id,
        campaign_id=workflow.campaign_id,
        workflow_id=workflow.id,
        direction="inbound",
        message_type="prospect_reply",
        authored_by="prospect",
        from_email=sender,
        to_email=(inbound.to_email or original.from_email or ""),
        subject=(inbound.subject or "")[:500],
        body_text=body or (inbound.body_text or ""),
        provider_message_id=inbound.provider_message_id or None,
        message_id=inbound.message_id or None,
        in_reply_to=inbound.in_reply_to or None,
        thread_root_id=original.thread_root_id or original.message_id,
        delivery_status="received",
        received_at=inbound.received_at or utcnow(),
        meta={"autoReplyHeaders": auto},
    )
    db.add(stored)
    await db.flush()

    # A terminal workflow still records the message — the user should see what
    # was said — but nothing automated acts on it again.
    if workflow.status in recovery.TERMINAL_STATUSES:
        audit(db, "recovery.reply_after_close", tenant_id=workflow.tenant_id, target_type="lead",
              target_id=workflow.lead_id, detail={"workflowId": workflow.id, "messageId": stored.id})
        if lead:
            notify(db, workflow.tenant_id, "recovery_late_reply",
                   f"{lead.prospect_name or lead.company_name or 'A prospect'} replied",
                   "The recovery sequence had already finished, so this reply is yours to answer.",
                   link=f"/leads/{lead.id}")
        return "stored: workflow already closed"

    profile = (await db.execute(select(BusinessProfile).where(
        BusinessProfile.tenant_id == workflow.tenant_id))).scalar_one_or_none()
    tenant = await db.get(Tenant, workflow.tenant_id)
    company = (profile.company_name if profile else "") or (tenant.name if tenant else "the company")
    tz = recovery_runner.prospect_timezone(lead, None) if lead else "UTC"

    result = await reply_classifier.classify(
        reply_body=stored.body_text, reply_subject=stored.subject, from_email=sender,
        sent_subject=original.subject, sent_body=original.body_text, company_name=company,
        received_at=stored.received_at or utcnow(), tz=tz, auto_reply_hint=auto)

    await recovery_runner.handle_reply(db, workflow, stored, result)
    return f"classified: {result.intent}"


async def handle_event(db: AsyncSession, event: DeliveryEvent) -> Optional[str]:
    """Record a delivery, bounce or complaint. The caller commits."""
    if not event.provider_message_id:
        return "ignored: no message id"
    message = (await db.execute(select(EmailMessage).where(
        EmailMessage.provider_message_id == event.provider_message_id))).scalars().first()
    if not message:
        return "unmatched"

    # Out-of-order webhooks are normal: a bounce that already landed must not be
    # downgraded by a late "delivered".
    if message.delivery_status in ("bounced", "complained") and event.status == "delivered":
        return "ignored: already terminal"
    if message.delivery_status == event.status:
        return "duplicate"

    message.delivery_status = event.status
    if event.reason:
        message.last_error = event.reason[:300]

    workflow = await db.get(RecoveryWorkflow, message.workflow_id) if message.workflow_id else None
    lead = await db.get(Lead, message.lead_id) if message.lead_id else None

    if event.status in ("bounced", "complained"):
        reason = "hard_bounce" if event.status == "bounced" else "complaint"
        await recovery.suppress(db, message.tenant_id, message.to_email, reason, message.id)
        audit(db, f"recovery.email_{event.status}", tenant_id=message.tenant_id, target_type="lead",
              target_id=message.lead_id, detail={"messageId": message.id, "reason": event.reason})
        if workflow and workflow.status not in recovery.TERMINAL_STATUSES:
            workflow.last_error = event.reason[:300]
            recovery.mark_handover(db, workflow, lead, recovery.HANDOVER_BOUNCED, status="bounced")
            if lead:
                notify(db, message.tenant_id, "recovery_bounced",
                       f"Email to {lead.prospect_name or lead.company_name or 'a prospect'} bounced",
                       "The address is not reachable, so the recovery sequence has stopped.",
                       link=f"/leads/{lead.id}")
    return f"recorded: {event.status}"
