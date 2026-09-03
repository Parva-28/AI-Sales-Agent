import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { DemoBadge } from '../components/ui/DemoBadge';
import { LeadTable } from '../components/leads/LeadTable';
import type { Lead } from '../types';
import { apiAdapter } from '../services/apiAdapter';
import { aiService } from '../services/aiService';
import type { DiscoveryResponse } from '../services/aiService';
import {
  Compass,
  CheckCircle2,
  Loader2,
  ArrowRight,
  ShieldCheck,
  Sparkles,
  Cpu
} from 'lucide-react';

export const LeadDiscoveryPage: React.FC = () => {
  const navigate = useNavigate();
  const [isScanning, setIsScanning] = useState(false);
  const [scanStepIndex, setScanStepIndex] = useState(0);
  const [hasCompleted, setHasCompleted] = useState(false);
  const [discoveredLeads, setDiscoveredLeads] = useState<Lead[]>([]);
  const [aiAvailable, setAiAvailable] = useState<boolean | null>(null);
  const [aiError, setAiError] = useState<string | null>(null);
  const [discoveryResult, setDiscoveryResult] = useState<DiscoveryResponse | null>(null);

  // Criteria Filters
  const [service, setService] = useState('SharePoint Implementation & M365');
  const [industry, setIndustry] = useState('Business Services & Healthcare');
  const [minFit, setMinFit] = useState(70);

  // Custom requirement text input for real AI analysis
  const [customRequirements, setCustomRequirements] = useState(
    "Looking for a reliable and experienced SharePoint implementation partner to support an upcoming project focused on collaboration, document management and workflow automation. Key requirements include SharePoint Online setup, custom application development, Microsoft 365 integration, migration from legacy systems, user training and post-go-live support. We are looking to move forward quickly."
  );

  // Check if AI backend is available on mount
  useEffect(() => {
    aiService.isAvailable().then(setAiAvailable);
  }, []);

  const scanProgressSteps = aiAvailable
    ? [
        'Sending requirement texts to Gemini AI for analysis...',
        'Extracting buying intent signals and evidence snippets...',
        'Matching against your Ideal Customer Profile (ICP)...',
        'Calculating explainable Opportunity Fit scores with AI reasoning...',
        'Assessing Outreach Readiness and data confidence...',
        'AI Discovery complete! Leads ranked by opportunity fit.'
      ]
    : [
        'Scanning 20 public requirement records from compliant sources...',
        'Extracting SharePoint, M365 and workflow migration requirements...',
        'Matching offerings against Ideal Customer Profile (ICP)...',
        'Enriching company records and checking data availability...',
        'Calculating explainable Opportunity Fit & Outreach Readiness scores...',
        'Discovery complete! 7 relevant opportunities ranked.'
      ];

  const handleRunDiscovery = async () => {
    setIsScanning(true);
    setHasCompleted(false);
    setAiError(null);
    setScanStepIndex(0);

    if (aiAvailable) {
      // ── REAL AI DISCOVERY ──
      // Show progress animation while waiting for Gemini
      let step = 0;
      const interval = setInterval(() => {
        step++;
        if (step < scanProgressSteps.length - 1) {
          setScanStepIndex(step);
        }
      }, 1500);

      try {
        const requirementTexts = customRequirements
          .split('\n---\n')
          .map((t) => t.trim())
          .filter((t) => t.length > 0);

        const result = await aiService.runDiscovery({
          companyName: 'Futurrizon IT Solutions',
          companyDescription:
            'IT consultancy delivering SharePoint Online architecture, M365 migrations, and enterprise Power Platform automation.',
          services: [
            { name: 'SharePoint Online Implementation', description: 'Custom intranet portals and setup', keywords: ['SharePoint'] },
            { name: 'Microsoft 365 Migration', description: 'Legacy system migration to M365', keywords: ['Migration', 'M365'] },
            { name: 'Workflow Automation', description: 'Power Automate and Power Apps solutions', keywords: ['Power Platform'] },
          ],
          icp: {
            targetIndustries: industry.split(' & '),
            targetCompanySizes: ['51-200', '201-500', '501-1000'],
            targetLocations: ['United Kingdom', 'United States', 'Europe'],
            buyerTitles: ['CIO', 'Head of IT', 'Director of IT', 'VP of Technology'],
            excludedIndustries: [],
            keywords: ['SharePoint', 'Microsoft 365', 'Migration', 'Intranet', 'Power Automate'],
          },
          requirementTexts,
          minOpportunityFit: minFit,
        });

        clearInterval(interval);
        setScanStepIndex(scanProgressSteps.length - 1);
        setDiscoveryResult(result);
        setDiscoveredLeads(result.leads);
        setIsScanning(false);
        setHasCompleted(true);
      } catch (err: any) {
        clearInterval(interval);
        setIsScanning(false);
        setAiError(err.message || 'AI Discovery failed');
        // Fallback to demo data
        const leads = await apiAdapter.getLeads({ minScore: minFit });
        setDiscoveredLeads(leads);
        setHasCompleted(true);
      }
    } else {
      // ── DEMO MODE FALLBACK ──
      let step = 0;
      const interval = setInterval(() => {
        step++;
        setScanStepIndex(step);
        if (step >= scanProgressSteps.length - 1) {
          clearInterval(interval);
          setTimeout(async () => {
            setIsScanning(false);
            setHasCompleted(true);
            const leads = await apiAdapter.getLeads({ minScore: minFit });
            setDiscoveredLeads(leads);
          }, 800);
        }
      }, 900);
    }
  };

  return (
    <div className="space-y-6">
      {/* Sourcing Transparency Banner */}
      <div className="p-3 bg-canvas border border-border-hairline rounded-card flex items-center justify-between text-xs">
        <div className="flex items-center gap-2">
          <ShieldCheck className="w-4 h-4 text-evidence shrink-0" />
          <span className="text-text-secondary">
            The platform ingests publicly available opportunities through compliant connectors, supported APIs, and customer-authorized sources.
          </span>
        </div>
        <DemoBadge label="Compliant Discovery" />
      </div>

      {/* Search Criteria Panel */}
      <Card padding="md" className="space-y-4">
        <div className="flex items-center justify-between border-b border-border-hairline pb-3">
          <div>
            <h2 className="text-base font-semibold text-text-primary flex items-center gap-2">
              <Compass className="w-4 h-4 text-brand" />
              AI Discovery Criteria (IT Agency Preset)
            </h2>
            <p className="text-xs text-text-secondary mt-0.5">
              Set target parameters to scan public tech requirement boards, RFPs, and customer authorized sources.
            </p>
          </div>
          <Badge variant="brand" size="sm">SharePoint / M365 Preset</Badge>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          <div>
            <label className="block font-semibold text-text-primary mb-1">Services Offered</label>
            <select
              value={service}
              onChange={(e) => setService(e.target.value)}
              className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring"
            >
              <option value="SharePoint Implementation & M365">SharePoint Online & M365 Migration</option>
              <option value="Workflow Automation">Workflow & Power Platform Automation</option>
            </select>
          </div>

          <div>
            <label className="block font-semibold text-text-primary mb-1">Target Industries</label>
            <select
              value={industry}
              onChange={(e) => setIndustry(e.target.value)}
              className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring"
            >
              <option value="Business Services & Healthcare">Business Services & Healthcare</option>
              <option value="Financial Services & Logistics">Financial Services & Logistics</option>
            </select>
          </div>

          <div>
            <label className="block font-semibold text-text-primary mb-1">
              Minimum Opportunity Fit Threshold ({minFit}/100)
            </label>
            <input
              type="range"
              min="40"
              max="90"
              step="10"
              value={minFit}
              onChange={(e) => setMinFit(Number(e.target.value))}
              className="w-full accent-brand cursor-pointer mt-2"
            />
          </div>
        </div>

        {/* Source Platforms Selection */}
        <div className="pt-2 border-t border-border-hairline">
          <span className="text-xs font-semibold text-text-primary block mb-2">Ingestion Source Connectors</span>
          <div className="flex flex-wrap gap-2 text-xs">
            <span className="px-2.5 py-1 bg-evidence-tint text-evidence border border-evidence/25 rounded-ctrl font-medium flex items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5" /> Public Tech Requirement Board
            </span>
            <span className="px-2.5 py-1 bg-evidence-tint text-evidence border border-evidence/25 rounded-ctrl font-medium flex items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5" /> Public Tender Directory
            </span>
            <span className="px-2.5 py-1 bg-evidence-tint text-evidence border border-evidence/25 rounded-ctrl font-medium flex items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5" /> Company Career & RFP Portals
            </span>
            <span className="px-2.5 py-1 bg-canvas text-text-muted border border-border-hairline rounded-ctrl flex items-center gap-1.5 cursor-not-allowed">
              LinkedIn & X (Supported Integration Roadmap)
            </span>
          </div>
        </div>

        {/* AI Backend Status Indicator */}
        <div className="pt-2 border-t border-border-hairline">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs">
              <Cpu className="w-3.5 h-3.5" />
              <span className="font-semibold text-text-primary">AI Engine Status:</span>
              {aiAvailable === null ? (
                <Badge variant="muted" size="sm">Checking...</Badge>
              ) : aiAvailable ? (
                <Badge variant="success" size="sm" icon={<Sparkles className="w-3 h-3" />}>
                  Gemini AI Connected — Live Analysis
                </Badge>
              ) : (
                <Badge variant="muted" size="sm">
                  Demo Mode — Seeded Data
                </Badge>
              )}
            </div>
          </div>
        </div>

        {/* Custom Requirement Text Input (only when AI is available) */}
        {aiAvailable && (
          <div className="pt-2 border-t border-border-hairline space-y-2">
            <label className="text-xs font-semibold text-text-primary block">
              <Sparkles className="w-3.5 h-3.5 inline-block mr-1.5 text-brand" />
              Paste Requirement Texts for Real-Time AI Analysis
            </label>
            <p className="text-[11px] text-text-muted">
              Paste one or more requirement texts below. Separate multiple requirements with a line containing only "---".
            </p>
            <textarea
              value={customRequirements}
              onChange={(e) => setCustomRequirements(e.target.value)}
              rows={5}
              className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring text-xs text-text-primary resize-y font-sans leading-relaxed"
              placeholder="Paste a requirement text here, e.g.: 'Looking for a SharePoint implementation partner for our upcoming migration project...'"
            />
          </div>
        )}

        {/* AI Error Banner */}
        {aiError && (
          <div className="p-3 bg-danger-tint border border-danger/25 rounded-card flex items-start gap-2 text-xs">
            <span className="text-danger font-semibold shrink-0">AI Error:</span>
            <span className="text-text-secondary">{aiError} — Showing demo data as fallback.</span>
          </div>
        )}

        <div className="pt-3 flex justify-end">
          <Button
            variant="brand"
            size="lg"
            isLoading={isScanning}
            onClick={handleRunDiscovery}
            leftIcon={aiAvailable ? <Sparkles className="w-4 h-4" /> : <Compass className="w-4 h-4" />}
          >
            {aiAvailable ? 'Run AI Discovery (Gemini)' : 'Run AI Discovery Scan'}
          </Button>
        </div>
      </Card>

      {/* Progress Animation State */}
      {isScanning && (
        <Card padding="md" className="space-y-4 bg-brand-tint/20 border-brand/20 text-center py-8">
          <Loader2 className="w-8 h-8 text-brand animate-spin mx-auto" />
          <h3 className="text-sm font-semibold text-text-primary">
            {scanProgressSteps[scanStepIndex]}
          </h3>
          <div className="w-full max-w-md mx-auto bg-canvas h-2 rounded-full overflow-hidden">
            <div
              className="bg-brand h-full transition-all duration-500"
              style={{ width: `${((scanStepIndex + 1) / scanProgressSteps.length) * 100}%` }}
            />
          </div>
        </Card>
      )}

      {/* Discovery Results State */}
      {hasCompleted && (
        <div className="space-y-6">
          {/* Summary Box */}
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3 p-4 bg-surface border border-border-hairline rounded-card text-xs">
            <div>
              <span className="text-text-muted block text-[11px]">Posts Analyzed</span>
              <span className="num-mono font-bold text-base text-text-primary">{discoveryResult?.job.records_scanned ?? 20}</span>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">Relevant Ops</span>
              <span className="num-mono font-bold text-base text-text-primary">{discoveryResult?.job.relevant_opportunities ?? 7}</span>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">High-Intent Ops</span>
              <span className="num-mono font-bold text-base text-evidence">{discoveryResult?.job.high_intent_opportunities ?? 5}</span>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">Outreach Ready</span>
              <span className="num-mono font-bold text-base text-brand">{discoveryResult?.job.outreach_ready ?? 4}</span>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">Filtered Out</span>
              <span className="num-mono font-bold text-base text-text-muted">{discoveryResult?.job.filtered_out ?? 13}</span>
            </div>
          </div>

          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-text-primary">
              Ranked Discovery Results (Top Match: Northstar Operations)
            </h3>
            <div className="flex items-center gap-2">
              <Button
                variant="brand"
                size="sm"
                onClick={() => navigate('/leads/lead_001')}
                rightIcon={<ArrowRight className="w-3.5 h-3.5" />}
              >
                View Top SharePoint Lead (Elena Carter)
              </Button>
            </div>
          </div>

          <LeadTable leads={discoveredLeads} />
        </div>
      )}
    </div>
  );
};
