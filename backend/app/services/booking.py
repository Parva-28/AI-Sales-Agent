"""
Human handoff by booking link.

When a prospect on a phone call asks for a person, the agent offers to text a
link where they can choose a time with the team. This module owns everything
after the model says "handoff":

1. Offer. Ordinary code, not the model, turns the handoff into the offer
   question and marks it in the transcript.
2. Consent. The prospect's next words are read by ordinary code too. Only a
   clear yes creates the invite and queues the text; "no", a question, or
   anything unclear sends nothing. The model can phrase a reply; it cannot
   cause a text.
3. Invite. One per source call (a unique constraint), with an unguessable,
   expiring token for the public page.
4. Booking. The page reports what the Calendly embed saw; Calendly's own API
   decides whether it is real (services/calendly.py).
5. Follow-up. If nobody books in time, one AI call — claimed under a lease so
   two instances cannot both place it, and re-checked against Calendly and
   every opt-out right before dialling. When Calendly cannot be asked, the
   follow-up pauses: not knowing is never taken to mean "not booked".

   The clock starts only when the gateway confirms the text was sent, never
   when it was queued, so nobody is rung up about a text they never got. And
   the whole step stays off (BOOKING_FOLLOWUP_ENABLED) until STOP replies are
   proven to reach this server: they arrive only as the phone's signed webhook.
"""

from __future__ import annotations

import hashlib
import logging
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Optional

from sqlalchemy import func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.activity import audit, notify
from app.core.entitlements import remaining_voice_seconds, trial_expired
from app.core.fraud import check_call_velocity
from app.db import SessionLocal
from app.models.db_models import (BookingInvite, BusinessProfile, Call, Campaign, DoNotCall, Lead, SmsMessage,
                                  Tenant, utcnow)
from app.services import calendly, language_switch, sms_gateway, sms_outbox
from app.services.calendly import CalendlyError
from app.services.campaign_engine import create_and_dial
from app.services.phones import normalize_phone, phone_digits
from app.services.sms_gateway import SmsGatewayError
from app.services.telephony import TelephonyError, telephony_status
from app.services.timezones import next_time_within_window, resolve_timezone, valid_tz, within_window

logger = logging.getLogger(__name__)

OFFER_TEXT = "I can text you a link to choose a suitable time with our team. Shall I send it to this number?"
OFFER_BY_LANGUAGE = {
    "hi": "मैं आपको हमारी टीम के साथ सही समय चुनने के लिए एक लिंक टेक्स्ट कर सकता हूँ। क्या मैं इसे इसी नंबर पर भेज दूँ?",
}
REASK_TEXT = "Sorry, just to confirm: shall I text the booking link to this number? Please say yes or no."
SENT_TEXT = ("Thank you. I'm texting the link to this number now. Choose any time that suits you, "
             "and you'll get a confirmation once you book. Goodbye!")
DEFAULT_SMS = "Hi {first_name}, book a time with our team here: {booking_link} Reply STOP to opt out."

# Transcript markers, in the order they happen. Their presence is the state of
# the offer within one call: offered, then agreed, declined or impossible.
MARKERS = ("booking_offer", "booking_consent", "booking_declined", "booking_unavailable")
MAX_OFFERS = 2
OPEN_STATUSES = ("waiting", "paused")
TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{32,64}$")

FOLLOWUP_LEASE_SECONDS = 300
FOLLOWUP_BATCH = 20
# Someone who opened the link a moment ago may be choosing a time right now.
RECENT_OPEN_GRACE = timedelta(minutes=5)
PAUSED_RECHECK = timedelta(minutes=15)
BLOCKED_RETRY = timedelta(minutes=30)
BUSY_RETRY = timedelta(minutes=2)
MAX_RESENDS = 3


class BookingUnavailable(Exception):
    """A booking link cannot be sent for this call, with the reason."""


@dataclass
class BookingConfig:
    event_url: str
    followup_minutes: int
    max_followups: int


def config_for(tenant: Tenant) -> BookingConfig:
    return BookingConfig(
        event_url=(tenant.calendly_event_url or settings.calendly_event_type_url or "").strip(),
        followup_minutes=(tenant.booking_followup_minutes if tenant.booking_followup_minutes is not None
                          else settings.booking_followup_minutes),
        max_followups=(tenant.booking_max_followups if tenant.booking_max_followups is not None
                       else settings.booking_max_followup_calls),
    )


def frontend_base() -> str:
    """FRONTEND_URL as one public origin for links a prospect opens on a phone.

    Tolerates what a hosting dashboard tends to add or keep: surrounding quotes or
    spaces, a trailing slash, or a comma-separated list like CORS_ORIGINS — the
    first public HTTPS entry wins.
    """
    raw = settings.frontend_url or ""
    parts = [p.strip().strip("'\"").strip().rstrip("/") for p in raw.split(",")]
    public = [p for p in parts if p.startswith("https://") and "localhost" not in p]
    return public[0] if public else (parts[0] if parts else "")


def _public_frontend() -> bool:
    url = frontend_base()
    return settings.debug or (url.startswith("https://") and "localhost" not in url)


def unavailable_reason(tenant: Tenant) -> Optional[str]:
    """Why this workspace cannot text a booking link right now, or None."""
    if not settings.sms_configured:
        return "Text messages are not set up (SMSGATE_* settings)."
    if not settings.smsgate_device_id:
        return "Pin the tested gateway phone with SMSGATE_DEVICE_ID."
    if not settings.calendly_configured:
        return "Calendly is not connected (CALENDLY_TOKEN)."
    url = config_for(tenant).event_url
    if not url:
        return "No Calendly event link is set (Settings → Calling)."
    try:
        calendly.normalize_scheduling_url(url)
    except ValueError:
        return "The Calendly event link is not valid."
    if not _public_frontend():
        return "FRONTEND_URL must be the public HTTPS address of the app, or the link cannot open on a phone."
    return None


def followups_off_reason() -> Optional[str]:
    """Why automatic follow-up calls are off on this server, or None when they are on."""
    if not settings.booking_followup_enabled:
        return "Automatic follow-up calls are switched off on this server (BOOKING_FOLLOWUP_ENABLED)."
    if not settings.smsgate_webhook_signing_key:
        return ("Automatic follow-up calls need STOP replies to reach this server "
                "(SMSGATE_WEBHOOK_SIGNING_KEY is not set).")
    return None


def new_token() -> str:
    return secrets.token_urlsafe(24)  # 192 bits


def booking_url(invite: BookingInvite) -> str:
    return f"{frontend_base()}/b/{invite.token}"


_GSM_NAME = re.compile(r"^[A-Za-z][A-Za-z.'-]{0,19}$")


def first_name(lead: Optional[Lead]) -> str:
    """A first name that keeps the text in one plain SMS segment, or ''.

    A character outside the GSM alphabet switches the whole message to UCS-2,
    which cuts a segment from 160 characters to 70.
    """
    parts = ((lead.prospect_name if lead else "") or "").split()
    name = parts[0] if parts else ""
    return name if _GSM_NAME.match(name) else ""


def sms_body(lead: Optional[Lead], invite: BookingInvite) -> str:
    return DEFAULT_SMS.format(first_name=first_name(lead) or "there", booking_link=booking_url(invite))


def mask(phone: Optional[str]) -> str:
    digits = phone_digits(phone)
    return f"•••{digits[-4:]}" if len(digits) >= 4 else "•••"


def recipient_for(call: Call) -> Optional[str]:
    """The number "this number" means: the one we rang, or the one that rang us."""
    return normalize_phone(call.to_number if call.direction == "outbound" else call.from_number)


async def on_dnc(db: AsyncSession, tenant_id: str, phone: Optional[str]) -> bool:
    digits = phone_digits(phone)
    if not digits:
        return False
    phones = (await db.execute(select(DoNotCall.phone).where(DoNotCall.tenant_id == tenant_id))).scalars()
    return any(phone_digits(p) == digits for p in phones)


async def invite_for_call(db: AsyncSession, call_id: str) -> Optional[BookingInvite]:
    return (await db.execute(select(BookingInvite).where(
        BookingInvite.source_call_id == call_id))).scalars().first()


# ───────────────────────────── During the call ─────────────────────────────


def _markers(call: Call) -> list[str]:
    return [t.get("kind") for t in call.transcript or [] if t.get("kind") in MARKERS]


def awaiting_consent(call: Call) -> bool:
    """The agent asked to text the link and the prospect has not yet answered it."""
    markers = _markers(call)
    return bool(markers) and markers[-1] == "booking_offer"


def _mark(call: Call, kind: str, text: str) -> None:
    # Reassign so SQLAlchemy sees the JSON change.
    call.transcript = [*(call.transcript or []),
                       {"speaker": "system", "text": text, "at": utcnow().isoformat(), "kind": kind}]
    call.turn_count = len(call.transcript)


def _english(language: Optional[str]) -> bool:
    return (language or "en").split("-")[0].lower() == "en"


def offer_text(language: Optional[str], model_reply: str = "") -> str:
    base = (language or "en").split("-")[0].lower()
    if base == "en":
        return OFFER_TEXT
    if base in OFFER_BY_LANGUAGE:
        return OFFER_BY_LANGUAGE[base]
    # Other languages: the model was told to ask exactly this question in the
    # call's language. Anything that is not a question falls back to English.
    return model_reply if "?" in (model_reply or "") else OFFER_TEXT


def spoken_in(language: Optional[str], text: str) -> str:
    """The language a scripted English line must be voiced in during a non-English call."""
    return language_switch.english_for(language) if text in (OFFER_TEXT, REASK_TEXT, SENT_TEXT) \
        else (language or "en")


_WORD = re.compile(r"[^\s,.!?;:।\"()]+")
_BENIGN = ("no problem", "no problems", "no issue", "no issues", "no worries", "not a problem", "why not")
# Asking for another channel or number is not a yes to *this* number.
_REDIRECT = ("email", "e-mail", "mail", "whatsapp", "another number", "other number", "different number",
             "my number is", "दूसरे नंबर", "ईमेल", "ઈમેલ", "ઇમેઇલ", "બીજા નંબર", "correo", "otro número",
             "courriel", "autre numéro", "andere nummer", "anderen nummer", "outro número")
# A no in any supported language is a no, whatever language the call is in.
_NEGATIVE = {"no", "nope", "nah", "not", "don't", "dont", "never", "stop", "nahi", "nahin", "nai", "mat",
             "नहीं", "नही", "मत", "ना", "नको", "नाही", "ના", "નહીં", "નહિ", "નથી", "না", "নাহ", "ਨਹੀਂ",
             "இல்லை", "வேண்டாம்", "வேணாம்", "కాదు", "వద్దు", "లేదు", "ಇಲ್ಲ", "ಬೇಡ", "ഇല്ല", "വേണ്ട",
             "non", "nein", "nicht", "kein", "não", "nao", "nunca", "jamais", "لا"}
_STRONG_YES = {"yes", "yeah", "yep", "yup", "ya", "yah", "sure", "ok", "okay", "okey", "alright",
               "definitely", "absolutely", "haan", "haa", "han", "ha", "ji", "jee", "bilkul", "zaroor",
               "zarur", "jaroor", "हाँ", "हां", "जी", "बिल्कुल", "ज़रूर", "जरूर"}
_WEAK_YES = {"send", "fine", "theek", "thik", "bhejo", "bhej", "bhejiye", "bhejdo", "ठीक", "भेजो", "भेज",
             "भेजिए", "भेजें"}
# Yes in the language the offer was asked in. Only that language's words count, so
# a word that means yes in one language and something else in another ("ja", "si",
# "हो") is read as yes only where it is one.
_YES_BY_LANGUAGE = {
    "gu": ({"હા", "હાં", "જી", "ચોક્કસ", "ha", "haa"}, {"મોકલો", "મોકલી", "મોકલજો", "બરાબર", "moklo", "mokli"}),
    "mr": ({"हो", "होय", "नक्की", "hoy", "nakki"}, {"पाठवा", "पाठव", "ठीक", "pathva"}),
    "bn": ({"হ্যাঁ", "হ্যা", "হাঁ", "অবশ্যই"}, {"পাঠান", "পাঠিয়ে", "ঠিক"}),
    "pa": ({"ਹਾਂ", "ਜੀ", "ਜ਼ਰੂਰ"}, {"ਭੇਜੋ", "ਠੀਕ"}),
    "ta": ({"ஆமா", "ஆமாம்"}, {"சரி", "அனுப்புங்க", "அனுப்புங்கள்"}),
    "te": ({"అవును"}, {"సరే", "పంపండి"}),
    "kn": ({"ಹೌದು"}, {"ಸರಿ", "ಕಳುಹಿಸಿ"}),
    "ml": ({"അതെ"}, {"ശരി", "അയക്കൂ"}),
    "es": ({"sí", "si", "claro", "vale"}, {"envíelo", "envíalo", "adelante"}),
    "fr": ({"oui", "d'accord"}, {"envoyez", "allez-y"}),
    "de": ({"ja", "gerne", "klar", "einverstanden"}, {"schicken"}),
    "pt": ({"sim", "claro"}, {"envie", "mande", "pode"}),
    "ar": ({"نعم", "أيوه", "ايوه"}, {"حسنا", "أرسل", "ارسل"}),
}
_YES_PHRASES = ("go ahead", "do it", "of course", "sounds good", "that works", "all right", "please do",
                "please send", "yes please")
# A reply that asks something, puts the offer off, or wants to hear more first is
# not a yes, even with "okay" or "yes" in it: "Okay, first tell me about the
# product" is someone still deciding. It is asked again, and answered.
_QUESTION_WORDS = {"what", "how", "why", "which", "when", "where", "who", "whom", "whose", "kya", "kaise",
                   "kyun", "kyon", "kab", "kitna", "kitne", "kitni", "kaun", "kahan", "shu", "kem", "kay",
                   "क्या", "कैसे", "क्यों", "कब", "कितना", "कितने", "कौन", "कहाँ", "કેમ", "શું", "ક્યારે"}
_DEFER_WORDS = {"first", "pehle", "pahle", "before", "later", "baad", "wait", "hold", "ruko", "rukiye", "ruk",
                "think", "soch", "sochta", "sochti", "sochke", "maybe", "shayad", "perhaps", "tomorrow", "kal",
                "minute", "moment", "tell", "explain", "describe", "batao", "bataiye", "bataye", "samjhao",
                "samjhaiye", "पहले", "बाद", "रुको", "रुकिए", "सोच", "शायद", "कल", "बताओ", "बताइए", "समझाओ",
                "પહેલા", "પછી", "કાલે"}
_DEFER_PHRASES = ("let me", "not yet", "more about", "about the", "hang on", "one sec")


def consent_decision(text: str, language: Optional[str] = None) -> str:
    """"yes", "no" or "unclear" for a reply to the offer. Deliberately cautious.

    Any negation, or a request for a different channel or number, is a no. A
    question, a deferral ("first tell me...", "later", "let me think"), a request
    to explain, or a request to change language is unclear, whatever else was
    said. Only a plain yes is a yes. English and Hindi are always read;
    `language`, the one the offer was asked in, adds its own words for yes.
    """
    lowered = (text or "").lower().replace("’", "'")
    lowered = lowered.replace("why not?", " ")  # "Sure, why not?" agrees; its question mark asks nothing
    for phrase in _BENIGN:
        lowered = lowered.replace(phrase, " ")
    if any(phrase in lowered for phrase in _REDIRECT):
        return "no"
    words = {w.strip("'") for w in _WORD.findall(lowered)}
    if words & _NEGATIVE:
        return "no"
    if ("?" in lowered or words & (_QUESTION_WORDS | _DEFER_WORDS)
            or any(phrase in lowered for phrase in _DEFER_PHRASES) or language_switch.find_request(text)):
        return "unclear"
    strong, weak = _YES_BY_LANGUAGE.get((language or "en").split("-")[0].lower(), (set(), set()))
    if words & (_STRONG_YES | strong | _WEAK_YES | weak) or any(phrase in lowered for phrase in _YES_PHRASES):
        return "yes"
    return "unclear"


def may_offer(call: Call, tenant: Optional[Tenant], lead: Optional[Lead]) -> bool:
    """The prompt's quick version of can_offer, from what is already loaded.

    It runs on every turn of a live call, where each database round trip is time
    Twilio is counting, so it makes none; intercept_turn runs the full check
    (Do-Not-Call, an existing invite) only when the prospect asks for a person.
    """
    return bool(call.channel == "phone" and tenant and lead and lead.tenant_id == call.tenant_id
                and lead.status != "do_not_call" and not _markers(call)
                and not unavailable_reason(tenant) and recipient_for(call))


async def can_offer(db: AsyncSession, call: Call) -> bool:
    """Whether the agent may offer to text a booking link on this call, right now."""
    if call.channel != "phone" or not call.lead_id or _markers(call):
        return False
    tenant = await db.get(Tenant, call.tenant_id)
    if not tenant or unavailable_reason(tenant):
        return False
    phone = recipient_for(call)
    lead = await db.get(Lead, call.lead_id)
    if not phone or not lead or lead.tenant_id != call.tenant_id or lead.status == "do_not_call":
        return False
    if await on_dnc(db, call.tenant_id, phone) or await invite_for_call(db, call.id):
        return False
    if call.booking_invite_id:
        prior = await db.get(BookingInvite, call.booking_invite_id)
        if prior and prior.status == "booked":
            return False
    return True


async def intercept_turn(db: AsyncSession, call: Call, turn: dict[str, Any]) -> dict[str, Any]:
    """Turn the model's "handoff" into the offer question, when a link can be sent.

    The call stays open for the answer: nothing is sent and nobody is
    transferred until the prospect has actually said yes or no.
    """
    if turn.get("intent") != "handoff" or not await can_offer(db, call):
        return turn
    reply = offer_text(call.language, turn.get("reply") or "")
    return {**turn, "intent": "continue", "kind": "booking_offer", "callback_at": None, "meeting_at": None,
            "reply": reply, "language": spoken_in(call.language, reply)}


async def _model_turn(db: AsyncSession, call: Call, mode: str, deadline: Optional[float]) -> dict[str, Any]:
    from app.services.voice_agent import agent_turn, call_context

    ctx = await call_context(db, call)
    return await agent_turn(ctx, call.transcript or [], mode, deadline=deadline)


async def repeat_offer(db: AsyncSession, call: Call, deadline: Optional[float] = None) -> dict[str, Any]:
    """The prospect changed language while the offer was waiting for an answer.

    That answers nothing, so nothing is sent: the same question is asked again in
    the language now in use. No new offer marker is added, so this does not use
    up one of the MAX_OFFERS asks, and the offer stays open for a real yes or no.
    """
    base = (call.language or "en").split("-")[0].lower()
    if base == "en" or base in OFFER_BY_LANGUAGE:
        ack, _ = language_switch.line("ack", call.language)
        reply = f"{ack} {offer_text(call.language)}"
    else:
        reply = offer_text(call.language, (await _model_turn(db, call, "booking_unclear", deadline)).get("reply") or "")
    return {"reply": reply, "language": spoken_in(call.language, reply), "intent": "continue",
            "is_objection": False, "callback_at": None, "meeting_at": None}


async def consent_turn(db: AsyncSession, call: Call, speech: str, deadline: Optional[float] = None) -> dict[str, Any]:
    """The prospect answered the offer. Decide in code; let the model only phrase."""
    decision = consent_decision(speech, call.language)
    if decision == "yes":
        try:
            invite, sms = await request_link(db, call)
        except BookingUnavailable as exc:
            _mark(call, "booking_unavailable", f"The booking link could not be texted: {exc}")
            turn = await _model_turn(db, call, "booking_unavailable", deadline)
            return {**turn, "intent": turn["intent"] if turn["intent"] != "continue" else "handoff"}
        _mark(call, "booking_consent", f"Consent recorded: the prospect agreed to receive the booking link "
                                       f"by text at {mask(invite.phone)}.")
        sent = SENT_TEXT if _english(call.language) else await _model_turn(db, call, "booking_sent", deadline)
        reply, language = ((sent, call.language) if isinstance(sent, str)
                           else (sent["reply"], sent.get("language") or call.language))
        return {"reply": reply, "language": language, "intent": "handoff", "is_objection": False,
                "callback_at": None, "meeting_at": None, "booking_sent": True, "sms_ids": [sms.id] if sms else []}

    if decision == "unclear" and _markers(call).count("booking_offer") < MAX_OFFERS:
        turn = await _model_turn(db, call, "booking_unclear", deadline)
        reply = turn.get("reply") or ""
        language = turn.get("language") or call.language
        if _english(call.language) and "?" not in reply:
            reply, language = REASK_TEXT, call.language
        return {**turn, "reply": reply, "language": language, "intent": "continue", "kind": "booking_offer",
                "callback_at": None, "meeting_at": None}

    _mark(call, "booking_declined", "The prospect did not agree to a text, so nothing was sent."
          if decision == "no" else "No clear yes to the text after asking twice, so nothing was sent.")
    return await _model_turn(db, call, "booking_declined", deadline)


async def request_link(db: AsyncSession, call: Call, reason: str = "prospect_requested_human"
                       ) -> tuple[BookingInvite, Optional[SmsMessage]]:
    """Create this call's invite and queue its text, or return what already exists.

    Called only after consent. The caller commits, then starts the send.
    """
    tenant = await db.get(Tenant, call.tenant_id)
    lead = await db.get(Lead, call.lead_id) if call.lead_id else None
    if not tenant or not lead or lead.tenant_id != call.tenant_id:
        raise BookingUnavailable("there is no lead on this call")
    why = unavailable_reason(tenant)
    if why:
        raise BookingUnavailable(why)
    phone = recipient_for(call)
    if not phone:
        raise BookingUnavailable("there is no phone number to text")
    if lead.status == "do_not_call" or await on_dnc(db, tenant.id, phone):
        raise BookingUnavailable("the number is on the Do-Not-Call list")

    existing = await invite_for_call(db, call.id)
    if existing:  # the same decision again: a retried webhook
        return existing, await _first_sms(db, existing)

    now = utcnow()
    if call.booking_invite_id:
        # A follow-up call re-sends the link it is following up, rather than
        # starting a second invite with its own follow-up schedule.
        prior = await db.get(BookingInvite, call.booking_invite_id)
        if prior and prior.tenant_id == tenant.id and prior.status in OPEN_STATUSES and now < prior.expires_at:
            prior.consent_recorded_at = now
            sms = await sms_outbox.queue(db, tenant_id=tenant.id, recipient=prior.phone, body=sms_body(lead, prior),
                                         idempotency_key=f"invite:{prior.id}:call:{call.id}", purpose="resend",
                                         invite_id=prior.id, lead_id=lead.id)
            audit(db, "booking.link_resent", tenant_id=tenant.id, target_type="lead", target_id=lead.id,
                  detail={"inviteId": prior.id, "callId": call.id})
            return prior, sms

    invite = BookingInvite(
        tenant_id=tenant.id, lead_id=lead.id, campaign_id=call.campaign_id, source_call_id=call.id,
        token=new_token(), phone=phone, reason=reason, status="waiting", consent_recorded_at=now,
        expires_at=now + timedelta(days=max(1, settings.booking_link_expiry_days)),
        # Set by schedule_followup once the gateway confirms the text left.
        next_followup_at=None,
    )
    try:
        async with db.begin_nested():
            db.add(invite)
    except IntegrityError:
        # A concurrent retry of the same webhook created it first.
        raced = await invite_for_call(db, call.id)
        if not raced:
            raise
        return raced, await _first_sms(db, raced)

    sms = await sms_outbox.queue(db, tenant_id=tenant.id, recipient=phone, body=sms_body(lead, invite),
                                 idempotency_key=f"invite:{invite.id}:initial", purpose="booking_link",
                                 invite_id=invite.id, lead_id=lead.id)
    who = lead.prospect_name or lead.company_name or "A prospect"
    audit(db, "booking.link_requested", tenant_id=tenant.id, target_type="lead", target_id=lead.id,
          detail={"inviteId": invite.id, "callId": call.id, "reason": reason})
    notify(db, tenant.id, "booking.link_sent", f"{who} asked to speak with your team",
           "They agreed to a text with your booking link. The AI is sending it now.", f"/leads/{lead.id}")
    return invite, sms


async def _first_sms(db: AsyncSession, invite: BookingInvite) -> Optional[SmsMessage]:
    return (await db.execute(select(SmsMessage).where(
        SmsMessage.booking_invite_id == invite.id, SmsMessage.direction == "outbound")
        .order_by(SmsMessage.created_at))).scalars().first()


async def latest_text(db: AsyncSession, invite: BookingInvite) -> Optional[SmsMessage]:
    """The most recent text we sent for this invite (replies are not counted)."""
    return (await db.execute(select(SmsMessage).where(
        SmsMessage.booking_invite_id == invite.id, SmsMessage.direction == "outbound")
        .order_by(SmsMessage.created_at.desc()))).scalars().first()


async def schedule_followup(db: AsyncSession, invite: BookingInvite) -> bool:
    """Start the follow-up clock from the moment the text was confirmed sent.

    Called when a text for this invite first reaches `sent`. A text that is
    still queued, failed, or never heard of again starts nothing.
    """
    if (invite.status not in OPEN_STATUSES or invite.stopped_at or invite.next_followup_at
            or not invite.sent_at or followups_off_reason()):
        return False
    tenant = await db.get(Tenant, invite.tenant_id)
    if not tenant:
        return False
    config = config_for(tenant)
    if invite.followup_count >= config.max_followups:
        return False
    invite.next_followup_at = invite.sent_at + timedelta(minutes=max(1, config.followup_minutes))
    return True


async def followup_context(db: AsyncSession, call: Call) -> str:
    """What the agent must know when it rings back about an unused booking link."""
    if not call.booking_invite_id:
        return ""
    invite = await db.get(BookingInvite, call.booking_invite_id)
    if not invite or invite.tenant_id != call.tenant_id:
        return ""
    sms = await latest_text(db, invite)
    delivery = {
        "delivered": "The text was delivered.",
        "sent": "The text was sent.",
        "failed": "The text could not be sent, so do not say they received it.",
    }.get(sms.status if sms else "", "The text may not have arrived yet, so do not insist that they received it.")
    opened = ("They opened the link but did not choose a time." if invite.first_opened_at
              else "They have not opened the link.")
    when = invite.consent_recorded_at.strftime("%A %d %B")
    return (f"This is a follow-up call, not a cold call. On {when}, on an earlier call, the prospect asked to "
            f"speak with a person and agreed to receive a text message with a link to choose a time with our "
            f"team. {delivery} {opened} They have not booked a time yet.\n"
            "Open by reminding them of that in one sentence and asking whether they would like help choosing a "
            "time, or have questions first. Do not re-introduce the company from scratch. If they want the link "
            "sent again, treat that as asking to speak with a person.")


# ───────────────────────────── Booking state ─────────────────────────────


def mark_booked(db: AsyncSession, invite: BookingInvite, booking: calendly.Booking, lead: Optional[Lead]) -> bool:
    """Record a booking Calendly confirmed. Idempotent; booked is final."""
    if invite.status == "booked":
        return False
    invite.status = "booked"
    invite.booked_at = utcnow()
    invite.calendly_event_uri = booking.event_uri
    invite.calendly_invitee_uri = booking.invitee_uri
    invite.meeting_start_at = booking.start_at
    invite.match_method = booking.match_method
    invite.next_followup_at = invite.followup_lease_until = None
    invite.error = ""
    who = (lead.prospect_name or lead.company_name) if lead else None
    when = booking.start_at.strftime("%d %b %Y, %H:%M UTC") if booking.start_at else "the time they chose"
    notify(db, invite.tenant_id, "booking.booked", f"{who or 'A prospect'} booked a meeting",
           f"Confirmed in Calendly for {when}.", f"/leads/{invite.lead_id}")
    audit(db, "booking.booked", tenant_id=invite.tenant_id, target_type="lead", target_id=invite.lead_id,
          detail={"inviteId": invite.id, "matchMethod": booking.match_method, "event": booking.event_uri})
    return True


def stop(invite: BookingInvite, reason: str) -> bool:
    """End the automation for this invite. The page still works if they book anyway."""
    if invite.status in ("booked", "stopped", "expired"):
        return False
    invite.status = "stopped"
    invite.stopped_at = utcnow()
    invite.stop_reason = reason
    invite.next_followup_at = invite.followup_lease_until = None
    return True


async def stop_open_invites_for_lead(db: AsyncSession, tenant_id: str, lead_id: str, reason: str) -> int:
    invites = (await db.execute(select(BookingInvite).where(
        BookingInvite.tenant_id == tenant_id, BookingInvite.lead_id == lead_id,
        BookingInvite.status.in_(OPEN_STATUSES)))).scalars().all()
    return sum(1 for invite in invites if stop(invite, reason))


_STOP_WORDS = {"stop", "stopall", "unsubscribe", "cancel", "end", "quit", "optout"}


def is_stop(text: str) -> bool:
    words = re.findall(r"[a-z]+", (text or "").lower())
    return bool(words) and (words[0] in _STOP_WORDS or words[:2] == ["opt", "out"])


def same_number(a: Optional[str], b: Optional[str]) -> bool:
    """Whether two numbers are one phone. The gateway may report a sender without
    its country code ("9800000001" for "+919800000001"), so the last ten digits
    decide — never fewer than eight."""
    da, db_ = phone_digits(a), phone_digits(b)
    n = min(len(da), len(db_), 10)
    return n >= 8 and da[-n:] == db_[-n:]


async def apply_inbound_sms(db: AsyncSession, sender: str, text: str, message_id: str = "",
                            skip_tenants: Optional[set[str]] = None) -> int:
    """A text the gateway phone received. Record it; STOP opts the number out.

    Matched to every workspace that texted this number a booking link in the
    last 90 days; a reply from anyone else is not stored. Idempotent: the phone
    retries its webhook, and a repeat changes nothing. Returns how many
    workspaces the number was newly opted out of. The caller commits.

    `skip_tenants` are workspaces where the text answers a missed-call follow-up
    instead (services/followup.py took it); a STOP is still honoured there.
    """
    if len(phone_digits(sender)) < 8:
        return 0
    recent = (await db.execute(select(BookingInvite).where(
        BookingInvite.created_at >= utcnow() - timedelta(days=90))
        .order_by(BookingInvite.created_at.desc()))).scalars().all()
    by_tenant: dict[str, list[BookingInvite]] = {}
    for invite in recent:
        if same_number(invite.phone, sender):
            by_tenant.setdefault(invite.tenant_id, []).append(invite)
    stop_requested = is_stop(text)
    digest = hashlib.sha256(f"{phone_digits(sender)}|{text}".encode()).hexdigest()[:24]
    key = f"in:{message_id}" if message_id else f"in:{digest}"
    opted_out = 0
    for tenant_id, invites in by_tenant.items():
        if skip_tenants and tenant_id in skip_tenants and not stop_requested:
            continue
        latest = invites[0]
        reply = SmsMessage(tenant_id=tenant_id, booking_invite_id=latest.id, lead_id=latest.lead_id,
                           direction="inbound", purpose="reply", provider="smsgate",
                           provider_message_id=(message_id or None), recipient=latest.phone,
                           body=(text or "")[:1000], status="received", idempotency_key=key[:120])
        try:
            async with db.begin_nested():
                db.add(reply)
            first_time = True
        except IntegrityError:
            first_time = False  # the phone retried its webhook
        if not stop_requested:
            if first_time:
                notify(db, tenant_id, "booking.reply", "A prospect replied to the booking text",
                       (text or "").strip()[:140], f"/leads/{latest.lead_id}")
            continue
        changed = sum(1 for invite in invites if stop(invite, "opted_out"))
        if not await on_dnc(db, tenant_id, latest.phone):
            db.add(DoNotCall(tenant_id=tenant_id, phone=latest.phone, reason="Replied STOP to the booking text"))
            changed += 1
        for lead_id in {invite.lead_id for invite in invites}:
            lead = await db.get(Lead, lead_id)
            if lead and lead.tenant_id == tenant_id and lead.status != "do_not_call":
                lead.status = "do_not_call"
                changed += 1
        if changed:
            opted_out += 1
            audit(db, "booking.opted_out", tenant_id=tenant_id, target_type="lead", target_id=latest.lead_id,
                  detail={"inviteId": latest.id})
            notify(db, tenant_id, "booking.opted_out", "A prospect replied STOP",
                   "They will not be texted or called again.", f"/leads/{latest.lead_id}")
    return opted_out


# ───────────────────────────── Follow-up call ─────────────────────────────


async def _claim(now) -> list[str]:
    """Take a lease on each due invite. The UPDATE, not the read, picks the winner."""
    async with SessionLocal() as db:
        due = (await db.execute(select(BookingInvite.id).where(
            BookingInvite.status.in_(OPEN_STATUSES),
            BookingInvite.next_followup_at.is_not(None),
            BookingInvite.next_followup_at <= now,
            or_(BookingInvite.followup_lease_until.is_(None), BookingInvite.followup_lease_until <= now),
        ).order_by(BookingInvite.next_followup_at).limit(FOLLOWUP_BATCH))).scalars().all()
        # End the read before writing: a read held open while another instance
        # takes its lease is how two SQLite writers deadlock each other.
        await db.commit()
        claimed = []
        for invite_id in due:
            result = await db.execute(update(BookingInvite).where(
                BookingInvite.id == invite_id,
                BookingInvite.status.in_(OPEN_STATUSES),
                BookingInvite.next_followup_at.is_not(None),
                BookingInvite.next_followup_at <= now,
                or_(BookingInvite.followup_lease_until.is_(None), BookingInvite.followup_lease_until <= now),
            ).values(followup_lease_until=now + timedelta(seconds=FOLLOWUP_LEASE_SECONDS)))
            await db.commit()
            if result.rowcount:
                claimed.append(invite_id)
    return claimed


async def followup_tick() -> int:
    """Place the follow-up calls that are due. Returns how many were dialled."""
    placed = 0
    for invite_id in await _claim(utcnow()):
        try:
            placed += await _follow_up(invite_id)
        except Exception:
            # The lease expires on its own and the next tick looks again.
            logger.exception("Booking follow-up failed for invite %s", invite_id)
    return placed


async def _in_flight(db: AsyncSession, tenant_id: str) -> int:
    return (await db.execute(select(func.count(Call.id)).where(
        Call.tenant_id == tenant_id, Call.channel == "phone",
        Call.status.in_(("queued", "ringing", "in_progress"))))).scalar_one()


async def _permanent_block(db: AsyncSession, invite: BookingInvite, lead: Optional[Lead]) -> Optional[str]:
    """A reason never to call about this invite again, or None."""
    if invite.stopped_at or invite.status not in OPEN_STATUSES:
        return invite.stop_reason or invite.status
    if not lead or lead.tenant_id != invite.tenant_id or not lead.phone:
        return "no_lead"
    if lead.status == "do_not_call":
        return "do_not_call"
    if lead.status == "not_interested":
        return "not_interested"
    if await on_dnc(db, invite.tenant_id, lead.phone) or await on_dnc(db, invite.tenant_id, invite.phone):
        return "do_not_call"
    return None


async def _temporary_block(db: AsyncSession, tenant: Tenant) -> Optional[str]:
    """A reason the call cannot be placed right now, though it may later."""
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


def _parse_time(value) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")) if value else None
    except ValueError:
        return None


async def _gateway_silence(now: datetime) -> Optional[str]:
    """Why the gateway phone cannot be trusted to have passed on every reply, or None."""
    try:
        phones = await sms_gateway.devices()
    except SmsGatewayError as exc:
        return f"could not check the SMS gateway phone, so a STOP reply may not have reached us. {exc}"
    phone = next((p for p in phones if p.get("id") == settings.smsgate_device_id), None)
    if not phone:
        return "the pinned SMS gateway phone (SMSGATE_DEVICE_ID) is not registered with SMSGate."
    seen = _parse_time(phone.get("lastSeen"))
    if not seen or now - seen > timedelta(minutes=max(1, settings.smsgate_max_silence_minutes)):
        return (f"the SMS gateway phone was last seen {seen.isoformat() if seen else 'never'}, so a STOP "
                "reply may not have reached us.")
    return None


async def _follow_up(invite_id: str) -> int:
    async with SessionLocal() as db:
        invite = await db.get(BookingInvite, invite_id)
        if not invite:
            return 0
        now = utcnow()
        lease = invite.followup_lease_until

        def release(after: Optional[timedelta] = None, error: Optional[str] = None) -> None:
            invite.followup_lease_until = None
            if after is not None:
                invite.next_followup_at = now + after
            if error is not None:
                invite.error = error[:300]

        tenant = await db.get(Tenant, invite.tenant_id)
        lead = await db.get(Lead, invite.lead_id)
        config = config_for(tenant) if tenant else None
        if not tenant or not config:
            release()
            await db.commit()
            return 0
        off = followups_off_reason()
        if off:
            invite.next_followup_at = None
            release(error=off)
            await db.commit()
            return 0
        if now >= invite.expires_at and invite.status in OPEN_STATUSES:
            invite.status, invite.stop_reason, invite.stopped_at = "expired", "expired", now
            invite.next_followup_at = None
            release()
            await db.commit()
            return 0
        if invite.followup_count >= config.max_followups:
            invite.next_followup_at = None
            release()
            await db.commit()
            return 0
        blocked = await _permanent_block(db, invite, lead)
        if blocked:
            stop(invite, blocked if blocked in ("do_not_call", "not_interested", "opted_out") else "manual")
            release()
            await db.commit()
            return 0
        text = await latest_text(db, invite)
        if not text or text.status not in ("sent", "delivered"):
            # "We texted you a link" must be true. A text that failed, or was
            # never confirmed sent, is no reason to ring anyone.
            invite.next_followup_at = None
            release(error=("No follow-up call: the text was not sent, so the prospect has no link."
                           if text and text.status == "failed" else
                           "No follow-up call: the text was never confirmed as sent."))
            await db.commit()
            return 0
        waiting = ("Automatic calls are paused on this server (AUTOMATIC_CALLS_PAUSED)."
                   if settings.automatic_calls_paused else await _temporary_block(db, tenant))
        if waiting:
            release(BLOCKED_RETRY, f"Follow-up call waiting: {waiting}")
            await db.commit()
            return 0
        if invite.last_opened_at and now - invite.last_opened_at < RECENT_OPEN_GRACE:
            release(RECENT_OPEN_GRACE - (now - invite.last_opened_at))
            await db.commit()
            return 0

        campaign = await db.get(Campaign, invite.campaign_id) if invite.campaign_id else None
        if campaign and campaign.tenant_id != tenant.id:
            campaign = None
        tz = ((valid_tz(lead.timezone) if not campaign or campaign.respect_lead_timezone else None)
              or resolve_timezone(None, lead.country, lead.location, lead.phone)
              or (campaign.default_timezone if campaign else None) or "UTC")
        start, end = (campaign.window_start, campaign.window_end) if campaign else ("09:00", "18:00")
        if not within_window(now, tz, start, end):
            invite.next_followup_at = next_time_within_window(now, tz, start, end)
            release()
            await db.commit()
            return 0
        if settings.max_concurrent_calls_per_tenant - await _in_flight(db, tenant.id) <= 0:
            release(BUSY_RETRY)
            await db.commit()
            return 0

        # A STOP reply reaches us only when the gateway phone is online to send its
        # webhook. A phone that has gone quiet may be holding one.
        silent = await _gateway_silence(now)
        if silent:
            first_pause = invite.status != "paused"
            invite.status = "paused"
            release(PAUSED_RECHECK, f"Follow-up paused — {silent}")
            if first_pause:
                notify(db, tenant.id, "booking.paused", "Booking follow-up paused", silent, f"/leads/{lead.id}")
            await db.commit()
            return 0

        # Calendly is asked last, immediately before dialling. Not being able to
        # ask is not an answer: the follow-up pauses instead of calling someone
        # who may well have booked.
        try:
            booking = await calendly.find_booking(invite, config.event_url, lead.email)
        except (CalendlyError, ValueError) as exc:
            first_pause = invite.status != "paused"
            invite.status = "paused"
            release(PAUSED_RECHECK, f"Follow-up paused — could not check Calendly: {exc}")
            if first_pause:
                notify(db, tenant.id, "booking.paused", "Booking follow-up paused",
                       f"Calendly could not be checked, so the AI will not call "
                       f"{lead.prospect_name or lead.company_name or 'this prospect'} until it can. {exc}",
                       f"/leads/{lead.id}")
            await db.commit()
            return 0
        if booking:
            mark_booked(db, invite, booking, lead)
            await db.commit()
            return 0
        if invite.status == "paused":
            invite.status, invite.error = "waiting", ""  # Calendly answers again

        # The last look before a real phone rings. Commit what is known, then
        # read again in a fresh transaction, so a Stop or an opt-out committed
        # while Calendly was being asked is seen here.
        await db.commit()
        await db.refresh(invite)
        await db.refresh(lead)
        if (invite.status not in OPEN_STATUSES or invite.stopped_at
                or invite.followup_lease_until != lease
                or await _permanent_block(db, invite, lead)):
            await db.rollback()
            return 0
        if not await check_call_velocity(db, tenant.id):
            release(BLOCKED_RETRY, "Follow-up call waiting: call volume limit reached.")
            await db.commit()
            return 0

        from app.services import followup  # the follow-up service imports this module lazily too

        if await followup.call_in_progress(db, lead):
            release(BUSY_RETRY)  # never two calls to one person at once
            await db.commit()
            return 0
        source = await db.get(Call, invite.source_call_id)
        language = lead.preferred_language or (source.language if source else None) \
            or (campaign.language if campaign else None) or "en"
        try:
            call = await create_and_dial(db, tenant, lead, campaign, None, language)
        except TelephonyError as exc:
            release(BLOCKED_RETRY, f"Could not place the follow-up call: {exc}")
            notify(db, tenant.id, "booking.followup_failed", "Could not place a booking follow-up call",
                   str(exc), f"/leads/{lead.id}")
            await db.commit()
            return 0
        call.booking_invite_id = invite.id
        invite.followup_count += 1
        invite.last_followup_call_id = call.id
        invite.next_followup_at = (now + timedelta(minutes=max(1, config.followup_minutes))
                                   if invite.followup_count < config.max_followups else None)
        invite.error = ""
        invite.followup_lease_until = None
        audit(db, "booking.followup_call", tenant_id=tenant.id, target_type="lead", target_id=lead.id,
              detail={"inviteId": invite.id, "callId": call.id, "followup": invite.followup_count})
        notify(db, tenant.id, "booking.followup_call", "AI is calling again about the booking link",
               f"{lead.prospect_name or lead.company_name or 'The prospect'} has not booked a time yet.",
               f"/calls/{call.id}")
        await db.commit()
        return 1


# ───────────────────────────── For the UI ─────────────────────────────


async def resend(db: AsyncSession, invite: BookingInvite) -> SmsMessage:
    """Text the same link again, at a person's request. The caller commits."""
    if invite.status in ("booked", "stopped", "expired") or utcnow() >= invite.expires_at:
        raise BookingUnavailable("This booking link is no longer active.")
    tenant = await db.get(Tenant, invite.tenant_id)
    if not settings.sms_configured:
        raise BookingUnavailable("Text messages are not set up (SMSGATE_* settings).")
    lead = await db.get(Lead, invite.lead_id)
    if (lead and lead.status == "do_not_call") or await on_dnc(db, invite.tenant_id, invite.phone):
        raise BookingUnavailable("The number is on the Do-Not-Call list.")
    sent = (await db.execute(select(func.count(SmsMessage.id)).where(
        SmsMessage.booking_invite_id == invite.id, SmsMessage.purpose == "resend"))).scalar_one()
    if sent >= MAX_RESENDS:
        raise BookingUnavailable("This link has already been re-sent the maximum number of times.")
    assert tenant is not None
    return await sms_outbox.queue(db, tenant_id=tenant.id, recipient=invite.phone, body=sms_body(lead, invite),
                                  idempotency_key=f"invite:{invite.id}:resend:{sent + 1}", purpose="resend",
                                  invite_id=invite.id, lead_id=invite.lead_id)
