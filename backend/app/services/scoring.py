"""
Deterministic parts of lead scoring. The LLM judges intent / ICP / urgency;
freshness comes from the post date and the weighted total is computed here, so
the displayed total always matches its explained components.
"""

from datetime import datetime, timezone
from typing import Optional

WEIGHTS = {"intent": 0.35, "icp": 0.30, "urgency": 0.20, "freshness": 0.15}


def clamp(value, lo: int = 0, hi: int = 100) -> int:
    try:
        return max(lo, min(hi, int(round(float(value)))))
    except (TypeError, ValueError):
        return lo


def freshness_score(posted_at: Optional[datetime]) -> int:
    if not posted_at:
        return 50
    if posted_at.tzinfo is None:
        posted_at = posted_at.replace(tzinfo=timezone.utc)
    days = (datetime.now(timezone.utc) - posted_at).days
    if days <= 2:
        return 100
    if days <= 7:
        return 85
    if days <= 14:
        return 70
    if days <= 30:
        return 50
    if days <= 60:
        return 30
    return 15


def normalize_weights(raw: Optional[dict]) -> dict[str, float]:
    """A workspace's own weighting of the four factors, scaled so they sum to 1.

    Unset, negative or all-zero weights fall back to the defaults: a total must always
    mean something, and a weighting of nothing would make every lead score zero.
    """
    if not raw:
        return dict(WEIGHTS)
    values = {factor: float(raw.get(factor) or 0) for factor in WEIGHTS}
    if any(v < 0 for v in values.values()) or sum(values.values()) <= 0:
        return dict(WEIGHTS)
    total = sum(values.values())
    return {factor: value / total for factor, value in values.items()}


def weighted_total(intent: int, icp: int, urgency: int, freshness: int, weights: Optional[dict] = None) -> int:
    w = normalize_weights(weights)
    return clamp(intent * w["intent"] + icp * w["icp"] + urgency * w["urgency"] + freshness * w["freshness"])


def fit_label(total: int) -> str:
    if total >= 85:
        return "Excellent Fit"
    if total >= 70:
        return "Strong Fit"
    if total >= 50:
        return "Moderate Fit"
    return "Weak Fit"
