import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { DemoBadge } from '../components/ui/DemoBadge';
import { LeadTable } from '../components/leads/LeadTable';
import type { Lead } from '../types';
import { apiAdapter } from '../services/apiAdapter';
import {
  Compass,
  CheckCircle2,
  Loader2,
  ArrowRight,
  ShieldCheck
} from 'lucide-react';

export const LeadDiscoveryPage: React.FC = () => {
  const navigate = useNavigate();
  const [isScanning, setIsScanning] = useState(false);
  const [scanStepIndex, setScanStepIndex] = useState(0);
  const [hasCompleted, setHasCompleted] = useState(false);
  const [discoveredLeads, setDiscoveredLeads] = useState<Lead[]>([]);

  // Criteria Filters
  const [service, setService] = useState('SharePoint Implementation & M365');
  const [industry, setIndustry] = useState('Business Services & Healthcare');
  const [minFit, setMinFit] = useState(70);

  const scanProgressSteps = [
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
    setScanStepIndex(0);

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

        <div className="pt-3 flex justify-end">
          <Button
            variant="brand"
            size="lg"
            isLoading={isScanning}
            onClick={handleRunDiscovery}
            leftIcon={<Compass className="w-4 h-4" />}
          >
            Run AI Discovery Scan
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
              <span className="num-mono font-bold text-base text-text-primary">20</span>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">Relevant Ops</span>
              <span className="num-mono font-bold text-base text-text-primary">7</span>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">High-Intent Ops</span>
              <span className="num-mono font-bold text-base text-evidence">5</span>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">Outreach Ready</span>
              <span className="num-mono font-bold text-base text-brand">4</span>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">Filtered Out</span>
              <span className="num-mono font-bold text-base text-text-muted">13</span>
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
