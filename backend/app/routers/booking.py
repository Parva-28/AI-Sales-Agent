"""
Booking links: the workspace's view and controls, and the public booking page.

Authenticated routes are tenant-scoped like every other router: a row is loaded
by id and refused with 404 when it belongs to another workspace.

The public routes are reached with nothing but the invite's token. They say
as little as the page needs (a first name, the company, the Calendly link) and
never the phone number, notes or anything about the call. Reading the page
changes nothing, because link-preview bots read it too; an open is counted only
by a separate request the page makes once it has loaded in a browser.
"""

import asyncio
import logging
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core import ratelimit
from app.core.activity import audit
from app.core.security import CurrentUser, client_ip, get_current_user, require_owner
from app.core.serializers import booking_invite_out, iso, sms_out
from app.db import get_db
from app.models.db_models import BookingInvite, BusinessProfile, Call, Lead, SmsMessage, Tenant, utcnow
from app.services import booking, calendly, sms_gateway, sms_outbox
from app.services.booking import BookingUnavailable
from app.services.calendly import CalendlyError
from app.services.phones import normalize_phone

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/bookings", tags=["Booking links"])
public_router = APIRouter(prefix="/public/booking", tags=["Booking page"])

TEST_SMS_PER_HOUR = 5
VERIFY_PER_TEN_MINUTES = 10


async def invite_payload(db: AsyncSession, invite: BookingInvite, tenant: Tenant) -> dict:
    messages = (await db.execute(select(SmsMessage).where(
        SmsMessage.booking_invite_id == invite.id).order_by(SmsMessage.created_at))).scalars().all()
    followup = await db.get(Call, invite.last_followup_call_id) if invite.last_followup_call_id else None
    return booking_invite_out(invite, booking_url=booking.booking_url(invite), messages=list(messages),
                              followup_call=followup, max_followups=booking.config_for(tenant).max_followups,
                              followups_off=booking.followups_off_reason())


async def _get_invite(db: AsyncSession, current: CurrentUser, invite_id: str) -> BookingInvite:
    invite = await db.get(BookingInvite, invite_id)
    if not invite or invite.tenant_id != current.tenant_id:
        raise HTTPException(404, "Booking link not found")
    return invite


# ───────────────────────────── Settings ─────────────────────────────


async def _settings_out(db: AsyncSession, tenant: Tenant) -> dict:
    config = booking.config_for(tenant)
    reason = booking.unavailable_reason(tenant)
    last_reply = (await db.execute(select(SmsMessage.created_at).where(
        SmsMessage.tenant_id == tenant.id, SmsMessage.direction == "inbound")
        .order_by(SmsMessage.created_at.desc()).limit(1))).scalar_one_or_none()
    return {
        "ready": reason is None,
        "reason": reason,
        "followupsOff": booking.followups_off_reason(),
        "repliesConfigured": bool(settings.smsgate_webhook_signing_key),
        "devicePinned": bool(settings.smsgate_device_id),
        "lastReplyAt": iso(last_reply),
        "smsConfigured": settings.sms_configured,
        "calendlyConfigured": settings.calendly_configured,
        "eventUrl": tenant.calendly_event_url or "",
        "defaultEventUrl": settings.calendly_event_type_url,
        "effectiveEventUrl": config.event_url,
        "followupMinutes": config.followup_minutes,
        "maxFollowupCalls": config.max_followups,
        "defaultFollowupMinutes": settings.booking_followup_minutes,
        "defaultMaxFollowupCalls": settings.booking_max_followup_calls,
    }


@router.get("/settings")
async def get_settings(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await _settings_out(db, current.tenant)


class BookingSettingsIn(BaseModel):
    eventUrl: Optional[str] = Field(None, max_length=300)
    followupMinutes: Optional[int] = Field(None, ge=5, le=10080)
    maxFollowupCalls: Optional[int] = Field(None, ge=0, le=3)


@router.put("/settings")
async def put_settings(body: BookingSettingsIn, request: Request, current: CurrentUser = Depends(require_owner),
                       db: AsyncSession = Depends(get_db)):
    """Only the fields sent change; sending one as null or empty returns it to the platform default."""
    tenant = current.tenant
    given = body.model_fields_set
    if "eventUrl" in given:
        url = (body.eventUrl or "").strip()
        if url:
            try:
                url = calendly.normalize_scheduling_url(url)
            except ValueError as exc:
                raise HTTPException(400, str(exc))
            if not settings.calendly_configured:
                raise HTTPException(409, "Calendly is not connected on the server (CALENDLY_TOKEN).")
            try:
                await calendly.event_type_uri(url)
            except CalendlyError as exc:
                raise HTTPException(400 if exc.kind == "invalid" else 502 if exc.kind == "auth" else 503, str(exc))
        tenant.calendly_event_url = url or None
    if "followupMinutes" in given:
        tenant.booking_followup_minutes = body.followupMinutes
    if "maxFollowupCalls" in given:
        tenant.booking_max_followups = body.maxFollowupCalls
    audit(db, "booking.settings_updated", tenant_id=tenant.id, actor_user_id=current.id,
          actor_email=current.user.email, detail={"fields": sorted(given)}, ip=client_ip(request))
    await db.commit()
    return await _settings_out(db, tenant)


class TestSmsIn(BaseModel):
    phone: str = Field(..., max_length=40)


@router.post("/settings/test-sms")
async def test_sms(body: TestSmsIn, request: Request, current: CurrentUser = Depends(require_owner),
                   db: AsyncSession = Depends(get_db)):
    """Send one real text now and report what the gateway said."""
    phone = normalize_phone(body.phone)
    if not phone:
        raise HTTPException(400, "Enter the number in international format, e.g. +919876543210.")
    if not settings.sms_configured:
        raise HTTPException(503, "Text messages are not set up (SMSGATE_* settings).")
    allowed, _ = await ratelimit.hit(db, f"sms-test|{current.tenant_id}", TEST_SMS_PER_HOUR, 3600)
    if not allowed:
        raise HTTPException(429, "Test message limit reached. Try again in an hour.")
    profile = (await db.execute(select(BusinessProfile).where(
        BusinessProfile.tenant_id == current.tenant_id))).scalar_one_or_none()
    company = (profile.company_name if profile else "") or current.tenant.name
    message = await sms_outbox.queue(db, tenant_id=current.tenant_id, recipient=phone,
                                     body=f"Test from KHOJ.AI: text messages for {company} are working.",
                                     idempotency_key=f"test:{uuid4().hex}", purpose="test")
    audit(db, "sms.test", tenant_id=current.tenant_id, actor_user_id=current.id, actor_email=current.user.email,
          target_type="sms", target_id=message.id, ip=client_ip(request))
    await db.commit()
    await sms_outbox.send_now(message.id)
    await db.refresh(message)
    return sms_out(message)


@router.get("/sms/{sms_id}")
async def get_sms(sms_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    message = await db.get(SmsMessage, sms_id)
    if not message or message.tenant_id != current.tenant_id:
        raise HTTPException(404, "Message not found")
    return sms_out(message)


@router.get("/gateway")
async def gateway(current: CurrentUser = Depends(get_current_user)):
    """The SMS gateway phones and when each was last seen."""
    if not settings.sms_configured:
        raise HTTPException(503, "Text messages are not set up (SMSGATE_* settings).")
    try:
        devices = await sms_gateway.devices()
    except sms_gateway.SmsGatewayError as exc:
        raise HTTPException(502, str(exc))
    return {"devices": [{"id": d.get("id"), "name": d.get("name"), "lastSeen": d.get("lastSeen")}
                        for d in devices],
            "pinnedDeviceId": settings.smsgate_device_id or None}


# ───────────────────────────── Status and controls ─────────────────────────────


@router.get("/meetings")
async def meetings(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Meetings prospects booked through the texted link, as Calendly confirmed them."""
    rows = (await db.execute(select(BookingInvite, Lead).join(Lead, Lead.id == BookingInvite.lead_id).where(
        BookingInvite.tenant_id == current.tenant_id, BookingInvite.status == "booked")
        .order_by(BookingInvite.meeting_start_at.desc()).limit(50))).all()

    async def live(invite: BookingInvite) -> dict:
        if not invite.calendly_event_uri or not settings.calendly_configured:
            return {}
        try:
            return await calendly.meeting_details(invite.calendly_event_uri, invite.calendly_invitee_uri)
        except (CalendlyError, ValueError) as exc:
            logger.info("Calendly details unavailable for invite %s: %s", invite.id, exc)
            return {}

    # Calendly is asked about the most recent twenty; older ones show what was stored.
    details = await asyncio.gather(*(live(invite) for invite, _ in rows[:20]))
    items = []
    for n, (invite, lead) in enumerate(rows):
        d = details[n] if n < len(details) else {}
        cancelled = "canceled" in (d.get("status"), d.get("inviteeStatus"))
        items.append({
            "inviteId": invite.id,
            "leadId": lead.id,
            "leadName": lead.prospect_name or lead.company_name or "Prospect",
            "companyName": lead.company_name,
            "phone": lead.phone,
            "title": d.get("name") or "Meeting",
            "startAt": d.get("startAt") or iso(invite.meeting_start_at),
            "endAt": d.get("endAt"),
            "joinUrl": d.get("joinUrl"),
            "inviteeEmail": d.get("inviteeEmail"),
            "status": "cancelled" if cancelled else "scheduled",
            "detailsAvailable": bool(d),
            "sourceCallId": invite.source_call_id,
            "bookedAt": iso(invite.booked_at),
        })
    return {"items": items}


@router.get("/leads/{lead_id}")
async def for_lead(lead_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    lead = await db.get(Lead, lead_id)
    if not lead or lead.tenant_id != current.tenant_id:
        raise HTTPException(404, "Lead not found")
    invites = (await db.execute(select(BookingInvite).where(
        BookingInvite.tenant_id == current.tenant_id, BookingInvite.lead_id == lead.id)
        .order_by(BookingInvite.created_at.desc()))).scalars().all()
    return {"items": [await invite_payload(db, i, current.tenant) for i in invites]}


@router.get("/calls/{call_id}")
async def for_call(call_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    call = await db.get(Call, call_id)
    if not call or call.tenant_id != current.tenant_id:
        raise HTTPException(404, "Call not found")
    conds = [BookingInvite.source_call_id == call.id]
    if call.booking_invite_id:
        conds.append(BookingInvite.id == call.booking_invite_id)
    invites = (await db.execute(select(BookingInvite).where(
        BookingInvite.tenant_id == current.tenant_id, or_(*conds)))).scalars().all()
    return {"items": [await invite_payload(db, i, current.tenant) for i in invites]}


@router.post("/{invite_id}/resend")
async def resend(invite_id: str, request: Request, current: CurrentUser = Depends(get_current_user),
                 db: AsyncSession = Depends(get_db)):
    invite = await _get_invite(db, current, invite_id)
    try:
        message = await booking.resend(db, invite)
    except BookingUnavailable as exc:
        raise HTTPException(409, str(exc))
    audit(db, "booking.link_resent", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="lead", target_id=invite.lead_id,
          detail={"inviteId": invite.id, "smsId": message.id}, ip=client_ip(request))
    await db.commit()
    sms_outbox.send_soon(message.id)
    return await invite_payload(db, invite, current.tenant)


@router.post("/{invite_id}/stop")
async def stop(invite_id: str, request: Request, current: CurrentUser = Depends(get_current_user),
               db: AsyncSession = Depends(get_db)):
    """Stop the follow-up call. The prospect can still use the link to book."""
    invite = await _get_invite(db, current, invite_id)
    if booking.stop(invite, "manual"):
        audit(db, "booking.stopped", tenant_id=current.tenant_id, actor_user_id=current.id,
              actor_email=current.user.email, target_type="lead", target_id=invite.lead_id,
              detail={"inviteId": invite.id}, ip=client_ip(request))
        await db.commit()
    return await invite_payload(db, invite, current.tenant)


# ───────────────────────────── Public booking page ─────────────────────────────


async def _public_invite(db: AsyncSession, token: str) -> BookingInvite:
    # Checked before any lookup, so a malformed path never reaches the database.
    if not booking.TOKEN_RE.match(token or ""):
        raise HTTPException(404, "This booking link is not valid.")
    invite = (await db.execute(select(BookingInvite).where(BookingInvite.token == token))).scalars().first()
    if not invite:
        raise HTTPException(404, "This booking link is not valid.")
    return invite


def _expired(invite: BookingInvite) -> bool:
    return invite.status == "expired" or (invite.status != "booked" and utcnow() >= invite.expires_at)


@public_router.get("/{token}")
async def public_view(token: str, db: AsyncSession = Depends(get_db)):
    """What the booking page shows. Reading it records nothing."""
    invite = await _public_invite(db, token)
    lead = await db.get(Lead, invite.lead_id)
    tenant = await db.get(Tenant, invite.tenant_id)
    profile = (await db.execute(select(BusinessProfile).where(
        BusinessProfile.tenant_id == invite.tenant_id))).scalar_one_or_none()
    company = (profile.company_name if profile else "") or (tenant.name if tenant else "") or "our team"
    name = booking.first_name(lead)
    if invite.status == "booked":
        state = "booked"
    elif _expired(invite):
        state = "expired"
    else:
        state = "open"
    calendly_url = None
    if state == "open" and tenant:
        try:
            calendly_url = calendly.booking_page_url(booking.config_for(tenant).event_url, invite.token, name)
        except ValueError:
            state = "unavailable"
    return {"status": state, "companyName": company, "firstName": name, "calendlyUrl": calendly_url,
            "meetingStartAt": iso(invite.meeting_start_at) if state == "booked" else None,
            "expiresAt": iso(invite.expires_at)}


@public_router.post("/{token}/opened", status_code=204)
async def public_opened(token: str, db: AsyncSession = Depends(get_db)):
    """Sent by the page once it has loaded in a real browser."""
    invite = await _public_invite(db, token)
    if not _expired(invite):
        now = utcnow()
        invite.first_opened_at = invite.first_opened_at or now
        invite.last_opened_at = now
        await db.commit()
    return Response(status_code=204)


class ScheduledIn(BaseModel):
    eventUri: str = Field(..., max_length=300)
    inviteeUri: str = Field(..., max_length=300)


@public_router.post("/{token}/scheduled")
async def public_scheduled(token: str, body: ScheduledIn, db: AsyncSession = Depends(get_db)):
    """The embed says a time was booked. Believe it only once Calendly's API agrees."""
    invite = await _public_invite(db, token)
    if invite.status == "booked":
        return {"status": "booked", "meetingStartAt": iso(invite.meeting_start_at)}
    if _expired(invite):
        raise HTTPException(410, "This booking link has expired.")
    # Each check costs Calendly API calls, so one link gets only a few a minute
    # however many browsers or instances ask.
    allowed, _ = await ratelimit.hit(db, f"booking-verify|{invite.id}", VERIFY_PER_TEN_MINUTES, 600)
    if not allowed:
        raise HTTPException(429, "Too many attempts. Please wait a moment.")
    tenant = await db.get(Tenant, invite.tenant_id)
    lead = await db.get(Lead, invite.lead_id)
    try:
        found = await calendly.verify_scheduled(invite, body.eventUri, body.inviteeUri,
                                                booking.config_for(tenant).event_url, lead.email if lead else None)
    except ValueError:
        raise HTTPException(400, "That is not a Calendly booking reference.")
    except CalendlyError as exc:
        logger.warning("Could not verify a booking for invite %s: %s", invite.id, exc)
        raise HTTPException(503, "We could not confirm the booking with Calendly yet.")
    if not found:
        raise HTTPException(409, "We could not match this booking to your invitation.")
    booking.mark_booked(db, invite, found, lead)
    await db.commit()
    return {"status": "booked", "meetingStartAt": iso(invite.meeting_start_at)}
