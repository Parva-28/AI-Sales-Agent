"""
Business understanding (journey steps 2 & 6): turn a website + documents +
description into a structured business profile, ICP, discovery search queries,
call-ready FAQs and an AI-selling suitability verdict.
"""

import logging
from typing import Any

from app.services.gemini_service import ensure_str_list, gemini_service
from app.services.persona import analysis_context, analysis_notes
from app.services.web_fetch import crawl_site

logger = logging.getLogger(__name__)

APPROVE_MIN_CONFIDENCE = 0.6
REJECT_MIN_CONFIDENCE = 0.7
PLACEHOLDERS = {"", "not provided", "unknown", "n/a", "na", "none", "null", "not specified", "not stated", "-"}


def _clean_str(value: Any) -> str:
    """LLMs sometimes fill missing fields with placeholder words; treat those as empty."""
    text = (value or "").strip() if isinstance(value, str) else ""
    return "" if text.lower().strip(".") in PLACEHOLDERS else text


def _clean_services(raw: Any) -> list[dict[str, Any]]:
    services = []
    for item in raw if isinstance(raw, list) else []:
        if isinstance(item, dict) and (item.get("name") or "").strip():
            services.append(
                {
                    "name": item["name"].strip(),
                    "description": (item.get("description") or "").strip(),
                    "keywords": ensure_str_list(item.get("keywords"))[:10],
                }
            )
    return services[:15]


def _clean_faqs(raw: Any) -> list[dict[str, str]]:
    faqs = []
    for item in raw if isinstance(raw, list) else []:
        if isinstance(item, dict) and (item.get("question") or "").strip():
            faqs.append({"question": item["question"].strip(), "answer": (item.get("answer") or "").strip()})
    return faqs[:20]


def _clean_icp(raw: Any) -> dict[str, list[str]]:
    raw = raw if isinstance(raw, dict) else {}
    keys = ["target_industries", "company_sizes", "locations", "buyer_titles", "keywords", "excluded_industries"]
    return {k: ensure_str_list(raw.get(k))[:15] for k in keys}


def decide_validation(suitability: dict[str, Any]) -> tuple[str, str, float]:
    verdict = (suitability.get("verdict") or "inconclusive").lower()
    try:
        confidence = float(suitability.get("confidence") or 0)
    except (TypeError, ValueError):
        confidence = 0.0
    reason = (suitability.get("reason") or "").strip()
    if verdict == "suitable" and confidence >= APPROVE_MIN_CONFIDENCE:
        return "approved", reason, confidence
    if verdict == "unsuitable" and confidence >= REJECT_MIN_CONFIDENCE:
        return "rejected", reason, confidence
    # Inconclusive or low-confidence either way -> a human administrator decides.
    return "needs_review", reason or "The AI could not confidently validate this offering.", confidence


def _lines(items: list[Any], render) -> str:
    rendered = [render(item) for item in items or []]
    return "\n".join(f"- {line}" for line in rendered if line) or "(none)"


async def recheck_offering(profile: Any, account_type: str = "business") -> tuple[str, str, float]:
    """Journey step 6 again, for an offering the customer edited after it was judged.

    Only the offering itself is re-read — the stored description, services, value
    propositions and the FAQ answers the voice agent will give — so an approval can
    never outlive the thing that was approved.
    """
    prompt = gemini_service.load_prompt("suitability_prompt.txt").format(
        seller_context=analysis_context(account_type),
        company_name=profile.company_name or "(not given)",
        description=profile.description or "(none)",
        services=_lines(profile.services, lambda s: f"{s.get('name', '')}: {s.get('description', '')}".strip(": ")
                        if isinstance(s, dict) else str(s)),
        value_propositions=_lines(profile.value_propositions, str),
        faqs=_lines(profile.faqs, lambda f: f"Q: {f.get('question', '')} A: {f.get('answer', '')}"
                    if isinstance(f, dict) else str(f)),
    )
    raw = await gemini_service.generate_object(prompt)
    return decide_validation(raw.get("suitability") or raw)


async def gather_context(website: str, description: str, documents: list[tuple[str, str]]) -> dict[str, Any]:
    parts: list[str] = []
    crawled_pages: list[dict] = []
    errors: list[str] = []
    if website:
        crawl = await crawl_site(website)
        crawled_pages = crawl["pages"]
        errors.extend(crawl["errors"])
        if crawl["text"]:
            parts.append(crawl["text"])
    for filename, text in documents:
        if text:
            parts.append(f"[DOCUMENT {filename}]\n{text}")
    return {
        "content": "\n\n".join(parts)[:30000],
        "pages": crawled_pages,
        "errors": errors,
        "description": description.strip(),
    }


async def analyze_business(website: str, description: str, documents: list[tuple[str, str]],
                           account_type: str = "business", seller_name: str = "") -> dict[str, Any]:
    ctx = await gather_context(website, description, documents)
    if not ctx["content"] and not ctx["description"]:
        detail = "; ".join(ctx["errors"]) or "No readable content was provided."
        raise ValueError(f"Could not read any business content. {detail}")

    prompt = gemini_service.load_prompt("business_analysis_prompt.txt").format(
        seller_context=analysis_context(account_type),
        persona_notes=analysis_notes(account_type, seller_name),
        user_description=ctx["description"] or "(none provided)",
        content=ctx["content"] or "(no website or documents — rely on the description)",
    )
    raw = await gemini_service.generate_object(prompt)

    status, reason, confidence = decide_validation(raw.get("suitability") or {})
    return {
        "company_name": _clean_str(raw.get("company_name")),
        "industry": _clean_str(raw.get("industry")),
        "location": _clean_str(raw.get("location")),
        "description": _clean_str(raw.get("description")),
        "services": _clean_services(raw.get("services")),
        "value_propositions": ensure_str_list(raw.get("value_propositions"))[:10],
        "icp": _clean_icp(raw.get("icp")),
        "search_queries": ensure_str_list(raw.get("search_queries"))[:15],
        "faqs": _clean_faqs(raw.get("faqs")),
        "validation_status": status,
        "validation_reason": reason,
        "validation_confidence": confidence,
        "raw_context": ctx["content"][:20000] or ctx["description"],
        "pages": ctx["pages"],
        "fetch_errors": ctx["errors"],
    }
