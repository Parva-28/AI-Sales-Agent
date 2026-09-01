import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { LeadTable } from '../components/leads/LeadTable';
import { ScoreDrawer } from '../components/leads/ScoreDrawer';
import type { OverviewMetrics, Lead } from '../types';
import { apiAdapter } from '../services/apiAdapter';
import {
  Compass,
  PhoneCall,
  Sparkles,
  ArrowRight,
  AlertTriangle
} from 'lucide-react';

export const OverviewPage: React.FC = () => {
  const navigate = useNavigate();
  const [metrics, setMetrics] = useState<OverviewMetrics | null>(null);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [selectedDrawerLead, setSelectedDrawerLead] = useState<Lead | null>(null);

  useEffect(() => {
    async function loadData() {
      const m = await apiAdapter.getOverviewMetrics();
      const l = await apiAdapter.getLeads();
      setMetrics(m);
      setLeads(l.slice(0, 5));
    }
    loadData();
  }, []);

  const topLead = leads[0]; // Elena Carter - Northstar Operations

  return (
    <div className="space-y-6">
      {/* Prominent Hackathon Golden Path Banner */}
      <div className="p-5 bg-brand-tint border border-brand/25 rounded-card flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div className="flex items-start gap-3">
          <div className="w-10 h-10 rounded-ctrl bg-brand text-white flex items-center justify-center font-bold shrink-0">
            <Sparkles className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-sm font-semibold text-text-primary">
                Golden Path Hackathon Demo Sequence
              </h2>
              <Badge variant="evidence" size="sm">
                5-Min Video Ready
              </Badge>
            </div>
            <p className="text-xs text-text-secondary mt-0.5 max-w-2xl leading-relaxed">
              Target Vertical: <strong>SharePoint Online & Microsoft 365 Partner</strong>. Top lead{' '}
              <strong>Northstar Operations (Elena Carter)</strong> has an explicit high-intent requirement score of{' '}
              <span className="num-mono font-bold text-evidence">92/100</span>.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <Button
            variant="brand"
            size="md"
            rightIcon={<ArrowRight className="w-4 h-4" />}
            onClick={() => navigate(topLead ? `/leads/${topLead.id}` : '/discover')}
          >
            Continue Demo Journey
          </Button>
        </div>
      </div>

      {/* KPI Cards Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        <Card padding="sm" className="space-y-1">
          <span className="text-[11px] font-medium text-text-secondary uppercase tracking-wider block">
            Opportunities Discovered
          </span>
          <div className="flex items-baseline justify-between">
            <span className="num-mono text-2xl font-bold text-text-primary">
              {metrics?.opportunities_discovered || 20}
            </span>
            <Badge variant="muted" size="sm">20 Scanned</Badge>
          </div>
        </Card>

        <Card padding="sm" className="space-y-1">
          <span className="text-[11px] font-medium text-text-secondary uppercase tracking-wider block">
            High-Intent Leads
          </span>
          <div className="flex items-baseline justify-between">
            <span className="num-mono text-2xl font-bold text-evidence">
              {metrics?.high_intent_leads || 5}
            </span>
            <Badge variant="evidence" size="sm">Fit ≥ 80</Badge>
          </div>
        </Card>

        <Card padding="sm" className="space-y-1">
          <span className="text-[11px] font-medium text-text-secondary uppercase tracking-wider block">
            Contact Ready
          </span>
          <div className="flex items-baseline justify-between">
            <span className="num-mono text-2xl font-bold text-brand">
              {metrics?.contact_ready || 4}
            </span>
            <Badge variant="brand" size="sm">Verified</Badge>
          </div>
        </Card>

        <Card padding="sm" className="space-y-1">
          <span className="text-[11px] font-medium text-text-secondary uppercase tracking-wider block">
            Qualified Calls
          </span>
          <div className="flex items-baseline justify-between">
            <span className="num-mono text-2xl font-bold text-success">
              {metrics?.qualified_calls || 1}
            </span>
            <Badge variant="success" size="sm">1 Completed</Badge>
          </div>
        </Card>

        <Card padding="sm" className="space-y-1">
          <span className="text-[11px] font-medium text-text-secondary uppercase tracking-wider block">
            Recommended Meetings
          </span>
          <div className="flex items-baseline justify-between">
            <span className="num-mono text-2xl font-bold text-text-primary">
              {metrics?.meetings_recommended || 1}
            </span>
            <Badge variant="success" size="sm">Thursday</Badge>
          </div>
        </Card>
      </div>

      {/* Main Grid: Priority Action Card & Funnel Summary */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Priority Opportunities */}
        <div className="lg:col-span-2 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-semibold text-text-primary tracking-tight">
                Priority Opportunities Requiring Action
              </h3>
              <p className="text-xs text-text-secondary mt-0.5">
                Top leads ranked by evidence-backed Opportunity Fit
              </p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => navigate('/leads')}
              rightIcon={<ArrowRight className="w-3.5 h-3.5" />}
              className="text-xs"
            >
              View All {leads.length} Leads
            </Button>
          </div>

          <LeadTable
            leads={leads}
            onOpenDrawer={(lead) => setSelectedDrawerLead(lead)}
          />
        </div>

        {/* Right Column: Intent Bottleneck & Voice Agent Status */}
        <div className="space-y-6">
          {/* Bottleneck Alert */}
          <Card padding="md" className="space-y-3 bg-canvas border-border-hairline">
            <div className="flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-warning shrink-0" />
              <h4 className="text-xs font-semibold text-text-primary">
                3 High-Intent Leads Require Review
              </h4>
            </div>
            <p className="text-xs text-text-secondary leading-relaxed">
              Proactive leads for SharePoint Online migration are ready in campaign queue.
            </p>
            <Button
              variant="outline"
              size="sm"
              className="w-full text-xs"
              onClick={() => navigate('/discover')}
              leftIcon={<Compass className="w-3.5 h-3.5 text-brand" />}
            >
              Run AI Discovery Scan
            </Button>
          </Card>

          {/* Recent AI Voice Outcomes */}
          <Card padding="md" className="space-y-3">
            <div className="flex items-center justify-between border-b border-border-hairline pb-2.5">
              <h4 className="text-xs font-semibold text-text-primary flex items-center gap-1.5">
                <PhoneCall className="w-3.5 h-3.5 text-brand" />
                Recent AI Voice Outcome
              </h4>
              <Badge variant="success" size="sm">Qualified</Badge>
            </div>

            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between font-semibold text-text-primary">
                <span>Elena Carter (Northstar Operations)</span>
                <span className="num-mono text-[11px] text-text-muted">2m 14s</span>
              </div>
              <p className="text-text-secondary text-[11px] leading-relaxed">
                Confirmed active requirement for SharePoint Online setup. Requested technical consultation for Thursday.
              </p>
              <div className="pt-2 flex items-center justify-between">
                <span className="text-[10px] text-text-muted">CRM-Ready Payload Generated</span>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => navigate('/calls/call_001')}
                  className="text-xs text-brand p-0 hover:bg-transparent"
                >
                  View Transcript & Action →
                </Button>
              </div>
            </div>
          </Card>
        </div>
      </div>

      {/* Score Breakdown Drawer */}
      {selectedDrawerLead && (
        <ScoreDrawer
          isOpen={!!selectedDrawerLead}
          onClose={() => setSelectedDrawerLead(null)}
          lead={selectedDrawerLead}
          onStartCampaign={() => navigate(`/leads/${selectedDrawerLead.id}`)}
        />
      )}
    </div>
  );
};
