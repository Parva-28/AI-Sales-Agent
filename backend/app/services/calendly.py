"""
Calendly read API: is this prospect really booked?

Only read endpoints are used — current user, event types, scheduled events and
their invitees — so a free Calendly plan works; webhooks (a paid feature) are
not needed. The browser tells us when the embed reports a booking, and this
module decides whether that is true.

Three rules hold everywhere:

* A URI from a browser is never fetched until it matches the exact shape of a
  Calendly API resource on the configured host. The access token is only ever
  sent to that host.
* An error is never an answer. A failed request raises `CalendlyError`; it is
  never read as "not booked", because acting on that would call someone who
  may have booked.
* A booking belongs to an invite through the invite's own token, carried as
  `utm_content`. An email or phone match is accepted only when the booking
  carries no token at all, was made after the invite, is for the right event
  type, and is the only such booking.
"""

from __future__ import annotations

import hmac
import logging
import re
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Optional
from urllib.parse import quote, urlencode, urlparse

import httpx

from app.config import settings
from app.services.phones import phone_digits

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 10
CACHE_SECONDS = 600
MAX_EVENT_PAGES = 5
# A booking made a moment before the invite row was written is impossible for a
# token match, but clocks differ; this is the only slack allowed.
CLOCK_SLACK = timedelta(minutes=2)

_UUID = r"[A-Za-z0-9-]{8,64}"
SCHEDULING_URL_RE = re.compile(r"^https://calendly\.com/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")

_cache: dict[str, tuple[float, Any]] = {}


class CalendlyError(Exception):
    """Calendly could not answer. `kind` is auth | not_found | invalid | unavailable."""

    def __init__(self, message: str, kind: str = "unavailable"):
        super().__init__(message)
        self.kind = kind


@dataclass
class Booking:
    event_uri: str
    invitee_uri: str
    start_at: Optional[datetime]
    match_method: str  # token | email | phone


def configured() -> bool:
    return settings.calendly_configured


def _api_base() -> str:
    base = settings.calendly_api_base.rstrip("/")
    parsed = urlparse(base)
    if parsed.scheme != "https" or not parsed.netloc or parsed.path not in ("", "/"):
        raise CalendlyError("CALENDLY_API_BASE must be an https origin such as https://api.calendly.com",
                            "invalid")
    return base


def normalize_scheduling_url(url: str) -> str:
    """The canonical form of an event type's booking link, or ValueError.

    Query strings and fragments are dropped: the link is compared, and it is
    later rebuilt with our own parameters.
    """
    parsed = urlparse((url or "").strip())
    cleaned = f"{parsed.scheme}://{parsed.netloc.lower()}{parsed.path.rstrip('/')}"
    if not SCHEDULING_URL_RE.match(cleaned):
        raise ValueError("Use the event's Calendly link, e.g. https://calendly.com/your-name/30min")
    return cleaned


def event_uuid(uri: str) -> str:
    """The uuid in a scheduled-event URI, or ValueError for anything else."""
    match = re.fullmatch(rf"{re.escape(_api_base())}/scheduled_events/({_UUID})", uri or "")
    if not match:
        raise ValueError("Not a Calendly scheduled event URI")
    return match.group(1)


def invitee_uuids(uri: str) -> tuple[str, str]:
    """(event uuid, invitee uuid) in an invitee URI, or ValueError."""
    match = re.fullmatch(rf"{re.escape(_api_base())}/scheduled_events/({_UUID})/invitees/({_UUID})", uri or "")
    if not match:
        raise ValueError("Not a Calendly invitee URI")
    return match.group(1), match.group(2)


def booking_page_url(scheduling_url: str, token: str, first_name: str = "") -> str:
    """The Calendly link the booking page embeds: our token rides along as utm_content."""
    params = {"hide_gdpr_banner": "1", "utm_source": "khoj", "utm_medium": "sms",
              "utm_campaign": "booking", "utm_content": token}
    if first_name:
        params["name"] = first_name
    return f"{normalize_scheduling_url(scheduling_url)}?{urlencode(params, quote_via=quote)}"


def _parse_time(value: Any) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


async def _get(url: str, params: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    if not configured():
        raise CalendlyError("Calendly is not connected (CALENDLY_TOKEN).", "invalid")
    base = _api_base()
    if not url.startswith(base + "/"):
        # Nothing but the configured API host ever sees the token.
        raise CalendlyError("Refusing to send the Calendly token to another host.", "invalid")
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
            response = await client.get(url, params=params,
                                        headers={"Authorization": f"Bearer {settings.calendly_token}"})
    except httpx.HTTPError as exc:
        raise CalendlyError(f"Could not reach Calendly ({type(exc).__name__}).") from exc
    if response.status_code in (401, 403):
        raise CalendlyError("Calendly rejected the access token (CALENDLY_TOKEN).", "auth")
    if response.status_code == 404:
        raise CalendlyError("Calendly has no such record.", "not_found")
    if response.status_code != 200:
        raise CalendlyError(f"Calendly answered {response.status_code}.")
    try:
        data = response.json()
    except ValueError as exc:
        raise CalendlyError("Calendly sent a response that is not JSON.") from exc
    if not isinstance(data, dict):
        raise CalendlyError("Calendly sent an unexpected response.")
    return data


async def _cached(key: str, load):
    hit = _cache.get(key)
    if hit and time.monotonic() - hit[0] < CACHE_SECONDS:
        return hit[1]
    value = await load()
    _cache[key] = (time.monotonic(), value)
    return value


def clear_cache() -> None:
    _cache.clear()


async def current_user() -> dict[str, Any]:
    async def load():
        resource = (await _get(f"{_api_base()}/users/me")).get("resource") or {}
        if not resource.get("uri"):
            raise CalendlyError("Calendly did not say who the token belongs to.")
        return resource
    return await _cached("user", load)


async def event_type_uri(scheduling_url: str) -> str:
    """The API URI of the event type behind a booking link, if the token's account owns it."""
    wanted = normalize_scheduling_url(scheduling_url)

    async def load():
        user = await current_user()
        url, params = f"{_api_base()}/event_types", {"user": user["uri"], "count": 100}
        for _ in range(MAX_EVENT_PAGES):
            data = await _get(url, params)
            for item in data.get("collection") or []:
                try:
                    if normalize_scheduling_url(item.get("scheduling_url") or "") == wanted and item.get("uri"):
                        return str(item["uri"])
                except ValueError:
                    continue
            next_page = (data.get("pagination") or {}).get("next_page")
            if not next_page:
                break
            url, params = str(next_page), None
        raise CalendlyError("That event is not one of the connected Calendly account's event types.", "invalid")
    return await _cached(f"event_type:{wanted}", load)


async def meeting_details(event_uri: str, invitee_uri: Optional[str]) -> dict[str, Any]:
    """What the Meetings page shows for a booked meeting, read live from Calendly.

    The meeting link and end time are Calendly's, so they are read rather than
    copied: a rescheduled or cancelled meeting then shows as such. Cached briefly.
    Raises ValueError for a malformed URI and CalendlyError when Calendly cannot answer.
    """
    event_uuid(event_uri)
    if invitee_uri:
        invitee_uuids(invitee_uri)

    async def load():
        event = (await _get(event_uri)).get("resource") or {}
        invitee = ((await _get(invitee_uri)).get("resource") or {}) if invitee_uri else {}
        location = event.get("location") or {}
        where = str(location.get("location") or "")
        return {
            "name": event.get("name") or "",
            "status": event.get("status") or "",
            "inviteeStatus": invitee.get("status") or "",
            "startAt": event.get("start_time"),
            "endAt": event.get("end_time"),
            "joinUrl": location.get("join_url") or (where if where.startswith("https://") else None),
            "inviteeEmail": invitee.get("email"),
        }
    return await _cached(f"meeting:{event_uri}", load)


def match(invite, invitee: dict[str, Any], event: dict[str, Any], expected_type_uri: str,
          lead_email: Optional[str], *, allow_secondary: bool = True) -> Optional[Booking]:
    """Whether this Calendly booking belongs to this invite. Pure: no I/O."""
    if not invitee or not event or invitee.get("event") != event.get("uri"):
        return None
    if event.get("event_type") != expected_type_uri:
        return None
    if invitee.get("status") != "active" or event.get("status") != "active":
        return None
    created = _parse_time(invitee.get("created_at"))
    if not created or created < invite.created_at - CLOCK_SLACK:
        return None  # booked before we ever sent the link

    token = str((invitee.get("tracking") or {}).get("utm_content") or "")
    method = None
    if token:
        if not hmac.compare_digest(token.encode(), (invite.token or "").encode()):
            return None  # carries another invite's token
        method = "token"
    elif allow_secondary:
        email = (invitee.get("email") or "").strip().lower()
        if lead_email and email and email == lead_email.strip().lower():
            method = "email"
        elif invite.phone and phone_digits(invitee.get("text_reminder_number")) == phone_digits(invite.phone):
            method = "phone"
    if not method:
        return None
    return Booking(event_uri=str(event["uri"]), invitee_uri=str(invitee["uri"]),
                   start_at=_parse_time(event.get("start_time")), match_method=method)


async def verify_scheduled(invite, event_uri: str, invitee_uri: str, scheduling_url: str,
                           lead_email: Optional[str]) -> Optional[Booking]:
    """Check what the booking page reported. ValueError for malformed URIs."""
    event_id = event_uuid(event_uri)
    invitee_event_id, _ = invitee_uuids(invitee_uri)
    if invitee_event_id != event_id:
        raise ValueError("The invitee does not belong to that event")
    expected = await event_type_uri(scheduling_url)
    invitee = (await _get(invitee_uri)).get("resource") or {}
    event = (await _get(event_uri)).get("resource") or {}
    return match(invite, invitee, event, expected, lead_email)


async def find_booking(invite, scheduling_url: str, lead_email: Optional[str]) -> Optional[Booking]:
    """Look through Calendly for a booking that belongs to this invite.

    Used before every follow-up call, when the page may never have reported
    anything (a closed tab, a booking finished in another browser). Raises
    CalendlyError rather than guess when it cannot look at everything.
    """
    expected = await event_type_uri(scheduling_url)
    user = await current_user()
    since = invite.created_at - CLOCK_SLACK
    url = f"{_api_base()}/scheduled_events"
    params: Optional[dict[str, Any]] = {
        "user": user["uri"], "status": "active", "count": 100, "sort": "start_time:asc",
        # A meeting booked after the invite cannot start before it.
        "min_start_time": since.isoformat().replace("+00:00", "Z"),
    }
    candidates: list[dict[str, Any]] = []
    for page in range(MAX_EVENT_PAGES):
        data = await _get(url, params)
        for event in data.get("collection") or []:
            created = _parse_time(event.get("created_at"))
            if event.get("event_type") == expected and created and created >= since:
                candidates.append(event)
        next_page = (data.get("pagination") or {}).get("next_page")
        if not next_page:
            break
        if page == MAX_EVENT_PAGES - 1:
            raise CalendlyError("Too many Calendly bookings to check them all.")
        url, params = str(next_page), None

    secondary: list[Booking] = []
    for event in candidates:
        try:
            uuid = event_uuid(str(event.get("uri") or ""))
        except ValueError as exc:
            raise CalendlyError("Calendly returned an event reference in an unexpected form.") from exc
        data = await _get(f"{_api_base()}/scheduled_events/{uuid}/invitees", {"count": 100, "status": "active"})
        for invitee in data.get("collection") or []:
            found = match(invite, invitee, event, expected, lead_email)
            if found and found.match_method == "token":
                return found
            if found:
                secondary.append(found)
    # Two bookings that both look like this prospect are not evidence of either.
    return secondary[0] if len(secondary) == 1 else None
