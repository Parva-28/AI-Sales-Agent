import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { ScoreRing } from '../components/ui/ScoreRing';
import { StatusPill } from '../components/ui/StatusPill';
import { DemoBadge } from '../components/ui/DemoBadge';
import { ScoreDrawer } from '../components/leads/ScoreDrawer';
import { DuplicateWarningBanner } from '../components/leads/DuplicateWarningBanner';
import { MissingContactFallback } from '../components/leads/MissingContactFallback';
import { Modal } from '../components/ui/Modal';
import type { Lead } from '../types';
import { apiAdapter } from '../services/apiAdapter';
import { aiService } from '../services/aiService';
import {
  Building2,
  MapPin,
  ExternalLink,
  PhoneCall,
  Sparkles,
  CheckCircle2,
  Quote,
  Code,
  Calendar,
  ArrowLeft,
  Mail,
  Phone,
  Globe,
  RefreshCw
} from 'lucide-react';

export const LeadDetailPage: React.FC = () => {
  const { leadId } = useParams<{ leadId: string }>();
  const navigate = useNavigate();

  const [lead, setLead] = useState<Lead | null>(null);
  const [loading, setLoading] = useState(true);
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);
  const [isCrmModalOpen, setIsCrmModalOpen] = useState(false);
  const [aiAvailable, setAiAvailable] = useState<boolean | null>(null);
  const [isRegenerating, setIsRegenerating] = useState(false);
  const [regenerateError, setRegenerateError] = useState<string | null>(null);

  const fetchLead = async () => {
    setLoading(true);
    const id = leadId || 'lead_001';
    const found = await apiAdapter.getLeadById(id);
    setLead(found);
    setLoading(false);
  };

  useEffect(() => {
    fetchLead();
  }, [leadId]);

  useEffect(() => {
    aiService.isAvailable().then(setAiAvailable);
  }, []);

  const handleRegenerateWithLiveAI = async () => {
    if (!lead) return;
    setIsRegenerating(true);
    setRegenerateError(null);
    try {
      const onboarding = await apiAdapter.getOnboarding();
      const services = onboarding.services.map((s) => ({ name: s.name, description: s.description, keywords: s.keywords }));

      const [scoring, recommendation] = await Promise.all([
        aiService.scoreLead(lead, onboarding.icp, services),
        aiService.getRecommendation(lead)
      ]);

      setLead((prev) =>
        prev
          ? {
              ...prev,
              opportunityFit: scoring.opportunityFit,
              outreachReadiness: scoring.outreachReadiness,
              dataConfidence: scoring.dataConfidence,
              evidenceSnippets: scoring.evidenceSnippets.length ? scoring.evidenceSnippets : prev.evidenceSnippets,
              recommendedApproach: recommendation.recommendedApproach,
              marketIntelligence: recommendation.marketIntelligence ?? prev.marketIntelligence
            }
          : prev
      );
    } catch (err: any) {
      setRegenerateError(err.message || 'Live AI regeneration failed');
    } finally {
      setIsRegenerating(false);
    }
  };

  if (loading || !lead) {
    return (
      <div className="p-12 text-center text-text-muted text-xs">
        Loading lead intelligence profile...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Back Button & Navigation */}
      <div className="flex items-center justify-between">
        <Button
          variant="ghost"
          size="sm"
          onClick={() => navigate('/leads')}
          leftIcon={<ArrowLeft className="w-3.5 h-3.5" />}
          className="text-xs"
        >
          Back to Leads Workspace
        </Button>

        <div className="flex items-center gap-2">
          <DemoBadge label="Benchmarked Lead Profile" />
          {aiAvailable && (
            <Badge variant="success" size="sm" icon={<Sparkles className="w-3 h-3" />}>
              Live AI Connected
            </Badge>
          )}
          {aiAvailable && (
            <Button
              variant="outline"
              size="sm"
              onClick={handleRegenerateWithLiveAI}
              isLoading={isRegenerating}
              leftIcon={<RefreshCw className="w-3.5 h-3.5 text-brand" />}
              className="text-xs"
            >
              Regenerate with Live AI
            </Button>
          )}
          <Button
            variant="outline"
            size="sm"
            onClick={() => setIsCrmModalOpen(true)}
            leftIcon={<Code className="w-3.5 h-3.5 text-brand" />}
            className="text-xs"
          >
            View CRM Payload
          </Button>
        </div>
      </div>

      {regenerateError && (
        <div className="p-3 bg-danger-tint border border-danger/25 rounded-card flex items-start gap-2 text-xs">
          <span className="text-danger font-semibold shrink-0">AI Error:</span>
          <span className="text-text-secondary">{regenerateError} — showing existing scores.</span>
        </div>
      )}

      {/* Duplicate Warning Banner if Flagged */}
      {lead.status === 'duplicate_review' && (
        <DuplicateWarningBanner
          originalLeadName="Elena Carter (Northstar Operations)"
          originalLeadId="lead_001"
          onConfirmDistinct={async () => {
            await apiAdapter.confirmDuplicateDistinct(lead.id);
            await fetchLead();
          }}
        />
      )}

      {/* TOP HEADER CARD: Contact & Headline Score Rings */}
      <Card padding="lg" elevated className="space-y-6">
        <div className="flex flex-col lg:flex-row items-start lg:items-center justify-between gap-6">
          {/* Prospect Summary */}
          <div className="space-y-2 max-w-xl">
            <div className="flex flex-wrap items-center gap-2">
              <StatusPill status={lead.status} />
              <Badge variant="muted" size="sm">
                Source: {lead.sourcePlatform}
              </Badge>
              <Badge variant="muted" size="sm" icon={<Calendar className="w-3 h-3" />}>
                Discovered {lead.discoveryDate}
              </Badge>
            </div>

            <h1 className="text-xl font-bold text-text-primary tracking-tight">
              {lead.name}
            </h1>
            <p className="text-sm font-medium text-text-secondary">
              {lead.title} at <strong className="text-text-primary">{lead.company.name}</strong>
            </p>

            <div className="flex flex-wrap items-center gap-4 text-xs text-text-secondary pt-1">
              <span className="flex items-center gap-1">
                <Building2 className="w-3.5 h-3.5 text-text-muted" />
                {lead.company.industry} ({lead.company.companySize} seats)
              </span>
              <span className="flex items-center gap-1">
                <MapPin className="w-3.5 h-3.5 text-text-muted" />
                {lead.company.location}
              </span>
            </div>
          </div>

          {/* Headline Score Rings (Evidence Color & Brand Color) */}
          <div className="flex items-center gap-6 p-4 bg-canvas border border-border-hairline rounded-card shrink-0">
            {/* Opportunity Fit Ring (Evidence Teal) */}
            <button
              onClick={() => setIsDrawerOpen(true)}
              className="group text-center focus-ring rounded-ctrl p-1 transition-all cursor-pointer"
              title="Click to expand Score Breakdown Drawer"
            >
              <ScoreRing
                score={lead.opportunityFit.total}
                size="md"
                label="Opportunity Fit"
                subtitle="Evidence-backed"
              />
              <span className="text-[10px] text-evidence font-medium group-hover:underline block mt-1">
                Expand Drawer →
              </span>
            </button>

            <div className="w-px h-16 bg-border-hairline" />

            {/* Outreach Readiness Ring */}
            <div className="text-center">
              <ScoreRing
                score={lead.outreachReadiness.score}
                size="md"
                color="#2F4B9E"
                label="Outreach Readiness"
                subtitle="Contactability"
              />
            </div>
          </div>
        </div>

        {/* Primary Action Buttons */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-4 border-t border-border-hairline">
          <div className="flex items-center gap-2">
            <Button
              variant="brand"
              size="md"
              leftIcon={<PhoneCall className="w-4 h-4" />}
              onClick={() => navigate('/campaigns')}
            >
              Start AI Qualification Call
            </Button>
            <Button
              variant="evidence"
              size="md"
              leftIcon={<Sparkles className="w-4 h-4" />}
              onClick={() => setIsDrawerOpen(true)}
            >
              Explain Opportunity Fit Score
            </Button>
          </div>

          <a
            href={lead.originalRequirementUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-medium bg-canvas border border-border-hairline rounded-ctrl text-text-primary hover:bg-surface transition-colors focus-ring"
          >
            <span>Open Original Requirement URL</span>
            <ExternalLink className="w-3.5 h-3.5 text-text-muted" />
          </a>
        </div>
      </Card>

      {/* ORIGINAL REQUIREMENT POST & EXPLAINABLE EVIDENCE */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left 2 Columns: Verbatim Post & Score Breakdown */}
        <div className="lg:col-span-2 space-y-6">
          {/* Verbatim Post Card */}
          <Card padding="md" className="space-y-4">
            <div className="flex items-center justify-between border-b border-border-hairline pb-3">
              <h3 className="text-xs font-semibold text-text-primary uppercase tracking-wider flex items-center gap-2">
                <Quote className="w-4 h-4 text-evidence" />
                Original Public Requirement Post Excerpt
              </h3>
              <Badge variant="muted" size="sm">{lead.sourcePlatform}</Badge>
            </div>

            <div className="p-4 bg-canvas border border-border-hairline rounded-card leading-relaxed text-xs text-text-primary space-y-2">
              <p className="font-normal italic">
                "{lead.requirementText}"
              </p>
            </div>

            {/* Verbatim Evidence Chips */}
            <div className="space-y-2">
              <span className="text-xs font-semibold text-text-secondary block">
                Evidence Snippets Extracted by AI Model:
              </span>
              <div className="flex flex-wrap gap-2 text-xs">
                {lead.evidenceSnippets.map((snippet, idx) => (
                  <span
                    key={idx}
                    className="px-2.5 py-1 bg-evidence-tint text-evidence border border-evidence/25 rounded-ctrl font-medium flex items-center gap-1.5"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    "{snippet}"
                  </span>
                ))}
              </div>
            </div>
          </Card>

          {/* Explainable Score Breakdown Card */}
          <Card padding="md" className="space-y-4">
            <div className="flex items-center justify-between border-b border-border-hairline pb-3">
              <div>
                <h3 className="text-sm font-semibold text-text-primary">
                  Explainable Opportunity Fit ({lead.opportunityFit.total}/100)
                </h3>
                <p className="text-xs text-text-secondary">
                  Transparent weighted scoring derived from verifiable signals
                </p>
              </div>

              <Button
                variant="outline"
                size="sm"
                onClick={() => setIsDrawerOpen(true)}
                className="text-xs text-evidence border-evidence/30"
              >
                Expand Drawer
              </Button>
            </div>

            <p className="text-xs text-text-secondary leading-relaxed bg-canvas p-3 rounded-ctrl border border-border-hairline">
              "This prospect demonstrates explicit partner-seeking intent, strong alignment with the client’s SharePoint and Microsoft 365 services, and near-term urgency."
            </p>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              <div className="p-3 bg-surface border border-border-hairline rounded-card">
                <span className="text-[11px] text-text-muted block">Explicit Buying Intent</span>
                <span className="num-mono font-bold text-evidence text-sm">
                  {lead.opportunityFit.buyingIntent}/35
                </span>
              </div>
              <div className="p-3 bg-surface border border-border-hairline rounded-card">
                <span className="text-[11px] text-text-muted block">ICP & Service Match</span>
                <span className="num-mono font-bold text-evidence text-sm">
                  {lead.opportunityFit.icpMatch}/30
                </span>
              </div>
              <div className="p-3 bg-surface border border-border-hairline rounded-card">
                <span className="text-[11px] text-text-muted block">Urgency</span>
                <span className="num-mono font-bold text-evidence text-sm">
                  {lead.opportunityFit.urgency}/20
                </span>
              </div>
              <div className="p-3 bg-surface border border-border-hairline rounded-card">
                <span className="text-[11px] text-text-muted block">Freshness</span>
                <span className="num-mono font-bold text-evidence text-sm">
                  {lead.opportunityFit.freshness}/15
                </span>
              </div>
            </div>
          </Card>

          {/* Recommended Approach Card */}
          {lead.recommendedApproach && (
            <Card padding="md" className="space-y-4">
              <div className="border-b border-border-hairline pb-2.5">
                <h3 className="text-sm font-semibold text-text-primary flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-brand" />
                  Recommended Consultative Outreach Approach
                </h3>
              </div>

              <div className="space-y-3 text-xs">
                <div>
                  <span className="font-semibold text-text-primary block mb-1">
                    Opening Conversation Script:
                  </span>
                  <p className="p-3 bg-canvas border border-border-hairline rounded-ctrl text-text-secondary leading-relaxed italic">
                    "{lead.recommendedApproach.openingMessage}"
                  </p>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <span className="font-semibold text-text-primary block mb-1">
                      Suggested Qualification Questions:
                    </span>
                    <ul className="space-y-1 text-text-secondary list-disc pl-4">
                      {lead.recommendedApproach.suggestedQuestions.map((q, idx) => (
                        <li key={idx}>{q}</li>
                      ))}
                    </ul>
                  </div>

                  <div>
                    <span className="font-semibold text-text-primary block mb-1">
                      Likely Objections & Objections Prep:
                    </span>
                    <ul className="space-y-1 text-text-secondary list-disc pl-4">
                      {lead.recommendedApproach.likelyObjections.map((obj, idx) => (
                        <li key={idx}>{obj}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            </Card>
          )}
        </div>

        {/* Right Column: Contact Info & Market Intelligence */}
        <div className="space-y-6">
          {/* Contact Information & Fallback Card */}
          <Card padding="md" className="space-y-4">
            <h3 className="text-xs font-semibold text-text-muted uppercase tracking-wider border-b border-border-hairline pb-2">
              Contact & Sourcing Availability
            </h3>

            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between p-2 bg-canvas rounded-ctrl border border-border-hairline">
                <span className="text-text-secondary flex items-center gap-1.5">
                  <Mail className="w-3.5 h-3.5 text-text-muted" /> Public Email:
                </span>
                <span className="font-medium text-text-primary">
                  {lead.email || 'Unavailable'}
                </span>
              </div>

              <div className="flex items-center justify-between p-2 bg-canvas rounded-ctrl border border-border-hairline">
                <span className="text-text-secondary flex items-center gap-1.5">
                  <Phone className="w-3.5 h-3.5 text-text-muted" /> Direct Phone:
                </span>
                <span className="font-medium text-text-primary">
                  {lead.phone || 'Unverified'}
                </span>
              </div>

              <div className="flex items-center justify-between p-2 bg-canvas rounded-ctrl border border-border-hairline">
                <span className="text-text-secondary flex items-center gap-1.5">
                  <Globe className="w-3.5 h-3.5 text-text-muted" /> Company Web:
                </span>
                <a
                  href={lead.company.website}
                  target="_blank"
                  rel="noreferrer"
                  className="font-medium text-brand hover:underline"
                >
                  {lead.company.name}
                </a>
              </div>
            </div>

            {/* Safe Fallback Action if Phone Missing */}
            {!lead.phone && (
              <MissingContactFallback
                sourcePlatform={lead.sourcePlatform}
                sourceUrl={lead.originalRequirementUrl}
              />
            )}
          </Card>

          {/* Lightweight Evidence-Backed Market Intelligence */}
          {lead.marketIntelligence && (
            <Card padding="md" className="space-y-3">
              <h3 className="text-xs font-semibold text-text-muted uppercase tracking-wider border-b border-border-hairline pb-2">
                Market Intelligence Signals
              </h3>

              <div className="space-y-2 text-xs">
                <div>
                  <span className="text-text-muted block text-[11px]">Detected Tech Stack</span>
                  <div className="flex flex-wrap gap-1.5 mt-1">
                    {lead.marketIntelligence.techStack.map((tech, idx) => (
                      <Badge key={idx} variant="muted" size="sm">
                        {tech}
                      </Badge>
                    ))}
                  </div>
                </div>

                <div>
                  <span className="text-text-muted block text-[11px]">Current Primary Need</span>
                  <span className="font-medium text-text-primary">
                    {lead.marketIntelligence.currentNeed}
                  </span>
                </div>

                <div>
                  <span className="text-text-muted block text-[11px]">Hiring Signal</span>
                  <span className="font-medium text-text-primary">
                    {lead.marketIntelligence.hiringSignal}
                  </span>
                </div>

                <div>
                  <span className="text-text-muted block text-[11px]">Funding & Budget Signal</span>
                  <span className="font-medium text-text-primary">
                    {lead.marketIntelligence.fundingSignal}
                  </span>
                </div>
              </div>
            </Card>
          )}
        </div>
      </div>

      {/* Score Breakdown Drawer */}
      <ScoreDrawer
        isOpen={isDrawerOpen}
        onClose={() => setIsDrawerOpen(false)}
        lead={lead}
        onStartCampaign={() => navigate('/campaigns')}
      />

      {/* CRM Payload Modal */}
      <Modal
        isOpen={isCrmModalOpen}
        onClose={() => setIsCrmModalOpen(false)}
        title="CRM-Ready JSON Payload Preview"
        subtitle="Formatted payload generated for CRM sync (HubSpot / Salesforce / Webhooks)"
      >
        <pre className="p-4 bg-canvas border border-border-hairline rounded-ctrl num-mono text-xs text-text-primary overflow-x-auto">
          {JSON.stringify(
            {
              event: "lead.scraped_and_scored",
              lead_id: lead.id,
              prospect_name: lead.name,
              job_title: lead.title,
              company: lead.company,
              opportunity_fit: lead.opportunityFit,
              outreach_readiness: lead.outreachReadiness,
              verbatim_evidence: lead.evidenceSnippets,
              sync_status: "CRM-Ready",
              timestamp: new Date().toISOString()
            },
            null,
            2
          )}
        </pre>
      </Modal>
    </div>
  );
};
