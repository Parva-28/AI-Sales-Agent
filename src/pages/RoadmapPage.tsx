import React from 'react';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { CheckCircle2, ArrowRight, MapPin, Sparkles } from 'lucide-react';

export const RoadmapPage: React.FC = () => {
  const builtCapabilities = [
    "Deterministic In-Memory Demo Dataset (17 Seeded Benchmark Leads)",
    "Vertical Anchor: IT Services Agency (SharePoint Online & Microsoft 365)",
    "Compliant Sourcing Copy Enforcement (No scraping claim)",
    "Explainable Opportunity Fit Scoring (0-100 derived from 4 weighted criteria)",
    "Score Breakdown Drawer with Animated Ring Fill (0E7C86 Evidence Color)",
    "Outreach Readiness Scoring & Safe Missing Contact Fallbacks",
    "Duplicate Record Verification Workflow & Resolution Banner",
    "Voice Qualification Simulator (Maya Agent with Waveform & State Machine)",
    "Human-in-the-Loop Escalation Control & Full Context Handoff Card",
    "Call Outcome View (Transcript Timeline, Sentiment, CRM Payload JSON)",
    "Onboarding 5-Step Setup Wizard with 4-Step Processing Pulse",
    "Analytics Funnel, Score Distribution & Source Performance Charts",
    "Multilingual Proof of Concept (English fully shipped, Hindi POC script)",
    "Role-Based Demo Workspaces (Individual / Business / Admin)",
    "Business Workspace: Rep Roster, Lead Assignment & Org Analytics Rollup",
    "Platform Admin: Tenant Directory, Plan Tier Control & Usage Billing",
    "Platform Admin: Live Audit Log of Governance Actions"
  ];

  const upcomingRoadmap = [
    "Live Compliant LinkedIn & X Official API Connectors",
    "Continuous Background Lead Monitoring & Notification Alerts",
    "Verified 3rd-Party Contact Data Providers (ZoomInfo / Clearbit API)",
    "Full Multilingual Coverage (Spanish, German, French, Japanese)",
    "Bidirectional Native CRM Sync (HubSpot & Salesforce App Exchange)",
    "Native Mobile App for On-the-Go Sales Rep Escalations",
    "Campaign Scheduling & Automatic Retry Orchestration",
    "Server-Enforced RBAC, SAML SSO & OAuth2 User Management (today's role switch is a client-side demo, not backend-enforced auth)",
    "Automated Billing, Usage Metering & Stripe Integration",
    "Real-time Fraud Detection & SOC-2 / ISO-27001 Security Certification"
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border-b border-border-hairline pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-base font-semibold text-text-primary tracking-tight">
              Product Capabilities Architecture & Roadmap
            </h2>
            <Badge variant="evidence" size="sm">Honest Product Story</Badge>
          </div>
          <p className="text-xs text-text-secondary mt-0.5">
            Transparent comparison of Hackathon Prototype capabilities vs. Enterprise Expansion Phase
          </p>
        </div>

        <Badge variant="brand" size="md" icon={<MapPin className="w-3.5 h-3.5" />}>
          Futurrizon Technologies
        </Badge>
      </div>

      {/* Two-Column Comparison View */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Built Now Column */}
        <Card padding="md" className="space-y-4 border-evidence/30 bg-evidence-tint/20">
          <div className="flex items-center justify-between border-b border-evidence/20 pb-3">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-5 h-5 text-evidence" />
              <h3 className="text-sm font-semibold text-text-primary">
                Built Now (Hackathon Prototype)
              </h3>
            </div>
            <Badge variant="evidence" size="sm">
              {builtCapabilities.length} Fully Functional Features
            </Badge>
          </div>

          <ul className="space-y-2.5 text-xs text-text-primary">
            {builtCapabilities.map((cap, i) => (
              <li key={i} className="flex items-start gap-2">
                <CheckCircle2 className="w-4 h-4 text-evidence shrink-0 mt-0.5" />
                <span className="leading-snug">{cap}</span>
              </li>
            ))}
          </ul>
        </Card>

        {/* Enterprise Expansion Column */}
        <Card padding="md" className="space-y-4 border-brand/20 bg-brand-tint/20">
          <div className="flex items-center justify-between border-b border-brand/15 pb-3">
            <div className="flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-brand" />
              <h3 className="text-sm font-semibold text-text-primary">
                Next Phase (Enterprise Roadmap)
              </h3>
            </div>
            <Badge variant="brand" size="sm">
              {upcomingRoadmap.length} Planned Modules
            </Badge>
          </div>

          <ul className="space-y-2.5 text-xs text-text-primary">
            {upcomingRoadmap.map((item, i) => (
              <li key={i} className="flex items-start gap-2">
                <ArrowRight className="w-4 h-4 text-brand shrink-0 mt-0.5" />
                <span className="leading-snug text-text-secondary">{item}</span>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  );
};
