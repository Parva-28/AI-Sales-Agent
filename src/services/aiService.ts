/**
 * AI Service — HTTP client for the FastAPI AI backend.
 * Handles discovery, scoring, and recommendation API calls.
 * Falls back to demo mode if the backend is unreachable.
 */

import { AI_API_BASE_URL, DEMO_MODE } from '../config/constants';
import type { Lead } from '../types';

// ─── Request/Response Types ───

export interface ICPConfig {
  targetIndustries: string[];
  targetCompanySizes: string[];
  targetLocations: string[];
  buyerTitles: string[];
  excludedIndustries: string[];
  keywords: string[];
}

export interface ServiceOffering {
  name: string;
  description: string;
  keywords: string[];
}

export interface DiscoveryRequest {
  companyName: string;
  companyDescription: string;
  services: ServiceOffering[];
  icp: ICPConfig;
  requirementTexts: string[];
  minOpportunityFit: number;
}

export interface DiscoveryJobResult {
  job_id: string;
  status: 'completed' | 'running' | 'failed';
  records_scanned: number;
  relevant_opportunities: number;
  high_intent_opportunities: number;
  outreach_ready: number;
  filtered_out: number;
  completed_at: string;
}

export interface DiscoveryResponse {
  job: DiscoveryJobResult;
  leads: Lead[];
}

export interface ScoringResponse {
  opportunityFit: {
    buyingIntent: number;
    icpMatch: number;
    urgency: number;
    freshness: number;
    total: number;
    label: string;
    confidence: number;
    reasoning: string;
  };
  outreachReadiness: {
    score: number;
    business_email_available: boolean;
    business_phone_verified: boolean;
    source_messaging_available: boolean;
    timezone_identified: boolean;
  };
  dataConfidence: 'high' | 'medium' | 'low';
  evidenceSnippets: string[];
}

export interface RecommendationResponse {
  recommendedApproach: {
    openingMessage: string;
    suggestedQuestions: string[];
    likelyObjections: string[];
    nextAction: string;
    bestContactTime: string;
  };
  marketIntelligence?: {
    techStack: string[];
    currentNeed: string;
    hiringSignal: string;
    fundingSignal: string;
    competitorInsight: string[];
    lastVerifiedDate: string;
  };
}

// ─── Helper: snake_case ↔ camelCase conversion ───

function toSnakeCase(obj: Record<string, any>): Record<string, any> {
  const result: Record<string, any> = {};
  for (const [key, value] of Object.entries(obj)) {
    const snakeKey = key.replace(/[A-Z]/g, (m) => `_${m.toLowerCase()}`);
    if (value && typeof value === 'object' && !Array.isArray(value)) {
      result[snakeKey] = toSnakeCase(value);
    } else if (Array.isArray(value)) {
      result[snakeKey] = value.map((v) =>
        v && typeof v === 'object' ? toSnakeCase(v) : v
      );
    } else {
      result[snakeKey] = value;
    }
  }
  return result;
}

/**
 * The backend scores each Opportunity Fit dimension on its own 0-100 scale and
 * weight-averages them into `total` (see backend/app/prompts/scoring_prompt.txt).
 * The rest of the frontend — the seeded demo leads, the score breakdown cards,
 * and the drawer's progress bars — was built assuming each dimension is already
 * pre-weighted (0-35 / 0-30 / 0-20 / 0-15, summing to `total`). This converts a
 * live backend score into that pre-weighted scale once, at the API boundary,
 * so every live result matches the seeded demo data's convention. `total` is
 * left untouched — it's already the correct, backend-computed weighted score.
 */
function normalizeOpportunityFitScale<T extends { buyingIntent: number; icpMatch: number; urgency: number; freshness: number }>(
  fit: T
): T {
  return {
    ...fit,
    buyingIntent: Math.round((fit.buyingIntent / 100) * 35),
    icpMatch: Math.round((fit.icpMatch / 100) * 30),
    urgency: Math.round((fit.urgency / 100) * 20),
    freshness: Math.round((fit.freshness / 100) * 15),
  };
}

function toCamelCase(obj: Record<string, any>): Record<string, any> {
  const result: Record<string, any> = {};
  for (const [key, value] of Object.entries(obj)) {
    const camelKey = key.replace(/_([a-z])/g, (_, c) => c.toUpperCase());
    if (value && typeof value === 'object' && !Array.isArray(value)) {
      result[camelKey] = toCamelCase(value);
    } else if (Array.isArray(value)) {
      result[camelKey] = value.map((v) =>
        v && typeof v === 'object' ? toCamelCase(v) : v
      );
    } else {
      result[camelKey] = value;
    }
  }
  return result;
}

// ─── AI Service Class ───

class AIService {
  private baseUrl: string;

  constructor() {
    this.baseUrl = AI_API_BASE_URL;
  }

  /** Check if the AI backend is reachable */
  async isAvailable(): Promise<boolean> {
    if (DEMO_MODE) return false;
    try {
      const res = await fetch(`${this.baseUrl}/health`, {
        method: 'GET',
        signal: AbortSignal.timeout(3000),
      });
      return res.ok;
    } catch {
      return false;
    }
  }

  /**
   * Run AI-powered lead discovery on requirement texts.
   * Calls POST /api/v1/discover
   */
  async runDiscovery(request: DiscoveryRequest): Promise<DiscoveryResponse> {
    const body = toSnakeCase({
      companyName: request.companyName,
      companyDescription: request.companyDescription,
      services: request.services,
      icp: request.icp,
      requirementTexts: request.requirementTexts,
      minOpportunityFit: request.minOpportunityFit,
    });

    const res = await fetch(`${this.baseUrl}/discover`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });

    if (!res.ok) {
      const error = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(error.detail || `Discovery failed: ${res.status}`);
    }

    const data = await res.json();

    // Transform snake_case backend response to camelCase for frontend
    const leads: Lead[] = (data.leads || []).map((raw: any) => transformLeadFromAPI(raw));

    return {
      job: data.job,
      leads,
    };
  }

  /**
   * Score a single lead with explainable AI.
   * Calls POST /api/v1/score-lead
   */
  async scoreLead(lead: Lead, icp?: ICPConfig, services?: ServiceOffering[]): Promise<ScoringResponse> {
    const body = toSnakeCase({
      prospectName: lead.name,
      jobTitle: lead.title,
      company: lead.company,
      requirementText: lead.requirementText,
      evidenceSnippets: lead.evidenceSnippets,
      sourcePlatform: lead.sourcePlatform,
      icp: icp || {},
      services: services || [],
    });

    const res = await fetch(`${this.baseUrl}/score-lead`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });

    if (!res.ok) {
      const error = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(error.detail || `Scoring failed: ${res.status}`);
    }

    const data = await res.json();
    const scored = toCamelCase(data) as ScoringResponse;
    return { ...scored, opportunityFit: normalizeOpportunityFitScale(scored.opportunityFit) };
  }

  /**
   * Generate AI-powered outreach recommendations.
   * Calls POST /api/v1/recommend-approach
   */
  async getRecommendation(lead: Lead): Promise<RecommendationResponse> {
    const body = toSnakeCase({
      prospectName: lead.name,
      jobTitle: lead.title,
      company: lead.company,
      requirementText: lead.requirementText,
      evidenceSnippets: lead.evidenceSnippets,
      opportunityFit: lead.opportunityFit,
      companyName: 'Futurrizon IT Solutions',
      companyDescription: 'IT consultancy delivering SharePoint Online architecture, M365 migrations, and enterprise Power Platform automation.',
      services: [],
    });

    const res = await fetch(`${this.baseUrl}/recommend-approach`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });

    if (!res.ok) {
      const error = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(error.detail || `Recommendation failed: ${res.status}`);
    }

    const data = await res.json();
    return toCamelCase(data) as RecommendationResponse;
  }
}

/** Transform a snake_case lead from the API into the frontend Lead type */
function transformLeadFromAPI(raw: any): Lead {
  return {
    id: raw.id || `lead_${Date.now()}`,
    name: raw.name || raw.prospect_name || 'Unknown',
    title: raw.title || raw.job_title || '',
    company: {
      name: raw.company?.name || '',
      website: raw.company?.website || '',
      industry: raw.company?.industry || '',
      companySize: raw.company?.company_size || '',
      location: raw.company?.location || '',
      headquarters: raw.company?.headquarters,
      techStack: raw.company?.tech_stack,
      hiringSignal: raw.company?.hiring_signal,
      fundingSignal: raw.company?.funding_signal,
    },
    email: raw.email,
    phone: raw.phone,
    linkedinProfile: raw.linkedin_profile,
    sourcePlatform: raw.source_platform || 'AI Discovery',
    originalRequirementUrl: raw.original_requirement_url || '',
    discoveryDate: raw.discovery_date || new Date().toISOString().slice(0, 10),
    requirementText: raw.requirement_text || '',
    evidenceSnippets: raw.evidence_snippets || [],
    opportunityFit: normalizeOpportunityFitScale({
      buyingIntent: raw.opportunity_fit?.buying_intent ?? 50,
      icpMatch: raw.opportunity_fit?.icp_match ?? 50,
      urgency: raw.opportunity_fit?.urgency ?? 50,
      freshness: raw.opportunity_fit?.freshness ?? 50,
      total: raw.opportunity_fit?.total ?? 50,
      label: raw.opportunity_fit?.label,
      confidence: raw.opportunity_fit?.confidence,
    }),
    outreachReadiness: {
      score: raw.outreach_readiness?.score ?? 30,
      business_email_available: raw.outreach_readiness?.business_email_available ?? false,
      business_phone_verified: raw.outreach_readiness?.business_phone_verified ?? false,
      source_messaging_available: raw.outreach_readiness?.source_messaging_available ?? false,
      timezone_identified: raw.outreach_readiness?.timezone_identified ?? false,
    },
    dataConfidence: raw.data_confidence || 'medium',
    status: raw.status || 'new',
    isDuplicate: raw.is_duplicate || false,
    duplicateOfId: raw.duplicate_of_id,
    recommendedApproach: raw.recommended_approach
      ? {
          openingMessage: raw.recommended_approach.opening_message || '',
          suggestedQuestions: raw.recommended_approach.suggested_questions || [],
          likelyObjections: raw.recommended_approach.likely_objections || [],
          nextAction: raw.recommended_approach.next_action || '',
          bestContactTime: raw.recommended_approach.best_contact_time || '',
        }
      : undefined,
    marketIntelligence: raw.market_intelligence
      ? {
          techStack: raw.market_intelligence.tech_stack || [],
          currentNeed: raw.market_intelligence.current_need || '',
          hiringSignal: raw.market_intelligence.hiring_signal || '',
          fundingSignal: raw.market_intelligence.funding_signal || '',
          competitorInsight: raw.market_intelligence.competitor_insight || [],
          lastVerifiedDate: raw.market_intelligence.last_verified_date || '',
        }
      : undefined,
  };
}

export const aiService = new AIService();
