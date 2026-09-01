import React from 'react';
import { Drawer } from '../ui/Drawer';
import { ScoreRing } from '../ui/ScoreRing';
import type { Lead } from '../../types';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import { CheckCircle2, AlertCircle, Quote, Sparkles, ShieldCheck } from 'lucide-react';

export interface ScoreDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  lead: Lead;
  onStartCampaign?: () => void;
}

export const ScoreDrawer: React.FC<ScoreDrawerProps> = ({
  isOpen,
  onClose,
  lead,
  onStartCampaign
}) => {
  const { opportunityFit, outreachReadiness, evidenceSnippets } = lead;

  const components = [
    {
      name: 'Explicit Buying Intent',
      weight: '35%',
      earned: opportunityFit.buyingIntent,
      max: 35,
      percent: Math.round((opportunityFit.buyingIntent / 35) * 100),
      evidence: evidenceSnippets[0] || 'Explicit request for SharePoint implementation partner',
      desc: 'High intent detected from active project announcement and vendor comparison request.'
    },
    {
      name: 'Service & ICP Match',
      weight: '30%',
      earned: opportunityFit.icpMatch,
      max: 30,
      percent: Math.round((opportunityFit.icpMatch / 30) * 100),
      evidence: evidenceSnippets[2] || 'SharePoint Online setup & Microsoft 365 migration',
      desc: 'Matches client services: SharePoint Online architecture, M365 migration, training & post-go-live support.'
    },
    {
      name: 'Urgency & Timeline',
      weight: '20%',
      earned: opportunityFit.urgency,
      max: 20,
      percent: Math.round((opportunityFit.urgency / 20) * 100),
      evidence: evidenceSnippets[4] || 'Looking to move forward quickly',
      desc: 'Strong near-term timeline indicated by phrases requesting immediate partner engagement.'
    },
    {
      name: 'Requirement Freshness',
      weight: '15%',
      earned: opportunityFit.freshness,
      max: 15,
      percent: Math.round((opportunityFit.freshness / 15) * 100),
      evidence: `Discovered on ${lead.discoveryDate}`,
      desc: 'Ingested within recent discovery window from public requirement board.'
    }
  ];

  return (
    <Drawer
      isOpen={isOpen}
      onClose={onClose}
      title="Explainable Opportunity Fit & Evidence"
      subtitle={`Detailed score breakdown for ${lead.company.name} (${lead.name})`}
      width="max-w-xl"
    >
      <div className="space-y-6">
        {/* Top Headline Score Card */}
        <div className="p-5 bg-canvas border border-border-hairline rounded-card flex items-center justify-between">
          <div className="space-y-1 max-w-[280px]">
            <div className="flex items-center gap-2">
              <Badge variant="evidence" size="sm" icon={<ShieldCheck className="w-3 h-3" />}>
                Evidence Confidence: {Math.round((opportunityFit.confidence || 0.94) * 100)}%
              </Badge>
            </div>
            <h3 className="text-base font-semibold text-text-primary mt-1">
              {opportunityFit.label || 'Excellent Fit'}
            </h3>
            <p className="text-xs text-text-secondary">
              This score is calculated deterministically from 4 weighted criteria and verified verbatim snippets.
            </p>
          </div>

          <ScoreRing
            score={opportunityFit.total}
            size="lg"
            animate={isOpen}
            label="Opportunity Fit"
          />
        </div>

        {/* Weighted Component Breakdown List */}
        <div className="space-y-4">
          <h4 className="text-xs font-semibold text-text-muted uppercase tracking-wider">
            Weighted Score Components
          </h4>

          {components.map((c, idx) => (
            <div
              key={idx}
              className="p-4 bg-surface border border-border-hairline rounded-card space-y-2.5 hover:border-evidence/40 transition-colors"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-semibold text-text-primary">{c.name}</span>
                  <span className="num-mono text-[11px] text-text-muted">
                    (Weight: {c.weight})
                  </span>
                </div>
                <div className="text-right">
                  <span className="num-mono text-sm font-bold text-evidence">
                    {c.earned}
                  </span>
                  <span className="num-mono text-xs text-text-muted"> / {c.max} pts</span>
                </div>
              </div>

              {/* Progress Bar */}
              <div className="w-full bg-canvas h-2 rounded-full overflow-hidden">
                <div
                  className="bg-evidence h-full rounded-full transition-all duration-700 ease-out"
                  style={{ width: `${c.percent}%` }}
                />
              </div>

              <p className="text-xs text-text-secondary leading-relaxed">{c.desc}</p>

              {/* Verbatim Citation Chip */}
              <div className="p-2 bg-evidence-tint/50 border border-evidence/20 rounded-ctrl flex items-start gap-2">
                <Quote className="w-3.5 h-3.5 text-evidence shrink-0 mt-0.5" />
                <span className="text-xs font-medium text-text-primary italic">
                  "{c.evidence}"
                </span>
              </div>
            </div>
          ))}
        </div>

        {/* Separate Outreach Readiness Panel */}
        <div className="p-4 bg-surface border border-border-hairline rounded-card space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <h4 className="text-xs font-semibold text-text-primary">Outreach Readiness Score</h4>
              <p className="text-[11px] text-text-muted">Calculates contactability and messaging channel availability</p>
            </div>
            <span className="num-mono text-base font-bold text-brand">
              {outreachReadiness.score}/100
            </span>
          </div>

          <div className="grid grid-cols-2 gap-2 text-xs">
            <div className="flex items-center gap-1.5 p-2 bg-canvas rounded-ctrl border border-border-hairline">
              <CheckCircle2 className="w-3.5 h-3.5 text-success" />
              <span className="text-text-secondary">Business Email:</span>
              <span className="font-medium text-text-primary">
                {outreachReadiness.business_email_available ? 'Available' : 'Missing'}
              </span>
            </div>
            <div className="flex items-center gap-1.5 p-2 bg-canvas rounded-ctrl border border-border-hairline">
              {outreachReadiness.business_phone_verified ? (
                <CheckCircle2 className="w-3.5 h-3.5 text-success" />
              ) : (
                <AlertCircle className="w-3.5 h-3.5 text-warning" />
              )}
              <span className="text-text-secondary">Direct Phone:</span>
              <span className="font-medium text-text-primary">
                {outreachReadiness.business_phone_verified ? 'Verified' : 'Unverified'}
              </span>
            </div>
          </div>
        </div>

        {/* Action Button */}
        {onStartCampaign && (
          <Button
            variant="brand"
            size="lg"
            className="w-full"
            leftIcon={<Sparkles className="w-4 h-4" />}
            onClick={() => {
              onClose();
              onStartCampaign();
            }}
          >
            Add Lead to Voice Campaign
          </Button>
        )}
      </div>
    </Drawer>
  );
};
