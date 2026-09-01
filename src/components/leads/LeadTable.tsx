import React from 'react';
import { useNavigate } from 'react-router-dom';
import type { Lead } from '../../types';
import { StatusPill } from '../ui/StatusPill';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import { ChevronRight, Sparkles, Eye, AlertTriangle } from 'lucide-react';

export interface LeadTableProps {
  leads: Lead[];
  onOpenDrawer?: (lead: Lead) => void;
}

export const LeadTable: React.FC<LeadTableProps> = ({ leads, onOpenDrawer }) => {
  const navigate = useNavigate();

  if (leads.length === 0) {
    return (
      <div className="p-12 text-center bg-surface border border-border-hairline rounded-card space-y-3">
        <div className="w-12 h-12 rounded-full bg-canvas text-text-muted flex items-center justify-center mx-auto border border-border-hairline">
          <Sparkles className="w-6 h-6" />
        </div>
        <h3 className="text-sm font-semibold text-text-primary">No leads found matching criteria</h3>
        <p className="text-xs text-text-secondary max-w-sm mx-auto">
          Try lowering the minimum Opportunity Fit score filter or resetting the status dropdown.
        </p>
      </div>
    );
  }

  return (
    <div className="bg-surface border border-border-hairline rounded-card overflow-hidden shadow-none">
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs border-collapse">
          <thead>
            <tr className="bg-canvas border-b border-border-hairline text-text-secondary font-semibold uppercase tracking-wider text-[11px]">
              <th className="py-3 px-4">Prospect & Company</th>
              <th className="py-3 px-4">Requirement Excerpt</th>
              <th className="py-3 px-4">Source Platform</th>
              <th className="py-3 px-4 text-right">Discovery Date</th>
              <th className="py-3 px-4 text-right">Opportunity Fit</th>
              <th className="py-3 px-4 text-right">Readiness</th>
              <th className="py-3 px-4 text-center">Confidence</th>
              <th className="py-3 px-4 text-center">Status</th>
              <th className="py-3 px-4 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border-hairline">
            {leads.map((lead) => {
              const isTop = lead.id === 'lead_001';

              return (
                <tr
                  key={lead.id}
                  className={`group transition-colors hover:bg-brand-tint/30 cursor-pointer ${
                    isTop ? 'bg-brand-tint/15' : ''
                  }`}
                  onClick={() => navigate(`/leads/${lead.id}`)}
                >
                  {/* Prospect & Company */}
                  <td className="py-3.5 px-4 font-medium">
                    <div className="flex flex-col">
                      <span className="font-semibold text-text-primary text-xs flex items-center gap-1.5">
                        {lead.name}
                        {isTop && (
                          <Badge variant="brand" size="sm">
                            Golden Path Lead
                          </Badge>
                        )}
                        {lead.isDuplicate && (
                          <AlertTriangle className="w-3.5 h-3.5 text-warning shrink-0" />
                        )}
                      </span>
                      <span className="text-text-secondary text-[11px]">
                        {lead.title} · <strong className="text-text-primary">{lead.company.name}</strong>
                      </span>
                    </div>
                  </td>

                  {/* Requirement Snippet */}
                  <td className="py-3.5 px-4 max-w-xs">
                    <p className="text-text-secondary line-clamp-2 text-[11px] leading-relaxed">
                      "{lead.requirementText}"
                    </p>
                  </td>

                  {/* Source Platform */}
                  <td className="py-3.5 px-4">
                    <Badge variant="muted" size="sm">
                      {lead.sourcePlatform}
                    </Badge>
                  </td>

                  {/* Discovery Date (Mono) */}
                  <td className="py-3.5 px-4 text-right num-mono text-text-secondary">
                    {lead.discoveryDate}
                  </td>

                  {/* Opportunity Fit Score (Mono Evidence Color) */}
                  <td className="py-3.5 px-4 text-right">
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        if (onOpenDrawer) onOpenDrawer(lead);
                        else navigate(`/leads/${lead.id}`);
                      }}
                      className="inline-flex items-center gap-1 text-right group/score hover:underline focus-ring rounded-ctrl px-1"
                    >
                      <span className="num-mono text-sm font-bold text-evidence">
                        {lead.opportunityFit.total}
                      </span>
                      <span className="num-mono text-[10px] text-text-muted">/100</span>
                    </button>
                  </td>

                  {/* Outreach Readiness Score (Mono) */}
                  <td className="py-3.5 px-4 text-right">
                    <span className="num-mono text-xs font-semibold text-brand">
                      {lead.outreachReadiness.score}%
                    </span>
                  </td>

                  {/* Data Confidence */}
                  <td className="py-3.5 px-4 text-center">
                    <Badge
                      variant={
                        lead.dataConfidence === 'high'
                          ? 'success'
                          : lead.dataConfidence === 'medium'
                          ? 'warning'
                          : 'muted'
                      }
                      size="sm"
                    >
                      {lead.dataConfidence}
                    </Badge>
                  </td>

                  {/* Status Pill */}
                  <td className="py-3.5 px-4 text-center">
                    <StatusPill status={lead.status} />
                  </td>

                  {/* Actions */}
                  <td className="py-3.5 px-4 text-right" onClick={(e) => e.stopPropagation()}>
                    <div className="flex items-center justify-end gap-1.5">
                      {onOpenDrawer && (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => onOpenDrawer(lead)}
                          leftIcon={<Eye className="w-3.5 h-3.5 text-text-muted" />}
                          title="Open Score Breakdown Drawer"
                          className="px-2"
                        />
                      )}
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => navigate(`/leads/${lead.id}`)}
                        rightIcon={<ChevronRight className="w-3.5 h-3.5" />}
                        className="text-xs"
                      >
                        Inspect
                      </Button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};
