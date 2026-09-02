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
from app.services.gemini_service import gemini_service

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
        fit_raw = raw_result.get("opportunity_fit", {})
        opportunity_fit = OpportunityFit(
            buying_intent=fit_raw.get("buying_intent", 50),
            icp_match=fit_raw.get("icp_match", 50),
            urgency=fit_raw.get("urgency", 50),
            freshness=fit_raw.get("freshness", 50),
            total=fit_raw.get("total", 50),
            label=fit_raw.get("label", ""),
            confidence=fit_raw.get("confidence"),
            reasoning=fit_raw.get("reasoning", ""),
        )

        reach_raw = raw_result.get("outreach_readiness", {})
        outreach_readiness = OutreachReadiness(
            score=reach_raw.get("score", 30),
            business_email_available=reach_raw.get("business_email_available", False),
            business_phone_verified=reach_raw.get("business_phone_verified", False),
            source_messaging_available=reach_raw.get("source_messaging_available", False),
            timezone_identified=reach_raw.get("timezone_identified", False),
        )

        return ScoringResponse(
            opportunity_fit=opportunity_fit,
            outreach_readiness=outreach_readiness,
            data_confidence=raw_result.get("data_confidence", "medium"),
            evidence_snippets=raw_result.get("evidence_snippets", []),
        )

    except RuntimeError as config_err:
        raise HTTPException(status_code=503, detail=str(config_err))
    except Exception as e:
        logger.exception("Scoring failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Lead scoring failed: {str(e)}")
