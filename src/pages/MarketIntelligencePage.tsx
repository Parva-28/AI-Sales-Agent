import React, { useEffect, useState } from 'react';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { apiAdapter } from '../services/apiAdapter';
import { aiService } from '../services/aiService';
import type { RecommendationResponse } from '../services/aiService';
import type { Lead } from '../types';
import { Cpu, TrendingUp, Sparkles, Search, Info } from 'lucide-react';

export const MarketIntelligencePage: React.FC = () => {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [selectedLeadId, setSelectedLeadId] = useState<string>('');
  const [aiAvailable, setAiAvailable] = useState<boolean | null>(null);
  const [isFetching, setIsFetching] = useState(false);
  const [liveIntel, setLiveIntel] = useState<RecommendationResponse['marketIntelligence'] | null>(null);
  const [liveIntelLeadName, setLiveIntelLeadName] = useState<string>('');
  const [fetchError, setFetchError] = useState<string | null>(null);

  useEffect(() => {
    apiAdapter.getLeads().then((all) => {
      setLeads(all);
      if (all.length > 0) setSelectedLeadId(all[0].id);
    });
    aiService.isAvailable().then(setAiAvailable);
  }, []);

  const handleFetchLiveIntel = async () => {
    const lead = leads.find((l) => l.id === selectedLeadId);
    if (!lead) return;
    setIsFetching(true);
    setFetchError(null);
    try {
      const result = await aiService.getRecommendation(lead);
      setLiveIntel(result.marketIntelligence ?? null);
      setLiveIntelLeadName(lead.name);
    } catch (err: any) {
      setFetchError(err.message || 'Live lookup failed');
    } finally {
      setIsFetching(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border-b border-border-hairline pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-base font-semibold text-text-primary tracking-tight">
              Evidence-Backed Market Intelligence
            </h2>
            <Badge variant="evidence" size="sm">Preview Module</Badge>
            {aiAvailable && (
              <Badge variant="success" size="sm" icon={<Sparkles className="w-3 h-3" />}>
                Live AI Connected
              </Badge>
            )}
          </div>
          <p className="text-xs text-text-secondary mt-0.5">
            Technology stack detection, hiring signals & enterprise pain point analysis
          </p>
        </div>
      </div>

      {/* Live Lookup Panel — only when the AI backend is reachable */}
      {aiAvailable && (
        <Card padding="md" className="space-y-3">
          <h3 className="text-xs font-semibold text-text-primary uppercase tracking-wider flex items-center gap-1.5">
            <Search className="w-3.5 h-3.5 text-brand" />
            Look Up Live Market Intelligence for a Lead
          </h3>
          <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2">
            <select
              value={selectedLeadId}
              onChange={(e) => setSelectedLeadId(e.target.value)}
              className="flex-1 px-3 py-2 bg-canvas border border-border-hairline rounded-ctrl focus-ring text-xs"
            >
              {leads.map((lead) => (
                <option key={lead.id} value={lead.id}>
                  {lead.name} — {lead.company.name}
                </option>
              ))}
            </select>
            <Button
              variant="brand"
              size="md"
              onClick={handleFetchLiveIntel}
              isLoading={isFetching}
              leftIcon={<Sparkles className="w-4 h-4" />}
              disabled={!selectedLeadId}
            >
              Fetch Live Signals
            </Button>
          </div>
          {fetchError && (
            <div className="p-3 bg-danger-tint border border-danger/25 rounded-card text-xs text-text-secondary">
              <span className="text-danger font-semibold">AI Error:</span> {fetchError}
            </div>
          )}
        </Card>
      )}

      {/* Live Result Card */}
      {liveIntel && (
        <Card padding="md" className="space-y-3 border-evidence/30 bg-evidence-tint/10">
          <div className="flex items-center justify-between border-b border-evidence/20 pb-2">
            <h3 className="text-sm font-semibold text-text-primary flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-evidence" />
              Live Market Intelligence — {liveIntelLeadName}
            </h3>
            <Badge variant="evidence" size="sm">AI-Generated</Badge>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div>
              <span className="text-text-muted block text-[11px] mb-1">Detected Tech Stack</span>
              <div className="flex flex-wrap gap-1.5">
                {liveIntel.techStack.map((tech, idx) => (
                  <Badge key={idx} variant="muted" size="sm">{tech}</Badge>
                ))}
              </div>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">Current Primary Need</span>
              <span className="font-medium text-text-primary">{liveIntel.currentNeed}</span>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">Hiring Signal</span>
              <span className="font-medium text-text-primary">{liveIntel.hiringSignal}</span>
            </div>
            <div>
              <span className="text-text-muted block text-[11px]">Funding & Budget Signal</span>
              <span className="font-medium text-text-primary">{liveIntel.fundingSignal}</span>
            </div>
            {liveIntel.competitorInsight.length > 0 && (
              <div className="sm:col-span-2">
                <span className="text-text-muted block text-[11px] mb-1">Competitor Insight</span>
                <ul className="list-disc pl-4 text-text-secondary space-y-0.5">
                  {liveIntel.competitorInsight.map((insight, idx) => (
                    <li key={idx}>{insight}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </Card>
      )}

      {/* Static Reference Cards (fallback / always-visible baseline) */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Card padding="md" className="space-y-3">
          <div className="flex items-center justify-between border-b border-border-hairline pb-2">
            <h3 className="text-sm font-semibold text-text-primary flex items-center gap-2">
              <Cpu className="w-4 h-4 text-evidence" />
              Detected Technology Stacks
            </h3>
            <Badge variant="evidence" size="sm">High Confidence</Badge>
          </div>
          <p className="text-xs text-text-secondary">
            Verified tech stack signatures for top shortlisted leads (Microsoft 365, SharePoint Server 2013/2016, Azure AD, Power Platform).
          </p>
        </Card>

        <Card padding="md" className="space-y-3">
          <div className="flex items-center justify-between border-b border-border-hairline pb-2">
            <h3 className="text-sm font-semibold text-text-primary flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-brand" />
              Hiring & Growth Signals
            </h3>
            <Badge variant="brand" size="sm">Verified</Badge>
          </div>
          <p className="text-xs text-text-secondary">
            Active job posting indicators for Workplace Experience Specialists and IT System Analysts.
          </p>
        </Card>
      </div>

      {aiAvailable === false && (
        <p className="text-[11px] text-text-muted flex items-center gap-1.5">
          <Info className="w-3 h-3" />
          Connect the AI backend to look up live, per-lead market intelligence instead of these reference cards.
        </p>
      )}
    </div>
  );
};
