"""
Missed-call follow-up and callback scheduling (India, Asia/Kolkata).

One place decides what happens after an outbound call that did not reach the
prospect, so a single failed call produces at most one retry, one email and one
SMS, however often the provider repeats its webhook.

* `classify` names what the attempt achieved with the person. It is kept apart
  from the provider's status: "completed", a long duration or a "hello?" is not a
  conversation.
* Routine retries (busy 15 min, no answer 30 min, unreachable 60 min) are still
  carried by the record the existing diallers already use — the campaign
  enrolment, or the call itself for "Call now" — so those diallers place them.
  `dial_gate` is checked by every dialler: calling hours, the daily attempt
  limit, one call per lead at a time, and a plan paused on the prospect's reply.
* `ContactPlan` is the per-lead record. It shows the latest outcome, owns every
  callback the prospect asked for by SMS (or a person scheduled), and pauses
  automatic calling while a reply is awaited. `place_due` dials those.
* Replies to our follow-up texts arrive through the gateway phone's signed
  webhook. `apply_inbound_sms` matches them to exactly one lead or does nothing,
  reads them into a fixed structure (rules first, then optionally the AI filling
  the same structure), and only code acts on the result. A time is saved before
  it is confirmed, and a time outside calling hours gets an alternative.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional
from zoneinfo import ZoneInfo

from sqlalchemy import func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.activity import audit, notify
from app.models.db_models import (BusinessProfile, Call, Campaign, CampaignLead, ContactPlan, DoNotCall,
                                  EmailMessage, Lead, RecoveryWorkflow, SmsMessage, Tenant, utcnow)
from app.services import sms_outbox
from app.services.phones import normalize_phone, phone_digits
from app.services.recovery import is_suppressed, usable_email
from app.services.timezones import next_time_within_window, parse_hhmm, valid_tz, within_window

logger = logging.getLogger(__name__)

# ───────────────────────────── Outcomes ─────────────────────────────

CONVERSATION = "conversation"
BUSY = "busy"
UNREACHABLE = "unreachable"
NO_ANSWER = "no_answer"
VOICEMAIL = "voicemail"
ENDED_EARLY = "ended_before_conversation"
INTERRUPTED = "conversation_interrupted"
CALLBACK = "callback_requested"
INVALID = "invalid_number"
TECHNICAL = "technical_failure"
NOT_INTERESTED = "not_interested"

# An attempt that did not reach the person: each earns one email and one SMS.
UNSUCCESSFUL = (BUSY, UNREACHABLE, NO_ANSWER, VOICEMAIL, ENDED_EARLY)

# A SIP answer that says the number itself is wrong, as opposed to a phone that
# is off, out of coverage or not answering. Anything else stays "unreachable".
INVALID_SIP_CODES = {"404", "410", "484", "604"}
# Twilio refusing to place the call because the number is not a valid one.
INVALID_TWILIO_CODES = {21211, 21217, 13223, 13224}

# Words that make up a greeting or a "who is this?", in English, Hinglish and Hindi.
# A prospect who said only these has not had a conversation with the agent.
_FILLER = {
    "hello", "hallo", "helo", "hellow", "hullo", "hi", "hii", "hey", "haan", "han", "ha", "haa", "hmm", "hm",
    "hmmm", "ji", "jee", "haanji", "hanji", "yes", "yeah", "yep", "ya", "ok", "okay", "namaste", "namaskar",
    "speaking", "who", "whos", "who's", "is", "this", "it", "that", "kaun", "kon", "bol", "bolo", "boliye",
    "raha", "rahe", "rahi", "hu", "hoon", "hun", "ho", "hai", "sir", "madam", "mam", "ma'am", "what", "kya",
    "sorry", "pardon", "again", "come", "please", "the", "a", "an", "sun", "suniye", "awaaz", "aawaz",
    "voice", "are", "you", "there", "can", "hear", "me", "i", "am", "main", "mai", "acha", "accha", "achha",
    "theek", "thik", "haan?", "calling", "call", "from", "where", "kahan", "se",
    "हेलो", "हैलो", "हलो", "हाँ", "हां", "जी", "नमस्ते", "कौन", "बोलिए", "बोलो", "क्या", "है", "हूँ", "हूं", "कहाँ", "से",
}
_PUNCT = ".,!?;:'\"()[]-–—।…"


def content_words(text: str) -> list[str]:
    words = [w.strip(_PUNCT) for w in (text or "").lower().replace("’", "'").split()]
    return [w for w in words if w and w not in _FILLER]


def _concluded(call: Call) -> bool:
    """The agent brought the call to a close, rather than the line going dead."""
    if call.agent_outcome in ("end", "interested", "handoff", "callback", "not_interested", "do_not_call"):
        return True
    return any(t.get("speaker") == "agent" and t.get("end") for t in call.transcript or [])


def classify(call: Call, sip_code: str = "") -> str:
    """What this finished attempt achieved with the person.

    Provider status comes first only where it is conclusive (busy, no-answer,
    failed). A "completed" call is judged by what was said: at least one real
    sentence from the prospect, not a greeting, is needed for a conversation.
    """
    if call.agent_outcome in ("not_interested", "do_not_call"):
        return NOT_INTERESTED
    if call.agent_outcome == "callback" and call.callback_requested_at:
        return CALLBACK
    if call.status == "voicemail" or call.voicemail_left:
        return VOICEMAIL
    if call.status == "busy":
        return BUSY
    if call.status == "no_answer":
        return NO_ANSWER
    if call.status == "failed":
        if str(sip_code or "").strip() in INVALID_SIP_CODES:
            return INVALID
        # Never placed, or placed and never heard of again: our side, not theirs.
        if not call.provider_call_sid or (call.error or "").startswith("No status update"):
            return TECHNICAL
        return UNREACHABLE
    if call.status == "canceled":
        return TECHNICAL
    if call.agent_outcome in ("interested", "handoff"):
        return CONVERSATION
    said = [t for t in call.transcript or [] if t.get("speaker") == "prospect" and (t.get("text") or "").strip()]
    if any(len(content_words(t.get("text") or "")) >= 2 for t in said):
        return CONVERSATION if _concluded(call) else INTERRUPTED
    if said or call.started_at:
        return ENDED_EARLY
    return NO_ANSWER


def dial_failure_outcome(exc: Exception) -> str:
    """A call Twilio refused to place: a bad number, or our own configuration."""
    code = getattr(exc.__cause__, "code", None)
    return INVALID if code in INVALID_TWILIO_CODES else TECHNICAL


# ───────────────────────────── Calling hours and limits ─────────────────────────────


def tz_name() -> str:
    return valid_tz(settings.followup_timezone) or "Asia/Kolkata"


def zone() -> ZoneInfo:
    return ZoneInfo(tz_name())


def in_calling_hours(when: datetime) -> bool:
    return within_window(when, tz_name(), settings.followup_call_window_start, settings.followup_call_window_end,
                         weekdays_only=settings.followup_weekdays_only)


def _campaign_tz(campaign: Campaign, lead: Optional[Lead]) -> str:
    return ((valid_tz(lead.timezone) if lead and campaign.respect_lead_timezone else None)
            or campaign.default_timezone or "UTC")


def next_calling_time(when: datetime, campaign: Optional[Campaign] = None, lead: Optional[Lead] = None) -> datetime:
    """The first moment at or after `when` inside the calling hours, and inside the
    campaign's own window for a campaign call (the engine checks both)."""
    at = when
    for _ in range(12):
        moved = next_time_within_window(at, tz_name(), settings.followup_call_window_start,
                                        settings.followup_call_window_end,
                                        weekdays_only=settings.followup_weekdays_only)
        if campaign:
            moved = next_time_within_window(moved, _campaign_tz(campaign, lead), campaign.window_start,
                                            campaign.window_end)
        if moved == at:
            return at
        at = moved
    return at


RETRY_MINUTES = {
    BUSY: lambda: settings.followup_busy_retry_minutes,
    NO_ANSWER: lambda: settings.followup_no_answer_retry_minutes,
    UNREACHABLE: lambda: settings.followup_unreachable_retry_minutes,
}


def policy_applies(outcome: Optional[str]) -> bool:
    return bool(settings.followup_enabled and outcome in RETRY_MINUTES)


def retry_time(outcome: str, now: datetime, campaign: Optional[Campaign] = None,
               lead: Optional[Lead] = None) -> datetime:
    return next_calling_time(now + timedelta(minutes=max(1, int(RETRY_MINUTES[outcome]()))), campaign, lead)


def retry_outcome(call: Call, contact: Optional[str]) -> str:
    """The retry rule an unsuccessful attempt falls under. Voicemail and our own
    failures keep the policy they always had."""
    if contact in RETRY_MINUTES:
        return contact
    if contact == ENDED_EARLY:
        return NO_ANSWER
    if contact == TECHNICAL:
        return "failed"  # our side: the old interval, never the fast missed-call one
    return call.status if call.status in ("busy", "no_answer", "failed", "voicemail") else "no_answer"


def local_day_start(now: datetime) -> datetime:
    local = now.astimezone(zone())
    return local.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)


async def attempts_today(db: AsyncSession, tenant_id: str, lead_id: str, now: Optional[datetime] = None) -> int:
    """Automatic calls to this lead today (local day). A callback the prospect asked
    for, or one a person scheduled, is not an automatic attempt."""
    start = local_day_start(now or utcnow())
    return (await db.execute(select(func.count(Call.id)).where(
        Call.tenant_id == tenant_id, Call.lead_id == lead_id, Call.direction == "outbound",
        Call.channel == "phone", Call.created_at >= start, Call.created_at < start + timedelta(days=1),
        or_(Call.dial_purpose.is_(None), Call.dial_purpose.notin_(("callback", "scheduled")))))).scalar_one()


async def call_in_progress(db: AsyncSession, lead: Lead) -> bool:
    """Whether this lead (or anyone on the same number in this workspace) is on a call now."""
    digits = phone_digits(lead.phone)
    live = (await db.execute(select(Call.lead_id, Call.to_number).where(
        Call.tenant_id == lead.tenant_id, Call.channel == "phone",
        Call.status.in_(("queued", "ringing", "in_progress"))))).all()
    return any(lead_id == lead.id or (digits and phone_digits(to) == digits) for lead_id, to in live)


# States in which automatic dialling waits: the prospect is being asked, a callback
# they asked for is booked (the plan places it), or they asked us to stop.
PAUSED_STATES = ("awaiting_reply", "awaiting_confirmation", "email_only", "callback_scheduled", "dialing",
                 "stopped")


@dataclass
class Gate:
    reason: str = ""  # empty when the call may go ahead
    retry_at: Optional[datetime] = None  # when to look again; None leaves the schedule alone

    def __bool__(self) -> bool:  # truthy when blocked
        return bool(self.reason)


async def get_plan(db: AsyncSession, tenant_id: str, lead_id: str) -> Optional[ContactPlan]:
    return (await db.execute(select(ContactPlan).where(
        ContactPlan.tenant_id == tenant_id, ContactPlan.lead_id == lead_id))).scalar_one_or_none()


async def plan_for(db: AsyncSession, lead: Lead) -> ContactPlan:
    plan = await get_plan(db, lead.tenant_id, lead.id)
    if plan:
        return plan
    plan = ContactPlan(tenant_id=lead.tenant_id, lead_id=lead.id, state="idle")
    try:
        async with db.begin_nested():
            db.add(plan)
    except IntegrityError:
        # A retried webhook created it a moment ago.
        plan = await get_plan(db, lead.tenant_id, lead.id)
        assert plan is not None
    return plan


async def dial_gate(db: AsyncSession, lead: Lead, now: datetime, *, campaign: Optional[Campaign] = None,
                    requested: bool = False) -> Gate:
    """Why an automatic call to this lead must not be placed right now, if it must not.

    `requested` is a time the prospect named on the call or by email: only the
    one-call-at-a-time rule applies, the time itself was theirs.
    """
    if await call_in_progress(db, lead):
        return Gate("call_in_progress", now + timedelta(minutes=5))
    if not settings.followup_enabled or requested:
        return Gate()
    plan = await get_plan(db, lead.tenant_id, lead.id)
    if plan and plan.state in PAUSED_STATES:
        return Gate(f"plan_{plan.state}")
    if not in_calling_hours(now):
        return Gate("outside_calling_hours", next_calling_time(now, campaign, lead))
    if await attempts_today(db, lead.tenant_id, lead.id, now) >= settings.followup_max_attempts_per_day:
        return Gate("daily_limit", next_calling_time(local_day_start(now) + timedelta(days=1), campaign, lead))
    return Gate()


# ───────────────────────────── Channels ─────────────────────────────


def indian_mobile(phone: Optional[str]) -> bool:
    digits = phone_digits(phone)
    return len(digits) == 12 and digits.startswith("91") and digits[2] in "6789"


async def on_dnc(db: AsyncSession, tenant_id: str, phone: Optional[str]) -> bool:
    digits = phone_digits(phone)
    if not digits:
        return False
    phones = (await db.execute(select(DoNotCall.phone).where(DoNotCall.tenant_id == tenant_id))).scalars()
    return any(phone_digits(p) == digits for p in phones)


def sms_setup_problem() -> Optional[str]:
    if not settings.followup_sms_enabled:
        return "SMS follow-up is switched off (FOLLOWUP_SMS_ENABLED=false)."
    if not settings.sms_configured:
        return "Text messages are not set up (SMSGATE_* settings)."
    if not settings.smsgate_device_id:
        return "Pin the tested gateway phone with SMSGATE_DEVICE_ID."
    if not settings.smsgate_webhook_signing_key:
        return ("Replies, including STOP, cannot reach this server until SMSGATE_WEBHOOK_SIGNING_KEY is set, "
                "so no follow-up SMS is sent.")
    return None


async def sms_block(db: AsyncSession, lead: Lead, plan: Optional[ContactPlan] = None) -> Optional[str]:
    """Why a follow-up SMS may not go to this lead, or None."""
    problem = sms_setup_problem()
    if problem:
        return problem
    phone = normalize_phone(lead.phone)
    if not phone:
        return "No phone number on this lead."
    if not indian_mobile(phone):
        return "Follow-up SMS is limited to Indian mobile numbers (+91)."
    if lead.status in ("do_not_call", "not_interested"):
        return "The lead asked not to be contacted."
    if plan and plan.stop_reason in ("opted_out", "wrong_number", "not_interested"):
        return "The lead asked us to stop, or said this is the wrong number."
    if await on_dnc(db, lead.tenant_id, phone):
        return "The number is on the Do-Not-Call list."
    return None


def email_sender_warning() -> Optional[str]:
    sender = (settings.resend_from_email or "").lower()
    if sender.endswith("@resend.dev"):
        return ("Sent from Resend's test address (onboarding@resend.dev): Resend delivers it only to the Resend "
                "account owner's own inbox until a domain is verified in Resend.")
    return None


async def email_block(db: AsyncSession, lead: Lead) -> Optional[str]:
    """Why a follow-up email may not go to this lead, or None."""
    if not settings.followup_email_enabled:
        return "Email follow-up is switched off (FOLLOWUP_EMAIL_ENABLED=false)."
    if not settings.email_configured:
        return "Email is not set up (RESEND_API_KEY / RESEND_FROM_EMAIL)."
    email = usable_email(lead.email)
    if not email:
        return "No email address on this lead."
    if lead.status in ("do_not_call", "not_interested"):
        return "The lead asked not to be contacted."
    if await is_suppressed(db, lead.tenant_id, email):
        return "The address is on the do-not-email list."
    return None


# ───────────────────────────── Messages ─────────────────────────────


async def company_name(db: AsyncSession, tenant_id: str) -> str:
    """The account the lead belongs to, as prospects know it."""
    profile = (await db.execute(select(BusinessProfile).where(
        BusinessProfile.tenant_id == tenant_id))).scalar_one_or_none()
    tenant = await db.get(Tenant, tenant_id)
    return (((profile.company_name if profile else "") or "").strip()
            or ((tenant.name if tenant else "") or "").strip() or settings.followup_default_company)


def _short(text: str, limit: int) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[:limit - 3].rstrip() + "..."


async def _topic(db: AsyncSession, lead: Lead, hindi: bool) -> str:
    """What the call was about, from stored fields only."""
    if (lead.requirement_title or "").strip():
        # Plain quotes: a curly one would switch the whole SMS to 70-character segments.
        return f'"{_short(lead.requirement_title, 60)}"'
    profile = (await db.execute(select(BusinessProfile).where(
        BusinessProfile.tenant_id == lead.tenant_id))).scalar_one_or_none()
    services = [s.get("name") for s in (profile.services if profile else []) or [] if isinstance(s, dict)]
    if services and services[0]:
        return _short(str(services[0]), 60)
    return "हमारी सेवाओं" if hindi else "our services"


def _first_name(lead: Lead) -> str:
    parts = (lead.prospect_name or "").split()
    return parts[0] if parts and re.match(r"^[A-Za-z][A-Za-z.'-]{0,19}$", parts[0]) else ""


def fmt_time(when: datetime) -> str:
    """4:30 PM IST, Sat 26 Sep — spelt out so there is no doubt which day."""
    local = when.astimezone(zone())
    label = "IST" if tz_name() == "Asia/Kolkata" else local.tzname()
    return f"{local.strftime('%I:%M %p').lstrip('0')} {label}, {local.strftime('%a %d %b')}"


def hours_label() -> str:
    def h(value: str) -> str:
        t = parse_hhmm(value)
        suffix = "AM" if t.hour < 12 else "PM"
        hour = t.hour % 12 or 12
        return f"{hour}{':%02d' % t.minute if t.minute else ''} {suffix}"
    label = "IST" if tz_name() == "Asia/Kolkata" else tz_name()
    return f"{h(settings.followup_call_window_start)}-{h(settings.followup_call_window_end)} {label}"


_SMS_EN = {
    BUSY: "We tried calling you about {topic}, but your line was busy.",
    NO_ANSWER: "We called you about {topic} but couldn't reach you.",
    UNREACHABLE: "We tried to call you about {topic}, but the call did not go through.",
    VOICEMAIL: "We called you about {topic} and left a voicemail.",
    ENDED_EARLY: "Our call about {topic} ended before we could explain why we called.",
}
_SMS_HI = {
    BUSY: "हमने आपको {topic} के बारे में कॉल किया, लेकिन आपकी लाइन व्यस्त थी।",
    NO_ANSWER: "हमने आपको {topic} के बारे में कॉल किया, लेकिन बात नहीं हो पाई।",
    UNREACHABLE: "हमने आपको {topic} के बारे में कॉल करने की कोशिश की, लेकिन कॉल नहीं लग पाई।",
    VOICEMAIL: "हमने आपको {topic} के बारे में कॉल किया और वॉइसमेल छोड़ा।",
    ENDED_EARLY: "{topic} के बारे में हमारी कॉल बात होने से पहले ही कट गई।",
}


def _hindi(language: Optional[str]) -> bool:
    return (language or "en").split("-")[0].lower() == "hi"


async def compose_sms(db: AsyncSession, lead: Lead, outcome: str, next_at: Optional[datetime],
                      language: Optional[str]) -> str:
    company = await company_name(db, lead.tenant_id)
    hindi = _hindi(language)
    topic = await _topic(db, lead, hindi)
    name = _first_name(lead)
    if hindi:
        head = f"नमस्ते{' ' + name if name else ''}, यह {company} की ओर से संदेश है। "
        body = _SMS_HI[outcome].format(topic=topic)
        tail = (f" हम {fmt_time(next_at)} पर फिर कॉल करेंगे। कोई और समय ठीक हो तो जवाब में लिखें, या STOP भेजें।"
                if next_at else f" आपके लिए कौन सा समय ठीक है? समय लिखकर जवाब दें ({hours_label()}), या STOP भेजें।")
        return head + body + tail
    head = f"Hi {name}, this is {company}. " if name else f"Hello, this is {company}. "
    body = _SMS_EN[outcome].format(topic=topic)
    tail = (f" We'll try again at {fmt_time(next_at)}. Reply with a better time, or STOP to opt out."
            if next_at else f" What time suits you? Reply with a time ({hours_label()}), or STOP to opt out.")
    return head + body + tail


async def compose_email(db: AsyncSession, lead: Lead, outcome: str, next_at: Optional[datetime],
                        language: Optional[str]) -> tuple[str, str]:
    company = await company_name(db, lead.tenant_id)
    hindi = _hindi(language)
    topic = await _topic(db, lead, hindi)
    name = _first_name(lead)
    if hindi:
        lines = [f"नमस्ते {name}," if name else "नमस्ते,", "",
                 f"यह {company} की ओर से संदेश है। " + _SMS_HI[outcome].format(topic=topic), ""]
        lines.append(f"हम {fmt_time(next_at)} पर फिर कॉल करेंगे।" if next_at
                     else "हम अपने आप दोबारा कॉल नहीं करेंगे।")
        lines += ["", f"अगर कोई और समय आपके लिए बेहतर हो, तो इस ईमेल के जवाब में दिन और समय लिखें ({hours_label()})।",
                  "अगर आप हमसे संपर्क नहीं चाहते, तो जवाब में \"unsubscribe\" लिखें।", "", f"— {company} टीम"]
        return f"{company}: हमने आपसे संपर्क करने की कोशिश की", "\n".join(lines)
    lines = [f"Hi {name}," if name else "Hello,", "",
             f"This is {company}. " + _SMS_EN[outcome].format(topic=topic), ""]
    lines.append(f"We'll try calling again at {fmt_time(next_at)}." if next_at
                 else "We won't call again automatically.")
    lines += ["", f"If another time suits you better, just reply to this email with a day and time "
                  f"({hours_label()}).",
              "If you'd rather not hear from us, reply \"unsubscribe\".", "", f"— The {company} team"]
    return f"{company}: we tried to reach you", "\n".join(lines)


async def queue_email(db: AsyncSession, lead: Lead, *, key: str, subject: str, body: str,
                      campaign_id: Optional[str], call_id: Optional[str]) -> EmailMessage:
    """One follow-up email into the outbox, or the one this key already wrote. The caller commits."""
    from app.services.recovery_email import new_message_id, sender_identity  # imports the AI client

    existing = (await db.execute(select(EmailMessage).where(
        EmailMessage.tenant_id == lead.tenant_id, EmailMessage.idempotency_key == key))).scalar_one_or_none()
    if existing:
        return existing
    tenant = await db.get(Tenant, lead.tenant_id)
    profile = (await db.execute(select(BusinessProfile).where(
        BusinessProfile.tenant_id == lead.tenant_id))).scalar_one_or_none()
    from_email, from_name, reply_to = sender_identity(tenant, profile)
    message_id = new_message_id()
    message = EmailMessage(
        tenant_id=lead.tenant_id, lead_id=lead.id, campaign_id=campaign_id, workflow_id=None,
        direction="outbound", message_type="missed_call_followup", authored_by="system",
        from_email=from_email, to_email=usable_email(lead.email), subject=subject[:500], body_text=body,
        message_id=message_id, thread_root_id=message_id, delivery_status="queued", idempotency_key=key,
        next_attempt_at=utcnow(), approval_status="not_required",
        meta={"replyTo": settings.followup_reply_to or reply_to, "fromName": from_name, "callId": call_id,
              **({"senderWarning": email_sender_warning()} if email_sender_warning() else {})},
    )
    try:
        async with db.begin_nested():
            db.add(message)
    except IntegrityError:
        message = (await db.execute(select(EmailMessage).where(
            EmailMessage.tenant_id == lead.tenant_id, EmailMessage.idempotency_key == key))).scalar_one()
    return message


# ───────────────────────────── After a call ─────────────────────────────

# Enrolment statuses the campaign engine dials. Mirrors campaign_engine.DUE_STATUSES.
_DUE = ("pending", "no_answer", "busy", "failed", "voicemail", "callback_scheduled")


async def can_ask_for_time(db: AsyncSession, call: Call) -> bool:
    """Whether a prospect who hung up early can be asked for a time instead of re-rung."""
    lead = await db.get(Lead, call.lead_id) if call.lead_id else None
    if not lead or not settings.followup_enabled:
        return False
    plan = await get_plan(db, lead.tenant_id, lead.id)
    return not await sms_block(db, lead, plan) or not await email_block(db, lead)


def _vehicle_next(call: Call, cl: Optional[CampaignLead]) -> Optional[datetime]:
    if cl is not None:
        return cl.next_attempt_at if cl.status in _DUE else None
    return None if call.retry_cancelled else call.next_retry_at


async def after_attempt(db: AsyncSession, call: Call, cl: Optional[CampaignLead], campaign: Optional[Campaign],
                        recovered: bool = False) -> None:
    """Record a finished outbound attempt on the lead's plan and queue its follow-ups.

    Runs once per call (the status handler returns early for a call already
    ended), and every message is keyed by the call, so a repeated webhook adds
    nothing. The caller commits.
    """
    if not settings.followup_enabled or call.direction != "outbound" or call.channel != "phone" or not call.lead_id:
        return
    lead = await db.get(Lead, call.lead_id)
    if not lead or lead.tenant_id != call.tenant_id:
        return
    outcome = call.contact_outcome or classify(call)
    plan = await plan_for(db, lead)
    plan.last_call_id, plan.last_outcome = call.id, outcome
    plan.last_attempt_at = call.started_at or call.created_at
    plan.campaign_id = call.campaign_id or plan.campaign_id
    was_plan_call = plan.callback_call_id == call.id

    def settle(state: str, *, reason: Optional[str] = None, source: Optional[str] = None, note: str = "") -> None:
        plan.state = state
        plan.retry_reason = reason
        plan.next_source = source
        plan.next_attempt_at = None
        plan.proposed_at = plan.pending_day = plan.pending_part = None
        plan.note = note[:300]

    if outcome == CONVERSATION:
        settle("done", note="Spoke with the prospect; pending follow-up attempts were cancelled.")
        await _cancel_vehicles(db, lead, reason="Spoke with the prospect")
        return
    if outcome == INTERRUPTED:
        # The conversation had started; the existing analysis decides what comes next.
        if plan.state in ("retry_scheduled", "dialing") or was_plan_call:
            settle("idle", note="The conversation was cut off. Review the call before calling again.")
        return
    if outcome == CALLBACK:
        settle("retry_scheduled", reason=CALLBACK, source="lead_requested",
               note="The prospect named a callback time on the call.")
        return
    if outcome == NOT_INTERESTED:
        settle("stopped", note="The prospect declined on the call.")
        plan.stop_reason = "not_interested" if call.agent_outcome == "not_interested" else "opted_out"
        return
    if outcome == INVALID:
        settle("stopped", note="The number appears to be invalid, so it will not be called or texted again.")
        plan.stop_reason = "invalid_number"
        return
    if outcome == TECHNICAL:
        next_at = _vehicle_next(call, cl)
        settle("retry_scheduled" if next_at else "idle", reason=TECHNICAL if next_at else None,
               source="automatic" if next_at else None,
               note=f"The call could not be placed: {call.error or 'provider error'}"[:300])
        return
    if outcome not in UNSUCCESSFUL:
        return

    next_at = _vehicle_next(call, cl)
    if call.booking_invite_id:
        # The one follow-up call about a texted booking link: that text is the message.
        settle("retry_scheduled" if next_at else "idle", reason=outcome, source="automatic" if next_at else None,
               note="Booking-link follow-up call; the booking text already reached them.")
        return
    asked = outcome == ENDED_EARLY and not next_at
    if next_at:
        settle("retry_scheduled", reason=outcome, source="automatic")
    elif asked:
        settle("awaiting_reply", reason=outcome,
               note="The call ended before any conversation; asking for a suitable time instead of calling back.")
    else:
        settle("idle", reason=outcome, note="No more automatic attempts for this lead.")

    language = call.language or lead.preferred_language
    problems = []
    sms_reason = await sms_block(db, lead, plan)
    if sms_reason:
        problems.append(f"SMS not sent: {sms_reason}")
    else:
        text = await compose_sms(db, lead, outcome, next_at, language)
        phone = normalize_phone(lead.phone)
        await sms_outbox.queue(db, tenant_id=lead.tenant_id, recipient=phone, body=text,
                               idempotency_key=f"followup:{call.id}:sms", purpose="followup", lead_id=lead.id)
        plan.sms_phone, plan.last_sms_at = phone, utcnow()
    if recovered:
        pass  # the call-drop recovery sequence is this call's email
    else:
        email_reason = await email_block(db, lead)
        if email_reason:
            problems.append(f"Email not sent: {email_reason}")
        else:
            subject, body = await compose_email(db, lead, outcome, next_at, language)
            await queue_email(db, lead, key=f"followup:{call.id}:email", subject=subject, body=body,
                              campaign_id=call.campaign_id, call_id=call.id)
    if problems:
        plan.note = " ".join([plan.note, *problems]).strip()[:300]
    audit(db, "followup.attempt_recorded", tenant_id=lead.tenant_id, target_type="lead", target_id=lead.id,
          detail={"callId": call.id, "outcome": outcome, "nextAttemptAt": next_at.isoformat() if next_at else None,
                  "sms": not sms_reason, "asked": asked})


async def record_dial_failure(db: AsyncSession, call: Call, exc: Exception) -> None:
    """Twilio refused to place the call. Nothing rang, so nothing is sent to the prospect."""
    call.contact_outcome = dial_failure_outcome(exc)
    if not settings.followup_enabled or not call.lead_id:
        return
    lead = await db.get(Lead, call.lead_id)
    if not lead:
        return
    plan = await plan_for(db, lead)
    plan.last_call_id, plan.last_outcome, plan.last_attempt_at = call.id, call.contact_outcome, call.created_at
    plan.note = f"The call could not be placed: {call.error or exc}"[:300]
    if call.contact_outcome == INVALID:
        plan.state, plan.stop_reason, plan.next_attempt_at = "stopped", "invalid_number", None


_kicks: set[asyncio.Task] = set()


def send_queued_soon() -> None:
    """Send what a finished call just queued now, instead of at the next outbox tick.

    The recovery email is written by the recovery tick and sent by the email
    outbox, so those two run in order; texts go in parallel. Each is the same
    locked job the scheduler runs, so an overlap with a scheduled tick is simply
    skipped, and every message keeps its own claim. Only where this process stays
    alive to finish (a serverless host leaves it to the cron ticks).
    """
    if not settings.runs_work_in_process:
        return
    from app.services import scheduler  # the scheduler imports the dialler, which imports this module

    async def emails() -> None:
        await scheduler.recovery_tick()
        await scheduler.email_outbox_tick()

    for job in (emails(), scheduler.sms_outbox_tick()):
        task = asyncio.create_task(job)
        _kicks.add(task)
        task.add_done_callback(_kicks.discard)


# ───────────────────────────── Stopping and cancelling ─────────────────────────────


async def _cancel_vehicles(db: AsyncSession, lead: Lead, *, reason: str, park: bool = False) -> None:
    """Clear every automatic call waiting for this lead on the existing diallers.

    `park` hands a campaign enrolment to the plan ("followup") instead of ending it,
    so the campaign keeps its record of the lead while the plan places the call.
    """
    calls = (await db.execute(select(Call).where(
        Call.tenant_id == lead.tenant_id, Call.lead_id == lead.id, Call.next_retry_at.is_not(None)))).scalars().all()
    for c in calls:
        c.next_retry_at, c.retry_cancelled = None, True
    enrolments = (await db.execute(select(CampaignLead).where(
        CampaignLead.tenant_id == lead.tenant_id, CampaignLead.lead_id == lead.id,
        CampaignLead.status.in_((*_DUE, "followup"))))).scalars().all()
    for cl in enrolments:
        if cl.status == "pending" and not park:
            continue  # a first attempt that has not happened yet is not a retry
        cl.next_attempt_at = None
        if park:
            cl.status = "followup"
        else:
            cl.status, cl.skip_reason = "skipped", reason[:200]
    workflows = (await db.execute(select(RecoveryWorkflow).where(
        RecoveryWorkflow.tenant_id == lead.tenant_id, RecoveryWorkflow.lead_id == lead.id,
        RecoveryWorkflow.status == "callback_scheduled", RecoveryWorkflow.callback_call_id.is_(None)))).scalars().all()
    for workflow in workflows:
        workflow.status, workflow.callback_at, workflow.completed_at = "cancelled", None, utcnow()


async def _cancel_queued_messages(db: AsyncSession, lead: Lead, reason: str) -> None:
    """Texts and emails still waiting in the outbox for this lead do not leave."""
    texts = (await db.execute(select(SmsMessage).where(
        SmsMessage.tenant_id == lead.tenant_id, SmsMessage.lead_id == lead.id, SmsMessage.direction == "outbound",
        SmsMessage.status == "queued", SmsMessage.provider_message_id.is_(None)))).scalars().all()
    for sms in texts:
        sms.status, sms.next_check_at, sms.last_error = "failed", None, f"Not sent: {reason}"[:300]
    emails = (await db.execute(select(EmailMessage).where(
        EmailMessage.tenant_id == lead.tenant_id, EmailMessage.lead_id == lead.id,
        EmailMessage.direction == "outbound", EmailMessage.delivery_status == "queued"))).scalars().all()
    for email in emails:
        email.delivery_status, email.next_attempt_at, email.last_error = "failed", None, f"Not sent: {reason}"[:300]


async def stop_outreach(db: AsyncSession, plan: ContactPlan, lead: Lead, reason: str, phone: Optional[str] = None) -> None:
    """The prospect said stop, not interested, or wrong number. Nothing more goes out."""
    from app.services import booking  # the booking service imports the dialler, which imports this module

    plan.state, plan.stop_reason = "stopped", reason
    plan.next_attempt_at = plan.proposed_at = None
    plan.pending_day = plan.pending_part = None
    plan.next_source = plan.retry_reason = None
    number = phone or lead.phone
    if reason in ("opted_out", "wrong_number") and number and not await on_dnc(db, lead.tenant_id, number):
        db.add(DoNotCall(tenant_id=lead.tenant_id, phone=normalize_phone(number) or number,
                         reason="Replied STOP to a follow-up text" if reason == "opted_out"
                         else "Reported as a wrong number"))
    if reason == "opted_out":
        lead.status, lead.attention_reason = "do_not_call", None
    elif reason == "not_interested" and lead.status != "do_not_call":
        lead.status = "not_interested"
    elif reason == "wrong_number":
        lead.attention_reason = "wrong_number"
    label = {"opted_out": "The prospect replied STOP", "not_interested": "The prospect is not interested",
             "wrong_number": "Reported as a wrong number"}.get(reason, reason)
    plan.note = f"{label}. All pending calls and messages were cancelled."[:300]
    await _cancel_vehicles(db, lead, reason=label)
    await _cancel_queued_messages(db, lead, label.lower())
    await booking.stop_open_invites_for_lead(db, lead.tenant_id, lead.id,
                                             "opted_out" if reason == "opted_out" else "not_interested")
    for workflow in (await db.execute(select(RecoveryWorkflow).where(
            RecoveryWorkflow.tenant_id == lead.tenant_id, RecoveryWorkflow.lead_id == lead.id,
            RecoveryWorkflow.status.notin_(("completed", "cancelled", "opted_out", "no_response", "bounced",
                                            "needs_human"))))).scalars().all():
        workflow.status, workflow.next_followup_at, workflow.callback_at = "cancelled", None, None
        workflow.completed_at = utcnow()
    audit(db, "followup.stopped", tenant_id=lead.tenant_id, target_type="lead", target_id=lead.id,
          detail={"reason": reason})
    notify(db, lead.tenant_id, "followup.stopped", f"{lead.prospect_name or lead.company_name or 'A prospect'}: "
           f"{label.lower()}", "No further calls or messages will be sent automatically.", f"/leads/{lead.id}")


async def cancel(db: AsyncSession, lead: Lead, actor: str = "user") -> ContactPlan:
    """A person stops the pending attempt. The caller commits."""
    plan = await plan_for(db, lead)
    await _cancel_vehicles(db, lead, reason="Follow-up cancelled by your team")
    plan.state, plan.next_attempt_at, plan.proposed_at = "cancelled", None, None
    plan.pending_day = plan.pending_part = None
    plan.next_source = plan.retry_reason = None
    plan.note = "Cancelled by your team. No automatic call is scheduled."
    audit(db, "followup.cancelled", tenant_id=lead.tenant_id, target_type="lead", target_id=lead.id,
          detail={"by": actor})
    return plan


async def schedule_callback(db: AsyncSession, plan: ContactPlan, lead: Lead, at: datetime, *,
                            source: str, note: str = "") -> None:
    """Book a call at `at`, replacing any automatic retry. The plan places it."""
    await _cancel_vehicles(db, lead, reason="Replaced by a scheduled callback", park=True)
    plan.state, plan.next_attempt_at, plan.next_source = "callback_scheduled", at, source
    plan.retry_reason = "lead_requested" if source == "lead_requested" else "rescheduled"
    plan.proposed_at = None
    plan.pending_day = plan.pending_part = None
    plan.callback_call_id = None
    plan.stop_reason = None if plan.stop_reason not in ("opted_out", "wrong_number") else plan.stop_reason
    plan.note = (note or f"Callback booked for {fmt_time(at)}.")[:300]
    audit(db, "followup.callback_scheduled", tenant_id=lead.tenant_id, target_type="lead", target_id=lead.id,
          detail={"at": at.isoformat(), "source": source})


def parse_local(value: str) -> Optional[datetime]:
    """A time from the reschedule form: ISO with an offset, or a local wall-clock time."""
    try:
        parsed = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=zone())
    return parsed.astimezone(timezone.utc)


async def reschedule(db: AsyncSession, lead: Lead, at: datetime, actor: str = "user") -> ContactPlan:
    """A person books the next call. Raises ValueError with a reason a person can act on."""
    now = utcnow()
    if at < now + timedelta(minutes=1):
        raise ValueError("Choose a time at least a minute from now.")
    if at > now + timedelta(days=30):
        raise ValueError("Choose a time within the next 30 days.")
    if not in_calling_hours(at):
        raise ValueError(f"That is outside calling hours ({hours_label()}). "
                         f"The next allowed time is {fmt_time(next_calling_time(at))}.")
    if not lead.phone:
        raise ValueError("This lead has no phone number.")
    if lead.status in ("do_not_call", "not_interested") or await on_dnc(db, lead.tenant_id, lead.phone):
        raise ValueError("This lead asked not to be contacted.")
    plan = await plan_for(db, lead)
    if plan.stop_reason in ("opted_out", "wrong_number", "invalid_number"):
        raise ValueError("This number was reported as wrong, invalid or opted out.")
    await schedule_callback(db, plan, lead, at, source="manual", note=f"Scheduled by your team for {fmt_time(at)}.")
    audit(db, "followup.rescheduled", tenant_id=lead.tenant_id, target_type="lead", target_id=lead.id,
          detail={"at": at.isoformat(), "by": actor})
    return plan


# ───────────────────────────── Placing booked callbacks ─────────────────────────────


async def _calling_blocked(db: AsyncSession, tenant: Tenant) -> Optional[str]:
    from app.core.entitlements import remaining_voice_seconds, trial_expired
    from app.services.telephony import telephony_status

    if tenant.status != "active" or trial_expired(tenant) or not tenant.calling_enabled:
        return "AI calling is not currently allowed on this workspace."
    profile = (await db.execute(select(BusinessProfile).where(
        BusinessProfile.tenant_id == tenant.id))).scalar_one_or_none()
    if not profile or profile.validation_status != "approved":
        return "The offering must be approved for AI calling."
    status = telephony_status(tenant)
    if not status["ready"]:
        return status["reason"]
    if await remaining_voice_seconds(db, tenant) <= 0:
        return "Monthly voice minutes are used up."
    return None


async def place_due(db: AsyncSession, now: datetime) -> int:
    """Dial the callbacks the plan owns whose time has come. Returns how many rang.

    Everything is read again right before dialling: the prospect may have moved or
    cancelled the time by SMS a second ago, or opted out.
    """
    from app.core.fraud import check_call_velocity
    from app.services.campaign_engine import create_and_dial
    from app.services.telephony import TelephonyError

    due = (await db.execute(select(ContactPlan.id).where(
        ContactPlan.state == "callback_scheduled", ContactPlan.next_attempt_at.is_not(None),
        ContactPlan.next_attempt_at <= now).order_by(ContactPlan.next_attempt_at).limit(20))).scalars().all()
    placed = 0
    for plan_id in due:
        plan = await db.get(ContactPlan, plan_id)
        if plan is None:
            continue
        await db.refresh(plan)
        if plan.state != "callback_scheduled" or not plan.next_attempt_at or plan.next_attempt_at > now:
            continue
        lead = await db.get(Lead, plan.lead_id)
        if lead is not None:
            await db.refresh(lead)
        tenant = await db.get(Tenant, plan.tenant_id)
        if not lead or not tenant or lead.tenant_id != plan.tenant_id or not lead.phone:
            plan.state, plan.next_attempt_at, plan.note = "idle", None, "The lead or its phone number is gone."
            continue
        if lead.status in ("do_not_call", "not_interested") or await on_dnc(db, lead.tenant_id, lead.phone):
            await stop_outreach(db, plan, lead, "opted_out" if lead.status != "not_interested" else "not_interested")
            continue
        if not in_calling_hours(now):
            # Only reachable if the hours changed after the time was agreed.
            plan.next_attempt_at = next_calling_time(now)
            plan.note = f"Moved to {fmt_time(plan.next_attempt_at)}: outside calling hours."
            notify(db, tenant.id, "followup.moved", "A booked callback moved to calling hours",
                   plan.note, f"/leads/{lead.id}")
            continue
        blocked = await _calling_blocked(db, tenant)
        if blocked:
            plan.next_attempt_at = now + timedelta(minutes=30)
            plan.note = f"Waiting: {blocked}"[:300]
            continue
        if await call_in_progress(db, lead):
            plan.next_attempt_at = now + timedelta(minutes=2)
            continue
        live = (await db.execute(select(func.count(Call.id)).where(
            Call.tenant_id == tenant.id, Call.channel == "phone",
            Call.status.in_(("queued", "ringing", "in_progress"))))).scalar_one()
        if settings.max_concurrent_calls_per_tenant - live <= 0:
            plan.next_attempt_at = now + timedelta(minutes=2)
            continue
        if not await check_call_velocity(db, tenant.id):
            plan.next_attempt_at = now + timedelta(minutes=30)
            plan.note = "Waiting: call volume limit reached."
            continue
        # The claim: only the reader that moves it out of callback_scheduled dials.
        claimed = await db.execute(update(ContactPlan).where(
            ContactPlan.id == plan.id, ContactPlan.state == "callback_scheduled",
            ContactPlan.next_attempt_at == plan.next_attempt_at).values(state="dialing"))
        if not claimed.rowcount:
            continue
        await db.refresh(plan)
        cl = (await db.execute(select(CampaignLead).where(
            CampaignLead.tenant_id == tenant.id, CampaignLead.lead_id == lead.id,
            CampaignLead.status == "followup").order_by(CampaignLead.last_attempt_at.desc()))).scalars().first()
        campaign = await db.get(Campaign, cl.campaign_id) if cl else None
        last = await db.get(Call, plan.last_call_id) if plan.last_call_id else None
        language = lead.preferred_language or (last.language if last else None) or (
            campaign.language if campaign else None) or "en"
        try:
            call = await create_and_dial(db, tenant, lead, campaign, cl, language)
        except TelephonyError as exc:
            plan.state, plan.next_attempt_at = "idle", None
            plan.note = f"Could not place the booked callback: {exc}"[:300]
            notify(db, tenant.id, "followup.callback_failed", "Could not place a booked callback",
                   f"{lead.prospect_name or lead.company_name or 'A prospect'}: {exc}", f"/leads/{lead.id}")
            continue
        call.dial_purpose = "callback" if plan.next_source == "lead_requested" else "scheduled"
        if last and not cl:
            call.attempt_number = last.attempt_number + 1
        plan.callback_call_id = call.id
        plan.note = "Calling now at the booked time."
        audit(db, "followup.callback_placed", tenant_id=tenant.id, target_type="lead", target_id=lead.id,
              detail={"callId": call.id, "source": plan.next_source})
        placed += 1
    return placed


async def expire_stale(db: AsyncSession, now: datetime) -> int:
    """While automatic calls are paused, drop what went overdue instead of queueing it.

    A retry hours late is not the retry that was planned, and a callback at the
    wrong time is worse than none, so nothing overdue by more than the grace
    period is kept for the moment calling resumes. Automatic retries are simply
    cleared; a time the prospect asked for goes back to a person. Returns how many
    were expired.
    """
    cutoff = now - timedelta(minutes=max(1, settings.followup_stale_after_minutes))
    why = "Expired: automatic calling was paused when this was due."
    expired = 0
    missed_callbacks: list[tuple[str, str]] = []

    calls = (await db.execute(select(Call).where(
        Call.next_retry_at.is_not(None), Call.next_retry_at < cutoff, Call.retry_cancelled.is_(False)))).scalars().all()
    for c in calls:
        # A browser test call analysed before such calls stopped holding a callback still
        # carries the marker; it is cleared, but nothing was ever going to be dialled.
        if (c.channel == "phone" and c.agent_outcome == "callback" and c.callback_requested_at == c.next_retry_at
                and c.lead_id):
            missed_callbacks.append((c.tenant_id, c.lead_id))
        c.next_retry_at = None
        expired += 1
    enrolments = (await db.execute(select(CampaignLead).where(
        CampaignLead.status.in_(("no_answer", "busy", "failed", "voicemail", "callback_scheduled")),
        CampaignLead.next_attempt_at.is_not(None), CampaignLead.next_attempt_at < cutoff))).scalars().all()
    for cl in enrolments:
        if cl.status == "callback_scheduled":
            missed_callbacks.append((cl.tenant_id, cl.lead_id))
        cl.status, cl.next_attempt_at, cl.skip_reason = "skipped", None, why[:200]
        expired += 1
    workflows = (await db.execute(select(RecoveryWorkflow).where(
        RecoveryWorkflow.status == "callback_scheduled", RecoveryWorkflow.callback_at.is_not(None),
        RecoveryWorkflow.callback_at < cutoff, RecoveryWorkflow.callback_call_id.is_(None)))).scalars().all()
    for workflow in workflows:
        missed_callbacks.append((workflow.tenant_id, workflow.lead_id))
        workflow.status, workflow.callback_at, workflow.last_error = "needs_human", None, why[:300]
        expired += 1
    plans = (await db.execute(select(ContactPlan).where(
        ContactPlan.state == "callback_scheduled", ContactPlan.next_attempt_at.is_not(None),
        ContactPlan.next_attempt_at < cutoff))).scalars().all()
    for plan in plans:
        missed_callbacks.append((plan.tenant_id, plan.lead_id))
        plan.state, plan.next_attempt_at, plan.next_source = "awaiting_reply", None, None
        plan.note = "The booked callback time passed while automatic calling was paused. Agree a new time with them."
        expired += 1
    for tenant_id, lead_id in dict.fromkeys(missed_callbacks):
        lead = await db.get(Lead, lead_id)
        who = (lead.prospect_name or lead.company_name) if lead else None
        notify(db, tenant_id, "followup.callback_missed", f"Missed a callback with {who or 'a prospect'}",
               "Automatic calling was paused at the time they asked for. Contact them to agree a new time.",
               f"/leads/{lead_id}")
    if expired:
        logger.info("Automatic calls are paused; expired %s overdue retries/callbacks", expired)
    return expired


# ───────────────────────────── Replies by SMS ─────────────────────────────

REPLY_WINDOW = timedelta(days=14)
# How much later one lead's text must be than another's on the same number for a
# reply to be taken as answering it.
LATEST_TEXT_MARGIN = timedelta(seconds=30)
MAX_AUTO_REPLIES = 8
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_UNIT = r"(m|min|mins|minute|minutes|minat|h|hr|hrs|hour|hours|ghanta|ghante)"
REL_RE = re.compile(r"\b(?:in|after|within)\s+(?:(\d{1,3})|(an?|one)|(half\s+an?))\s*" + _UNIT + r"\b")
REL_AFTER_RE = re.compile(r"\b(\d{1,3})\s*" + _UNIT + r"\s*(?:baad|bad|me|mein|later|after)\b")
HALF_HOUR_RE = re.compile(r"\bhalf\s+an?\s+hour\b|\badha\s+ghanta\b")
MERIDIEM_RE = re.compile(r"\b(\d{1,2})(?:[:.](\d{2}))?\s*(a\.?m\.?|p\.?m\.?)(?![a-z])")
CLOCK_RE = re.compile(r"\b([01]?\d|2[0-3])[:.]([0-5]\d)\b")
BARE_RE = re.compile(r"(?:\b(?:at|@|around|by|about)\s*(\d{1,2})(?:[:.](\d{2}))?\b(?!\s*(?:min|hour|hr|ghant|%)))"
                     r"|(?:\b(\d{1,2})(?:[:.](\d{2}))?\s*(?:baje|bje|o'?clock|oclock)\b)")
# Full names only: "sun" is also Hindi for "listen".
WEEKDAYS = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6}
PARTS = {"morning": "morning", "subah": "morning", "सुबह": "morning", "afternoon": "afternoon",
         "dopahar": "afternoon", "दोपहर": "afternoon", "evening": "evening", "shaam": "evening", "sham": "evening",
         "शाम": "evening", "night": "night", "raat": "night", "रात": "night", "tonight": "evening"}
_YES = {"yes", "y", "ok", "okay", "sure", "confirm", "confirmed", "yes please", "yep", "yeah", "haan", "ha", "han",
        "ji", "haan ji", "ha ji", "done", "fine", "theek hai", "thik hai", "हाँ", "हां", "जी", "ठीक है", "correct"}
_NO = {"no", "nope", "nah", "nahi", "nahin", "na", "नहीं", "not that", "no thanks"}
_LATER = ("later", "not now", "busy", "baad me", "baad mein", "bad me", "another time", "some other time",
          "abhi nahi", "can't talk", "cant talk", "cannot talk", "in a meeting", "driving", "call back",
          "call me back", "बाद में", "अभी नहीं")
_STOP_PHRASES = ("do not call", "don't call", "dont call", "stop calling", "stop messaging", "do not contact",
                 "don't contact", "dont contact", "don't message", "dont message", "मत करो", "call mat")
_NOT_INTERESTED = ("not interested", "no interest", "nahi chahiye", "interest nahi", "interested nahi",
                   "don't want", "dont want", "रुचि नहीं", "नहीं चाहिए")
_WRONG = ("wrong number", "galat number", "wrong person", "गलत नंबर")
_EMAIL_WORDS = re.compile(r"\b(e-?mail|mail\s+me|email\s+me)\b|ईमेल")


@dataclass
class Reading:
    """A reply turned into fields. The only thing the AI may produce, and code checks every field."""

    intent: str  # stop | not_interested | wrong_number | email_instead | later | time | day | yes | no | unclear
    minutes: Optional[int] = None
    day_offset: Optional[int] = None
    weekday: Optional[int] = None
    hour: Optional[int] = None
    minute: int = 0
    meridiem: Optional[str] = None  # am | pm
    explicit: bool = False  # the hour cannot be read two ways
    part: Optional[str] = None
    email: Optional[str] = None


INTENTS = ("stop", "not_interested", "wrong_number", "email_instead", "later", "time", "day", "yes", "no",
           "unclear")


def _stop(text: str) -> bool:
    from app.services.booking import is_stop

    return is_stop(text) or any(p in text for p in _STOP_PHRASES)


def read_reply(raw: str) -> Reading:
    """Deterministic reading of the replies people actually send."""
    text = " ".join((raw or "").lower().replace("’", "'").split())
    bare = text.strip(" .!")
    if not text:
        return Reading("unclear")
    if _stop(text):
        return Reading("stop")
    if any(p in text for p in _WRONG):
        return Reading("wrong_number")
    if any(p in text for p in _NOT_INTERESTED):
        return Reading("not_interested")
    email = EMAIL_RE.search(raw or "")
    if _EMAIL_WORDS.search(text) or email:
        return Reading("email_instead", email=email.group(0) if email else None)

    day_offset = weekday = None
    if "day after tomorrow" in text or "parso" in text or "परसों" in text:
        day_offset = 2
    elif re.search(r"\b(tomorrow|tomorow|tmrw|tmr|kal)\b", text) or "कल" in text:
        day_offset = 1
    elif re.search(r"\b(today|aaj|tonight)\b", text) or "आज" in text:
        day_offset = 0
    else:
        for word, index in WEEKDAYS.items():
            if re.search(rf"\b{word}\b", text):
                weekday = index
                break
    part = next((p for word, p in PARTS.items() if re.search(rf"(?<![\w]){re.escape(word)}(?![\w])", text)), None)

    if HALF_HOUR_RE.search(text) and re.search(r"\b(in|after|baad|bad|me|mein)\b", text):
        return Reading("time", minutes=30)
    m = REL_RE.search(text) or REL_AFTER_RE.search(text)
    if m:
        groups = m.groups()
        if m.re is REL_RE:
            count = int(groups[0]) if groups[0] else (1 if groups[1] else None)
            unit = groups[3]
            if groups[2]:
                return Reading("time", minutes=30)
        else:
            count, unit = int(groups[0]), groups[1]
        if count is not None:
            minutes = count * 60 if unit.startswith(("h", "g")) else count
            return Reading("time", minutes=minutes)

    m = MERIDIEM_RE.search(text)
    if m:
        hour = int(m.group(1))
        if 1 <= hour <= 12:
            return Reading("time", day_offset=day_offset, weekday=weekday, hour=hour, minute=int(m.group(2) or 0),
                           meridiem="am" if m.group(3).startswith("a") else "pm", explicit=True, part=part)
    if re.search(r"\b(noon|12\s*noon)\b", text):
        return Reading("time", day_offset=day_offset, weekday=weekday, hour=12, minute=0, explicit=True, part=part)
    m = CLOCK_RE.search(text)
    if m:
        hour, minute = int(m.group(1)), int(m.group(2))
        explicit = hour >= 13 or hour == 0 or m.group(1).startswith("0")
        return Reading("time", day_offset=day_offset, weekday=weekday, hour=hour, minute=minute,
                       explicit=explicit, part=part)
    m = BARE_RE.search(text)
    if m:
        hour = int(m.group(1) or m.group(3))
        minute = int(m.group(2) or m.group(4) or 0)
        if 0 <= hour <= 23 and minute < 60:
            return Reading("time", day_offset=day_offset, weekday=weekday, hour=hour, minute=minute,
                           explicit=hour >= 13, part=part)
    if day_offset is not None or weekday is not None or part:
        return Reading("day", day_offset=day_offset, weekday=weekday, part=part)
    if any(p in text for p in _LATER) or re.search(r"\btalk\b.*\blater\b", text):
        return Reading("later")
    if bare in _YES:
        return Reading("yes")
    if bare in _NO:
        return Reading("no")
    return Reading("unclear")


async def read_reply_with_ai(raw: str) -> Reading:
    """For a reply the rules could not read: the model fills the same fields, nothing more."""
    from app.services.gemini_service import gemini_service

    if not settings.followup_sms_ai_parse or not gemini_service.is_configured():
        return Reading("unclear")
    prompt = gemini_service.load_prompt("followup_sms_reply_prompt.txt").format(reply=(raw or "")[:500])
    try:
        data = await asyncio.wait_for(gemini_service.generate_object(prompt), timeout=12)
    except Exception:
        logger.warning("SMS reply could not be read by the AI; treating it as unclear")
        return Reading("unclear")

    def number(key: str, low: int, high: int) -> Optional[int]:
        value = data.get(key)
        try:
            value = int(value) if value is not None and str(value).strip() != "" else None
        except (TypeError, ValueError):
            return None
        return value if value is not None and low <= value <= high else None

    intent = str(data.get("intent") or "unclear").strip().lower()
    try:
        confidence = float(data.get("confidence") or 0)
    except (TypeError, ValueError):
        confidence = 0.0
    if intent not in INTENTS or confidence < 0.7:
        return Reading("unclear")
    meridiem = str(data.get("meridiem") or "").lower() or None
    part = str(data.get("part_of_day") or "").lower() or None
    reading = Reading(intent, minutes=number("minutes_from_now", 1, 24 * 60),
                      day_offset=number("day_offset", 0, 14), hour=number("hour", 0, 23),
                      minute=number("minute", 0, 59) or 0,
                      meridiem=meridiem if meridiem in ("am", "pm") else None,
                      part=part if part in ("morning", "afternoon", "evening", "night") else None)
    reading.explicit = bool(reading.meridiem) or (reading.hour is not None and reading.hour >= 13)
    if intent == "time" and reading.minutes is None and reading.hour is None:
        return Reading("unclear")
    return reading


@dataclass
class Decision:
    kind: str  # schedule | propose | ask_time | ask_day_time | unclear
    at: Optional[datetime] = None
    why: str = ""  # outside_hours | past | ambiguous
    day: Optional[date] = None
    part: Optional[str] = None


def _base_date(reading: Reading, plan: ContactPlan, now_local: datetime) -> tuple[date, bool]:
    """The day meant, and whether the prospect actually said it."""
    today = now_local.date()
    if reading.day_offset is not None:
        return today + timedelta(days=reading.day_offset), True
    if reading.weekday is not None:
        ahead = (reading.weekday - today.weekday()) % 7 or 7
        return today + timedelta(days=ahead), True
    if plan.pending_day:
        try:
            return date.fromisoformat(plan.pending_day), True
        except ValueError:
            pass
    return today, False


def decide(reading: Reading, plan: ContactPlan, received_at: datetime, now: datetime) -> Decision:
    """Turn a reading into a time, an alternative to confirm, or a question back."""
    local_zone = zone()
    now_local = now.astimezone(local_zone)
    horizon = now + timedelta(days=14)

    def checked(at: datetime) -> Decision:
        if at > horizon:
            return Decision("ask_time")
        if not in_calling_hours(at):
            return Decision("propose", next_calling_time(at), "outside_hours")
        return Decision("schedule", at)

    if reading.intent == "time" and reading.minutes is not None:
        at = received_at + timedelta(minutes=reading.minutes)
        if at < now + timedelta(minutes=1):
            at = now + timedelta(minutes=1)
        return checked(at)

    if reading.intent == "time" and reading.hour is not None:
        day, day_given = _base_date(reading, plan, now_local)
        part = reading.part or plan.pending_part
        hour = reading.hour
        ambiguous = False
        if reading.meridiem:
            hour = hour % 12 + (12 if reading.meridiem == "pm" else 0)
        elif not reading.explicit:
            if part == "morning":
                hour = hour % 12
            elif part in ("afternoon", "evening", "night"):
                hour = hour % 12 + 12
            elif 1 <= hour <= 11:
                ambiguous = True
        if not 0 <= hour <= 23:
            return Decision("ask_time")
        at = datetime(day.year, day.month, day.day, hour, reading.minute, tzinfo=local_zone).astimezone(timezone.utc)
        if ambiguous:
            # "at 5": offer the reading inside calling hours that is still ahead; never pick silently.
            options = [at, at + timedelta(hours=12)]
            options = [o for o in options if o > now + timedelta(minutes=1) and in_calling_hours(o)]
            if not options and not day_given:
                options = [o + timedelta(days=1) for o in (at, at + timedelta(hours=12))
                           if in_calling_hours(o + timedelta(days=1))]
            return Decision("propose", options[0], "ambiguous") if options else Decision("ask_time")
        if at <= now + timedelta(minutes=1):
            return Decision("propose", next_calling_time(at + timedelta(days=1)), "past")
        return checked(at)

    if reading.intent == "day":
        day, _ = _base_date(reading, plan, now_local)
        return Decision("ask_day_time", day=day, part=reading.part)
    return Decision("unclear")


def _reply_text(kind: str, hindi: bool, **kw: Any) -> str:
    hours = hours_label()
    en = {
        "scheduled": "Done - we'll call you at {when}. Reply with another time to change it, or STOP to opt out.",
        "updated": "Updated - we'll now call you at {when}. Reply with another time to change it, or STOP to opt out.",
        "outside_hours": "We call only between " + hours + ". The earliest we can call is {when}. "
                         "Reply YES to confirm, or send another time.",
        "past": "That time has already passed today. Shall we call at {when}? Reply YES to confirm, or send another time.",
        "ambiguous": "Did you mean {when}? Reply YES to confirm, or send another time.",
        "ask_time": "No problem - we won't call until you choose a time. What time suits you? Reply with a time ("
                    + hours + "), e.g. '4 PM' or 'in 30 minutes'.",
        "ask_day_time": "Sure - what time {day}? Reply with a time (" + hours + "), e.g. '10:30 AM'.",
        "unclear": "Sorry, we couldn't read a time in that. Reply with a time (" + hours + "), e.g. '4 PM', "
                   "or STOP to opt out.",
        "email_has": "Sure - we've paused our calls and will email you at {email} instead.",
        "email_missing": "Sure - we've paused our calls. Please reply with the email address you'd like us to use.",
        "email_noted": "Thanks - we've paused our calls and passed your email address to our team.",
    }
    hi = {
        "scheduled": "ठीक है - हम आपको {when} पर कॉल करेंगे। समय बदलने के लिए नया समय लिखें, या STOP भेजें।",
        "updated": "बदल दिया - अब हम आपको {when} पर कॉल करेंगे। समय बदलने के लिए नया समय लिखें, या STOP भेजें।",
        "outside_hours": "हम केवल " + hours + " के बीच कॉल करते हैं। सबसे जल्दी हम {when} पर कॉल कर सकते हैं। "
                         "पुष्टि के लिए YES लिखें, या कोई और समय भेजें।",
        "past": "आज वह समय निकल चुका है। क्या हम {when} पर कॉल करें? पुष्टि के लिए YES लिखें, या कोई और समय भेजें।",
        "ambiguous": "क्या आपका मतलब {when} था? पुष्टि के लिए YES लिखें, या कोई और समय भेजें।",
        "ask_time": "कोई बात नहीं - जब तक आप समय नहीं बताते, हम कॉल नहीं करेंगे। आपके लिए कौन सा समय ठीक है? ("
                    + hours + "), जैसे '4 PM' या '30 मिनट में'।",
        "ask_day_time": "ज़रूर - {day} किस समय? समय लिखें (" + hours + "), जैसे '10:30 AM'।",
        "unclear": "माफ़ कीजिए, हम समय नहीं समझ पाए। समय लिखें (" + hours + "), जैसे '4 PM', या STOP भेजें।",
        "email_has": "ठीक है - हमने कॉल रोक दी हैं और आपको {email} पर ईमेल करेंगे।",
        "email_missing": "ठीक है - हमने कॉल रोक दी हैं। कृपया वह ईमेल पता भेजें जिस पर हम लिखें।",
        "email_noted": "धन्यवाद - हमने कॉल रोक दी हैं और आपका ईमेल पता अपनी टीम को दे दिया है।",
    }
    return (hi if hindi else en)[kind].format(**kw)


def _day_label(day: date, part: Optional[str], hindi: bool) -> str:
    today = utcnow().astimezone(zone()).date()
    if hindi:
        name = "आज" if day == today else "कल" if day == today + timedelta(days=1) else day.strftime("%a %d %b")
        return name + {"morning": " सुबह", "afternoon": " दोपहर", "evening": " शाम", "night": " रात"}.get(part or "", "")
    name = "today" if day == today else "tomorrow" if day == today + timedelta(days=1) else f"on {day.strftime('%a %d %b')}"
    return f"{name} {part}".strip() if part else name


def _mask_email(email: str) -> str:
    local, _, domain = email.partition("@")
    return f"{local[:1]}•••@{domain}" if local and domain else email


async def _queue_reply(db: AsyncSession, plan: ContactPlan, lead: Lead, inbound: SmsMessage, text: str,
                       sms_ids: list[str]) -> None:
    if plan.auto_replies >= MAX_AUTO_REPLIES:
        plan.note = "Automatic replies paused after several messages; please reply personally."[:300]
        return
    if await sms_block(db, lead, plan):
        return
    reply = await sms_outbox.queue(db, tenant_id=lead.tenant_id, recipient=plan.sms_phone or lead.phone, body=text,
                                   idempotency_key=f"followup:reply:{inbound.id}", purpose="followup_reply",
                                   lead_id=lead.id)
    plan.auto_replies += 1
    plan.last_sms_at = utcnow()
    sms_ids.append(reply.id)


def _parse_received(value: Any) -> Optional[datetime]:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00")) if value else None
    except ValueError:
        return None
    if parsed and parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc) if parsed else None


async def apply_inbound_sms(db: AsyncSession, sender: str, text: str, message_id: str = "",
                            received_at: Any = None, sim_number: Any = None) -> tuple[set[str], list[str]]:
    """A text the gateway phone received, if it answers one of our follow-up texts.

    Returns the workspaces whose follow-up conversation took it (the booking
    handler leaves those alone, except to honour STOP) and the ids of replies
    queued, to send once the caller has committed. The caller commits.
    """
    handled: set[str] = set()
    sms_ids: list[str] = []
    if not settings.followup_enabled or len(phone_digits(sender)) < 8:
        return handled, sms_ids
    from app.services.booking import same_number

    if settings.smsgate_sim_number and str(sim_number or "").strip() not in ("", str(settings.smsgate_sim_number)):
        logger.info("Ignored a reply received on SIM %s; follow-up texts go out on SIM %s",
                    sim_number, settings.smsgate_sim_number)
        return handled, sms_ids

    now = utcnow()
    received = _parse_received(received_at)
    # The phone's clock sets receivedAt; a wildly wrong one must not move a callback.
    if not received or abs((received - now).total_seconds()) > 600:
        received = now
    since = now - REPLY_WINDOW
    plans = [p for p in (await db.execute(select(ContactPlan).where(
        ContactPlan.sms_phone.is_not(None), ContactPlan.last_sms_at >= since))).scalars().all()
        if same_number(p.sms_phone, sender)]
    if not plans:
        return handled, sms_ids

    from app.models.db_models import BookingInvite
    # Every conversation this number might be answering, with when we last texted it.
    latest: dict[tuple[str, str], tuple[datetime, str]] = {}
    for p in plans:
        latest[(p.tenant_id, p.lead_id)] = (p.last_sms_at, "followup")
    invites = (await db.execute(select(BookingInvite).where(BookingInvite.created_at >= since))).scalars().all()
    for invite in invites:
        if same_number(invite.phone, sender):
            key = (invite.tenant_id, invite.lead_id)
            sent = invite.sent_at or invite.created_at
            if key not in latest or sent > latest[key][0]:
                latest[key] = (sent, "booking")

    reading = read_reply(text)
    digest = hashlib.sha256(f"{phone_digits(sender)}|{text}|{received_at or ''}".encode()).hexdigest()[:24]
    key = (f"in:{message_id}" if message_id else f"in:{digest}")[:120]

    if reading.intent == "stop":
        # Safe in every direction: STOP applies to every workspace that texted this number.
        for p in plans:
            lead = await db.get(Lead, p.lead_id)
            if not lead or lead.tenant_id != p.tenant_id:
                continue
            inbound, first = await _record_inbound(db, p, sender, text, message_id, key)
            if p.stop_reason != "opted_out":
                await stop_outreach(db, p, lead, "opted_out", phone=p.sms_phone)
            p.last_inbound_at = received
        # The booking handler still runs for STOP, so its invites stop too.
        return handled, sms_ids

    if len(latest) > 1:
        # One phone can stand for several leads (a switchboard, or a demo list on the
        # team's one verified phone), even across workspaces. Every workspace texts
        # from the same gateway phone, so the person sees one SMS thread and a reply
        # answers its last text: the conversation texted clearly last owns it. Only
        # texts sent at almost the same moment stay ambiguous for a person to sort out.
        ranked = sorted(latest.items(), key=lambda item: item[1][0], reverse=True)
        (top_key, (top_at, _)), (_, (next_at, _)) = ranked[0], ranked[1]
        if top_at - next_at >= LATEST_TEXT_MARGIN:
            latest = {top_key: latest[top_key]}
    if len(latest) != 1:
        for p in plans:
            _, first = await _record_inbound(db, p, sender, text, message_id, key, matched=False)
            handled.add(p.tenant_id)
            if first:
                notify(db, p.tenant_id, "followup.reply_unmatched", "An SMS reply needs a person",
                       f"A reply from •••{phone_digits(sender)[-4:]} matches more than one lead or conversation, "
                       f"so nothing was done automatically: {(text or '').strip()[:120]}", "/leads")
        return handled, sms_ids

    (tenant_id, lead_id), (_, kind) = next(iter(latest.items()))
    if kind != "followup":
        return handled, sms_ids  # the booking link is the conversation this answers
    plan = next(p for p in plans if p.tenant_id == tenant_id and p.lead_id == lead_id)
    lead = await db.get(Lead, lead_id)
    if not lead or lead.tenant_id != tenant_id:
        return handled, sms_ids
    handled.add(tenant_id)
    inbound, first = await _record_inbound(db, plan, sender, text, message_id, key)
    if not first:
        return handled, sms_ids  # the phone retried its webhook
    plan.last_inbound_at = received

    if reading.intent == "unclear":
        reading = await read_reply_with_ai(text)
    await _act(db, plan, lead, inbound, reading, received, now, text, sms_ids)
    return handled, sms_ids


async def _record_inbound(db: AsyncSession, plan: ContactPlan, sender: str, text: str, message_id: str, key: str,
                          matched: bool = True) -> tuple[SmsMessage, bool]:
    row = SmsMessage(tenant_id=plan.tenant_id, lead_id=plan.lead_id if matched else None, direction="inbound",
                     purpose="reply", provider="smsgate", provider_message_id=(message_id or None)[:64]
                     if message_id else None, recipient=normalize_phone(sender) or sender,
                     body=(text or "")[:1000], status="received", idempotency_key=key)
    try:
        async with db.begin_nested():
            db.add(row)
        return row, True
    except IntegrityError:
        existing = (await db.execute(select(SmsMessage).where(
            SmsMessage.tenant_id == plan.tenant_id, SmsMessage.idempotency_key == key))).scalar_one()
        return existing, False


async def _act(db: AsyncSession, plan: ContactPlan, lead: Lead, inbound: SmsMessage, reading: Reading,
               received: datetime, now: datetime, raw: str, sms_ids: list[str]) -> None:
    """Carry out what the reply asked for. Only these fixed actions exist."""
    last = await db.get(Call, plan.last_call_id) if plan.last_call_id else None
    hindi = _hindi(last.language if last else lead.preferred_language) or bool(re.search(r"[ऀ-ॿ]", raw))
    who = lead.prospect_name or lead.company_name or "A prospect"
    audit(db, "followup.sms_reply", tenant_id=lead.tenant_id, target_type="lead", target_id=lead.id,
          detail={"intent": reading.intent, "smsId": inbound.id})

    if reading.intent in ("stop", "not_interested", "wrong_number"):
        reason = "opted_out" if reading.intent == "stop" else reading.intent
        await stop_outreach(db, plan, lead, reason, phone=plan.sms_phone)
        return
    if plan.state == "stopped" and plan.stop_reason in ("opted_out", "wrong_number", "invalid_number",
                                                          "not_interested"):
        notify(db, lead.tenant_id, "followup.reply", f"{who} replied by SMS", raw.strip()[:140], f"/leads/{lead.id}")
        return

    if reading.intent == "email_instead":
        await _cancel_vehicles(db, lead, reason="The prospect asked for email instead")
        plan.state, plan.next_attempt_at, plan.proposed_at = "email_only", None, None
        plan.next_source = plan.retry_reason = None
        plan.note = "The prospect asked for email instead of calls. Automatic calls are paused."
        address = usable_email(lead.email)
        if address and not await email_block(db, lead):
            company = await company_name(db, lead.tenant_id)
            topic = await _topic(db, lead, False)
            body = "\n".join([f"Hi {_first_name(lead)}," if _first_name(lead) else "Hello,", "",
                              f"Thanks for your message. As you asked, here is {company} by email instead of a call.",
                              f"We had called you about {topic}.", "",
                              "Just reply to this email with any questions, or a time if you'd like a call after all.",
                              "If you'd rather not hear from us, reply \"unsubscribe\".", "", f"— The {company} team"])
            await queue_email(db, lead, key=f"followup:email-instead:{inbound.id}",
                              subject=f"{company}: as requested, by email", body=body,
                              campaign_id=plan.campaign_id, call_id=plan.last_call_id)
            await _queue_reply(db, plan, lead, inbound, _reply_text("email_has", hindi, email=_mask_email(address)),
                               sms_ids)
        elif reading.email:
            await _queue_reply(db, plan, lead, inbound, _reply_text("email_noted", hindi), sms_ids)
            notify(db, lead.tenant_id, "followup.email_requested", f"{who} asked to be emailed",
                   f"They gave {reading.email} by SMS. Check it and email them; calls are paused.",
                   f"/leads/{lead.id}")
        else:
            await _queue_reply(db, plan, lead, inbound, _reply_text("email_missing", hindi), sms_ids)
        notify(db, lead.tenant_id, "followup.email_only", f"{who} asked for email instead of calls",
               raw.strip()[:140], f"/leads/{lead.id}")
        return

    if reading.intent == "yes":
        if plan.state == "awaiting_confirmation" and plan.proposed_at and plan.proposed_at > now + timedelta(minutes=1) \
                and in_calling_hours(plan.proposed_at):
            at = plan.proposed_at
            await schedule_callback(db, plan, lead, at, source="lead_requested",
                                    note=f"The prospect confirmed {fmt_time(at)} by SMS.")
            await _queue_reply(db, plan, lead, inbound, _reply_text("scheduled", hindi, when=fmt_time(at)), sms_ids)
            notify(db, lead.tenant_id, "followup.callback", f"Callback booked with {who}",
                   f"They confirmed {fmt_time(at)} by SMS.", f"/leads/{lead.id}")
            return
    if reading.intent == "no" and plan.state == "awaiting_confirmation":
        plan.state, plan.proposed_at = "awaiting_reply", None
        await _queue_reply(db, plan, lead, inbound, _reply_text("ask_time", hindi), sms_ids)
        return
    if reading.intent in ("yes", "no"):
        # A bare yes or no with nothing on the table to answer: a person reads it.
        notify(db, lead.tenant_id, "followup.reply", f"{who} replied by SMS", raw.strip()[:140], f"/leads/{lead.id}")
        return

    if reading.intent == "later":
        await _cancel_vehicles(db, lead, reason="The prospect asked to talk later", park=True)
        plan.state, plan.next_attempt_at, plan.proposed_at = "awaiting_reply", None, None
        plan.next_source, plan.retry_reason = None, "lead_asked_later"
        plan.note = "The prospect asked to talk later. Waiting for them to name a time."
        await _queue_reply(db, plan, lead, inbound, _reply_text("ask_time", hindi), sms_ids)
        return

    decision = decide(reading, plan, received, now)
    if decision.kind == "schedule":
        replacing = plan.state == "callback_scheduled"
        await schedule_callback(db, plan, lead, decision.at, source="lead_requested",
                                note=f"The prospect asked by SMS for {fmt_time(decision.at)}.")
        await _queue_reply(db, plan, lead, inbound, _reply_text("updated" if replacing else "scheduled", hindi,
                                                                when=fmt_time(decision.at)), sms_ids)
        notify(db, lead.tenant_id, "followup.callback", f"Callback booked with {who}",
               f"They asked by SMS for {fmt_time(decision.at)}.", f"/leads/{lead.id}")
        return
    if decision.kind == "propose":
        await _cancel_vehicles(db, lead, reason="Waiting for the prospect to confirm a time", park=True)
        plan.state, plan.proposed_at, plan.next_attempt_at = "awaiting_confirmation", decision.at, None
        plan.next_source, plan.retry_reason = None, "awaiting_confirmation"
        plan.note = f"Offered {fmt_time(decision.at)} ({decision.why.replace('_', ' ')}); waiting for YES."
        await _queue_reply(db, plan, lead, inbound, _reply_text(decision.why, hindi, when=fmt_time(decision.at)),
                           sms_ids)
        return
    if decision.kind == "ask_day_time":
        await _cancel_vehicles(db, lead, reason="Waiting for the prospect to name a time", park=True)
        plan.state, plan.next_attempt_at, plan.proposed_at = "awaiting_reply", None, None
        plan.pending_day = decision.day.isoformat() if decision.day else None
        plan.pending_part = decision.part
        plan.next_source, plan.retry_reason = None, "lead_asked_later"
        plan.note = "The prospect named a day but not a time; asked for a specific time."
        await _queue_reply(db, plan, lead, inbound, _reply_text(
            "ask_day_time", hindi, day=_day_label(decision.day, decision.part, hindi)), sms_ids)
        return
    if decision.kind == "ask_time":
        await _cancel_vehicles(db, lead, reason="Waiting for the prospect to name a time", park=True)
        plan.state, plan.next_attempt_at, plan.proposed_at = "awaiting_reply", None, None
        plan.next_source, plan.retry_reason = None, "lead_asked_later"
        await _queue_reply(db, plan, lead, inbound, _reply_text("ask_time", hindi), sms_ids)
        return
    # Unclear: nothing changes except a question back, and a person is told.
    await _queue_reply(db, plan, lead, inbound, _reply_text("unclear", hindi), sms_ids)
    notify(db, lead.tenant_id, "followup.reply", f"{who} replied by SMS", raw.strip()[:140], f"/leads/{lead.id}")


# ───────────────────────────── For the UI ─────────────────────────────


FOLLOWUP_EMAIL_TYPES = ("missed_call_followup", "recovery_initial", "recovery_followup", "recovery_reply",
                        "recovery_faq_answer")


def _iso(value: Optional[datetime]) -> Optional[str]:
    return value.isoformat() if value else None


async def view(db: AsyncSession, lead: Lead) -> dict[str, Any]:
    """Everything the lead and call pages show about follow-up, from the records themselves."""
    now = utcnow()
    plan = await get_plan(db, lead.tenant_id, lead.id)
    calls = (await db.execute(select(Call).where(
        Call.tenant_id == lead.tenant_id, Call.lead_id == lead.id, Call.direction == "outbound",
        Call.channel == "phone").order_by(Call.created_at.desc()).limit(25))).scalars().all()
    latest = calls[0] if calls else None

    upcoming: list[tuple[datetime, str, Optional[str]]] = []
    if plan and plan.state == "callback_scheduled" and plan.next_attempt_at:
        upcoming.append((plan.next_attempt_at, plan.next_source or "lead_requested", plan.retry_reason))
    for c in calls:
        if c.next_retry_at and not c.retry_cancelled:
            requested = c.agent_outcome == "callback" and c.callback_requested_at == c.next_retry_at
            upcoming.append((c.next_retry_at, "lead_requested" if requested else "automatic",
                             CALLBACK if requested else (c.contact_outcome or c.status)))
    enrolments = (await db.execute(select(CampaignLead).where(
        CampaignLead.tenant_id == lead.tenant_id, CampaignLead.lead_id == lead.id))).scalars().all()
    for cl in enrolments:
        if cl.status in _DUE and cl.next_attempt_at:
            requested = cl.status == "callback_scheduled"
            upcoming.append((cl.next_attempt_at, "lead_requested" if requested else "automatic",
                             CALLBACK if requested else (cl.outcome or cl.status)))
    workflows = (await db.execute(select(RecoveryWorkflow).where(
        RecoveryWorkflow.tenant_id == lead.tenant_id, RecoveryWorkflow.lead_id == lead.id,
        RecoveryWorkflow.status == "callback_scheduled", RecoveryWorkflow.callback_at.is_not(None),
        RecoveryWorkflow.callback_call_id.is_(None)))).scalars().all()
    for workflow in workflows:
        upcoming.append((workflow.callback_at, "lead_requested", "email_reply"))
    upcoming.sort(key=lambda item: item[0])
    nxt = upcoming[0] if upcoming else None

    # Whichever follow-up email actually went: ours, or the call-drop recovery email
    # that stands in for it when the prospect hung up within seconds.
    email = (await db.execute(select(EmailMessage).where(
        EmailMessage.tenant_id == lead.tenant_id, EmailMessage.lead_id == lead.id,
        EmailMessage.direction == "outbound", EmailMessage.message_type.in_(FOLLOWUP_EMAIL_TYPES))
        .order_by(EmailMessage.created_at.desc()))).scalars().first()
    # The whole SMS conversation with this lead, oldest first: our texts and their replies.
    thread = list(reversed((await db.execute(select(SmsMessage).where(
        SmsMessage.tenant_id == lead.tenant_id, SmsMessage.lead_id == lead.id)
        .order_by(SmsMessage.created_at.desc()).limit(40))).scalars().all()))
    # Read from the thread already loaded: each query is a round trip to a distant database.
    sms = next((m for m in reversed(thread) if m.direction == "outbound"
                and m.purpose in ("followup", "followup_reply")), None)
    replies = [m for m in reversed(thread) if m.direction == "inbound" and not m.booking_invite_id][:3]
    day_start = local_day_start(now)
    attempts = sum(1 for c in calls if day_start <= c.created_at < day_start + timedelta(days=1)
                   and c.dial_purpose not in ("callback", "scheduled"))

    sms_reason = await sms_block(db, lead, plan)
    email_reason = await email_block(db, lead)
    return {
        "leadId": lead.id,
        "enabled": settings.followup_enabled,
        "automaticCallsPaused": settings.automatic_calls_paused,
        "state": plan.state if plan else "idle",
        "stopReason": plan.stop_reason if plan else None,
        "note": plan.note if plan else "",
        "latestOutcome": latest.contact_outcome if latest else (plan.last_outcome if plan else None),
        "latestCallId": latest.id if latest else None,
        "latestProviderStatus": latest.status if latest else None,
        "lastAttemptAt": _iso((latest.started_at or latest.created_at) if latest else None),
        "nextAttemptAt": _iso(nxt[0]) if nxt else None,
        "nextSource": nxt[1] if nxt else None,
        "retryReason": nxt[2] if nxt else (plan.retry_reason if plan else None),
        "proposedAt": _iso(plan.proposed_at) if plan else None,
        "timezone": tz_name(),
        "callingHours": hours_label(),
        "attemptsToday": attempts,
        "maxAttemptsPerDay": settings.followup_max_attempts_per_day,
        "attemptNumber": next((cl.attempts for cl in enrolments if latest and cl.id == latest.campaign_lead_id),
                              latest.attempt_number if latest else 0),
        "email": {
            "available": email_reason is None, "reason": email_reason, "warning": email_sender_warning(),
            "latest": {"id": email.id, "status": email.delivery_status, "to": email.to_email,
                       "kind": "recovery" if email.message_type.startswith("recovery") else "followup",
                       "subject": email.subject,
                       "createdAt": _iso(email.created_at), "sentAt": _iso(email.sent_at),
                       "error": email.last_error or "", "callId": (email.meta or {}).get("callId")} if email else None,
        },
        "sms": {
            "available": sms_reason is None, "reason": sms_reason,
            "latest": {"id": sms.id, "status": sms.status, "to": sms.recipient, "purpose": sms.purpose,
                       "createdAt": _iso(sms.created_at), "sentAt": _iso(sms.sent_at),
                       "deliveredAt": _iso(sms.delivered_at), "error": sms.last_error or "",
                       "body": sms.body} if sms else None,
        },
        "replies": [{"id": r.id, "body": r.body, "receivedAt": _iso(r.created_at)} for r in replies],
        "smsThread": [{"id": m.id, "direction": m.direction, "body": m.body, "status": m.status,
                       "purpose": m.purpose, "at": _iso(m.sent_at or m.created_at), "error": m.last_error or ""}
                      for m in thread],
    }
