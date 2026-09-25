"""
The outbound SMS worker.

`sms_messages` is both the record and the queue, like `email_messages`: a row
is written in the same transaction as the decision to text, then a worker
claims it with a lease, submits it to the gateway and polls how it fared.

Why it cannot text a prospect twice:
  * the row is unique on (tenant, idempotency_key), so the same decision
    queued twice is one row;
  * the row's id is the gateway's message id, so a submission retried after a
    lost response is refused by the gateway as a duplicate;
  * a claim is a conditional UPDATE on the lease, so two instances never
    process the same row at once.

Delivery status only moves forward (queued → processed → sent → delivered, or
failed), and it is kept apart from the booking: a late report can move an SMS
from sent to delivered, but it never touches whether the prospect booked. The
one thing a text's progress does start is the follow-up clock, and only when
the gateway says it was actually sent.

Replies are not read here: in Cloud mode they arrive as the phone's signed
webhook (routers/sms_webhooks.py).
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.activity import audit
from app.db import SessionLocal
from app.models.db_models import BookingInvite, DoNotCall, SmsMessage, utcnow
from app.services import sms_gateway
from app.services.phones import phone_digits
from app.services.sms_gateway import SmsGatewayError

logger = logging.getLogger(__name__)

# Waits after the 1st, 2nd, … failed submission. An offline phone often comes
# back within minutes; after that a person should know the text did not go.
SUBMIT_BACKOFF_SECONDS = (30, 120, 600)
MAX_SUBMIT_ATTEMPTS = len(SUBMIT_BACKOFF_SECONDS) + 1
LEASE_SECONDS = 60
BATCH_SIZE = 10
# Poll often while someone may be watching the call page, then back off.
POLL_FAST, POLL_SLOW = timedelta(seconds=10), timedelta(minutes=2)
FAST_WINDOW = timedelta(minutes=5)
# A phone that has not picked a message up by now is probably offline.
OFFLINE_HINT_AFTER = timedelta(minutes=2)
STOP_POLLING_AFTER = timedelta(hours=24)
OPEN_STATUSES = ("queued", "processed", "sent")

_background: set[asyncio.Task] = set()


async def queue(db: AsyncSession, *, tenant_id: str, recipient: str, body: str, idempotency_key: str,
                purpose: str, invite_id: Optional[str] = None, lead_id: Optional[str] = None) -> SmsMessage:
    """Write the message row, or return the one this key already wrote. The caller commits."""
    existing = (await db.execute(select(SmsMessage).where(
        SmsMessage.tenant_id == tenant_id, SmsMessage.idempotency_key == idempotency_key))).scalars().first()
    if existing:
        return existing
    message = SmsMessage(tenant_id=tenant_id, recipient=recipient, body=body, idempotency_key=idempotency_key,
                         purpose=purpose, booking_invite_id=invite_id, lead_id=lead_id,
                         provider="smsgate", status="queued", next_check_at=utcnow())
    try:
        async with db.begin_nested():
            db.add(message)
    except IntegrityError:
        # Another request wrote it between our read and our insert.
        return (await db.execute(select(SmsMessage).where(
            SmsMessage.tenant_id == tenant_id, SmsMessage.idempotency_key == idempotency_key))).scalars().one()
    return message


def apply_state(message: SmsMessage, state: sms_gateway.GatewayState, now: datetime) -> None:
    """Record what the gateway reported, never moving the status backwards."""
    if state.raw_state:
        message.provider_state = state.raw_state[:20]
    before = message.status
    message.status = sms_gateway.advance(before, state.status)
    if message.status in ("sent", "delivered") and not message.sent_at:
        message.sent_at = now
    if message.status == "delivered" and not message.delivered_at:
        message.delivered_at = now
    if message.status == "failed" and before != "failed":
        message.last_error = sms_gateway.explain_failure(state.error)[:300]
    elif message.status != "failed" and message.status != before:
        message.last_error = ""  # progress clears an old transient complaint


async def _recipient_blocked(db: AsyncSession, message: SmsMessage) -> bool:
    digits = phone_digits(message.recipient)
    phones = (await db.execute(select(DoNotCall.phone).where(DoNotCall.tenant_id == message.tenant_id))).scalars()
    return any(phone_digits(p) == digits for p in phones)


async def _submit(db: AsyncSession, message: SmsMessage, now: datetime) -> None:
    if await _recipient_blocked(db, message):
        # The last gate before the number is used: an opt-out added after the
        # message was queued still stops it.
        message.status, message.next_check_at = "failed", None
        message.last_error = "Not sent: the number is on the Do-Not-Call list."
        return
    message.attempts += 1
    try:
        state = await sms_gateway.send(message.id, message.recipient, message.body)
    except SmsGatewayError as exc:
        message.last_error = str(exc)[:300]
        if exc.retryable and message.attempts < MAX_SUBMIT_ATTEMPTS:
            message.next_check_at = now + timedelta(seconds=SUBMIT_BACKOFF_SECONDS[message.attempts - 1])
        else:
            message.status, message.next_check_at = "failed", None
            audit(db, "sms.failed", tenant_id=message.tenant_id, target_type="sms", target_id=message.id,
                  detail={"reason": message.last_error, "inviteId": message.booking_invite_id})
        return
    message.provider_message_id = state.provider_id or message.id
    message.submitted_at = now
    message.last_error = ""  # an earlier refused attempt is no longer the story
    apply_state(message, state, now)
    message.next_check_at = None if message.status in sms_gateway.FINAL else now + POLL_FAST
    audit(db, "sms.submitted", tenant_id=message.tenant_id, target_type="sms", target_id=message.id,
          detail={"inviteId": message.booking_invite_id, "purpose": message.purpose})


async def _offline_hint() -> str:
    """Why a message may be stuck: when the gateway phone was last seen."""
    try:
        phones = await sms_gateway.devices()
    except SmsGatewayError as exc:
        return f"Still waiting for the gateway phone to pick this up. {exc}"
    if settings.smsgate_device_id:
        phones = [p for p in phones if p.get("id") == settings.smsgate_device_id]
    if not phones:
        return "No Android gateway phone is registered with SMSGate."
    seen = ", ".join(f"{p.get('name') or p.get('id')}: last seen {p.get('lastSeen') or 'never'}" for p in phones)
    return f"Still waiting for the gateway phone to pick this up — is it online with SMS Gate running? ({seen})"


async def _poll(message: SmsMessage, now: datetime) -> None:
    try:
        state = await sms_gateway.get_state(message.provider_message_id or message.id)
    except SmsGatewayError as exc:
        # Not knowing is not a status: keep the last one and look again later.
        message.last_error = f"Could not check delivery: {exc}"[:300]
        message.next_check_at = now + POLL_SLOW
        return
    apply_state(message, state, now)
    if message.status in sms_gateway.FINAL:
        message.next_check_at = None
        return
    submitted = message.submitted_at or message.created_at
    if message.status == "queued" and now - submitted >= OFFLINE_HINT_AFTER and not message.last_error:
        message.last_error = (await _offline_hint())[:300]
    if now - submitted >= STOP_POLLING_AFTER:
        message.next_check_at = None  # no report is coming; the last status stands
        return
    message.next_check_at = now + (POLL_FAST if now - submitted < FAST_WINDOW else POLL_SLOW)


async def process(message_id: str) -> None:
    """Submit or poll one claimed message and record the result."""
    async with SessionLocal() as db:
        message = await db.get(SmsMessage, message_id)
        if not message:
            return
        now = utcnow()
        if message.status in OPEN_STATUSES:
            if not sms_gateway.configured():
                if not message.provider_message_id:
                    message.status, message.next_check_at = "failed", None
                    message.last_error = "Not sent: text messages are not set up (SMSGATE_* settings)."
            elif not message.provider_message_id:
                await _submit(db, message, now)
            else:
                await _poll(message, now)
        message.lease_until = None

        invite = await db.get(BookingInvite, message.booking_invite_id) if message.booking_invite_id else None
        if invite and message.sent_at and not invite.sent_at:
            # Delivery facts only. The booking's own status is never touched here;
            # a confirmed send is what starts the follow-up clock.
            from app.services import booking  # the booking service imports this module

            invite.sent_at = message.sent_at
            await booking.schedule_followup(db, invite)
        await db.commit()


async def _claim(db: AsyncSession, message_id: str, now: datetime) -> bool:
    result = await db.execute(update(SmsMessage).where(
        SmsMessage.id == message_id,
        SmsMessage.direction == "outbound",
        SmsMessage.status.in_(OPEN_STATUSES),
        or_(SmsMessage.lease_until.is_(None), SmsMessage.lease_until <= now),
    ).values(lease_until=now + timedelta(seconds=LEASE_SECONDS)))
    return bool(result.rowcount)


async def send_now(message_id: str) -> None:
    """Try one message straight away rather than waiting for the next tick."""
    now = utcnow()
    async with SessionLocal() as db:
        claimed = await _claim(db, message_id, now)
        await db.commit()
    if claimed:
        await process(message_id)


def send_soon(message_id: str) -> None:
    """Start sending in the background, where a long-lived process can finish it.

    A per-request host would kill the task mid-send, so there the outbox tick
    (cron /cron/sms-outbox) is the only sender; the lease makes the two paths
    safe to overlap.
    """
    if not settings.run_scheduler:
        return
    task = asyncio.create_task(send_now(message_id))
    _background.add(task)
    task.add_done_callback(_background.discard)


async def tick() -> None:
    """Claim and process a batch of due messages."""
    now = utcnow()
    async with SessionLocal() as db:
        due = (await db.execute(select(SmsMessage.id).where(
            SmsMessage.direction == "outbound",
            SmsMessage.status.in_(OPEN_STATUSES),
            SmsMessage.next_check_at.is_not(None),
            SmsMessage.next_check_at <= now,
            or_(SmsMessage.lease_until.is_(None), SmsMessage.lease_until <= now),
        ).order_by(SmsMessage.next_check_at).limit(BATCH_SIZE))).scalars().all()
        await db.commit()  # end the read before the claiming writes
        claimed = []
        for message_id in due:
            if await _claim(db, message_id, now):
                claimed.append(message_id)
            await db.commit()
    for result in await asyncio.gather(*(process(mid) for mid in claimed), return_exceptions=True):
        if isinstance(result, Exception):
            logger.error("SMS worker failed; the lease will expire: %s", type(result).__name__)

