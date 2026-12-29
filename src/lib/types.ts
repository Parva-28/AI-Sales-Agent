// Mirrors backend/app/core/serializers.py — the API speaks camelCase.

export type Role = 'owner' | 'member' | 'platform_admin';
export type PlanId = 'trial' | 'starter' | 'growth' | 'enterprise';
export type ValidationStatus = 'pending' | 'approved' | 'rejected' | 'needs_review';

export interface Tenant {
  id: string;
  name: string;
  accountType: 'individual' | 'business';
  plan: PlanId;
  status: 'active' | 'suspended';
  trialEndsAt: string | null;
  leadGenEnabled: boolean;
  callingEnabled: boolean;
  continuousDiscovery: boolean;
  leadQuota: number;
  voiceMinutesQuota: number;
  telephonyMode: 'platform' | 'own';
  twilioFromNumber: string | null;
  ownTelephonyConfigured: boolean;
  /** A number to put callers through to is set (Settings → Calling). */
  handoffConfigured?: boolean;
  /** The person is taking live transfers. */
  handoffAvailable?: boolean;
  createdAt: string;
}

export interface HandoffHours {
  start: string;
  end: string;
  timezone: string;
  weekdaysOnly: boolean;
}

export interface HandoffSettings {
  number: string | null;
  name: string | null;
  available: boolean;
  hours: HandoffHours | null;
  /** Whether a caller asking for a person would be put through right now. */
  availableNow: boolean;
  reason: 'no_number' | 'switched_off' | 'outside_hours' | null;
}

/** ringing | connected | declined | not_answered | busy | failed. Still ringing on an ended call: it ended during the transfer. */
export type TransferStatus = 'ringing' | 'connected' | 'declined' | 'not_answered' | 'busy' | 'failed';

export interface User {
  id: string;
  tenantId: string;
  email: string;
  name: string;
  role: Role;
  isActive: boolean;
  preferredLanguage: string;
  createdAt: string;
  lastLoginAt: string | null;
}

export interface SessionInfo {
  user: User;
  tenant: Tenant;
  onboardingComplete: boolean;
  validationStatus: ValidationStatus;
}

export interface Service {
  name: string;
  description: string;
  keywords: string[];
}

export interface Icp {
  target_industries?: string[];
  company_sizes?: string[];
  locations?: string[];
  buyer_titles?: string[];
  keywords?: string[];
  excluded_industries?: string[];
}

export interface Faq {
  question: string;
  answer: string;
}

export interface BusinessProfile {
  id: string;
  companyName: string;
  website: string;
  industry: string;
  location: string;
  description: string;
  services: Service[];
  valuePropositions: string[];
  icp: Icp;
  faqs: Faq[];
  searchQueries: string[];
  /** Journey step 3: where the AI decided this business's buyers post. Null until planned. */
  buyerChannels: BuyerChannels | null;
  sourceDocuments: { url?: string; title?: string; filename?: string; characters?: number }[];
  validationStatus: ValidationStatus;
  validationReason: string;
  validationConfidence: number;
  reviewedBy: string | null;
  reviewedAt: string | null;
  analyzedAt: string | null;
  updatedAt: string;
  fetchErrors?: string[];
}

export type LeadStatus =
  | 'new'
  | 'reviewed'
  | 'in_campaign'
  | 'contacted'
  | 'callback'
  | 'interested'
  | 'not_interested'
  | 'handed_off'
  | 'do_not_call';

export interface LeadFit {
  intent: number;
  icp: number;
  urgency: number;
  freshness: number;
  total: number;
  label: string;
  reasoning: string;
}

export interface RecommendedApproach {
  openingMessage: string;
  suggestedQuestions: string[];
  likelyObjections: string[];
  nextAction: string;
  bestContactTime: string;
  generatedAt?: string;
}

export interface IntelSource {
  label: string;
  url: string;
}

/** Where one signal came from: a page we read, or the model's inference. */
export interface IntelEvidence {
  basis: 'observed' | 'inferred';
  sources: IntelSource[];
}

export interface MarketIntelligence {
  techStack: string[];
  currentNeed: string;
  hiringSignal: string;
  fundingSignal: string;
  competitorInsight: string[];
  evidence?: Record<string, IntelEvidence>;
  generatedAt?: string;
}

export interface Lead {
  id: string;
  origin: 'discovered' | 'imported' | 'manual' | 'crm';
  prospectName: string | null;
  title: string | null;
  companyName: string | null;
  companyWebsite: string | null;
  companyIndustry: string | null;
  companySize: string | null;
  location: string | null;
  country: string | null;
  timezone: string | null;
  email: string | null;
  phone: string | null;
  linkedinUrl: string | null;
  preferredLanguage: string | null;
  sourcePlatform: string;
  opportunityType: 'tender' | 'project' | 'job' | 'post' | null;
  sourceUrl: string | null;
  sourcePostedAt: string | null;
  requirementTitle: string | null;
  requirementText: string;
  evidenceSnippets: string[];
  fieldSources: Record<string, string>;
  fit: LeadFit;
  dataConfidence: 'high' | 'medium' | 'low';
  recommendedApproach: RecommendedApproach | null;
  marketIntelligence: MarketIntelligence | null;
  enrichedAt: string | null;
  /** Which scraper or provider filled each field after the lead was generated (null: it came with the lead). */
  discoveredContacts: { email: ContactProvider | null; phone: ContactProvider | null };
  /** Contact discovery job status; only on the lead list. */
  enrichmentStatus?: string | null;
  status: LeadStatus;
  interestScore: number;
  isHot: boolean;
  assignedUserId: string | null;
  notes: string;
  createdAt: string;
  updatedAt: string;
  calls?: Call[];
}

// ── Contact discovery (missing email / phone) ──
export type ContactProvider = 'website_contact_scraper' | 'hunter';

export interface ContactEvidence {
  provider: ContactProvider;
  method: 'website_scraping' | 'provider_api';
  sourceUrl: string | null;
  pageKind: 'home' | 'contact' | 'about' | 'team' | 'other' | 'provider';
  section?: string;
  extraction: string;
  snippet: string;
  hunterSources?: string[];
  at: string;
}

export interface DiscoveredContact {
  id: string;
  kind: 'email' | 'phone';
  value: string;
  displayValue: string;
  scope: 'company' | 'person';
  personName: string | null;
  role: string | null;
  method: 'website_scraping' | 'provider_api';
  provider: ContactProvider;
  providerLabel: string;
  providers: ContactProvider[];
  sourceUrl: string | null;
  evidence: ContactEvidence[];
  multipleSources: boolean;
  /** Distinct pages of the company website that show it. */
  pagesSeen: number;
  confidence: 'high' | 'medium' | 'low';
  verificationStatus: 'not_verified' | 'format_checked' | 'provider_reported_valid' | 'provider_reported_accept_all';
  verificationNote: string;
  status: 'applied' | 'alternate' | 'candidate' | 'dismissed';
  reviewReason: string;
  onLead: boolean;
  foundAt: string;
}

export interface DiscoveryEvent {
  at: string;
  tool: string;
  status: string;
  message: string;
  url: string | null;
}

export interface WebsiteCandidate {
  url: string;
  domain: string;
  via: string[];
  title: string;
  score: number;
  reasons: string[];
  error: string;
}

export interface EnrichmentJobView {
  id: string;
  status: string;
  outcome: string | null;
  attempts: number;
  maxAttempts: number;
  message: string;
  originalMissing: ('email' | 'phone')[];
  events: DiscoveryEvent[];
  website: string | null;
  websiteSource: 'lead' | 'user' | 'email_domain' | 'web_search' | 'company_directory' | null;
  websiteCandidates: WebsiteCandidate[];
  /** What the run noticed: js_rendered, website_blocked, hunter_not_configured, hunter_quota_exhausted, … */
  flags: string[];
  nextAttemptAt: string | null;
  createdAt: string | null;
  updatedAt: string | null;
  finishedAt: string | null;
}

export interface ContactDiscoveryView {
  leadId: string;
  leadWebsite: string | null;
  missingNow: ('email' | 'phone')[];
  originalMissing: ('email' | 'phone')[];
  identity: { sufficient: boolean; reason: string };
  job: EnrichmentJobView | null;
  contacts: DiscoveredContact[];
  suppressed: { phone: boolean; email: boolean };
  config: { websiteSearch: boolean; hunter: boolean; workerEnabled: boolean };
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page?: number;
  pageSize?: number;
  platforms?: string[];
}

export interface BuyerChannels {
  sources: { id: string; reason: string }[];
  sites: { domain: string; reason: string }[];
  plannedAt: string;
}

export interface SourceInfo {
  id: string;
  name: string;
  category: string;
  available: boolean;
  requires: string | null;
  /** Searched by default for this business: the AI's channel plan, else the persona defaults. */
  recommended: boolean;
  reason: string | null;
}

/** GET /discovery/schedule — journey step 8, when discovery re-scans on its own. */
export interface DiscoverySchedule {
  enabled: boolean;
  intervalHours: number;
  pausedReason: string | null;
  lastRunAt: string | null;
  lastTrigger: string | null;
  running: boolean;
  nextRunAt: string | null;
}

export interface DiscoveryRun {
  id: string;
  /** What a running run is doing now; null once it has finished. */
  phase?: 'fetching' | 'qualifying' | 'finalising' | null;
  /** 0-100, from the work actually done; 100 once finished. */
  progress?: number;
  trigger: 'manual' | 'scheduled' | 'onboarding';
  status: 'running' | 'completed' | 'failed';
  criteria: { keywords?: string[]; industries?: string[]; locations?: string[]; minFit?: number; queries?: string[]; autoSources?: boolean };
  sources: string[];
  sourceStats: Record<string, { fetched: number; errors: string[]; dropped?: number }>;
  recordsScanned: number;
  relevantFound: number;
  leadsCreated: number;
  duplicatesSkipped: number;
  error: string | null;
  startedAt: string;
  finishedAt: string | null;
}

export type CampaignStatus = 'draft' | 'scheduled' | 'running' | 'paused' | 'completed';

export interface Campaign {
  id: string;
  name: string;
  mode: 'calling_only' | 'leads_and_calling';
  status: CampaignStatus;
  language: string;
  agentName: string;
  objective: string;
  qualifyingQuestions: string[];
  startAt: string | null;
  windowStart: string;
  windowEnd: string;
  respectLeadTimezone: boolean;
  defaultTimezone: string;
  maxAttempts: number;
  retryIntervalMinutes: number;
  voicemailEnabled: boolean;
  voicemailMessage: string;
  recurrence: 'none' | 'daily' | 'weekly' | 'monthly';
  nextRunAt: string | null;
  runCount: number;
  autoEnrollMinFit: number;
  // Call-drop recovery. null means "use the platform default", which is not the
  // same as the value that default currently holds.
  recoveryEnabled: boolean | null;
  recoveryDisconnectSeconds: number | null;
  recoveryInitialDelayMinutes: number | null;
  recoveryFollowupHours: number | null;
  recoveryMaxFollowups: number | null;
  recoveryAutoReply: boolean;
  recoveryAutoCallback: boolean;
  recoveryBusinessHoursOnly: boolean;
  recoveryRequireApproval: boolean;
  recoveryMentionSource: boolean;
  targetRegions: string[];
  createdAt: string;
  stats: Record<string, number>;
}

export interface Enrollment {
  id: string;
  campaignId: string;
  leadId: string;
  status: string;
  outcome: string | null;
  attempts: number;
  lastAttemptAt: string | null;
  nextAttemptAt: string | null;
  callbackAt: string | null;
  lastCallId: string | null;
  skipReason: string | null;
  lead: Lead | null;
}

export interface TelephonyStatus {
  ready: boolean;
  reason: string;
  mode: 'platform' | 'own';
  platformAvailable?: boolean;
  fromNumber?: string | null;
  handoffNumber?: string | null;
  handoff?: HandoffSettings;
  inboundWebhook?: string;
  statusWebhook?: string;
}

export interface CampaignDetail extends Campaign {
  enrollments: Enrollment[];
  calls: Call[];
  telephony: TelephonyStatus;
}

export interface TranscriptLine {
  /** 'system' is never the prospect: either what an answering machine said, or, with
   *  kind 'transfer', the moment the call was put through to a person. */
  speaker: 'agent' | 'prospect' | 'system';
  text: string;
  at: string;
  kind?: string;
  objection?: boolean | null;
  /** The language an agent line was spoken in. */
  lang?: string;
  /** Sentences the claim guard dropped from this agent line before it was spoken. */
  blocked?: string[];
  /** Live transfer lines (kind transfer | transfer_connected | transfer_failed): who it went to. */
  to?: string;
  /** transfer_failed: why nobody took it. */
  reason?: Exclude<TransferStatus, 'ringing' | 'connected'>;
  /** Agent lines: the outcome the agent decided on this line (interested, callback, handoff…). */
  intent?: string;
  /** Agent lines: the call's closing line. */
  end?: boolean;
  /** Agent lines: the prospect spoke over it, and `text` is only what they heard. */
  interrupted?: boolean;
}

/** The prospect changed the call's language; `turn` is the transcript index of what they said. */
export interface LanguageEvent {
  from: string;
  to: string;
  reason: 'explicit' | 'detected';
  turn: number;
  at: string;
}

export interface Call {
  id: string;
  leadId: string | null;
  campaignId: string | null;
  direction: 'outbound' | 'inbound';
  channel: 'phone' | 'web';
  toNumber: string | null;
  fromNumber: string | null;
  status: string;
  answeredBy: string | null;
  /** The language the agent is speaking now (or when the call ended). */
  language: string;
  /** The language the call was started in; the agent follows the prospect from there. */
  initialLanguage: string;
  languageReason: 'initial' | 'explicit' | 'detected';
  languageEvents: LanguageEvent[];
  startedAt: string | null;
  endedAt: string | null;
  durationSeconds: number;
  recordingUrl: string | null;
  turnCount: number;
  analyzed: boolean;
  summary: string;
  sentiment: string | null;
  interestLevel: 'hot' | 'warm' | 'cold' | 'not_interested' | null;
  interestScore: number;
  qualification: Record<string, string>;
  objections: string[];
  questionsAsked: string[];
  nextBestAction: string;
  nextBestActionReason: string;
  callbackRequestedAt: string | null;
  /** A meeting the prospect agreed to on the call (UTC). */
  meetingAt?: string | null;
  outcomeClass?: string | null;
  /** What the attempt achieved with the person, apart from the provider's status. */
  contactOutcome?: ContactOutcome | null;
  dialPurpose?: string | null;
  attemptNumber: number;
  nextRetryAt: string | null;
  retryCancelled: boolean;
  voicemailLeft: boolean;
  transferStatus?: TransferStatus | null;
  transferredAt?: string | null;
  error: string | null;
  createdAt: string;
  lead: { id: string; prospectName: string | null; companyName: string | null; phone: string | null } | null;
  transcript?: TranscriptLine[];
  followUpEmail?: string;
  agentOutcome?: string | null;
  hasRecording?: boolean;
}

export interface AppNotification {
  id: string;
  type: string;
  title: string;
  body: string;
  link: string | null;
  read: boolean;
  createdAt: string;
}

export interface Language {
  code: string;
  name: string;
  naturalVoice: boolean;
  /** On a phone call: 'automatic' switches when asked or when heard; 'on_request' only when asked,
   *  and the request itself must be understood by a recognizer that hears this language alone. */
  phoneSwitching: 'automatic' | 'on_request';
}

export interface AnalyticsOverview {
  periodDays: number;
  kpis: Record<string, number>;
  funnel: { stage: string; value: number }[];
  sources: { source: string; leads: number; avgFit: number; hot: number; interested: number }[];
  fitDistribution: { range: string; count: number }[];
  callOutcomes: Record<string, number>;
  interestLevels: Record<string, number>;
  sentiment: Record<string, number>;
  series: { date: string; leads: number; calls: number; interested: number }[];
  campaigns: Record<string, number>;
  hotProspects: Lead[];
  usage: { voiceMinutesUsed: number; voiceMinutesQuota: number; leadsUsed: number; leadQuota: number };
}

export interface Plan {
  id: PlanId;
  name: string;
  priceMonthly: number;
  leads: number;
  voiceMinutes: number;
  seats: number;
  continuousDiscovery: boolean;
  discoveryIntervalHours: number;
  ownTelephony: boolean;
  features: string[];
}

export interface Subscription {
  tenant: Tenant;
  plan: Plan;
  trialExpired: boolean;
  usage: { leads: number; voiceMinutes: number; aiRequests: number; discoveryRuns: number; apiRequests: number };
  /** stripe = card checkout; invoice = plan changes apply now and are billed outside the platform. */
  paymentProvider: 'stripe' | 'invoice' | null;
}

export type CallVerdict = 'meeting' | 'interested' | 'callback' | 'missed' | 'not_qualified' | 'talked' | 'in_progress';

/** GET /calls/outcomes — one verdict per AI phone call. */
export interface CallOutcome {
  callId: string;
  verdict: CallVerdict;
  calledAt: string | null;
  durationSeconds: number;
  status: string;
  outcomeClass: string | null;
  attempt: number;
  maxAttempts: number | null;
  campaign: { id: string; name: string } | null;
  lead: {
    id: string; prospectName: string | null; companyName: string | null; phone: string | null; email: string | null;
    requirementTitle: string | null; timezone: string | null;
  } | null;
  toNumber: string | null;
  language: string;
  meetingAt: string | null;
  callbackAt: string | null;
  nextTryAt: string | null;
  voicemailLeft: boolean;
  interestLevel: string | null;
  interestScore: number;
  summary: string;
  nextBestAction: string;
  reason: string;
  analyzed: boolean;
}

/** POST /billing/change-plan: a Stripe checkout to follow, or (invoice billing) the updated workspace. */
export interface PlanChangeResult {
  checkoutUrl?: string;
  tenant?: Tenant;
  invoiced?: boolean;
}

export interface AuditEntry {
  id: string;
  tenantId: string | null;
  actorEmail: string;
  action: string;
  targetType: string | null;
  targetId: string | null;
  detail: Record<string, unknown>;
  ip: string | null;
  createdAt: string;
}

export interface FraudFlag {
  id: string;
  tenantId: string | null;
  userId: string | null;
  rule: string;
  severity: 'low' | 'medium' | 'high';
  detail: string;
  resolved: boolean;
  createdAt: string;
}

export interface AdminTenant extends Tenant {
  ownerEmail: string | null;
  validationStatus: ValidationStatus;
  usage: { leads: number; voiceMinutes: number; aiRequests: number };
}

// ── Talent marketplace (individual ↔ company) ──

export type Availability = 'available' | 'open' | 'unavailable';
export type Engagement = 'full_time' | 'part_time' | 'contract' | 'freelance';
export type MatchStatus = 'new' | 'agent_talked' | 'meeting_proposed' | 'meeting_confirmed' | 'declined' | 'closed';

export interface TalentProfile {
  id: string;
  headline: string;
  summary: string;
  skills: string[];
  roleTitles: string[];
  yearsExperience: number;
  seniority: string;
  engagement: Engagement[];
  availability: Availability;
  hoursPerWeek: number;
  noticePeriod: string;
  rateExpectation: string;
  locations: string[];
  remoteOk: boolean;
  languages: string[];
  timezone: string;
  portfolioUrl: string;
  agentName: string;
  hasResumeContext: boolean;
  published: boolean;
  publishedAt: string | null;
  updatedAt: string;
}

export interface TalentFit {
  total: number;
  skills: number;
  experience: number;
  availability: number;
  reasoning: string;
  evidence?: string[];
  gaps?: string[];
}

export interface TalentCard {
  talentTenantId: string;
  name: string;
  headline: string;
  summary: string;
  skills: string[];
  roleTitles: string[];
  yearsExperience: number;
  seniority: string;
  engagement: Engagement[];
  availability: Availability;
  hoursPerWeek: number;
  noticePeriod: string;
  rateExpectation: string;
  locations: string[];
  remoteOk: boolean;
  languages: string[];
  portfolioUrl: string;
  agentName: string;
  fit: TalentFit | null;
}

/** A company person talking to an individual's agent — a different pairing from a call transcript. */
export interface AgentTranscriptLine {
  speaker: 'agent' | 'company';
  text: string;
  at: string;
}

export interface AgentSession {
  id: string;
  matchId: string;
  language: string;
  status: 'in_progress' | 'completed';
  turnCount: number;
  outcome: string | null;
  summary: string;
  questionsAsked: string[];
  openPoints: string[];
  nextStep: string;
  startedAt: string;
  endedAt: string | null;
  durationSeconds: number;
  transcript?: AgentTranscriptLine[];
}

export interface Meeting {
  id: string;
  matchId: string;
  companyTenantId: string;
  talentTenantId: string;
  proposedBy: 'company' | 'talent';
  title: string;
  agenda: string;
  startAt: string;
  durationMinutes: number;
  timezone: string;
  joinUrl: string;
  status: 'proposed' | 'confirmed' | 'declined' | 'cancelled';
  decidedAt: string | null;
  createdAt: string;
  // only on GET /meetings
  side?: 'company' | 'talent';
  withName?: string;
  roleTitle?: string;
}

export interface Match {
  id: string;
  companyTenantId: string;
  talentTenantId: string;
  companyName: string;
  talentName: string;
  createdBy: 'company' | 'talent';
  roleTitle: string;
  roleDescription: string;
  fit: TalentFit;
  evidence: string[];
  gaps: string[];
  status: MatchStatus;
  companyInterest: 'high' | 'medium' | 'low' | 'none' | null;
  talent: TalentCard | null;
  meetings: Meeting[];
  sessions: AgentSession[];
  createdAt: string;
  updatedAt: string;
}


// ── Call-drop recovery ───────────────────────────────────────────────────────

export type RecoveryStatus =
  | 'pending_email' | 'awaiting_approval' | 'email_sent' | 'waiting_reply' | 'replied'
  | 'callback_scheduled' | 'needs_human' | 'no_response' | 'bounced' | 'opted_out'
  | 'completed' | 'cancelled';

export type HandoverReason =
  | 'negative_response' | 'no_response_after_recovery' | 'email_bounced' | 'ai_low_confidence'
  | 'prospect_requested_human' | 'complex_question' | 'manual_review';

export interface RecoveryWorkflow {
  id: string;
  leadId: string;
  campaignId: string | null;
  callId: string;
  status: RecoveryStatus;
  paused: boolean;
  triggerReason: string;
  disconnectSeconds: number;
  sequenceNumber: number;
  initialEmailSentAt: string | null;
  followupCount: number;
  nextFollowupAt: string | null;
  lastReplyAt: string | null;
  replyIntent: string | null;
  replyConfidence: number;
  replySummary: string;
  callbackAt: string | null;
  callbackTimezone: string | null;
  callbackCallId: string | null;
  handoverReason: HandoverReason | null;
  lastError: string | null;
  createdAt: string;
  completedAt: string | null;
}

export interface RecoveryReplyAnalysis {
  intent: string;
  sentiment: string;
  confidence: number;
  interested: boolean;
  callbackRequested: boolean;
  requestedTimeText: string | null;
  resolvedCallbackAt: string | null;
  timezone: string | null;
  requiresHuman: boolean;
  isAutoReply: boolean;
  summary: string;
  questions: string[];
}

export interface RecoveryMessage {
  id: string;
  direction: 'outbound' | 'inbound';
  messageType: string;
  followupNumber: number;
  authoredBy: 'ai' | 'user' | 'prospect';
  fromEmail: string;
  toEmail: string;
  subject: string;
  body: string;
  deliveryStatus: string;
  lastError: string | null;
  sentAt: string | null;
  receivedAt: string | null;
  createdAt: string;
  analysis: RecoveryReplyAnalysis | null;
}

export interface LeadRecovery {
  workflow: RecoveryWorkflow | null;
  messages: RecoveryMessage[];
  attentionReason: HandoverReason | null;
  emailSuppressed: boolean;
}

export interface RecoveryStats {
  immediateDrops: number;
  emailsSent: number;
  replies: number;
  replyRate: number;
  positiveReplies: number;
  callbacksScheduled: number;
  recoveredLeads: number;
  recoveryRate: number;
  noResponse: number;
  optedOut: number;
  bounced: number;
  needsHuman: number;
  awaitingApproval: number;
  pendingApprovals: number;
  questionsAnswered: number;
}

/** One AI-written email held for a person to release. */
export interface EmailDraft {
  id: string;
  leadId: string | null;
  leadName: string;
  leadCompany: string;
  workflowId: string | null;
  campaignId: string | null;
  messageType: string;
  authoredBy: 'ai' | 'user' | 'prospect';
  toEmail: string;
  subject: string;
  body: string;
  approvalStatus: 'not_required' | 'pending' | 'approved' | 'rejected';
  approvedByUserId: string | null;
  approvedAt: string | null;
  reviewNote: string;
  /** Which stored profile facts an AI answer was built from, e.g. `faq:0`. */
  answerSources: string[];
  deliveryStatus: string;
  createdAt: string;
}

export interface DraftQueue {
  drafts: EmailDraft[];
  pendingCount: number;
}

export interface DraftDetail {
  draft: EmailDraft;
  thread: RecoveryMessage[];
}

/** Platform-wide recovery health, for the admin console. */
export interface AdminRecoveryRow extends RecoveryStats {
  tenantId: string;
  tenantName: string;
  failedSends: number;
}

export interface AdminRecovery {
  days: number;
  totals: RecoveryStats & { failedSends: number };
  emailConfigured: boolean;
  oldestPendingApprovalAt: string | null;
  byTenant: AdminRecoveryRow[];
}

// ── Human handoff: booking link by SMS (mirrors core/serializers.py) ──

/** Delivery of one text message. Only ever moves forward. A prospect's reply is 'received'. */
export type SmsStatus = 'queued' | 'processed' | 'sent' | 'delivered' | 'failed' | 'received';

export interface SmsRecord {
  id: string;
  /** inbound = the prospect's reply, from the gateway phone's signed webhook */
  direction: 'outbound' | 'inbound';
  purpose: 'booking_link' | 'resend' | 'test' | 'reply';
  provider: string;
  recipient: string;
  body: string;
  status: SmsStatus;
  providerState: string;
  attempts: number;
  lastError: string;
  submittedAt: string | null;
  sentAt: string | null;
  deliveredAt: string | null;
  createdAt: string;
  updatedAt: string;
}

/** Where a booking link stands, as one word. Separate from how its text fared. */
export type BookingStage =
  | 'waiting'
  | 'followup_scheduled'
  | 'followup_calling'
  | 'followup_completed'
  | 'booked'
  | 'paused'
  | 'stopped'
  | 'expired';

export interface BookingInvite {
  id: string;
  leadId: string;
  campaignId: string | null;
  sourceCallId: string;
  phone: string;
  reason: string;
  status: 'waiting' | 'booked' | 'paused' | 'stopped' | 'expired';
  stage: BookingStage;
  bookingUrl: string;
  consentRecordedAt: string | null;
  sentAt: string | null;
  firstOpenedAt: string | null;
  lastOpenedAt: string | null;
  bookedAt: string | null;
  meetingStartAt: string | null;
  matchMethod: 'token' | 'email' | 'phone' | null;
  followupCount: number;
  maxFollowupCalls: number;
  /** Why automatic follow-up calls are off on this server, or null when they are on. */
  followupsOff: string | null;
  nextFollowupAt: string | null;
  lastFollowupCall: { id: string; status: string; startedAt: string | null } | null;
  stoppedAt: string | null;
  stopReason: string | null;
  expiresAt: string;
  error: string;
  sms: SmsRecord[];
  createdAt: string;
}

/** GET /bookings/settings */
export interface BookingSettings {
  ready: boolean;
  reason: string | null;
  followupsOff: string | null;
  /** SMSGATE_WEBHOOK_SIGNING_KEY is set, so signed STOP replies can be accepted */
  repliesConfigured: boolean;
  devicePinned: boolean;
  lastReplyAt: string | null;
  smsConfigured: boolean;
  calendlyConfigured: boolean;
  eventUrl: string;
  defaultEventUrl: string;
  effectiveEventUrl: string;
  followupMinutes: number;
  maxFollowupCalls: number;
  defaultFollowupMinutes: number;
  defaultMaxFollowupCalls: number;
}

/** GET /public/booking/:token — the only facts the public page receives. */
export interface PublicBooking {
  status: 'open' | 'booked' | 'expired' | 'unavailable';
  companyName: string;
  firstName: string;
  calendlyUrl: string | null;
  meetingStartAt: string | null;
  expiresAt: string;
}

/** GET /bookings/meetings — a meeting a prospect booked through the texted link. */
export interface SalesMeeting {
  inviteId: string;
  leadId: string;
  leadName: string;
  companyName: string | null;
  phone: string | null;
  title: string;
  startAt: string | null;
  endAt: string | null;
  joinUrl: string | null;
  inviteeEmail: string | null;
  /** cancelled = cancelled or moved in Calendly */
  status: 'scheduled' | 'cancelled';
  /** false when Calendly could not be asked; the stored time is shown */
  detailsAvailable: boolean;
  sourceCallId: string;
  bookedAt: string | null;
}

/** A CRM a workspace can connect in Settings → CRM & integrations. */
export type CrmProvider = 'hubspot' | 'zoho' | 'pipedrive';

export interface CrmCard {
  id: CrmProvider;
  name: string;
  connected: boolean;
  /** The organisation or company the credentials belong to. */
  account: string | null;
  connectedAt: string | null;
  lastSyncAt: string | null;
  lastError: string;
}

/** GET /integrations */
export interface IntegrationStatus {
  webhookUrl: string | null;
  hubspotConnected: boolean;
  crms: CrmCard[];
  zoho: { regions: { id: string; label: string }[]; scopes: string };
  apiKeyPrefix: string | null;
  events: string[];
  secret?: string | null;
  apiKey?: string;
}

// ── Missed-call follow-up (GET /leads/:id/followup) ──

export type ContactOutcome =
  | 'conversation'
  | 'busy'
  | 'unreachable'
  | 'no_answer'
  | 'voicemail'
  | 'ended_before_conversation'
  | 'conversation_interrupted'
  | 'callback_requested'
  | 'invalid_number'
  | 'technical_failure'
  | 'not_interested';

export type FollowupState =
  | 'idle'
  | 'retry_scheduled'
  | 'callback_scheduled'
  | 'dialing'
  | 'awaiting_reply'
  | 'awaiting_confirmation'
  | 'email_only'
  | 'done'
  | 'cancelled'
  | 'stopped';

export interface FollowupView {
  leadId: string;
  enabled: boolean;
  /** AUTOMATIC_CALLS_PAUSED on the server: nothing is dialled automatically. */
  automaticCallsPaused: boolean;
  state: FollowupState;
  stopReason: string | null;
  note: string;
  latestOutcome: ContactOutcome | null;
  latestCallId: string | null;
  latestProviderStatus: string | null;
  lastAttemptAt: string | null;
  nextAttemptAt: string | null;
  /** automatic | lead_requested | manual */
  nextSource: string | null;
  retryReason: string | null;
  proposedAt: string | null;
  timezone: string;
  callingHours: string;
  attemptsToday: number;
  maxAttemptsPerDay: number;
  attemptNumber: number;
  email: {
    available: boolean;
    reason: string | null;
    warning: string | null;
    latest: {
      id: string;
      status: string;
      to: string;
      /** followup = the missed-call email; recovery = the call-drop recovery email that stands in for it. */
      kind: 'followup' | 'recovery';
      subject: string;
      createdAt: string | null;
      sentAt: string | null;
      error: string;
      callId: string | null;
    } | null;
  };
  sms: {
    available: boolean;
    reason: string | null;
    latest: {
      id: string;
      status: string;
      to: string;
      purpose: string;
      createdAt: string | null;
      sentAt: string | null;
      deliveredAt: string | null;
      error: string;
      body: string;
    } | null;
  };
  replies: { id: string; body: string; receivedAt: string | null }[];
  /** Every text to and from this lead, oldest first. */
  smsThread: { id: string; direction: 'inbound' | 'outbound'; body: string; status: string; purpose: string; at: string | null; error: string }[];
}

export type JourneyStageKey = 'find' | 'check' | 'practise' | 'call' | 'review' | 'follow_up';

/** GET /analytics/journey: how far the workspace has got, from its own data. */
export interface Journey {
  stages: { key: JourneyStageKey; count: number; done: boolean }[];
  /** Why AI calling cannot start yet, if it cannot. */
  callBlocker: 'plan' | 'review' | 'rejected' | 'telephony' | null;
  leadGenEnabled: boolean;
}
