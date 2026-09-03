"""
Recommendations router — AI-powered outreach approach generation.
POST /api/v1/recommend-approach
"""

import logging

from fastapi import APIRouter, HTTPException

from app.models.schemas import (
    RecommendationRequest,
    RecommendationResponse,
    RecommendedApproach,
    MarketIntelligence,
)
from app.services.gemini_service import gemini_service, ensure_str_list

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/recommend-approach", response_model=RecommendationResponse)
async def recommend_approach(request: RecommendationRequest):
    """
    Generate a personalized consultative outreach approach using Gemini AI.

    Returns an opening script, qualification questions, objection handling,
    next action, and market intelligence signals.
    """
    try:
        services_dicts = [s.model_dump() for s in request.services] if request.services else []

        raw_result = await gemini_service.generate_approach(
            prospect_name=request.prospect_name,
            job_title=request.job_title,
            company=request.company.model_dump(),
            requirement_text=request.requirement_text,
            evidence_snippets=request.evidence_snippets,
            opportunity_fit_total=request.opportunity_fit.total if request.opportunity_fit else 50,
            company_name=request.company_name,
            company_description=request.company_description,
            services=services_dicts,
        )

        # Parse recommended approach
        # NOTE: `or default` rather than `.get(key, default)` — the LLM often
        # returns an explicit JSON `null` for a field it can't infer, and
        # `.get(key, default)` only applies the default when the key is absent.
        approach_raw = raw_result.get("recommended_approach") or {}
        recommended_approach = RecommendedApproach(
            opening_message=approach_raw.get("opening_message") or "",
            suggested_questions=ensure_str_list(approach_raw.get("suggested_questions")),
            likely_objections=ensure_str_list(approach_raw.get("likely_objections")),
            next_action=approach_raw.get("next_action") or "",
            best_contact_time=approach_raw.get("best_contact_time") or "",
        )

        # Parse market intelligence (optional)
        intel_raw = raw_result.get("market_intelligence")
        market_intelligence = None
        if intel_raw:
            market_intelligence = MarketIntelligence(
                tech_stack=ensure_str_list(intel_raw.get("tech_stack")),
                current_need=intel_raw.get("current_need") or "",
                hiring_signal=intel_raw.get("hiring_signal") or "",
                funding_signal=intel_raw.get("funding_signal") or "",
                competitor_insight=ensure_str_list(intel_raw.get("competitor_insight")),
                last_verified_date=intel_raw.get("last_verified_date") or "",
            )

        return RecommendationResponse(
            recommended_approach=recommended_approach,
            market_intelligence=market_intelligence,
        )

    except RuntimeError as config_err:
        raise HTTPException(status_code=503, detail=str(config_err))
    except Exception as e:
        logger.exception("Recommendation generation failed: %s", e)
        raise HTTPException(
            status_code=500,
            detail=f"Approach recommendation failed: {str(e)}",
        )
