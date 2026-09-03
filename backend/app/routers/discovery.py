"""
Discovery router — AI-powered lead discovery from requirement texts.
POST /api/v1/discover
"""

import logging
from uuid import uuid4

from fastapi import APIRouter, HTTPException

from app.models.schemas import (
    DiscoveryRequest,
    DiscoveryResponse,
    DiscoveryJobResult,
    LeadResponse,
    OpportunityFit,
    OutreachReadiness,
    CompanyInfo,
)
from app.services.gemini_service import gemini_service, ensure_str_list

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/discover", response_model=DiscoveryResponse)
async def run_discovery(request: DiscoveryRequest):
    """
    Run AI-powered lead discovery on provided requirement texts.

    Sends the requirement texts to Gemini for analysis against the company's
    ICP configuration, and returns scored, evidence-backed lead opportunities.
    """
    if not request.requirement_texts:
        raise HTTPException(status_code=400, detail="At least one requirement text is required")

    try:
        # Convert Pydantic models to dicts for the Gemini service
        services_dicts = [s.model_dump() for s in request.services]
        icp_dict = request.icp.model_dump()

        # Call Gemini for analysis
        raw_leads = await gemini_service.analyze_requirements(
            company_name=request.company_name,
            company_description=request.company_description,
            services=services_dicts,
            icp=icp_dict,
            requirement_texts=request.requirement_texts,
            min_opportunity_fit=request.min_opportunity_fit,
        )

        # Transform raw Gemini output into validated LeadResponse models
        leads: list[LeadResponse] = []
        for raw in raw_leads:
            try:
                lead = _parse_raw_lead(raw)
                leads.append(lead)
            except Exception as parse_err:
                logger.warning("Failed to parse lead from Gemini output: %s — %s", parse_err, raw)
                continue

        # Sort by opportunity fit descending
        leads.sort(key=lambda l: l.opportunity_fit.total, reverse=True)

        # Build job summary
        total_scanned = len(request.requirement_texts)
        relevant = len(leads)
        high_intent = sum(1 for l in leads if l.opportunity_fit.total >= 80)
        outreach_ready = sum(1 for l in leads if l.outreach_readiness.score >= 70)

        job = DiscoveryJobResult(
            records_scanned=total_scanned,
            relevant_opportunities=relevant,
            high_intent_opportunities=high_intent,
            outreach_ready=outreach_ready,
            filtered_out=total_scanned - relevant,
        )

        logger.info(
            "Discovery complete: %d scanned, %d relevant, %d high-intent",
            total_scanned, relevant, high_intent,
        )

        return DiscoveryResponse(job=job, leads=leads)

    except RuntimeError as config_err:
        raise HTTPException(status_code=503, detail=str(config_err))
    except Exception as e:
        logger.exception("Discovery failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Discovery analysis failed: {str(e)}")


def _parse_raw_lead(raw: dict) -> LeadResponse:
    """Parse a raw dict from Gemini into a validated LeadResponse."""
    # Handle nested company info
    # NOTE: use `or default` rather than `.get(key, default)` throughout this
    # function — the LLM often returns an explicit JSON `null` (not a missing
    # key) when it can't infer a field, and `.get(key, default)` only applies
    # the default when the key is absent, not when its value is None.
    company_raw = raw.get("company") or {}
    company = CompanyInfo(
        name=company_raw.get("name") or "Unknown Company",
        website=company_raw.get("website") or "",
        industry=company_raw.get("industry") or "",
        company_size=company_raw.get("company_size") or "",
        location=company_raw.get("location") or "",
    )

    # Handle opportunity fit
    fit_raw = raw.get("opportunity_fit") or {}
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

    # Handle outreach readiness
    reach_raw = raw.get("outreach_readiness") or {}
    outreach_readiness = OutreachReadiness(
        score=reach_raw.get("score") if reach_raw.get("score") is not None else 30,
        business_email_available=bool(reach_raw.get("business_email_available")),
        business_phone_verified=bool(reach_raw.get("business_phone_verified")),
        source_messaging_available=bool(reach_raw.get("source_messaging_available")),
        timezone_identified=bool(reach_raw.get("timezone_identified")),
    )

    return LeadResponse(
        id=f"lead_{uuid4().hex[:8]}",
        name=raw.get("name") or "Key Executive / Requester",
        title=raw.get("title") or "Technical Decision Maker",
        company=company,
        email=raw.get("email"),
        phone=raw.get("phone"),
        linkedin_profile=raw.get("linkedin_profile"),
        source_platform=raw.get("source_platform") or "AI Discovery",
        original_requirement_url=raw.get("original_requirement_url") or "",
        requirement_text=raw.get("requirement_text") or "",
        evidence_snippets=ensure_str_list(raw.get("evidence_snippets")),
        opportunity_fit=opportunity_fit,
        outreach_readiness=outreach_readiness,
        data_confidence=raw.get("data_confidence") or "medium",
        status="new",
    )
