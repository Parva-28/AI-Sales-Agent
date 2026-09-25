"""
The outbound email worker.

`email_messages` is both the record and the queue: a row is written first, then
a worker claims it with a lease and sends it. That ordering is what makes the
sequence safe — a crash between composing and sending leaves a queued row that
is picked up later, and a retry re-sends the same row with the same idempotency
key rather than emailing the prospect a second time.

Modelled on `delivery.py`, which does the same job for webhooks and CRM pushes.
"""

import asyncio
import logging
from datetime import timedelta
from typing import Optional

from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.activity import audit
from app.db import SessionLocal
from app.models.db_models import Campaign, EmailMessage, Lead, RecoveryWorkflow, utcnow
from app.services import recovery
from app.services.email import EmailError, OutboundEmail, get_provider

logger = logging.getLogger(__name__)

# Waits after the 1st, 2nd, … failed attempt. A provider can be down for a while
# and the email still goes out — recovery is not time-critical to the minute.
BACKOFF_SECONDS = (60, 300, 900, 3600, 21600)
MAX_ATTEMPTS = len(BACKOFF_SECONDS) + 1
LEASE_SECONDS = 120
BATCH_SIZE = 10


async def _send_one(db: AsyncSession, message: EmailMessage) -> tuple[bool, str, bool]:
    """Attempt one message. Returns whether it left, a short reason, and whether
    the provider said trying again cannot help (an unverified sender, say)."""
    provider = get_provider()
    if not provider.configured():
        return False, "Email provider is not configured", False

    # A suppression added after the message was queued still stops it: this is
    # the last gate before an address that asked not to be contacted is used.
    if await recovery.is_suppressed(db, message.tenant_id, message.to_email):
        return False, "Recipient is on the do-not-email list", True
    # Belt and braces with the claim query: a draft that still needs a person
    # must not leave even if it were somehow claimed.
    if message.approval_status not in ("not_required", "approved"):
        return False, "This draft has not been approved", False

    references: list[str] = []
    if message.thread_root_id:
        references.append(message.thread_root_id)
    if message.in_reply_to and message.in_reply_to not in references:
        references.append(message.in_reply_to)

    meta = message.meta or {}
    outbound = OutboundEmail(
        to_email=message.to_email,
        subject=message.subject,
        body_text=message.body_text,
        from_email=message.from_email,
        from_name=str(meta.get("fromName") or ""),
        reply_to=str(meta.get("replyTo") or ""),
        in_reply_to=message.in_reply_to,
        references=references,
        idempotency_key=message.idempotency_key,
        headers={"Message-ID": message.message_id} if message.message_id else {},
    )
    try:
        result = await provider.send(outbound)
    except EmailError as exc:
        return False, str(exc)[:300], not exc.retryable
    except Exception as exc:  # never let one bad message stop the worker
        logger.exception("Unexpected failure sending email %s", message.id)
        return False, f"{type(exc).__name__}"[:300], False

    message.provider_message_id = result.provider_message_id
    if result.message_id:
        message.message_id = result.message_id
    return True, "Sent", False


async def process(message_id: str) -> None:
    """Send one claimed message and record what happened."""
    async with SessionLocal() as db:
        message = await db.get(EmailMessage, message_id)
        if not message or message.delivery_status not in ("queued", "sending"):
            return

        sent, reason, permanent = await _send_one(db, message)
        now = utcnow()
        message.attempts += 1
        message.lease_until = None

        if sent:
            message.delivery_status = "sent"
            message.sent_at = now
            message.next_attempt_at = None
            message.last_error = ""
            audit(db, "recovery.email_sent", tenant_id=message.tenant_id, target_type="lead",
                  target_id=message.lead_id, detail={"messageId": message.id,
                                                     "type": message.message_type,
                                                     "followup": message.followup_number,
                                                     "workflowId": message.workflow_id})
        else:
            message.last_error = reason
            # A refusal the provider calls permanent (e.g. Resend's test sender writing
            # to someone other than the account owner) is shown as failed at once.
            terminal = permanent or message.attempts >= MAX_ATTEMPTS
            if terminal:
                message.delivery_status = "failed"
                message.next_attempt_at = None
                logger.warning("Giving up on email %s: %s", message.id, reason)
                audit(db, "recovery.email_failed", tenant_id=message.tenant_id, target_type="lead",
                      target_id=message.lead_id, detail={"messageId": message.id, "reason": reason})
            else:
                message.delivery_status = "queued"
                message.next_attempt_at = now + timedelta(seconds=BACKOFF_SECONDS[message.attempts - 1])

        # Keep the workflow honest about what actually happened.
        workflow = await db.get(RecoveryWorkflow, message.workflow_id) if message.workflow_id else None
        if workflow:
            await _apply_to_workflow(db, workflow, message, sent)
        await db.commit()


async def _apply_to_workflow(db: AsyncSession, workflow: RecoveryWorkflow,
                             message: EmailMessage, sent: bool) -> None:
    """Move the workflow on once its message left, or hand over when it cannot."""
    if not sent:
        if message.delivery_status == "failed":
            # Every attempt used up. A person should see this rather than the
            # lead sitting in a queue that will never drain.
            workflow.last_error = message.last_error
            recovery.mark_handover(db, workflow, await db.get(Lead, workflow.lead_id),
                                   recovery.HANDOVER_MANUAL)
        return

    campaign = await db.get(Campaign, workflow.campaign_id) if workflow.campaign_id else None
    config = recovery.resolve_settings(campaign)

    if message.message_type == "recovery_initial":
        workflow.initial_email_sent_at = message.sent_at
        workflow.status = "waiting_reply"
        workflow.next_followup_at = message.sent_at + timedelta(hours=config.followup_hours)
    elif message.message_type == "recovery_followup":
        workflow.followup_count = max(workflow.followup_count, message.followup_number)
        workflow.status = "waiting_reply"
        # Wake at the same interval either way: the runner decides then whether
        # another follow-up is allowed or the sequence is finished.
        workflow.next_followup_at = message.sent_at + timedelta(hours=config.followup_hours)
    elif message.message_type in ("recovery_reply", "recovery_faq_answer"):
        # An answer to the prospect; keep waiting for their response.
        workflow.status = "waiting_reply"
        workflow.next_followup_at = message.sent_at + timedelta(hours=config.followup_hours)


async def tick() -> None:
    """Claim and send a batch of due messages."""
    if not settings.email_configured:
        return
    now = utcnow()
    async with SessionLocal() as db:
        due = (await db.execute(select(EmailMessage).where(
            EmailMessage.direction == "outbound",
            EmailMessage.delivery_status == "queued",
            # A draft waiting on a person, or one already rejected, is not work.
            EmailMessage.approval_status.in_(("not_required", "approved")),
            EmailMessage.next_attempt_at.is_not(None),
            EmailMessage.next_attempt_at <= now,
            or_(EmailMessage.lease_until.is_(None), EmailMessage.lease_until <= now),
        ).order_by(EmailMessage.next_attempt_at).limit(BATCH_SIZE))).scalars().all()
        if not due:
            return
        claimed: list[str] = []
        for message in due:
            # Claiming only while the lease is still free stops a second instance
            # taking the same row — the UPDATE, not the read, decides the winner.
            result = await db.execute(update(EmailMessage).where(
                EmailMessage.id == message.id,
                EmailMessage.delivery_status == "queued",
                EmailMessage.approval_status.in_(("not_required", "approved")),
                or_(EmailMessage.lease_until.is_(None), EmailMessage.lease_until <= now),
            ).values(lease_until=now + timedelta(seconds=LEASE_SECONDS), delivery_status="sending"))
            if result.rowcount:
                claimed.append(message.id)
        await db.commit()

    for result in await asyncio.gather(*(process(mid) for mid in claimed), return_exceptions=True):
        if isinstance(result, Exception):
            logger.error("Email worker failed; the lease will expire: %s", type(result).__name__)
