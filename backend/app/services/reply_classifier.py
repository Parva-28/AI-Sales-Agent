"""
Reading a prospect's reply, and turning "call me Friday afternoon" into a time.

Two jobs, kept apart on purpose:

`classify` asks the model what the message means and validates the answer
against a fixed schema. Nothing downstream ever sees raw model output — an
unrecognised intent becomes UNCLEAR with zero confidence, which routes to a
human rather than acting on a guess.

`resolve_callback` turns the prospect's own words into an instant. The model is
deliberately not asked to do this: language models are unreliable at date
arithmetic, and a wrong answer here means phoning someone at the wrong hour. The
resolution is ordinary code, anchored to when the reply arrived and to the
prospect's timezone.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from zoneinfo import ZoneInfo

from app.services.gemini_service import ensure_str_list, gemini_service
from app.services.timezones import valid_tz

logger = logging.getLogger(__name__)

INTENTS = ("POSITIVE", "CALLBACK_TIME_PROVIDED", "INTERESTED_BUT_NO_TIME", "ASKING_QUESTION",
           "NEGATIVE", "UNSUBSCRIBE", "NEEDS_HUMAN", "OUT_OF_OFFICE", "WRONG_PERSON", "UNCLEAR")
SENTIMENTS = ("positive", "neutral", "negative")

# Intents that must stop all automated outreach immediately.
STOP_INTENTS = ("UNSUBSCRIBE",)
NEGATIVE_INTENTS = ("NEGATIVE", "UNSUBSCRIBE")
POSITIVE_INTENTS = ("POSITIVE", "CALLBACK_TIME_PROVIDED", "INTERESTED_BUT_NO_TIME")
HUMAN_INTENTS = ("NEEDS_HUMAN", "WRONG_PERSON")

# Phrases that settle the matter without the model. A person who writes "remove
# me from your list" has opted out whatever a classifier scores it, so this runs
# first and its verdict is final.
_UNSUBSCRIBE_RE = re.compile(
    r"\b(unsubscribe|remove me|take me off|opt[\s-]?out|stop (emailing|contacting|messaging)"
    r"|do not (contact|email|call)|don'?t (contact|email|call) me"
    r"|no further (contact|emails?)|delete my (data|details|information))\b", re.I)

WEEKDAYS = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
            "friday": 4, "saturday": 5, "sunday": 6}
# Vague parts of the day, mapped to a defensible hour inside business hours.
DAYPARTS = {"morning": 10, "afternoon": 15, "evening": 17, "lunch": 13,
            "after lunch": 14, "midday": 12, "noon": 12, "eod": 16, "end of day": 16}


class Classification:
    """A validated reading of one reply."""

    __slots__ = ("intent", "sentiment", "confidence", "interested", "callback_requested",
                 "callback_text", "timezone", "requires_human", "is_auto_reply", "return_date",
                 "questions", "summary", "raw")

    def __init__(self, **kw: Any) -> None:
        for name in self.__slots__:
            setattr(self, name, kw.get(name))

    def as_dict(self) -> dict[str, Any]:
        return {name: getattr(self, name) for name in self.__slots__}


def _coerce(raw: dict[str, Any]) -> Classification:
    """Force model output into the schema. Anything unrecognised becomes UNCLEAR."""
    intent = str(raw.get("intent") or "").strip().upper()
    if intent not in INTENTS:
        logger.warning("Reply classifier returned an unknown intent %r", intent)
        intent = "UNCLEAR"

    try:
        confidence = float(raw.get("confidence", 0) or 0)
    except (TypeError, ValueError):
        confidence = 0.0
    confidence = min(1.0, max(0.0, confidence))
    if intent == "UNCLEAR" and str(raw.get("intent") or "").strip().upper() not in INTENTS:
        confidence = 0.0  # we did not understand the answer, so claim no certainty

    sentiment = str(raw.get("sentiment") or "neutral").strip().lower()
    if sentiment not in SENTIMENTS:
        sentiment = "neutral"

    questions = raw.get("questions")
    questions = ensure_str_list(questions) if questions else []

    return Classification(
        intent=intent,
        sentiment=sentiment,
        confidence=confidence,
        interested=bool(raw.get("interested")) and intent in POSITIVE_INTENTS,
        callback_requested=bool(raw.get("callback_requested")) and intent == "CALLBACK_TIME_PROVIDED",
        callback_text=str(raw.get("callback_datetime") or "").strip()[:200],
        timezone=valid_tz(str(raw.get("timezone") or "").strip()) or "",
        requires_human=bool(raw.get("requires_human")) or intent in HUMAN_INTENTS,
        is_auto_reply=bool(raw.get("is_auto_reply")) or intent == "OUT_OF_OFFICE",
        return_date=str(raw.get("return_date") or "").strip()[:60],
        questions=questions[:6],
        summary=str(raw.get("summary") or "").strip()[:600],
        raw=raw,
    )


def _deterministic_override(body: str, subject: str) -> Optional[Classification]:
    """Opt-out wording is honoured without asking the model.

    A misread here is the one failure that keeps emailing someone who told us to
    stop, so the plain-text check wins and records full confidence.
    """
    if _UNSUBSCRIBE_RE.search(f"{subject}\n{body}"):
        return Classification(
            intent="UNSUBSCRIBE", sentiment="negative", confidence=1.0, interested=False,
            callback_requested=False, callback_text="", timezone="", requires_human=False,
            is_auto_reply=False, return_date="", questions=[],
            summary="The prospect asked not to be contacted again.",
            raw={"source": "deterministic_unsubscribe"})
    return None


async def classify(*, reply_body: str, reply_subject: str, from_email: str,
                   sent_subject: str, sent_body: str, company_name: str,
                   received_at: datetime, tz: str, auto_reply_hint: bool = False) -> Classification:
    """Read one reply. Never raises — a failure classifies as UNCLEAR."""
    override = _deterministic_override(reply_body, reply_subject)
    if override:
        return override

    prompt = gemini_service.load_prompt("reply_classification_prompt.txt").format(
        company_name=company_name,
        sent_subject=sent_subject[:200],
        sent_body=sent_body[:2000],
        from_email=from_email,
        reply_subject=reply_subject[:200],
        reply_body=reply_body[:4000],
        received_at=received_at.isoformat(timespec="minutes"),
        timezone=tz or "UTC",
    )
    try:
        raw = await gemini_service.generate_object(prompt)
    except Exception:
        logger.exception("Reply classification failed for %s", from_email)
        return Classification(intent="UNCLEAR", sentiment="neutral", confidence=0.0, interested=False,
                              callback_requested=False, callback_text="", timezone="",
                              requires_human=True, is_auto_reply=auto_reply_hint, return_date="",
                              questions=[], summary="The reply could not be analysed automatically.",
                              raw={"error": "classification_failed"})
    result = _coerce(raw)
    # The header check is evidence the model does not have; trust it.
    if auto_reply_hint and result.intent not in ("UNSUBSCRIBE",):
        result.is_auto_reply = True
        if result.intent in POSITIVE_INTENTS:
            result.intent = "OUT_OF_OFFICE"
            result.interested = False
            result.callback_requested = False
    return result


# ── Turning the prospect's words into a time ─────────────────────────────────


def _apply_daypart(text: str) -> Optional[int]:
    for phrase, hour in sorted(DAYPARTS.items(), key=lambda kv: -len(kv[0])):
        if phrase in text:
            return hour
    return None


def _explicit_time(text: str) -> Optional[tuple[int, int]]:
    """Pull an hour out of "3 pm", "15:30", "at 11"."""
    match = re.search(r"\b(\d{1,2})[:.](\d{2})\s*(am|pm)?\b", text)
    if match:
        hour, minute = int(match.group(1)), int(match.group(2))
        meridiem = match.group(3)
        if meridiem == "pm" and hour < 12:
            hour += 12
        elif meridiem == "am" and hour == 12:
            hour = 0
        return (hour, minute) if 0 <= hour <= 23 and 0 <= minute <= 59 else None
    match = re.search(r"\b(\d{1,2})\s*(am|pm)\b", text)
    if match:
        hour = int(match.group(1))
        if match.group(2) == "pm" and hour < 12:
            hour += 12
        elif match.group(2) == "am" and hour == 12:
            hour = 0
        return (hour, 0) if 0 <= hour <= 23 else None
    # A bare "call me at 4" — assume working hours, so 4 means the afternoon.
    match = re.search(r"\bat\s+(\d{1,2})\b", text)
    if match:
        hour = int(match.group(1))
        if 1 <= hour <= 7:
            hour += 12
        return (hour, 0) if 0 <= hour <= 23 else None
    return None


def resolve_callback(text: str, *, received_at: datetime, tz: str) -> Optional[datetime]:
    """Resolve "tomorrow at 3" against when the reply arrived, in the prospect's zone.

    Returns UTC, or None when the words do not pin down a day. Returning None is
    the right answer far more often than a guess: the workflow then asks the
    prospect for a time instead of calling at one they never agreed to.
    """
    if not text:
        return None
    zone = ZoneInfo(valid_tz(tz) or "UTC")
    local_now = received_at.astimezone(zone)
    lowered = " ".join(text.lower().split())

    # "in 30 minutes", "after 2 hours", or the bare "5 minutes" the model hands back
    # for "call me in 5 min": counted from the reply itself.
    relative = (re.search(r"\b(?:in|after|within)\s+(half an|an?|\d{1,3})\s*(minutes?|mins?|hours?|hrs?)\b", lowered)
                or re.fullmatch(r"(half an|an?|\d{1,3})\s*(minutes?|mins?|hours?|hrs?)(?:\s+(?:from now|later))?",
                                lowered))
    if relative:
        amount = {"half an": 0.5, "a": 1, "an": 1}.get(relative.group(1)) or int(relative.group(1))
        minutes = amount * (60 if relative.group(2).startswith("h") else 1)
        if 0 < minutes <= 7 * 24 * 60:
            return (received_at + timedelta(minutes=minutes)).astimezone(timezone.utc)

    day: Optional[datetime] = None
    if "day after tomorrow" in lowered:
        day = local_now + timedelta(days=2)
    elif "tomorrow" in lowered:
        day = local_now + timedelta(days=1)
    elif "today" in lowered or "this afternoon" in lowered or "this evening" in lowered:
        day = local_now
    else:
        for name, index in WEEKDAYS.items():
            if name in lowered:
                ahead = (index - local_now.weekday()) % 7
                if ahead == 0:
                    ahead = 7  # "Monday" said on a Monday means the one coming
                # "next Friday" is read as the coming Friday. People mean both
                # things by it, and calling a week late is the worse mistake.
                day = local_now + timedelta(days=ahead)
                break
    if day is None:
        # An explicit calendar date, "on the 24th" or "24/09".
        match = re.search(r"\b(\d{1,2})[/-](\d{1,2})\b", lowered)
        if match:
            first, second = int(match.group(1)), int(match.group(2))
            # Ambiguous by design worldwide; treat >12 as the day and prefer D/M.
            dayval, monthval = (first, second) if first > 12 or second <= 12 else (second, first)
            try:
                candidate = local_now.replace(month=monthval, day=dayval)
                if candidate.date() < local_now.date():
                    candidate = candidate.replace(year=candidate.year + 1)
                day = candidate
            except ValueError:
                day = None

    clock = _explicit_time(lowered)
    hour_from_part = _apply_daypart(lowered)
    if day is None:
        # A time with no day at all ("at 4") means the next time that hour comes.
        if clock is None and hour_from_part is None:
            return None
        day = local_now
        hour, minute = clock if clock else (hour_from_part or 10, 0)
        candidate = day.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if candidate <= local_now:
            candidate += timedelta(days=1)
        return candidate.astimezone(timezone.utc)

    hour, minute = clock if clock else ((hour_from_part, 0) if hour_from_part else (10, 0))
    resolved = day.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if resolved <= local_now:
        return None  # a time already past is not a time they asked for
    return resolved.astimezone(timezone.utc)
