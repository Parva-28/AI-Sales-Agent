export type DataConfidence = 'high' | 'medium' | 'low';

export type LeadStatus =
  | 'new'
  | 'reviewed'
  | 'in_campaign'
  | 'qualified'
  | 'not_qualified'
  | 'duplicate_review'
  | 'contact_ready'
  | 'follow_up_required';

export interface OpportunityFit {
  buyingIntent: number; // 0-100, weight 35%
  icpMatch: number; // 0-100, weight 30%
  urgency: number; // 0-100, weight 20%
  freshness: number; // 0-100, weight 15%
  total: number; // 0-100 weighted sum
  label?: string; // e.g. "Excellent Fit"
  confidence?: number; // 0-1
}

export interface OutreachReadiness {
  score: number; // 0-100
  business_email_available: boolean;
  business_phone_verified: boolean;
  source_messaging_available: boolean;
  timezone_identified: boolean;
}

export interface CompanyInfo {
  name: string;
  website: string;
  industry: string;
  companySize: string;
  location: string;
  headquarters?: string;
  techStack?: string[];
  hiringSignal?: string;
  fundingSignal?: string;
}

export interface Lead {
  id: string;
  name: string; // prospect_name
  title: string; // job_title
  company: CompanyInfo;
  email?: string;
  phone?: string;
  linkedinProfile?: string;
  sourcePlatform: string; // e.g. "LinkedIn", "Company Website", "Public Directory", "Demo Requirement Feed"
  originalRequirementUrl: string;
  discoveryDate: string;
  requirementText: string;
  evidenceSnippets: string[];
  opportunityFit: OpportunityFit;
  outreachReadiness: OutreachReadiness;
  dataConfidence: DataConfidence;
  status: LeadStatus;
  demo_data?: boolean;
  isDuplicate?: boolean;
  duplicateOfId?: string;
  assignedRepId?: string;
  recommendedApproach?: {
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

export interface CallQualification {
  need: string;
  timeline: string;
  budget: string;
  decisionProcess: string;
}

export interface CallRecord {
  call_id: string;
  lead_id: string;
  prospect_name: string;
  company_name: string;
  status: 'ready' | 'connecting' | 'active' | 'objection' | 'human_handoff' | 'completed' | 'failed' | 'voicemail';
  agent_name: string;
  language: 'en' | 'hi';
  duration_seconds: number;
  outcome: string;
  sentiment: 'Positive' | 'Neutral' | 'Negative';
  qualification: CallQualification;
  summary: string;
  next_best_action: string;
  next_best_action_reasoning: string;
  follow_up_required: boolean;
  created_at: string;
  transcript: {
    speaker: 'agent' | 'prospect' | 'system';
    text: string;
    timestamp: string;
    isObjection?: boolean;
  }[];
  crmPayload?: Record<string, any>;
}

export interface OverviewMetrics {
  opportunities_discovered: number;
  high_intent_leads: number;
  contact_ready: number;
  qualified_calls: number;
  meetings_recommended: number;
  pipeline_delta: string;
}

export interface OnboardingState {
  companyName: string;
  companyWebsite: string;
  industry: string;
  companySize: string;
  location: string;
  description: string;
  services: {
    id: string;
    name: string;
    description: string;
    keywords: string[];
    typicalCustomer: string;
    minProjectSize: string;
  }[];
  icp: {
    targetIndustries: string[];
    targetCompanySizes: string[];
    targetLocations: string[];
    buyerTitles: string[];
    excludedIndustries: string[];
    keywords: string[];
  };
  outreach: {
    language: 'en' | 'hi';
    callingTimezone: string;
    voiceTone: string;
    qualificationQuestions: string[];
    callbackPreference: string;
  };
}

export interface DiscoveryJobResult {
  job_id: string;
  status: 'completed' | 'running';
  records_scanned: number;
  relevant_opportunities: number;
  high_intent_opportunities: number;
  outreach_ready: number;
  filtered_out: number;
  completed_at: string;
}

// --- Role-Based Workspace Access (Demo Auth) ---

export type UserRole = 'individual' | 'business' | 'admin';

export interface AuthUser {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  orgName: string;
  title: string;
}

export interface AuthState {
  isAuthenticated: boolean;
  user: AuthUser | null;
}

// --- Business Workspace: Team & Org Management ---

export type RepStatus = 'active' | 'invited';

export interface TeamMember {
  id: string;
  name: string;
  email: string;
  role: 'rep' | 'manager';
  status: RepStatus;
  joinedDate: string;
}

export interface OrgBilling {
  planTier: 'Business Growth' | 'Business Enterprise';
  seatsUsed: number;
  seatsTotal: number;
  voiceMinutesUsed: number;
  voiceMinutesPool: number;
  renewalDate: string;
}

// --- Admin Workspace: Platform-Wide Tenant Oversight ---

export type TenantPlan = 'Individual Free' | 'Individual Pro' | 'Business Growth' | 'Business Enterprise';
export type TenantStatus = 'active' | 'trial' | 'suspended';

export interface TenantAccount {
  id: string;
  orgName: string;
  ownerEmail: string;
  accountType: 'individual' | 'business';
  plan: TenantPlan;
  seats: number;
  voiceMinutesUsed: number;
  voiceMinutesQuota: number;
  apiCallsThisMonth: number;
  status: TenantStatus;
  createdDate: string;
}

export interface AuditLogEntry {
  id: string;
  actor: string;
  action: string;
  target: string;
  timestamp: string;
}
