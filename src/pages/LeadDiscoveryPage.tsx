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
import { VERTICAL_PRESETS, type VerticalPreset } from '../config/constants';
import {
  Compass,
  CheckCircle2,
  Loader2,
  ArrowRight,
  ShieldCheck,
  Sparkles,
  Cpu,
  Layers,
  Building2,
  Activity,
  Cloud,
  Brain,
  CreditCard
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

  // Active Vertical Domain Preset (defaults to SharePoint, supports Tech, Medical, FinTech)
  const [selectedPresetId, setSelectedPresetId] = useState<string>('sharepoint');
  const currentPreset = VERTICAL_PRESETS.find((p) => p.id === selectedPresetId) || VERTICAL_PRESETS[0];

  // Criteria Filters initialized from active preset
  const [service, setService] = useState(currentPreset.services[0].name);
  const [industry, setIndustry] = useState(currentPreset.icp.targetIndustries.join(' & '));
  const [minFit, setMinFit] = useState(70);

  // Custom requirement text input initialized from active preset
  const [customRequirements, setCustomRequirements] = useState(currentPreset.defaultRequirementText);

  // Check if AI backend is available on mount
  useEffect(() => {
    aiService.isAvailable().then(setAiAvailable);
  }, []);

  // Handle Domain Selection
  const handleSelectPreset = (preset: VerticalPreset) => {
    setSelectedPresetId(preset.id);
    setService(preset.services[0].name);
    setIndustry(preset.icp.targetIndustries.slice(0, 2).join(' & '));
    setCustomRequirements(preset.defaultRequirementText);
    setHasCompleted(false);
  };

  const getCategoryIcon = (category: string, presetId?: string) => {
    if (presetId === 'enterprise_ai') return <Brain className="w-3.5 h-3.5" />;
    switch (category) {
      case 'medical':
        return <Activity className="w-3.5 h-3.5" />;
      case 'tech':
        return <Cloud className="w-3.5 h-3.5" />;
      case 'fintech':
        return <CreditCard className="w-3.5 h-3.5" />;
      default:
        return <Building2 className="w-3.5 h-3.5" />;
    }
  };

  const scanProgressSteps = aiAvailable
    ? [
        `Sending ${currentPreset.shortName} requirement texts to AI reasoning engine...`,
        'Extracting buying intent signals and evidence snippets...',
        `Matching against ${currentPreset.companyName} Ideal Customer Profile (ICP)...`,
        'Calculating explainable Opportunity Fit scores with neural reasoning...',
        'Assessing Outreach Readiness and verifying business contact channels...',
        `AI Discovery complete! Scored ${currentPreset.shortName} leads ranked by opportunity fit.`
      ]
    : [
        `Scanning public requirement records and RFPs for ${currentPreset.shortName}...`,
        `Extracting ${currentPreset.focus} specifications and budget signals...`,
        'Matching offerings against Ideal Customer Profile (ICP)...',
        'Enriching company records and checking data availability...',
        'Calculating explainable Opportunity Fit & Outreach Readiness scores...',
        `Discovery complete! ${currentPreset.shortName} opportunities ranked.`
      ];

  const handleRunDiscovery = async () => {
    setIsScanning(true);
    setHasCompleted(false);
    setAiError(null);
    setScanStepIndex(0);

    if (aiAvailable) {
      // ── REAL AI DISCOVERY ──
      let step = 0;
      const interval = setInterval(() => {
        step++;
        if (step < scanProgressSteps.length - 1) {
          setScanStepIndex(step);
        }
      }, 1400);

      try {
        const requirementTexts = customRequirements
          .split('\n---\n')
          .map((t) => t.trim())
          .filter((t) => t.length > 0);

        const result = await aiService.runDiscovery({
          companyName: currentPreset.companyName,
          companyDescription: currentPreset.companyDescription,
          services: currentPreset.services,
          icp: {
            targetIndustries: currentPreset.icp.targetIndustries,
            targetCompanySizes: currentPreset.icp.targetCompanySizes,
            targetLocations: currentPreset.icp.targetLocations,
            buyerTitles: currentPreset.icp.buyerTitles,
            excludedIndustries: [],
            keywords: currentPreset.icp.keywords
          },
          requirementTexts,
          minOpportunityFit: minFit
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
        // Fallback to domain-aware leads
        const leads = await apiAdapter.getLeads({ minScore: minFit, domain: currentPreset.id });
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
            const leads = await apiAdapter.getLeads({ minScore: minFit, domain: currentPreset.id });
            setDiscoveredLeads(leads);
          }, 800);
        }
      }, 800);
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
      <Card padding="md" className="space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-border-hairline pb-3">
          <div>
            <h2 className="text-base font-semibold text-text-primary flex items-center gap-2">
              <Compass className="w-4 h-4 text-brand" />
              AI Lead Discovery Engine
            </h2>
            <p className="text-xs text-text-secondary mt-0.5">
              Select your target vertical domain or paste custom requirements across tech, medical, financial, or workplace solutions.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Badge variant="brand" size="sm" icon={getCategoryIcon(currentPreset.category, currentPreset.id)}>
              {currentPreset.shortName}
            </Badge>
            <span className="text-[11px] px-2 py-0.5 bg-canvas rounded-full text-text-muted font-mono uppercase">
              {currentPreset.category}
            </span>
          </div>
        </div>

        {/* Vertical Domain Selector */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <label className="text-xs font-semibold text-text-primary flex items-center gap-1.5">
              <Layers className="w-3.5 h-3.5 text-brand" />
              Choose Vertical Domain Preset
            </label>
            <span className="text-[11px] text-text-muted">6 pre-tuned industry configurations available</span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2">
            {VERTICAL_PRESETS.map((preset) => {
              const isSelected = preset.id === selectedPresetId;
              return (
                <button
                  key={preset.id}
                  type="button"
                  onClick={() => handleSelectPreset(preset)}
                  className={`p-2.5 text-left rounded-ctrl border transition-all text-xs flex flex-col justify-between h-full ${
                    isSelected
                      ? 'bg-brand text-slate-950 font-bold border-brand shadow-xs ring-2 ring-brand/40'
                      : 'bg-canvas text-text-primary border-border-hairline hover:bg-surface hover:border-border'
                  }`}
                >
                  <div className="flex items-center gap-1.5 font-semibold leading-tight line-clamp-1">
                    {getCategoryIcon(preset.category, preset.id)}
                    <span>{preset.shortName}</span>
                  </div>
                  <div className={`text-[10px] mt-2 capitalize font-medium ${isSelected ? 'text-slate-900/80 font-bold' : 'text-text-muted'}`}>
                    {preset.category} · {preset.services.length} services
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* Dynamic Criteria Row */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs pt-1 border-t border-border-hairline">
          <div>
            <label className="block font-semibold text-text-primary mb-1">Services Offered</label>
            <select
              value={service}
              onChange={(e) => setService(e.target.value)}
              className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring"
            >
              {currentPreset.services.map((s) => (
                <option key={s.name} value={s.name}>
                  {s.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block font-semibold text-text-primary mb-1">Target Industries (ICP)</label>
            <input
              type="text"
              value={industry}
              onChange={(e) => setIndustry(e.target.value)}
              className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring text-xs"
              placeholder="e.g. Healthcare, Hospitals, Life Sciences"
            />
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
              <CheckCircle2 className="w-3.5 h-3.5" /> Public Tech & RFP Boards
            </span>
            <span className="px-2.5 py-1 bg-evidence-tint text-evidence border border-evidence/25 rounded-ctrl font-medium flex items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5" /> Healthcare & Tenders Directory
            </span>
            <span className="px-2.5 py-1 bg-evidence-tint text-evidence border border-evidence/25 rounded-ctrl font-medium flex items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5" /> Enterprise Career & Tender Portals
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
              <span className="font-semibold text-text-primary">AI Inference Engine:</span>
              {aiAvailable === null ? (
                <Badge variant="muted" size="sm">Checking Gateway...</Badge>
              ) : aiAvailable ? (
                <Badge variant="success" size="sm" icon={<Sparkles className="w-3 h-3" />}>
                  Groq LPU / Gemini Live Model Connected
                </Badge>
              ) : (
                <Badge variant="muted" size="sm">
                  Demo Mode — Dynamic Benchmark Dataset
                </Badge>
              )}
            </div>
            <span className="text-[11px] text-text-muted font-mono">
              Domain Anchor: {currentPreset.companyName}
            </span>
          </div>
        </div>

        {/* Custom Requirement Text Input */}
        <div className="pt-2 border-t border-border-hairline space-y-2">
          <div className="flex items-center justify-between">
            <label className="text-xs font-semibold text-text-primary flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-brand" />
              Buying Intent Requirement Text ({currentPreset.shortName})
            </label>
            <button
              type="button"
              onClick={() => setCustomRequirements(currentPreset.defaultRequirementText)}
              className="text-[11px] text-brand hover:underline"
            >
              Reset to Domain Preset
            </button>
          </div>
          <p className="text-[11px] text-text-muted">
            The AI engine extracts buying intent signals, urgency timelines, tech stacks, and buyer titles from this text.
          </p>
          <textarea
            value={customRequirements}
            onChange={(e) => setCustomRequirements(e.target.value)}
            rows={4}
            className="w-full px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring text-xs text-text-primary resize-y font-sans leading-relaxed"
            placeholder="Paste public requirement text, RFP snippet, or tender description..."
          />
        </div>

        {/* AI Error Banner */}
        {aiError && (
          <div className="p-3 bg-danger-tint border border-danger/25 rounded-card flex items-start gap-2 text-xs">
            <span className="text-danger font-semibold shrink-0">AI Gateway Note:</span>
            <span className="text-text-secondary">{aiError} — Seamlessly fell back to benchmark domain dataset.</span>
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
            {aiAvailable ? `Analyze & Score ${currentPreset.shortName} Leads` : `Run ${currentPreset.shortName} Discovery Scan`}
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
              <span className="text-text-muted block text-[11px]">Records Scanned</span>
              <span className="num-mono font-bold text-base text-text-primary">{discoveryResult?.job.records_scanned ?? 25}</span>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">Relevant Opportunities</span>
              <span className="num-mono font-bold text-base text-text-primary">{discoveredLeads.length}</span>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">High-Intent (≥80)</span>
              <span className="num-mono font-bold text-base text-evidence">
                {discoveredLeads.filter((l) => l.opportunityFit.total >= 80).length}
              </span>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">Outreach Ready</span>
              <span className="num-mono font-bold text-base text-brand">
                {discoveredLeads.filter((l) => l.outreachReadiness.score >= 70).length}
              </span>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">Domain Category</span>
              <span className="font-bold text-base text-text-secondary capitalize">{currentPreset.category}</span>
            </div>
          </div>

          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-text-primary">
              Ranked Discovery Results for {currentPreset.name} (Top Match: {currentPreset.topLeadCompany})
            </h3>
            <div className="flex items-center gap-2">
              <Button
                variant="brand"
                size="sm"
                onClick={() => navigate(`/leads/${currentPreset.topLeadId}`)}
                rightIcon={<ArrowRight className="w-3.5 h-3.5" />}
              >
                View Top Lead ({currentPreset.topLeadName})
              </Button>
            </div>
          </div>

          <LeadTable leads={discoveredLeads} />
        </div>
      )}
    </div>
  );
};
