"""
Phone number normalisation to E.164-style "+<digits>" strings for dialing.
"""

import re
from typing import Optional


def normalize_phone(raw: Optional[str], default_country_code: str = "") -> Optional[str]:
    if not raw:
        return None
    text = str(raw).strip()
    if text.endswith(".0"):  # numbers read from spreadsheets as floats
        text = text[:-2]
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
