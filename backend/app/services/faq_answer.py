"""
Answering a prospect's question from approved knowledge, or refusing to.

The default is refusal. A question is answered automatically only when every
one of these holds: the topic is not one where being wrong causes harm, the
answer is traceable to knowledge the tenant themselves stored, the model says it
is confident, and the finished text survives the same claim filter that guards
the recovery emails. Anything else routes to a person, which is what the
workflow did for every question before this module existed.

Three independent gates, in order, because each catches what the others cannot:

`sensitive_topic` reads the prospect's own words and stops pricing, legal,
security and personal-data questions before a model is even asked. No amount of
stored knowledge makes it safe for an unattended system to answer those.

The prompt is given a closed list of facts and told it may use nothing else.

`_validate` then checks the answer back: the cited sources must be ones we
actually supplied, and the text must pass `recovery_email`'s FORBIDDEN patterns,
which already reject prices, percentages, guarantees and certifications. A draft
that cites a source it was never given is treated as invented, not as a typo.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any, Optional

from app.config import settings
from app.models.db_models import BusinessProfile, Lead
from app.services.gemini_service import ensure_str_list, gemini_service
from app.services.languages import get_language
from app.services.recovery_email import MAX_BODY_CHARS, _FORBIDDEN_RE

logger = logging.getLogger(__name__)

# Below this the answer is not sent, however well-formed it looks.
MIN_CONFIDENCE = 0.8
MAX_ANSWER_CHARS = 900

# Topics an unattended system must never answer, whatever is stored. Matched
# against the prospect's own words, before any model runs: a question about a
# contract term or where data is held is answered by a person or not at all.
SENSITIVE = (
    r"\b(price|pricing|cost|costs|quote|quotation|budget|fee|fees|rate|rates|charge|charges)\b",
    r"\b(discount|deal|cheaper|negotiate|payment terms|invoice|refund)\b",
    r"\b(contract|agreement|terms|t&c|sla|liability|indemnit|penalt|notice period|cancel)\b",
    r"\b(legal|lawyer|compliance|regulat|licen[cs]e|certif|iso|soc\s*2|hipaa|gdpr|dpa)\b",
    r"\b(security|secure|encrypt|breach|pen[\s-]?test|vulnerab)\b",
    r"\b(personal data|my data|our data|data (protection|residency|retention|deletion)|privacy|pii)\b",
    r"\b(guarantee|guaranteed|warrant)\b",
    r"\b(how (long|soon|quickly)|lead time|turnaround|deadline|by when|delivery date)\b",
    r"\b(reference|case study|client list|who else|other clients)\b",
)
_SENSITIVE_RE = [re.compile(p, re.I) for p in SENSITIVE]


@dataclass(frozen=True)
class FaqAnswer:
    """An answer cleared for sending, with what it was built from."""

    text: str
    sources: list[str] = field(default_factory=list)
    confidence: float = 0.0


def sensitive_topic(text: str) -> str:
    """The first sensitive pattern the question matches, or "" if none do."""
    for pattern in _SENSITIVE_RE:
        if pattern.search(text or ""):
            return pattern.pattern
    return ""


def build_knowledge(profile: Optional[BusinessProfile]) -> tuple[str, set[str]]:
    """Render the tenant's approved knowledge, and the ids an answer may cite.

    Only stored fields go in. Nothing is inferred, summarised or filled in from
    the model's own knowledge of the company or its industry.
    """
    if not profile:
        return "", set()

    blocks: list[str] = []
    ids: set[str] = set()

    for index, item in enumerate(profile.faqs or []):
        if not isinstance(item, dict):
            continue
        question = str(item.get("question") or "").strip()
        answer = str(item.get("answer") or "").strip()
        if not question or not answer:
            continue
        key = f"faq:{index}"
        ids.add(key)
        blocks.append(f"[{key}] Approved answer to \"{question}\":\n{answer}")

    description = (profile.description or "").strip()
    if description:
        ids.add("description")
        blocks.append(f"[description] What the company does:\n{description[:800]}")

    for index, service in enumerate(profile.services or []):
        if not isinstance(service, dict):
            continue
        name = str(service.get("name") or "").strip()
        if not name:
            continue
        key = f"service:{index}"
        ids.add(key)
        detail = str(service.get("description") or "").strip()
        blocks.append(f"[{key}] Service offered — {name}:\n{detail[:400] or '(no further detail stored)'}")

    for index, value in enumerate(profile.value_propositions or []):
        text = str(value or "").strip()
        if not text:
            continue
        key = f"value:{index}"
        ids.add(key)
        blocks.append(f"[{key}] Value proposition:\n{text[:300]}")

    if (profile.website or "").strip():
        ids.add("website")
        blocks.append(f"[website] Public website: {profile.website.strip()}")
    if (profile.industry or "").strip():
        ids.add("industry")
        blocks.append(f"[industry] Industry: {profile.industry.strip()}")
    if (profile.location or "").strip():
        ids.add("location")
        blocks.append(f"[location] Based in: {profile.location.strip()}")

    return "\n\n".join(blocks), ids


def _validate(raw: dict[str, Any], allowed: set[str]) -> Optional[FaqAnswer]:
    """Accept the model's answer only if every check passes. None means hand over."""
    if not bool(raw.get("answerable")):
        return None
    if bool(raw.get("sensitive")):
        return None
    if ensure_str_list(raw.get("unsupported") or []):
        return None  # the model itself said part of the question is uncovered

    try:
        confidence = float(raw.get("confidence", 0) or 0)
    except (TypeError, ValueError):
        confidence = 0.0
    if confidence < MIN_CONFIDENCE:
        return None

    text = str(raw.get("answer") or "").strip()
    if not text or len(text) < 30 or len(text) > MAX_ANSWER_CHARS:
        return None
    if "{" in text or "}" in text:
        return None  # an unfilled placeholder
    if "<" in text and ">" in text and re.search(r"</?(p|div|br|a|span|table)\b", text, re.I):
        return None  # HTML in a plain-text mail

    # The same filter the recovery emails use: prices, percentages, guarantees,
    # certifications and superlatives are rejected outright rather than edited.
    for pattern in _FORBIDDEN_RE:
        if pattern.search(text):
            logger.info("FAQ answer rejected: unsupported claim (%s)", pattern.pattern)
            return None

    sources = [s for s in ensure_str_list(raw.get("sources") or []) if s]
    if not sources:
        return None  # an answer grounded in nothing is an invented one
    unknown = [s for s in sources if s not in allowed]
    if unknown:
        logger.warning("FAQ answer cited knowledge it was never given: %s", unknown[:3])
        return None

    return FaqAnswer(text=text, sources=sources[:8], confidence=min(1.0, max(0.0, confidence)))


async def answer_question(*, profile: Optional[BusinessProfile], lead: Lead, company_name: str,
                          questions: list[str], reply_body: str,
                          language: str = "en") -> Optional[FaqAnswer]:
    """Try to answer from stored knowledge. None means a person must reply.

    Never raises: any failure is a handover, which is the safe outcome.
    """
    asked = [q for q in (questions or []) if str(q or "").strip()]
    haystack = "\n".join(asked) or (reply_body or "")
    if not haystack.strip():
        return None

    topic = sensitive_topic(haystack)
    if topic:
        logger.info("FAQ answering declined for lead %s: sensitive topic", lead.id)
        return None

    knowledge, allowed = build_knowledge(profile)
    if not knowledge or not allowed:
        return None  # nothing approved to answer from

    prompt = gemini_service.load_prompt("faq_answer_prompt.txt").format(
        company_name=company_name,
        knowledge=knowledge[:6000],
        prospect_name=lead.prospect_name or "(unknown)",
        prospect_company=lead.company_name or "their organisation",
        questions="\n".join(f"- {q}" for q in asked[:6]) or "(see the reply below)",
        reply_body=(reply_body or "")[:1500],
        language=get_language(language)["name"],
    )
    try:
        raw = await gemini_service.generate_object(prompt)
    except Exception:
        logger.exception("FAQ answering failed for lead %s", lead.id)
        return None
    if not isinstance(raw, dict):
        return None
    return _validate(raw, allowed)


def compose_email(answer: FaqAnswer, lead: Lead, company: str) -> str:
    """Wrap a cleared answer in the same plain shape the other recovery mail uses."""
    name = (lead.prospect_name or "").split(" ")[0]
    greeting = f"Hi {name}," if name else "Hello,"
    body = "\n".join([
        greeting, "",
        answer.text.strip(), "",
        "If it would help to talk it through, let me know a day and a rough time "
        "and we will call then.",
        "", f"— The {company} team",
    ])
    return body[:MAX_BODY_CHARS]


def enabled() -> bool:
    """Whether automatic answering is switched on for the platform."""
    return bool(settings.recovery_faq_autoanswer)
