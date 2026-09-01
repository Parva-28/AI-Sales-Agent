import type { Lead, CallRecord, OverviewMetrics, DiscoveryJobResult, OnboardingState } from '../types';
import { INITIAL_LEADS } from '../mocks/seedLeads';
import { COMPLETED_DEMO_CALL } from '../mocks/mockCalls';
import { VERTICAL_ANCHOR } from '../config/constants';

const STORAGE_KEY = 'ai_sales_agent_demo_state_v1';

export interface DemoState {
  leads: Lead[];
  calls: CallRecord[];
  onboarding: OnboardingState;
  discoveryRan: boolean;
  selectedScenario: 'default' | 'before_discovery' | 'ranked_leads' | 'before_call' | 'completed_call';
}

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
        selectedScenario: 'default'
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
        selectedScenario: 'default'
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

  async getLeads(filters?: { search?: string; minScore?: number; status?: string; source?: string }): Promise<Lead[]> {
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

  resetDemo(): void {
    localStorage.removeItem(STORAGE_KEY);
  }
}

export const apiAdapter = new ApiAdapter();
