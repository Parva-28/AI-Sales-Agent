"""
Targeting that actually filters. The discovery form's industries and locations used
to reach only the model's prompt, so choosing "Gujarat" could still return a lead in
Texas. These checks run on what the lead itself says.

Only a lead that is KNOWN to be elsewhere, or in another industry, is removed. One
whose location or industry is unknown passes: nothing shows it is off target, and
dropping it would empty the page for want of data rather than on any evidence.
"""

import re
from typing import Iterable, Optional

# Posts name cities far more often than states, so a state covers its main cities.
STATE_CITIES: dict[str, tuple[str, ...]] = {
    "gujarat": ("ahmedabad", "surat", "vadodara", "baroda", "rajkot", "gandhinagar", "bhavnagar"),
    "maharashtra": ("mumbai", "bombay", "pune", "nagpur", "nashik", "thane", "navi mumbai"),
    "karnataka": ("bengaluru", "bangalore", "mysuru", "mysore", "mangaluru", "mangalore"),
    "tamil nadu": ("chennai", "madras", "coimbatore", "madurai"),
    "kerala": ("kochi", "cochin", "thiruvananthapuram", "trivandrum", "kozhikode"),
    "telangana": ("hyderabad", "secunderabad"),
    "andhra pradesh": ("visakhapatnam", "vizag", "vijayawada"),
    "west bengal": ("kolkata", "calcutta", "howrah"),
    "punjab": ("amritsar", "ludhiana", "jalandhar", "mohali"),
    "delhi": ("new delhi", "noida", "gurugram", "gurgaon", "faridabad", "ncr"),
    "uttar pradesh": ("lucknow", "kanpur", "noida", "ghaziabad", "varanasi"),
    "rajasthan": ("jaipur", "jodhpur", "udaipur"),
    "madhya pradesh": ("bhopal", "indore"),
    "haryana": ("gurugram", "gurgaon", "faridabad"),
    "bihar": ("patna",),
}
INDIAN_PLACES = set(STATE_CITIES) | {city for cities in STATE_CITIES.values() for city in cities}

# Other ways a country is written. Bare "us" is left out: it is also an ordinary word.
COUNTRY_ALIASES: dict[str, tuple[str, ...]] = {
    "india": ("bharat",),
    "united kingdom": ("uk", "u.k.", "england", "scotland", "wales", "britain", "great britain", "london",
                       "manchester"),
    "united states": ("usa", "u.s.", "u.s.a.", "america", "united states of america", "new york",
                      "san francisco", "california", "texas"),
    "united arab emirates": ("uae", "dubai", "abu dhabi"),
}

ANYWHERE = ("remote", "worldwide", "global", "anywhere")

INDUSTRY_SYNONYMS = {
    "it": "information technology", "ites": "information technology", "saas": "software",
    "fintech": "financial technology", "edtech": "education technology",
    "healthtech": "healthcare technology", "pharma": "pharmaceutical", "health care": "healthcare",
}
# Words too broad to show two industries are the same one.
GENERIC_INDUSTRY_WORDS = {"services", "service", "industry", "industries", "solutions", "technology",
                          "technologies", "company", "companies", "other", "general", "business"}


def _mentions(text: str, phrase: str) -> bool:
    return re.search(rf"(?<![a-z]){re.escape(phrase)}(?![a-z])", text) is not None


def places_for(target: str) -> set[str]:
    """Every place name a target stands for: itself, its cities, and its country's spellings."""
    place = target.split(",")[0].strip().lower()  # "Ahmedabad, Gujarat" targets Ahmedabad
    covered = {place}
    covered.update(STATE_CITIES.get(place, ()))
    country = place if place in COUNTRY_ALIASES else next(
        (name for name, aliases in COUNTRY_ALIASES.items() if place in aliases), None)
    if country:
        covered.add(country)
        covered.update(COUNTRY_ALIASES[country])
    if country == "india":
        covered.update(INDIAN_PLACES)
    return {c for c in covered if c}


def location_matches(location: Optional[str], country: Optional[str], targets: Iterable[str]) -> bool:
    wanted = [t for t in targets if t and t.strip()]
    if not wanted:
        return True
    where = f"{location or ''} {country or ''}".lower().strip()
    if not where or any(_mentions(where, word) for word in ANYWHERE):
        return True
    if any(_mentions(where, place) for target in wanted for place in places_for(target)):
        return True
    # A lead that only says "India" is not shown to be outside an Indian state.
    wants_india = any(places_for(t) & INDIAN_PLACES for t in wanted)
    names_indian_place = any(_mentions(where, place) for place in INDIAN_PLACES)
    return wants_india and _mentions(where, "india") and not names_indian_place


def _industry_words(text: str) -> set[str]:
    text = text.lower()
    for short, long in INDUSTRY_SYNONYMS.items():
        text = re.sub(rf"(?<![a-z]){re.escape(short)}(?![a-z])", long, text)
    return {w for w in re.findall(r"[a-z]+", text) if len(w) >= 4 and w not in GENERIC_INDUSTRY_WORDS}


def industry_matches(industry: Optional[str], targets: Iterable[str]) -> bool:
    wanted = [t.strip() for t in targets if t and t.strip()]
    if not wanted or not (industry or "").strip():
        return True
    have = industry.lower()
    return any(t.lower() in have or have in t.lower() or _industry_words(t) & _industry_words(industry)
               for t in wanted)


def lead_on_target(lead, industries: Iterable[str], locations: Iterable[str]) -> bool:
    return (location_matches(lead.location, lead.country, locations)
            and industry_matches(lead.company_industry, industries))
