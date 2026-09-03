"""
Pydantic models (schemas) for the AI Sales Agent API.
These mirror the TypeScript types in src/types/index.ts.
"""

from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Optional, List, Literal
from uuid import uuid4
from datetime import datetime


# ───────────────────────────────────────────────
# Scoring Models
# ───────────────────────────────────────────────

class OpportunityFit(BaseModel):
    """Explainable 4-criteria weighted opportunity score."""
    buying_intent: int = Field(ge=0, le=100, description="0-100, weight 35%")
    icp_match: int = Field(ge=0, le=100, description="0-100, weight 30%")
    urgency: int = Field(ge=0, le=100, description="0-100, weight 20%")
    freshness: int = Field(ge=0, le=100, description="0-100, weight 15%")
    total: int = Field(ge=0, le=100, description="Weighted sum")
    label: Optional[str] = Field(None, description="e.g. 'Excellent Fit'")
    confidence: Optional[float] = Field(None, ge=0, le=1)
    reasoning: Optional[str] = Field(None, description="AI explanation of the score")


class OutreachReadiness(BaseModel):
    """Contactability assessment."""
    score: int = Field(ge=0, le=100)
    business_email_available: bool = False
    business_phone_verified: bool = False
    source_messaging_available: bool = False
    timezone_identified: bool = False


# ───────────────────────────────────────────────
# Company & Lead Models
# ───────────────────────────────────────────────

class CompanyInfo(BaseModel):
    """Company enrichment data."""
    name: str
    website: str = ""
    industry: str = ""
    company_size: str = ""
    location: str = ""
    headquarters: Optional[str] = None
    tech_stack: Optional[List[str]] = None
    hiring_signal: Optional[str] = None
    funding_signal: Optional[str] = None


class MarketIntelligence(BaseModel):
    """Evidence-backed market signals for a company."""
    tech_stack: List[str] = []
    current_need: str = ""
    hiring_signal: str = ""
    funding_signal: str = ""
    competitor_insight: List[str] = []
    last_verified_date: str = ""


class RecommendedApproach(BaseModel):
    """AI-generated consultative outreach approach."""
    opening_message: str
    suggested_questions: List[str] = []
    likely_objections: List[str] = []
    next_action: str = ""
    best_contact_time: str = ""


class LeadResponse(BaseModel):
    """Full lead data returned by the API."""
    id: str = Field(default_factory=lambda: f"lead_{uuid4().hex[:8]}")
    name: str
    title: str
    company: CompanyInfo
    email: Optional[str] = None
    phone: Optional[str] = None
    linkedin_profile: Optional[str] = None
    source_platform: str = ""
    original_requirement_url: str = ""
    discovery_date: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d"))
    requirement_text: str = ""
    evidence_snippets: List[str] = []
    opportunity_fit: OpportunityFit
    outreach_readiness: OutreachReadiness
    data_confidence: Literal["high", "medium", "low"] = "medium"
    status: str = "new"
    is_duplicate: bool = False
    duplicate_of_id: Optional[str] = None
    recommended_approach: Optional[RecommendedApproach] = None
    market_intelligence: Optional[MarketIntelligence] = None
    demo_data: bool = False


# ───────────────────────────────────────────────
# Discovery Request/Response
# ───────────────────────────────────────────────

class ICPConfig(BaseModel):
    """Ideal Customer Profile configuration for discovery."""
    target_industries: List[str] = ["Business Services", "Healthcare", "Financial Services"]
    target_company_sizes: List[str] = ["51-200", "201-500", "501-1000"]
    target_locations: List[str] = ["United Kingdom", "United States", "Europe"]
    buyer_titles: List[str] = ["CIO", "Head of IT", "Director of IT"]
    excluded_industries: List[str] = []
    keywords: List[str] = ["SharePoint", "Microsoft 365", "Migration"]


class ServiceOffering(BaseModel):
    """Company service offering for context in discovery."""
    name: str
    description: str = ""
    keywords: List[str] = []


class DiscoveryRequest(BaseModel):
    """Request payload for the AI discovery endpoint."""
    company_name: str = "Futurrizon IT Solutions"
    company_description: str = "IT consultancy delivering SharePoint Online architecture, M365 migrations, and enterprise Power Platform automation."
    services: List[ServiceOffering] = []
    icp: ICPConfig = ICPConfig()
    requirement_texts: List[str] = Field(
        ...,
        description="Raw requirement texts to analyze (e.g. from public boards, RFPs, job postings)"
    )
    min_opportunity_fit: int = Field(default=50, ge=0, le=100)


class DiscoveryJobResult(BaseModel):
    """Summary of a discovery scan job."""
    job_id: str = Field(default_factory=lambda: f"discovery_{uuid4().hex[:8]}")
    status: Literal["completed", "running", "failed"] = "completed"
    records_scanned: int = 0
    relevant_opportunities: int = 0
    high_intent_opportunities: int = 0
    outreach_ready: int = 0
    filtered_out: int = 0
    completed_at: str = Field(default_factory=lambda: datetime.now().isoformat())


class DiscoveryResponse(BaseModel):
    """Full response from the discovery endpoint."""
    job: DiscoveryJobResult
    leads: List[LeadResponse] = []


# ───────────────────────────────────────────────
# Scoring Request/Response
# ───────────────────────────────────────────────

class ScoringRequest(BaseModel):
    """Request payload for AI scoring of a single lead."""
    prospect_name: str
    job_title: str
    company: CompanyInfo
    requirement_text: str
    evidence_snippets: List[str] = []
    source_platform: str = ""
    icp: ICPConfig = ICPConfig()
    services: List[ServiceOffering] = []


class ScoringResponse(BaseModel):
    """AI-generated explainable score for a lead."""
    opportunity_fit: OpportunityFit
    outreach_readiness: OutreachReadiness
    data_confidence: Literal["high", "medium", "low"]
    evidence_snippets: List[str] = []


# ───────────────────────────────────────────────
# Recommendation Request/Response
# ───────────────────────────────────────────────

class RecommendationRequest(BaseModel):
    """Request payload for AI-generated outreach recommendations."""
    prospect_name: str
    job_title: str
    company: CompanyInfo
    requirement_text: str
    evidence_snippets: List[str] = []
    opportunity_fit: Optional[OpportunityFit] = None
    company_name: str = "Futurrizon IT Solutions"
    company_description: str = "IT consultancy delivering SharePoint Online architecture, M365 migrations, and enterprise Power Platform automation."
    services: List[ServiceOffering] = []


class RecommendationResponse(BaseModel):
    """AI-generated consultative approach recommendation."""
    recommended_approach: RecommendedApproach
    market_intelligence: Optional[MarketIntelligence] = None


# ───────────────────────────────────────────────
# Voice Agent Request/Response
# ───────────────────────────────────────────────

class VoiceLeadContext(BaseModel):
    """Lead context handed to the voice agent so it can speak knowledgeably."""
    prospect_name: str
    company_name: str
    job_title: str = ""
    requirement_text: str = ""
    qualifying_questions: List[str] = []


class VoiceTranscriptTurn(BaseModel):
    """One line of a voice call transcript."""
    speaker: Literal["agent", "prospect"]
    text: str


class VoiceStartRequest(BaseModel):
    """Request to generate the opening line of a voice call (no audio yet)."""
    lead_context: VoiceLeadContext
    language: Literal["en", "hi"] = "en"


class VoiceChatResponse(BaseModel):
    """Response for both /voice/start and /voice/chat — one conversation turn."""
    prospect_transcript: Optional[str] = None
    agent_reply_text: str
    agent_audio_base64: str = ""
    is_objection: bool = False
    call_should_end: bool = False


class VoiceStatusResponse(BaseModel):
    """Whether the voice pipeline (Sarvam + an LLM provider) is ready to use."""
    configured: bool
    missing: List[str] = []
