"""
Resolve a lead's IANA time zone so campaigns call inside the prospect's local
business hours.
"""

import re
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


# Countries that span several zones: the state, province or city decides, and the
# country's own entry above is only the fallback. Each state's zone is where most
# of its people live (Florida's panhandle is Central, the rest Eastern).
_EAST, _CENTRAL, _MOUNTAIN, _PACIFIC = "America/New_York", "America/Chicago", "America/Denver", "America/Los_Angeles"
US_STATES = {
    "al": ("alabama", _CENTRAL), "ak": ("alaska", "America/Anchorage"), "az": ("arizona", "America/Phoenix"),
    "ar": ("arkansas", _CENTRAL), "ca": ("california", _PACIFIC), "co": ("colorado", _MOUNTAIN),
    "ct": ("connecticut", _EAST), "de": ("delaware", _EAST), "dc": ("district of columbia", _EAST),
    "fl": ("florida", _EAST), "ga": ("georgia", _EAST), "hi": ("hawaii", "Pacific/Honolulu"),
    "id": ("idaho", "America/Boise"), "il": ("illinois", _CENTRAL), "in": ("indiana", "America/Indiana/Indianapolis"),
    "ia": ("iowa", _CENTRAL), "ks": ("kansas", _CENTRAL), "ky": ("kentucky", _EAST), "la": ("louisiana", _CENTRAL),
    "me": ("maine", _EAST), "md": ("maryland", _EAST), "ma": ("massachusetts", _EAST), "mi": ("michigan", "America/Detroit"),
    "mn": ("minnesota", _CENTRAL), "ms": ("mississippi", _CENTRAL), "mo": ("missouri", _CENTRAL),
    "mt": ("montana", _MOUNTAIN), "ne": ("nebraska", _CENTRAL), "nv": ("nevada", _PACIFIC),
    "nh": ("new hampshire", _EAST), "nj": ("new jersey", _EAST), "nm": ("new mexico", _MOUNTAIN),
    "ny": ("new york", _EAST), "nc": ("north carolina", _EAST), "nd": ("north dakota", _CENTRAL),
    "oh": ("ohio", _EAST), "ok": ("oklahoma", _CENTRAL), "or": ("oregon", _PACIFIC), "pa": ("pennsylvania", _EAST),
    "ri": ("rhode island", _EAST), "sc": ("south carolina", _EAST), "sd": ("south dakota", _CENTRAL),
    "tn": ("tennessee", _CENTRAL), "tx": ("texas", _CENTRAL), "ut": ("utah", _MOUNTAIN), "vt": ("vermont", _EAST),
    "va": ("virginia", _EAST), "wa": ("washington", _PACIFIC), "wv": ("west virginia", _EAST),
    "wi": ("wisconsin", _CENTRAL), "wy": ("wyoming", _MOUNTAIN),
}
# Big cities, with their state so a city of the same name elsewhere ("Portland, ME")
# is decided by its state instead. A few sit in a different zone from most of their state.
US_CITIES = {
    "new york": "ny", "nyc": "ny", "manhattan": "ny", "brooklyn": "ny", "buffalo": "ny", "boston": "ma",
    "philadelphia": "pa", "pittsburgh": "pa", "baltimore": "md", "washington dc": "dc", "washington d.c.": "dc",
    "atlanta": "ga", "savannah": "ga", "miami": "fl", "orlando": "fl", "tampa": "fl", "jacksonville": "fl",
    "charlotte": "nc", "raleigh": "nc", "charleston": "sc", "richmond": "va", "virginia beach": "va", "newark": "nj",
    "jersey city": "nj", "providence": "ri", "hartford": "ct", "detroit": "mi", "cleveland": "oh", "columbus": "oh",
    "cincinnati": "oh", "indianapolis": "in", "louisville": "ky", "knoxville": "tn", "chattanooga": "tn",
    "chicago": "il", "houston": "tx", "dallas": "tx", "austin": "tx", "san antonio": "tx", "fort worth": "tx", "el paso": "tx",
    "memphis": "tn", "nashville": "tn", "new orleans": "la", "kansas city": "mo", "st. louis": "mo",
    "saint louis": "mo", "minneapolis": "mn", "st. paul": "mn", "milwaukee": "wi", "oklahoma city": "ok",
    "tulsa": "ok", "omaha": "ne", "des moines": "ia", "little rock": "ar", "denver": "co", "boulder": "co",
    "colorado springs": "co", "salt lake city": "ut", "albuquerque": "nm", "boise": "id", "phoenix": "az",
    "tucson": "az", "scottsdale": "az", "tempe": "az", "los angeles": "ca", "san francisco": "ca", "bay area": "ca",
    "silicon valley": "ca", "san jose": "ca", "oakland": "ca", "palo alto": "ca", "san diego": "ca", "irvine": "ca",
    "sacramento": "ca", "fresno": "ca", "seattle": "wa", "tacoma": "wa", "spokane": "wa", "portland": "or",
    "las vegas": "nv", "reno": "nv", "anchorage": "ak", "honolulu": "hi",
}
US_CITY_ZONE = {"el paso": ("tx", _MOUNTAIN), "knoxville": ("tn", _EAST), "chattanooga": ("tn", _EAST)}
CA_PROVINCES = {
    "bc": ("british columbia", "America/Vancouver"), "ab": ("alberta", "America/Edmonton"),
    "sk": ("saskatchewan", "America/Regina"), "mb": ("manitoba", "America/Winnipeg"), "on": ("ontario", "America/Toronto"),
    "qc": ("quebec", "America/Toronto"), "nb": ("new brunswick", "America/Halifax"), "ns": ("nova scotia", "America/Halifax"),
    "pe": ("prince edward island", "America/Halifax"), "nl": ("newfoundland", "America/St_Johns"),
    "yt": ("yukon", "America/Whitehorse"), "nt": ("northwest territories", "America/Yellowknife"),
}
CA_CITIES = {
    "vancouver": "bc", "victoria": "bc", "calgary": "ab", "edmonton": "ab", "regina": "sk", "saskatoon": "sk",
    "winnipeg": "mb", "toronto": "on", "ottawa": "on", "mississauga": "on", "montreal": "qc", "quebec city": "qc",
    "halifax": "ns", "st. john's": "nl",
}
AU_STATES = {
    "nsw": ("new south wales", "Australia/Sydney"), "act": ("australian capital territory", "Australia/Sydney"),
    "vic": ("victoria", "Australia/Melbourne"), "qld": ("queensland", "Australia/Brisbane"),
    "sa": ("south australia", "Australia/Adelaide"), "wa": ("western australia", "Australia/Perth"),
    "tas": ("tasmania", "Australia/Hobart"), "nt": ("northern territory", "Australia/Darwin"),
}
AU_CITIES = {
    "sydney": "nsw", "canberra": "act", "melbourne": "vic", "brisbane": "qld", "gold coast": "qld",
    "adelaide": "sa", "perth": "wa", "hobart": "tas", "darwin": "nt",
}
# Which tables apply, by country. +1 numbers without a country could be either side of the border.
_REGIONS = {"us": [(US_STATES, US_CITIES)], "canada": [(CA_PROVINCES, CA_CITIES)],
            "australia": [(AU_STATES, AU_CITIES)], "nanp": [(US_STATES, US_CITIES), (CA_PROVINCES, CA_CITIES)]}
# Not "america": "Latin America" is not the United States.
_COUNTRY_REGION = {"united states": "us", "usa": "us", "us": "us", "u.s.": "us", "u.s.a.": "us",
                   "canada": "canada", "australia": "australia"}
# "Austin, TX" / "Austin, TX 78701" / "Toronto, ON, Canada": the code after a comma.
_REGION_CODE = re.compile(r",\s*([a-z]{2,3})(?:\s+[\d\- ]{4,10})?\s*(?:,|$)")


def _has(text: str, name: str) -> bool:
    return re.search(rf"(?<![a-z]){re.escape(name)}(?![a-z])", text) is not None


def _region_family(country: Optional[str], location: Optional[str], phone: Optional[str]) -> Optional[str]:
    """Which set of state/city tables can place this lead, if its country spans several zones."""
    for text in (country, location):
        lowered = (text or "").lower().strip()
        if not lowered:
            continue
        for key in sorted(_COUNTRY_REGION, key=len, reverse=True):
            if lowered == key or (len(key) > 2 and _has(lowered, key)):
                return _COUNTRY_REGION[key]
        if text is country and any(len(k) > 2 and k in lowered or lowered == k for k in COUNTRY_TZ):
            return None  # another country, in one zone: no state or city to look for
    digits = "".join(ch for ch in phone or "" if ch.isdigit()) if (phone or "").strip().startswith("+") else ""
    if digits.startswith("1"):
        return "nanp"
    if digits.startswith("61"):
        return "australia"
    return None


def _zone_from_place(family: str, location: Optional[str]) -> Optional[str]:
    """The zone the location's state, province or city is in, when it names one."""
    text = (location or "").lower()
    if not text:
        return None
    for regions, cities in _REGIONS[family]:
        city = next((c for c in sorted(cities, key=len, reverse=True) if _has(text, c)), None)
        code = next((m for m in _REGION_CODE.findall(text) if m in regions), None)
        if code is None:
            # No "City, ST": a full state or province name, longest first ("west virginia"),
            # looked for outside the city's own name ("Washington DC" is not Washington state).
            rest = text.replace(city, " ") if city else text
            code = next((c for c, (name, _) in sorted(regions.items(), key=lambda kv: -len(kv[1][0]))
                         if _has(rest, name)), None)
        if city and (code is None or cities[city] == code):
            zone_of_city = US_CITY_ZONE.get(city) if cities is US_CITIES else None
            return zone_of_city[1] if zone_of_city else regions[cities[city]][1]
        if code:
            return regions[code][1]
    return None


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
    # In a country with several zones the state or city decides; a bare "United States"
    # would put a Chicago or Seattle lead on New York time and call it an hour or three off.
    family = _region_family(country, location, phone)
    if family:
        zone = _zone_from_place(family, location)
        if zone:
            return zone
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
