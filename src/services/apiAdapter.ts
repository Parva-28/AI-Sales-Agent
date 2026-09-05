import type { Lead, CallRecord, OverviewMetrics, DiscoveryJobResult, OnboardingState, TeamMember, OrgBilling, TenantAccount, TenantPlan, AuditLogEntry } from '../types';
import { INITIAL_LEADS } from '../mocks/seedLeads';
import { COMPLETED_DEMO_CALL } from '../mocks/mockCalls';
import { VERTICAL_ANCHOR } from '../config/constants';

const STORAGE_KEY = 'ai_sales_agent_demo_state_v4';

export interface DemoState {
  leads: Lead[];
  calls: CallRecord[];
  onboarding: OnboardingState;
  discoveryRan: boolean;
  selectedScenario: 'default' | 'before_discovery' | 'ranked_leads' | 'before_call' | 'completed_call';
  team: TeamMember[];
  billing: OrgBilling;
  tenants: TenantAccount[];
  auditLog: AuditLogEntry[];
}

const DEFAULT_TEAM: TeamMember[] = [
  { id: 'rep_001', name: 'Marcus Chen', email: 'marcus.chen@futurrizon-it.example', role: 'manager', status: 'active', joinedDate: '2025-11-03' },
  { id: 'rep_002', name: 'Aisha Rahman', email: 'aisha.rahman@futurrizon-it.example', role: 'rep', status: 'active', joinedDate: '2026-01-14' },
  { id: 'rep_003', name: 'Diego Fernandez', email: 'diego.fernandez@futurrizon-it.example', role: 'rep', status: 'active', joinedDate: '2026-02-02' },
  { id: 'rep_004', name: 'Naomi Foster', email: 'naomi.foster@futurrizon-it.example', role: 'rep', status: 'invited', joinedDate: '2026-08-28' }
];

const DEFAULT_BILLING: OrgBilling = {
  planTier: 'Business Growth',
  seatsUsed: 4,
  seatsTotal: 10,
  voiceMinutesUsed: 142,
  voiceMinutesPool: 500,
  renewalDate: '2026-10-01'
};

const DEFAULT_TENANTS: TenantAccount[] = [
  { id: 'tenant_001', orgName: 'Futurrizon IT Solutions', ownerEmail: 'priya.nandakumar@futurrizon-it.example', accountType: 'business', plan: 'Business Growth', seats: 10, voiceMinutesUsed: 142, voiceMinutesQuota: 500, apiCallsThisMonth: 8420, status: 'active', createdDate: '2025-11-03' },
  { id: 'tenant_002', orgName: 'Blake Digital Consulting', ownerEmail: 'jordan@independent-consulting.example', accountType: 'individual', plan: 'Individual Pro', seats: 1, voiceMinutesUsed: 38, voiceMinutesQuota: 100, apiCallsThisMonth: 1210, status: 'active', createdDate: '2026-01-22' },
  { id: 'tenant_003', orgName: 'Northwind Cloud Advisory', ownerEmail: 'ops@northwindcloud.example', accountType: 'business', plan: 'Business Enterprise', seats: 25, voiceMinutesUsed: 2140, voiceMinutesQuota: 3000, apiCallsThisMonth: 34110, status: 'active', createdDate: '2025-06-18' },
  { id: 'tenant_004', orgName: 'Ferra Analytics', ownerEmail: 'hello@ferraanalytics.example', accountType: 'individual', plan: 'Individual Free', seats: 1, voiceMinutesUsed: 12, voiceMinutesQuota: 25, apiCallsThisMonth: 340, status: 'trial', createdDate: '2026-08-20' },
  { id: 'tenant_005', orgName: 'Summit Ridge Consulting', ownerEmail: 'admin@summitridge.example', accountType: 'business', plan: 'Business Growth', seats: 8, voiceMinutesUsed: 305, voiceMinutesQuota: 500, apiCallsThisMonth: 6290, status: 'active', createdDate: '2026-08-14' },
  { id: 'tenant_006', orgName: 'Lonestar Systems Group', ownerEmail: 'billing@lonestarsystems.example', accountType: 'individual', plan: 'Individual Free', seats: 1, voiceMinutesUsed: 25, voiceMinutesQuota: 25, apiCallsThisMonth: 90, status: 'suspended', createdDate: '2026-04-09' }
];

const DEFAULT_AUDIT_LOG: AuditLogEntry[] = [
  { id: 'audit_006', actor: 'Sam Whitfield', action: 'Suspended tenant for failed payment', target: 'Lonestar Systems Group', timestamp: '2026-08-30T14:12:00Z' },
  { id: 'audit_005', actor: 'System', action: 'Auto-upgraded plan tier', target: 'Northwind Cloud Advisory → Business Enterprise', timestamp: '2026-08-25T09:40:00Z' },
  { id: 'audit_004', actor: 'Sam Whitfield', action: 'Approved trial extension', target: 'Ferra Analytics', timestamp: '2026-08-20T11:05:00Z' },
  { id: 'audit_003', actor: 'System', action: 'New tenant onboarded', target: 'Summit Ridge Consulting', timestamp: '2026-08-14T16:30:00Z' },
  { id: 'audit_002', actor: 'Sam Whitfield', action: 'Reset voice minute quota', target: 'Futurrizon IT Solutions', timestamp: '2026-08-10T08:55:00Z' },
  { id: 'audit_001', actor: 'System', action: 'Flagged approaching seat limit', target: 'Blake Digital Consulting', timestamp: '2026-08-05T13:20:00Z' }
];

const DEFAULT_ONBOARDING: OnboardingState = {
  companyName: VERTICAL_ANCHOR.companyName,
  companyWebsite: "https://futurrizon-it.example",
  industry: "IT Services & Enterprise Consulting",
  companySize: "51-200",
  location: "London, UK",
  description: "Specialized IT consultancy delivering SharePoint Online architecture, M365 migrations, and enterprise Power Platform automation.",
  services: [
    {
      id: "srv_01",
      name: "SharePoint Online Implementation",
      description: "Custom intranet portals, document governance, and SharePoint Online setup.",
      keywords: ["SharePoint Online", "Intranet", "Document Management"],
      typicalCustomer: "Mid-Market & Enterprise (100-5000 seats)",
      minProjectSize: "$15,000"
    },
    {
      id: "srv_02",
      name: "Microsoft 365 Legacy Migration",
      description: "Seamless data migration from on-premise SharePoint 2013/2016 and legacy file shares to M365.",
      keywords: ["Migration", "Legacy Systems", "SharePoint Server", "M365"],
      typicalCustomer: "Companies retiring on-premise infrastructure",
      minProjectSize: "$25,000"
    },
    {
      id: "srv_03",
      name: "Workflow & Power Platform Automation",
      description: "Automating manual business processes using Power Automate and custom applications.",
      keywords: ["Power Automate", "Workflow Automation", "Power Apps"],
      typicalCustomer: "Operations teams with manual approval bottlenecks",
      minProjectSize: "$10,000"
    }
  ],
  icp: {
    targetIndustries: ["Business Services", "Healthcare", "Financial Services", "Logistics", "Retail"],
    targetCompanySizes: ["51-200", "201-500", "501-1000", "1001-5000"],
    targetLocations: ["United Kingdom", "United States", "Europe", "Singapore"],
    buyerTitles: ["Head of Digital Workplace", "CIO", "Director of IT", "VP of Enterprise Technology"],
    excludedIndustries: ["Cryptocurrency", "Gambling", "Consumer Gaming"],
    keywords: ["SharePoint", "Microsoft 365", "Migration", "Intranet", "Power Automate"]
  },
  outreach: {
    language: "en",
    callingTimezone: "GMT / UTC+0",
    voiceTone: "Professional, concise and consultative",
    qualificationQuestions: [
      "What is your target timeline for retiring legacy document systems?",
      "Do you have existing budget allocated for SharePoint Online consulting?",
      "Are you open to a 30-minute technical scope consultation this week?"
    ],
    callbackPreference: "Business Hours (9 AM - 5 PM)"
  }
};

class ApiAdapter {
  private getState(): DemoState {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      const initial: DemoState = {
        leads: INITIAL_LEADS,
        calls: [COMPLETED_DEMO_CALL],
        onboarding: DEFAULT_ONBOARDING,
        discoveryRan: true,
        selectedScenario: 'default',
        team: DEFAULT_TEAM,
        billing: DEFAULT_BILLING,
        tenants: DEFAULT_TENANTS,
        auditLog: DEFAULT_AUDIT_LOG
      };
      localStorage.setItem(STORAGE_KEY, JSON.stringify(initial));
      return initial;
    }
    try {
      return JSON.parse(raw);
    } catch {
      return {
        leads: INITIAL_LEADS,
        calls: [COMPLETED_DEMO_CALL],
        onboarding: DEFAULT_ONBOARDING,
        discoveryRan: true,
        selectedScenario: 'default',
        team: DEFAULT_TEAM,
        billing: DEFAULT_BILLING,
        tenants: DEFAULT_TENANTS,
        auditLog: DEFAULT_AUDIT_LOG
      };
    }
  }

  private saveState(state: DemoState): void {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  }

  private delay<T>(data: T, ms: number = 300): Promise<T> {
    return new Promise((resolve) => setTimeout(() => resolve(data), ms));
  }

  // --- API METHODS ---

  async getOverviewMetrics(): Promise<OverviewMetrics> {
    const state = this.getState();
    const discovered = state.leads.length;
    const highIntent = state.leads.filter((l) => l.opportunityFit.total >= 80).length;
    const contactReady = state.leads.filter((l) => l.outreachReadiness.score >= 70).length;
    const qualifiedCalls = state.calls.filter((c) => c.status === 'completed' && c.outcome.includes('Qualified')).length;
    const meetingsRecommended = state.calls.filter((c) => c.follow_up_required).length;

    return this.delay({
      opportunities_discovered: discovered,
      high_intent_leads: highIntent,
      contact_ready: contactReady,
      qualified_calls: qualifiedCalls,
      meetings_recommended: meetingsRecommended,
      pipeline_delta: "+$140,000 (SharePoint & M365 Pipeline)"
    });
  }

  async runDiscovery(): Promise<DiscoveryJobResult> {
    const state = this.getState();
    state.discoveryRan = true;
    this.saveState(state);

    return this.delay(
      {
        job_id: `discovery_job_${Date.now()}`,
        status: "completed",
        records_scanned: 20,
        relevant_opportunities: 7,
        high_intent_opportunities: 5,
        outreach_ready: 4,
        filtered_out: 13,
        completed_at: new Date().toISOString()
      },
      1200
    );
  }

  async getLeads(filters?: { search?: string; minScore?: number; status?: string; source?: string; domain?: string }): Promise<Lead[]> {
    const state = this.getState();
    let result = [...state.leads];

    if (filters?.search) {
      const q = filters.search.toLowerCase();
      result = result.filter(
        (l) =>
          l.name.toLowerCase().includes(q) ||
          l.company.name.toLowerCase().includes(q) ||
          l.requirementText.toLowerCase().includes(q)
      );
    }
    if (filters?.minScore) {
      result = result.filter((l) => l.opportunityFit.total >= filters.minScore!);
    }
    if (filters?.status && filters.status !== 'all') {
      result = result.filter((l) => l.status === filters.status);
    }
    if (filters?.source && filters.source !== 'all') {
      result = result.filter((l) => l.sourcePlatform === filters.source);
    }
    if (filters?.domain && filters.domain !== 'all') {
      const d = filters.domain.toLowerCase();
      result = result.filter((l) => {
        const ind = (l.company.industry || '').toLowerCase();
        const req = (l.requirementText || '').toLowerCase();
        const tech = (l.company.techStack || []).map(t => t.toLowerCase()).join(' ');
        if (d === 'medical' || d === 'healthcare') {
          return ind.includes('health') || ind.includes('medical') || ind.includes('device') || req.includes('ehr') || req.includes('hipaa') || req.includes('fhir');
        }
        if (d === 'cloud' || d === 'tech') {
          return ind.includes('tech') || ind.includes('saas') || ind.includes('cloud') || req.includes('kubernetes') || req.includes('aws') || req.includes('terraform');
        }
        if (d === 'ai') {
          return ind.includes('ai') || ind.includes('machine learning') || req.includes('rag') || req.includes('llm') || tech.includes('pytorch');
        }
        if (d === 'fintech' || d === 'banking') {
          return ind.includes('finan') || ind.includes('bank') || req.includes('iso 20022') || req.includes('ledger') || req.includes('payment');
        }
        if (d === 'sharepoint') {
          return req.includes('sharepoint') || req.includes('m365') || req.includes('power automate');
        }
        return true;
      });
    }

    // Sort by Opportunity Fit descending
    result.sort((a, b) => b.opportunityFit.total - a.opportunityFit.total);

    return this.delay(result, 250);
  }

  async getLeadById(id: string): Promise<Lead | null> {
    const state = this.getState();
    const found = state.leads.find((l) => l.id === id);
    return this.delay(found || null, 200);
  }

  async markLeadReviewed(id: string): Promise<Lead> {
    const state = this.getState();
    const index = state.leads.findIndex((l) => l.id === id);
    if (index === -1) throw new Error("Lead not found");
    
    state.leads[index].status = "reviewed";
    this.saveState(state);
    return this.delay(state.leads[index], 200);
  }

  async confirmDuplicateDistinct(id: string): Promise<Lead> {
    const state = this.getState();
    const index = state.leads.findIndex((l) => l.id === id);
    if (index === -1) throw new Error("Lead not found");

    state.leads[index].status = "reviewed";
    state.leads[index].isDuplicate = false;
    this.saveState(state);
    return this.delay(state.leads[index], 300);
  }

  async addLeadToCampaign(id: string): Promise<Lead> {
    const state = this.getState();
    const index = state.leads.findIndex((l) => l.id === id);
    if (index === -1) throw new Error("Lead not found");

    state.leads[index].status = "in_campaign";
    this.saveState(state);
    return this.delay(state.leads[index], 200);
  }

  async addCallRecord(call: CallRecord): Promise<CallRecord> {
    const state = this.getState();
    const existingIdx = state.calls.findIndex((c) => c.call_id === call.call_id);
    if (existingIdx >= 0) {
      state.calls[existingIdx] = call;
    } else {
      state.calls.unshift(call);
    }

    // Update lead status to follow_up_required if qualified
    const leadIdx = state.leads.findIndex((l) => l.id === call.lead_id);
    if (leadIdx >= 0 && call.status === 'completed') {
      state.leads[leadIdx].status = 'follow_up_required';
    }

    this.saveState(state);
    return this.delay(call, 300);
  }

  async getCalls(): Promise<CallRecord[]> {
    const state = this.getState();
    return this.delay(state.calls, 200);
  }

  async getCallById(callId: string): Promise<CallRecord | null> {
    const state = this.getState();
    const found = state.calls.find((c) => c.call_id === callId);
    return this.delay(found || null, 200);
  }

  async saveOnboarding(data: OnboardingState): Promise<OnboardingState> {
    const state = this.getState();
    state.onboarding = data;
    this.saveState(state);
    return this.delay(data, 400);
  }

  async getOnboarding(): Promise<OnboardingState> {
    const state = this.getState();
    return this.delay(state.onboarding, 150);
  }

  // --- Business Workspace: Team & Org ---

  async getTeamMembers(): Promise<TeamMember[]> {
    const state = this.getState();
    return this.delay(state.team, 200);
  }

  async inviteTeamMember(input: { name: string; email: string }): Promise<TeamMember> {
    const state = this.getState();
    const member: TeamMember = {
      id: `rep_${Date.now()}`,
      name: input.name,
      email: input.email,
      role: 'rep',
      status: 'invited',
      joinedDate: new Date().toISOString().slice(0, 10)
    };
    state.team.push(member);
    this.saveState(state);
    return this.delay(member, 300);
  }

  async removeTeamMember(id: string): Promise<void> {
    const state = this.getState();
    state.team = state.team.filter((m) => m.id !== id);
    // Unassign any leads held by the removed rep so nothing points at a dangling id
    state.leads = state.leads.map((l) => (l.assignedRepId === id ? { ...l, assignedRepId: undefined } : l));
    this.saveState(state);
    return this.delay(undefined, 200);
  }

  async assignLeadToRep(leadId: string, repId: string | null): Promise<Lead> {
    const state = this.getState();
    const index = state.leads.findIndex((l) => l.id === leadId);
    if (index === -1) throw new Error("Lead not found");

    state.leads[index].assignedRepId = repId ?? undefined;
    this.saveState(state);
    return this.delay(state.leads[index], 200);
  }

  async getOrgBilling(): Promise<OrgBilling> {
    const state = this.getState();
    return this.delay(state.billing, 150);
  }

  async getOrgAnalyticsRollup(): Promise<{
    perRep: { repId: string; repName: string; leadsAssigned: number; callsCompleted: number; qualifiedRate: number }[];
    unassignedLeadCount: number;
  }> {
    const state = this.getState();

    const perRep = state.team.map((rep) => {
      const repLeads = state.leads.filter((l) => l.assignedRepId === rep.id);
      const repLeadIds = new Set(repLeads.map((l) => l.id));
      const repCalls = state.calls.filter((c) => repLeadIds.has(c.lead_id));
      const completedCalls = repCalls.filter((c) => c.status === 'completed');
      const qualifiedCalls = completedCalls.filter((c) => c.outcome.includes('Qualified'));

      return {
        repId: rep.id,
        repName: rep.name,
        leadsAssigned: repLeads.length,
        callsCompleted: completedCalls.length,
        qualifiedRate: completedCalls.length > 0 ? Math.round((qualifiedCalls.length / completedCalls.length) * 100) : 0
      };
    });

    const unassignedLeadCount = state.leads.filter((l) => !l.assignedRepId).length;

    return this.delay({ perRep, unassignedLeadCount }, 250);
  }

  // --- Admin Workspace: Platform-Wide Tenant Oversight ---

  private appendAuditEntry(state: DemoState, actor: string, action: string, target: string): void {
    state.auditLog.unshift({
      id: `audit_${Date.now()}`,
      actor,
      action,
      target,
      timestamp: new Date().toISOString()
    });
  }

  async getTenants(): Promise<TenantAccount[]> {
    const state = this.getState();
    return this.delay(state.tenants, 200);
  }

  async updateTenantPlan(tenantId: string, plan: TenantPlan): Promise<TenantAccount> {
    const state = this.getState();
    const index = state.tenants.findIndex((t) => t.id === tenantId);
    if (index === -1) throw new Error("Tenant not found");

    state.tenants[index].plan = plan;
    this.appendAuditEntry(state, 'Sam Whitfield', 'Changed plan tier', `${state.tenants[index].orgName} → ${plan}`);
    this.saveState(state);
    return this.delay(state.tenants[index], 250);
  }

  async suspendTenant(tenantId: string): Promise<TenantAccount> {
    const state = this.getState();
    const index = state.tenants.findIndex((t) => t.id === tenantId);
    if (index === -1) throw new Error("Tenant not found");

    state.tenants[index].status = 'suspended';
    this.appendAuditEntry(state, 'Sam Whitfield', 'Suspended tenant', state.tenants[index].orgName);
    this.saveState(state);
    return this.delay(state.tenants[index], 250);
  }

  async reactivateTenant(tenantId: string): Promise<TenantAccount> {
    const state = this.getState();
    const index = state.tenants.findIndex((t) => t.id === tenantId);
    if (index === -1) throw new Error("Tenant not found");

    state.tenants[index].status = 'active';
    this.appendAuditEntry(state, 'Sam Whitfield', 'Reactivated tenant', state.tenants[index].orgName);
    this.saveState(state);
    return this.delay(state.tenants[index], 250);
  }

  async getAuditLog(): Promise<AuditLogEntry[]> {
    const state = this.getState();
    return this.delay(state.auditLog, 200);
  }

  async getPlatformUsageSummary(): Promise<{
    totalTenants: number;
    totalVoiceMinutes: number;
    totalApiCalls: number;
    mrrEstimate: string;
  }> {
    const state = this.getState();
    const planMrr: Record<TenantPlan, number> = {
      'Individual Free': 0,
      'Individual Pro': 49,
      'Business Growth': 499,
      'Business Enterprise': 1999
    };
    const totalVoiceMinutes = state.tenants.reduce((sum, t) => sum + t.voiceMinutesUsed, 0);
    const totalApiCalls = state.tenants.reduce((sum, t) => sum + t.apiCallsThisMonth, 0);
    const mrr = state.tenants
      .filter((t) => t.status !== 'suspended')
      .reduce((sum, t) => sum + planMrr[t.plan], 0);

    return this.delay(
      {
        totalTenants: state.tenants.length,
        totalVoiceMinutes,
        totalApiCalls,
        mrrEstimate: `$${mrr.toLocaleString()}`
      },
      200
    );
  }

  resetDemo(): void {
    localStorage.removeItem(STORAGE_KEY);
  }
}

export const apiAdapter = new ApiAdapter();
