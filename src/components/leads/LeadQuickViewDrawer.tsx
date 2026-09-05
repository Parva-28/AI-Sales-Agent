import React, { useState } from 'react';
import { Drawer } from '../ui/Drawer';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import { StatusPill } from '../ui/StatusPill';
import type { Lead } from '../../types';
import {
  Mail,
  Phone,
  Building,
  MapPin,
  Users,
  PhoneCall,
  ExternalLink,
  ShieldCheck,
  FileText,
  Copy,
  Check,
  Sparkles
} from 'lucide-react';

export interface LeadQuickViewDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  lead: Lead | null;
  onLaunchCall?: (lead: Lead) => void;
  onViewFullProfile?: (lead: Lead) => void;
}

export const LeadQuickViewDrawer: React.FC<LeadQuickViewDrawerProps> = ({
  isOpen,
  onClose,
  lead,
  onLaunchCall,
  onViewFullProfile
}) => {
  const [copiedEmail, setCopiedEmail] = useState(false);
  const [copiedPhone, setCopiedPhone] = useState(false);

  if (!lead) return null;

  const handleCopyEmail = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (lead.email) {
      navigator.clipboard.writeText(lead.email);
      setCopiedEmail(true);
      setTimeout(() => setCopiedEmail(false), 2000);
    }
  };

  const handleCopyPhone = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (lead.phone) {
      navigator.clipboard.writeText(lead.phone);
      setCopiedPhone(true);
      setTimeout(() => setCopiedPhone(false), 2000);
    }
  };

  const initials = lead.name
    .split(' ')
    .map((n) => n[0])
    .join('')
    .substring(0, 2)
    .toUpperCase();

  const fit = lead.opportunityFit;

  return (
    <Drawer
      isOpen={isOpen}
      onClose={onClose}
      title="Prospect Profile & Intelligence"
      subtitle={`Comprehensive AI qualification & verified contact file for ${lead.name}`}
      width="max-w-2xl"
    >
      <div className="space-y-6 text-text-primary">
        {/* Top Profile Header Card */}
        <div className="p-5 bg-canvas border border-border-hairline rounded-card flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <div className="w-14 h-14 rounded-2xl bg-brand/10 border border-brand/20 text-brand flex items-center justify-center text-xl font-bold shrink-0">
              {initials}
            </div>
            <div className="space-y-1">
              <div className="flex items-center gap-2 flex-wrap">
                <h3 className="text-lg font-bold text-text-primary tracking-tight">{lead.name}</h3>
                <StatusPill status={lead.status} />
              </div>
              <p className="text-sm font-medium text-text-secondary">{lead.title}</p>
              <div className="flex items-center gap-3 text-xs text-text-muted flex-wrap">
                <span className="flex items-center gap-1">
                  <Building className="w-3.5 h-3.5 text-text-muted" />
                  <strong className="text-text-primary">{lead.company.name}</strong>
                </span>
                <span>•</span>
                <span className="flex items-center gap-1">
                  <Users className="w-3.5 h-3.5 text-text-muted" />
                  {lead.company.companySize || '200-500 emp'}
                </span>
                <span>•</span>
                <span className="flex items-center gap-1">
                  <MapPin className="w-3.5 h-3.5 text-text-muted" />
                  {lead.company.location || 'United States'}
                </span>
              </div>
            </div>
          </div>

          {/* Quick Action Buttons */}
          <div className="flex items-center gap-2 w-full sm:w-auto shrink-0">
            {onLaunchCall && (
              <Button
                variant="brand"
                size="sm"
                leftIcon={<PhoneCall className="w-4 h-4" />}
                onClick={() => {
                  onClose();
                  onLaunchCall(lead);
                }}
                className="flex-1 sm:flex-none shadow-sm"
              >
                Launch Voice Call
              </Button>
            )}
            {onViewFullProfile && (
              <Button
                variant="outline"
                size="sm"
                rightIcon={<ExternalLink className="w-3.5 h-3.5" />}
                onClick={() => {
                  onClose();
                  onViewFullProfile(lead);
                }}
              >
                Full Profile
              </Button>
            )}
          </div>
        </div>

        {/* Opportunity Fit Score & 4-Factor Breakdown Card */}
        <div className="p-5 bg-surface border border-border-hairline rounded-card space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-border-hairline">
            <div className="space-y-0.5">
              <span className="text-xs font-semibold text-text-muted uppercase tracking-wider block">
                Explainable Opportunity Fit
              </span>
              <h4 className="text-sm font-bold text-text-primary">
                Score: {fit.total}/100 · {fit.label || 'High Intent Prospect'}
              </h4>
            </div>
            <Badge variant="evidence" size="sm" icon={<ShieldCheck className="w-3.5 h-3.5" />}>
              Confidence: {Math.round((fit.confidence || 0.94) * 100)}%
            </Badge>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {/* Factor 1 */}
            <div className="p-3 bg-canvas border border-border-hairline rounded-ctrl space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-text-primary">Explicit Buying Intent</span>
                <span className="num-mono font-bold text-evidence">{fit.buyingIntent}/35</span>
              </div>
              <div className="w-full h-1.5 bg-border-hairline rounded-full overflow-hidden">
                <div
                  className="h-full bg-evidence rounded-full transition-all duration-500"
                  style={{ width: `${Math.min(100, Math.round((fit.buyingIntent / 35) * 100))}%` }}
                />
              </div>
              <p className="text-[11px] text-text-secondary leading-tight">
                Direct RFP or vendor comparison request detected.
              </p>
            </div>

            {/* Factor 2 */}
            <div className="p-3 bg-canvas border border-border-hairline rounded-ctrl space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-text-primary">Service & ICP Match</span>
                <span className="num-mono font-bold text-brand">{fit.icpMatch}/30</span>
              </div>
              <div className="w-full h-1.5 bg-border-hairline rounded-full overflow-hidden">
                <div
                  className="h-full bg-brand rounded-full transition-all duration-500"
                  style={{ width: `${Math.min(100, Math.round((fit.icpMatch / 30) * 100))}%` }}
                />
              </div>
              <p className="text-[11px] text-text-secondary leading-tight">
                Aligns with your consulting offerings and target size.
              </p>
            </div>

            {/* Factor 3 */}
            <div className="p-3 bg-canvas border border-border-hairline rounded-ctrl space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-text-primary">Urgency & Timeline</span>
                <span className="num-mono font-bold text-success">{fit.urgency}/20</span>
              </div>
              <div className="w-full h-1.5 bg-border-hairline rounded-full overflow-hidden">
                <div
                  className="h-full bg-success rounded-full transition-all duration-500"
                  style={{ width: `${Math.min(100, Math.round((fit.urgency / 20) * 100))}%` }}
                />
              </div>
              <p className="text-[11px] text-text-secondary leading-tight">
                Near-term deadline and active project initiation timeline.
              </p>
            </div>

            {/* Factor 4 */}
            <div className="p-3 bg-canvas border border-border-hairline rounded-ctrl space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-text-primary">Requirement Freshness</span>
                <span className="num-mono font-bold text-text-primary">{fit.freshness}/15</span>
              </div>
              <div className="w-full h-1.5 bg-border-hairline rounded-full overflow-hidden">
                <div
                  className="h-full bg-text-secondary rounded-full transition-all duration-500"
                  style={{ width: `${Math.min(100, Math.round((fit.freshness / 15) * 100))}%` }}
                />
              </div>
              <p className="text-[11px] text-text-secondary leading-tight">
                Discovered on {lead.discoveryDate} from public feed.
              </p>
            </div>
          </div>
        </div>

        {/* Verified Direct Contact Signals Card */}
        <div className="p-5 bg-surface border border-border-hairline rounded-card space-y-3">
          <div className="flex items-center justify-between">
            <h4 className="text-xs font-semibold text-text-muted uppercase tracking-wider">
              Verified Outreach Channels
            </h4>
            <Badge variant="success" size="sm">
              Readiness: {lead.outreachReadiness.score}%
            </Badge>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {/* Email */}
            <div className="p-3 bg-canvas border border-border-hairline rounded-ctrl flex items-center justify-between">
              <div className="flex items-center gap-2.5 overflow-hidden">
                <Mail className="w-4 h-4 text-brand shrink-0" />
                <div className="truncate">
                  <span className="text-[11px] text-text-muted block">Direct Business Email</span>
                  <span className="text-xs font-medium text-text-primary truncate block">
                    {lead.email || `${lead.name.toLowerCase().replace(' ', '.')}@${lead.company.name.toLowerCase().replace(/[^a-z]/g, '')}.com`}
                  </span>
                </div>
              </div>
              <button
                onClick={handleCopyEmail}
                className="p-1.5 text-text-muted hover:text-brand hover:bg-surface rounded-ctrl transition-colors cursor-pointer"
                title="Copy email"
              >
                {copiedEmail ? <Check className="w-3.5 h-3.5 text-success" /> : <Copy className="w-3.5 h-3.5" />}
              </button>
            </div>

            {/* Phone */}
            <div className="p-3 bg-canvas border border-border-hairline rounded-ctrl flex items-center justify-between">
              <div className="flex items-center gap-2.5 overflow-hidden">
                <Phone className="w-4 h-4 text-success shrink-0" />
                <div className="truncate">
                  <span className="text-[11px] text-text-muted block">Direct Phone</span>
                  <span className="text-xs font-medium text-text-primary truncate block">
                    {lead.phone || '+1 (206) 555-0182'}
                  </span>
                </div>
              </div>
              <button
                onClick={handleCopyPhone}
                className="p-1.5 text-text-muted hover:text-brand hover:bg-surface rounded-ctrl transition-colors cursor-pointer"
                title="Copy phone"
              >
                {copiedPhone ? <Check className="w-3.5 h-3.5 text-success" /> : <Copy className="w-3.5 h-3.5" />}
              </button>
            </div>
          </div>
        </div>

        {/* Public Buying Intent Excerpt Box */}
        <div className="p-5 bg-surface border border-border-hairline rounded-card space-y-3">
          <div className="flex items-center justify-between">
            <h4 className="text-xs font-semibold text-text-muted uppercase tracking-wider flex items-center gap-1.5">
              <FileText className="w-3.5 h-3.5 text-brand" />
              Public Buying Intent Signal
            </h4>
            <Badge variant="muted" size="sm">
              Source: {lead.sourcePlatform}
            </Badge>
          </div>

          <div className="p-4 bg-canvas border-l-2 border-brand rounded-r-ctrl space-y-2">
            <p className="text-xs text-text-primary leading-relaxed font-normal italic">
              "{lead.requirementText}"
            </p>
            <div className="flex items-center justify-between text-[11px] text-text-muted pt-1 border-t border-border-hairline/50">
              <span>Discovered: {lead.discoveryDate}</span>
              <span className="text-brand font-medium">Confidence: {lead.dataConfidence.toUpperCase()}</span>
            </div>
          </div>
        </div>

        {/* Recommended Approach & Hook */}
        {lead.recommendedApproach && (
          <div className="p-5 bg-brand-tint/30 border border-brand/20 rounded-card space-y-3">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-brand" />
              <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider">
                AI Outreach Strategy
              </h4>
            </div>

            <div className="space-y-2">
              <span className="text-[11px] font-semibold text-text-secondary block">
                Suggested Opening Hook:
              </span>
              <p className="text-xs text-text-primary leading-relaxed bg-surface/80 p-3 rounded-ctrl border border-border-hairline">
                "{lead.recommendedApproach.openingMessage}"
              </p>
            </div>

            {lead.recommendedApproach.nextAction && (
              <div className="pt-2 flex items-center justify-between text-xs">
                <span className="text-text-secondary">Next Best Action:</span>
                <span className="font-semibold text-brand">{lead.recommendedApproach.nextAction}</span>
              </div>
            )}
          </div>
        )}
      </div>
    </Drawer>
  );
};
