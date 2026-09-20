"""
Resolve a lead's IANA time zone so campaigns call inside the prospect's local
business hours.
"""

from calendar import monthrange
from datetime import datetime, time, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

COUNTRY_TZ = {
    "india": "Asia/Kolkata", "in": "Asia/Kolkata",
    "united kingdom": "Europe/London", "uk": "Europe/London", "england": "Europe/London", "gb": "Europe/London",
    "ireland": "Europe/Dublin", "germany": "Europe/Berlin", "france": "Europe/Paris", "spain": "Europe/Madrid",
    "italy": "Europe/Rome", "netherlands": "Europe/Amsterdam", "belgium": "Europe/Brussels",
    "switzerland": "Europe/Zurich", "sweden": "Europe/Stockholm", "norway": "Europe/Oslo", "denmark": "Europe/Copenhagen",
    "poland": "Europe/Warsaw", "portugal": "Europe/Lisbon", "uae": "Asia/Dubai", "united arab emirates": "Asia/Dubai",
    "saudi arabia": "Asia/Riyadh", "singapore": "Asia/Singapore", "japan": "Asia/Tokyo", "china": "Asia/Shanghai",
    "hong kong": "Asia/Hong_Kong", "australia": "Australia/Sydney", "new zealand": "Pacific/Auckland",
    "south africa": "Africa/Johannesburg", "nigeria": "Africa/Lagos", "kenya": "Africa/Nairobi",
    "brazil": "America/Sao_Paulo", "mexico": "America/Mexico_City", "canada": "America/Toronto",
    "united states": "America/New_York", "usa": "America/New_York", "us": "America/New_York",
    "pakistan": "Asia/Karachi", "bangladesh": "Asia/Dhaka", "sri lanka": "Asia/Colombo", "philippines": "Asia/Manila",
    "indonesia": "Asia/Jakarta", "malaysia": "Asia/Kuala_Lumpur", "israel": "Asia/Jerusalem",
}

# Phone country calling codes -> zone (longest prefix wins)
DIAL_CODE_TZ = {
    "+91": "Asia/Kolkata", "+44": "Europe/London", "+1": "America/New_York", "+61": "Australia/Sydney",
    "+65": "Asia/Singapore", "+971": "Asia/Dubai", "+49": "Europe/Berlin", "+33": "Europe/Paris",
    "+34": "Europe/Madrid", "+39": "Europe/Rome", "+31": "Europe/Amsterdam", "+353": "Europe/Dublin",
    "+27": "Africa/Johannesburg", "+81": "Asia/Tokyo", "+86": "Asia/Shanghai", "+55": "America/Sao_Paulo",
    "+52": "America/Mexico_City", "+966": "Asia/Riyadh", "+92": "Asia/Karachi", "+880": "Asia/Dhaka",
    "+94": "Asia/Colombo", "+63": "Asia/Manila", "+62": "Asia/Jakarta", "+60": "Asia/Kuala_Lumpur",
    "+64": "Pacific/Auckland", "+234": "Africa/Lagos", "+254": "Africa/Nairobi", "+972": "Asia/Jerusalem",
}


def valid_tz(name: Optional[str]) -> Optional[str]:
    if not name:
        return None
    try:
        ZoneInfo(name)
        return name
    except (ZoneInfoNotFoundError, ValueError):
        return None


def resolve_timezone(tz: Optional[str] = None, country: Optional[str] = None,
                     location: Optional[str] = None, phone: Optional[str] = None) -> Optional[str]:
    if valid_tz(tz):
        return tz
    for text in (country, location):
        if text:
            lowered = text.lower()
            for key, zone in COUNTRY_TZ.items():
                if len(key) > 2 and key in lowered or lowered.strip() == key:
                    return zone
    if phone:
        digits = "+" + "".join(ch for ch in phone if ch.isdigit()) if phone.strip().startswith("+") else ""
        for code in sorted(DIAL_CODE_TZ, key=len, reverse=True):
            if digits.startswith(code):
                return DIAL_CODE_TZ[code]
    return None


def parse_hhmm(value: str) -> time:
    hh, mm = (value or "09:00").split(":")
    return time(int(hh), int(mm))


def within_window(now_utc: datetime, tz_name: str, start: str, end: str, weekdays_only: bool = True) -> bool:
    local = now_utc.astimezone(ZoneInfo(valid_tz(tz_name) or "UTC"))
    if weekdays_only and local.weekday() >= 5:
        return False
    return parse_hhmm(start) <= local.time() <= parse_hhmm(end)


def next_time_within_window(when: datetime, tz_name: str, start: str = "09:00", end: str = "18:00",
                            weekdays_only: bool = True) -> datetime:
    """Move a moment forward to the next point inside the prospect's calling window.

    A retry two hours after an evening call lands in the middle of their night. Being
    called at 3am is how a prospect becomes a complaint, so the wait is only ever
    lengthened, never shortened.
    """
    zone = ZoneInfo(valid_tz(tz_name) or "UTC")
    local = when.astimezone(zone)
    open_at, close_at = parse_hhmm(start), parse_hhmm(end)
    for _ in range(8):  # at most a week of closed days, then give up and take it as is
        if weekdays_only and local.weekday() >= 5:
            local = (local + timedelta(days=1)).replace(hour=open_at.hour, minute=open_at.minute,
                                                        second=0, microsecond=0)
            continue
        if local.time() < open_at:
            local = local.replace(hour=open_at.hour, minute=open_at.minute, second=0, microsecond=0)
        elif local.time() > close_at:
            local = (local + timedelta(days=1)).replace(hour=open_at.hour, minute=open_at.minute,
                                                        second=0, microsecond=0)
            continue
        return local.astimezone(timezone.utc)
    return when


def next_monthly_run(now: datetime, anchor: datetime, tz_name: str) -> datetime:
    """Next calendar month after completion, on the original local day and time.

    Short months clamp to their final day without changing the original anchor.
    A nonexistent DST time moves forward by the gap; ambiguous times use fold 0.
    """
    zone = ZoneInfo(valid_tz(tz_name) or "UTC")
    local_now, local_anchor = now.astimezone(zone), anchor.astimezone(zone)
    year, month = local_now.year + local_now.month // 12, local_now.month % 12 + 1
    local_next = local_anchor.replace(year=year, month=month,
                                     day=min(local_anchor.day, monthrange(year, month)[1]), fold=0)
    return local_next.astimezone(timezone.utc)
