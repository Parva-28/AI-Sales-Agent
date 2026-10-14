"""
Live transfer to a person, in the middle of an AI call.

When a prospect asks to speak to someone, the agent puts them through to the
workspace's handoff number — but only when that person can actually take the
call. Ordinary code decides each step; the model only phrases what is said.

1. Availability. The person says whether they are taking transfers
   (`Tenant.handoff_available`) and, optionally, when (`Tenant.handoff_hours`).
   Outside that, the agent promises a call back instead of a transfer nobody
   will answer.
2. Screening. Their phone rings first and they hear who is waiting and why.
   Only pressing 1 connects the prospect. Without this, the person's own
   voicemail would "answer" the transfer and the prospect would be left
   talking to a recording.
3. Fallback. If nobody takes it, Twilio hands the call back to us (the <Dial>
   action) and the agent returns to arrange a call back. The prospect is never
   hung up on or left in silence.

One transfer is attempted per call, so a prospect is not put on hold again and
again for someone who is not there.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional
from zoneinfo import ZoneInfo

from app.config import settings
from app.models.db_models import Call, Lead, Tenant, utcnow
from app.services.timezones import parse_hhmm, valid_tz

# How long the person's phone rings before the agent takes the prospect back.
RING_SECONDS = 20
# How long the person has to press 1 once the briefing has been read to them.
ACCEPT_SECONDS = 8

# A call that ends while still "ringing" ended during the transfer: Twilio's status
# callback can arrive before the transfer's own result, so it is not guessed at.
RINGING = "ringing"
CONNECTED = "connected"
NOT_CONNECTED = ("declined", "not_answered", "busy", "failed")

REASONS = {
    "declined": "nobody pressed 1",
    "not_answered": "no answer",
    "busy": "the line was busy",
    "failed": "the number could not be reached",
}

_HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


@dataclass(frozen=True)
class Availability:
    available: bool
    # "" when available, else: no_number | switched_off | outside_hours
    reason: str = ""


def clean_hours(raw: Optional[dict[str, Any]]) -> Optional[dict[str, Any]]:
    """Validated transfer hours, or None for "any time". Raises ValueError with a readable message."""
    if not raw:
        return None
    start, end = str(raw.get("start") or ""), str(raw.get("end") or "")
    if not _HHMM.match(start) or not _HHMM.match(end):
        raise ValueError("Transfer hours must be times like 09:00 and 18:00.")
    if start == end:
        raise ValueError("Transfer hours must start and end at different times.")
    tz = valid_tz(str(raw.get("timezone") or "")) or settings.followup_timezone
    return {"start": start, "end": end, "timezone": tz, "weekdaysOnly": bool(raw.get("weekdaysOnly"))}


def _within(hours: dict[str, Any], now: datetime) -> bool:
    local = now.astimezone(ZoneInfo(valid_tz(hours.get("timezone")) or settings.followup_timezone))
    if hours.get("weekdaysOnly") and local.weekday() >= 5:
        return False
    start, end, moment = parse_hhmm(hours["start"]), parse_hhmm(hours["end"]), local.time()
    # A window such as 20:00–02:00 runs past midnight.
    return start <= moment < end if start < end else (moment >= start or moment < end)


def availability(tenant: Optional[Tenant], now: Optional[datetime] = None) -> Availability:
    """Whether the workspace's person can take a transfer at this moment, and if not, why."""
    if tenant is None or not tenant.handoff_number:
        return Availability(False, "no_number")
    if not tenant.handoff_available:
        return Availability(False, "switched_off")
    hours = tenant.handoff_hours
    if hours:
        try:
            if not _within(hours, now or utcnow()):
                return Availability(False, "outside_hours")
        except (KeyError, ValueError):
            pass  # unreadable hours are treated as "any time", as before hours existed
    return Availability(True)


def can_transfer(call: Call, tenant: Optional[Tenant], now: Optional[datetime] = None) -> bool:
    """A phone call, not yet transferred once, to a person who is available right now."""
    return bool(call.channel == "phone" and not call.transfer_status and availability(tenant, now).available)


def person(tenant: Optional[Tenant]) -> str:
    """Who the transfer goes to, as the workspace sees it on the call page."""
    if tenant and tenant.handoff_name:
        return tenant.handoff_name
    return (tenant.handoff_number if tenant else None) or "a person"


def _short(text: str, limit: int) -> str:
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    return cut[: cut.rfind(" ")] if " " in cut else cut


def briefing(lead: Optional[Lead]) -> str:
    """What the person hears before deciding to take the call: who, from where, and about what."""
    who = (lead.prospect_name if lead else None) or "A prospect"
    org = f" from {lead.company_name}" if lead and lead.company_name else ""
    topic = _short((lead.requirement_title or lead.requirement_text) if lead else "", 110)
    about = f", about {topic}" if topic else ""
    return (f"Live transfer from your KHOJ AI agent. {who}{org} is on the line{about}. "
            f"They asked to speak with a person. Press 1 to take the call now.")


def result_status(dial_status: str, bridged: Optional[str]) -> str:
    """Twilio's <Dial> result, in our words.

    `DialBridged` says whether the two were actually connected. "completed" alone
    is not enough: a person who answers and does not press 1, or a voicemail box
    that picks up, completes the dial without the prospect ever reaching anyone.
    """
    status = (dial_status or "").lower()
    if bridged is not None:
        if str(bridged).lower() == "true":
            return CONNECTED
    elif status in ("completed", "answered"):
        return CONNECTED  # older requests carry no DialBridged; "completed" then meant connected
    return {"busy": "busy", "no-answer": "not_answered", "failed": "failed",
            "canceled": "failed"}.get(status, "declined")


def settings_out(tenant: Tenant, now: Optional[datetime] = None) -> dict[str, Any]:
    state = availability(tenant, now)
    return {
        "number": tenant.handoff_number,
        "name": tenant.handoff_name,
        "available": bool(tenant.handoff_available),
        "hours": tenant.handoff_hours,
        "availableNow": state.available,
        "reason": state.reason or None,
    }
