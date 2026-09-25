"""
Phone number normalisation to E.164-style "+<digits>" strings for dialing.
"""

import re
from typing import Optional

# How Excel writes a long number it holds as a number, not text: 919876543210 is
# saved as "9.19877E+11". The digits past the sixth are gone.
SCIENTIFIC_RE = re.compile(r"^\+?(\d)(?:\.(\d+))?[eE]\+?(\d+)$")


def _expand_scientific(text: str) -> Optional[str]:
    """The digits of a number in scientific notation, or "" when Excel rounded it away.

    None when the text is not in scientific notation at all. A mantissa holding every
    digit (9.19876543210E+11) is exact and expanded; a shorter one is not a phone
    number any more, and guessing the rest would dial a stranger.
    """
    m = SCIENTIFIC_RE.match(text)
    if not m:
        return None
    digits = m.group(1) + (m.group(2) or "")
    return digits if len(digits) == int(m.group(3)) + 1 else ""


def excel_rounded(raw: Optional[str]) -> bool:
    """True when a phone number arrived as Excel's rounded scientific notation."""
    return _expand_scientific(str(raw or "").strip().replace(",", ".")) == ""


def normalize_phone(raw: Optional[str], default_country_code: str = "") -> Optional[str]:
    if not raw:
        return None
    text = str(raw).strip()
    if text.endswith(".0"):  # numbers read from spreadsheets as floats
        text = text[:-2]
    expanded = _expand_scientific(text.replace(",", "."))
    if expanded is not None:
        if not expanded:
            return None
        text = expanded
    has_plus = text.startswith("+") or text.startswith("00")
    digits = re.sub(r"\D", "", text)
    if text.startswith("00"):
        digits = digits[2:]
    if not digits:
        return None
    if not has_plus:
        cc = re.sub(r"\D", "", default_country_code or "")
        digits = digits.lstrip("0")
        if cc and not digits.startswith(cc) or (cc and len(digits) <= 10):
            digits = cc + digits
    if len(digits) < 8 or len(digits) > 15:
        return None
    return "+" + digits


def phone_digits(phone: Optional[str]) -> str:
    return re.sub(r"\D", "", phone or "")
