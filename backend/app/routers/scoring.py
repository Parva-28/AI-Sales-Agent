"""
Scoring router — AI-powered explainable lead scoring.
POST /api/v1/score-lead
"""

import logging

from fastapi import APIRouter, HTTPException

from app.models.schemas import (
    ScoringRequest,
    ScoringResponse,
    OpportunityFit,
    OutreachReadiness,
)
from app.services.gemini_service import gemini_service, ensure_str_list

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/score-lead", response_model=ScoringResponse)
async def score_lead(request: ScoringRequest):
    """
    Score a single lead with explainable, weighted criteria using Gemini AI.

    Returns the 4-criteria Opportunity Fit breakdown, Outreach Readiness score,
    data confidence level, and extracted evidence snippets.
    """
    try:
        services_dicts = [s.model_dump() for s in request.services]
        icp_dict = request.icp.model_dump()

        raw_result = await gemini_service.score_lead(
            prospect_name=request.prospect_name,
            job_title=request.job_title,
            company=request.company.model_dump(),
            requirement_text=request.requirement_text,
            evidence_snippets=request.evidence_snippets,
            source_platform=request.source_platform,
            icp=icp_dict,
            services=services_dicts,
        )

        # Parse into validated response
        # NOTE: `or default` rather than `.get(key, default)` throughout — the LLM
        # often returns an explicit JSON `null` for a field it can't infer, and
        # `.get(key, default)` only applies the default when the key is absent.
        fit_raw = raw_result.get("opportunity_fit") or {}
        opportunity_fit = OpportunityFit(
            buying_intent=fit_raw.get("buying_intent") if fit_raw.get("buying_intent") is not None else 50,
            icp_match=fit_raw.get("icp_match") if fit_raw.get("icp_match") is not None else 50,
            urgency=fit_raw.get("urgency") if fit_raw.get("urgency") is not None else 50,
            freshness=fit_raw.get("freshness") if fit_raw.get("freshness") is not None else 50,
            total=fit_raw.get("total") if fit_raw.get("total") is not None else 50,
            label=fit_raw.get("label") or "",
            confidence=fit_raw.get("confidence"),
            reasoning=fit_raw.get("reasoning") or "",
        )

        reach_raw = raw_result.get("outreach_readiness") or {}
        outreach_readiness = OutreachReadiness(
            score=reach_raw.get("score") if reach_raw.get("score") is not None else 30,
            business_email_available=bool(reach_raw.get("business_email_available")),
            business_phone_verified=bool(reach_raw.get("business_phone_verified")),
            source_messaging_available=bool(reach_raw.get("source_messaging_available")),
            timezone_identified=bool(reach_raw.get("timezone_identified")),
        )

        return ScoringResponse(
            opportunity_fit=opportunity_fit,
            outreach_readiness=outreach_readiness,
            data_confidence=raw_result.get("data_confidence") or "medium",
            evidence_snippets=ensure_str_list(raw_result.get("evidence_snippets")),
        )

    except RuntimeError as config_err:
        raise HTTPException(status_code=503, detail=str(config_err))
    except Exception as e:
        logger.exception("Scoring failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Lead scoring failed: {str(e)}")
