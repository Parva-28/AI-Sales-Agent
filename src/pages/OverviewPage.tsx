import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button } from '../components/ui/Button';
import { StatusPill } from '../components/ui/StatusPill';
import { LeadQuickViewDrawer } from '../components/leads/LeadQuickViewDrawer';
import type { OverviewMetrics, Lead } from '../types';
import { apiAdapter } from '../services/apiAdapter';
import {
  Compass,
  PhoneCall,
  Sparkles,
  ArrowRight,
  Building,
  CheckCircle2,
  ChevronRight,
  TrendingUp,
  UserCheck,
  CalendarCheck
} from 'lucide-react';
import { IncomeBreakdownWidget, ActivityOrdersWidget } from '../components/analytics/OnPointAnalyticsWidgets';

export const OverviewPage: React.FC = () => {
  const navigate = useNavigate();
  const [metrics, setMetrics] = useState<OverviewMetrics | null>(null);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [selectedLead, setSelectedLead] = useState<Lead | null>(null);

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
      {/* Top Header Command Title & Export/Action Buttons */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-slate-900 tracking-tight">
            Financial & Sales Command
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Welcome back, Jordan. Your active buying-intent pipeline is up <strong className="text-slate-900 font-bold">14.2%</strong> this quarter.
          </p>
        </div>
        <div className="flex items-center gap-2.5 shrink-0">
          <button
            onClick={() => navigate('/leads')}
            className="px-4 py-2 bg-white border border-border-hairline hover:bg-slate-50 text-slate-800 text-xs font-semibold rounded-xl shadow-xs transition-all cursor-pointer"
          >
            Export CSV
          </button>
          <button
            onClick={() => navigate('/discover')}
            className="px-4 py-2 bg-white border border-border-hairline hover:bg-slate-50 text-slate-800 text-xs font-semibold rounded-xl shadow-xs transition-all cursor-pointer"
          >
            Share Insights
          </button>
        </div>
      </div>

      {/* Sales metrics using the OnPoint CRM palette */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        {/* Discovered opportunities */}
        <div className="bg-white border border-border-hairline rounded-3xl p-5 shadow-card hover:shadow-elevated transition-all space-y-4">
          <div className="flex items-center justify-between">
            <div className="w-11 h-11 rounded-2xl bg-brand text-slate-950 font-black flex items-center justify-center shadow-md shadow-brand/25">
              <Compass className="w-5 h-5" />
            </div>
            <div className="bg-[#F4FDCE] text-slate-950 font-bold text-[11px] px-2 py-0.5 rounded-full flex items-center gap-1 num-mono">
              <span>12.4%</span>
              <span className="text-[10px]">▲</span>
            </div>
          </div>
          <div>
            <span className="text-xs font-semibold text-text-muted block tracking-wide">
              Total Opportunities Discovered
            </span>
            <span className="text-2xl font-black text-slate-900 num-mono tracking-tight mt-0.5 block">
              {metrics?.opportunities_discovered || 20}
            </span>
          </div>
        </div>

        {/* Buying intent */}
        <div className="bg-white border border-border-hairline rounded-3xl p-5 shadow-card hover:shadow-elevated transition-all space-y-4">
          <div className="flex items-center justify-between">
            <div className="w-11 h-11 rounded-2xl bg-accent text-white flex items-center justify-center shadow-md shadow-accent/25">
              <TrendingUp className="w-5 h-5" />
            </div>
            <div className="bg-accent-tint text-accent font-bold text-[11px] px-2 py-0.5 rounded-full flex items-center gap-1 num-mono">
              <span>2.1%</span>
              <span className="text-[10px]">▲</span>
            </div>
          </div>
          <div>
            <span className="text-xs font-semibold text-text-muted block tracking-wide">
              High-Intent Leads (Fit ≥ 80)
            </span>
            <span className="text-2xl font-black text-slate-900 num-mono tracking-tight mt-0.5 block">
              {metrics?.high_intent_leads || 12} Leads
            </span>
          </div>
        </div>

        {/* Outreach readiness */}
        <div className="bg-white border border-border-hairline rounded-3xl p-5 shadow-card hover:shadow-elevated transition-all space-y-4">
          <div className="flex items-center justify-between">
            <div className="w-11 h-11 rounded-2xl bg-evidence text-white flex items-center justify-center shadow-md shadow-evidence/25">
              <UserCheck className="w-5 h-5" />
            </div>
            <div className="bg-evidence-tint text-evidence font-bold text-[11px] px-2 py-0.5 rounded-full flex items-center gap-1 num-mono">
              <span>6</span>
              <span className="text-[10px]">▲</span>
            </div>
          </div>
          <div>
            <span className="text-xs font-semibold text-text-muted block tracking-wide">
              Active Outreach Accounts
            </span>
            <span className="text-2xl font-black text-slate-900 num-mono tracking-tight mt-0.5 block">
              {metrics?.contact_ready || 17} Verified
            </span>
          </div>
        </div>

        {/* Qualification outcomes */}
        <div className="bg-white border border-border-hairline rounded-3xl p-5 shadow-card hover:shadow-elevated transition-all space-y-4">
          <div className="flex items-center justify-between">
            <div className="w-11 h-11 rounded-2xl bg-emerald-500 text-white flex items-center justify-center shadow-md shadow-emerald-500/25">
              <CalendarCheck className="w-5 h-5" />
            </div>
            <div className="bg-emerald-50 text-emerald-700 font-bold text-[11px] px-2 py-0.5 rounded-full flex items-center gap-1 num-mono">
              <span>Ready</span>
            </div>
          </div>
          <div>
            <span className="text-xs font-semibold text-text-muted block tracking-wide">
              Voice Qualified Demos
            </span>
            <span className="text-2xl font-black text-slate-900 num-mono tracking-tight mt-0.5 block">
              {metrics?.qualified_calls || 2} Scheduled
            </span>
          </div>
        </div>
      </div>

      {/* OnPoint CRM Breakdown & Activity Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <IncomeBreakdownWidget />
        <ActivityOrdersWidget />
      </div>

      {/* Golden Path Journey Card with Smooth Curves */}
      <div className="p-6 bg-surface border border-border-hairline rounded-3xl shadow-card flex flex-col md:flex-row items-start md:items-center justify-between gap-5 relative overflow-hidden">
        <div className="absolute top-0 right-0 w-80 h-80 bg-gradient-to-br from-purple-200/20 via-brand/10 to-transparent rounded-full blur-2xl pointer-events-none" />
        <div className="flex items-start gap-4 z-10">
          <div className="w-12 h-12 rounded-2xl bg-brand text-slate-950 font-black flex items-center justify-center shrink-0 shadow-md shadow-brand/25">
            <Sparkles className="w-6 h-6" />
          </div>
          <div className="space-y-1">
            <div className="flex items-center gap-2 flex-wrap">
              <h2 className="text-base font-bold text-slate-900 tracking-tight">
                Golden Path Demo Journey
              </h2>
              <span className="text-[11px] font-bold bg-[#F4FDCE] text-slate-950 border border-brand/40 rounded-full px-2.5 py-0.5">
                SharePoint & M365 Anchor
              </span>
            </div>
            <p className="text-sm text-slate-500 max-w-2xl leading-relaxed">
              Top opportunity <strong className="text-slate-900 font-semibold">Elena Carter (Northstar Operations)</strong> has an explicit buying-intent score of{' '}
              <span className="num-mono font-bold text-teal-600 text-base">92/100</span>.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5 shrink-0 w-full md:w-auto z-10">
          <Button
            variant="brand"
            size="md"
            rightIcon={<ArrowRight className="w-4 h-4" />}
            onClick={() => (topLead ? setSelectedLead(topLead) : navigate('/discover'))}
            className="w-full md:w-auto rounded-xl font-bold shadow-sm"
          >
            Inspect Top Lead
          </Button>
          <Button
            variant="outline"
            size="md"
            onClick={() => navigate('/campaigns')}
            className="w-full md:w-auto rounded-xl font-bold bg-white border-slate-200 text-slate-800 hover:bg-slate-50"
          >
            Launch AI Call
          </Button>
        </div>
      </div>

      {/* Main Grid: Priority Opportunities (Left) + Focused Sidebars (Right) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left 2 Cols: Priority Opportunities */}
        <div className="lg:col-span-2 space-y-4">
          <div className="flex items-center justify-between pb-1">
            <div>
              <h3 className="text-base font-bold text-slate-900 tracking-tight">
                Priority Opportunities Requiring Action
              </h3>
              <p className="text-xs text-slate-500 mt-0.5">
                Top prospects ranked by AI Opportunity Fit · Click any person to inspect complete intelligence
              </p>
            </div>
            <button
              onClick={() => navigate('/leads')}
              className="text-xs font-semibold text-brand hover:text-brand-hover flex items-center gap-1 cursor-pointer transition-colors"
            >
              Full Database <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

          {/* Clean, Non-Congested Leads List Card Container with Smooth Curves */}
          <div className="bg-surface border border-border-hairline rounded-3xl p-3 divide-y divide-slate-100 shadow-card overflow-hidden">
            {leads.map((lead) => {
              const isTop = lead.id === 'lead_001';
              const initials = lead.name
                .split(' ')
                .map((n) => n[0])
                .join('')
                .substring(0, 2)
                .toUpperCase();

              return (
                <div
                  key={lead.id}
                  onClick={() => setSelectedLead(lead)}
                  className={`p-4 rounded-2xl transition-all duration-150 cursor-pointer hover:bg-slate-50/80 group flex flex-col sm:flex-row sm:items-center justify-between gap-4 ${
                    isTop ? 'bg-[#F4FDCE]/25 border border-brand/20' : ''
                  }`}
                >
                  {/* Person & Company Identity */}
                  <div className="flex items-center gap-3.5 min-w-0">
                    <div className="w-11 h-11 rounded-2xl bg-slate-100 text-slate-800 font-bold flex items-center justify-center text-sm shrink-0 group-hover:bg-brand group-hover:text-slate-950 transition-all shadow-xs">
                      {initials}
                    </div>
                    <div className="space-y-0.5 min-w-0">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="text-sm font-bold text-slate-900 group-hover:text-accent transition-colors">
                          {lead.name}
                        </span>
                        {isTop && (
                          <span className="text-[10px] font-bold bg-[#F4FDCE] text-slate-950 border border-brand/40 rounded-full px-2 py-0.5">
                            Golden Path
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-500 truncate">
                        {lead.title}
                      </p>
                      <div className="flex items-center gap-1.5 text-xs text-text-muted">
                        <Building className="w-3 h-3 shrink-0" />
                        <span className="font-semibold text-slate-700 truncate">{lead.company.name}</span>
                        <span>•</span>
                        <span className="text-text-muted">{lead.company.location}</span>
                      </div>
                    </div>
                  </div>

                  {/* Score & Status & Inspect Trigger */}
                  <div className="flex items-center gap-4 shrink-0 sm:self-center justify-between sm:justify-end border-t sm:border-t-0 pt-2 sm:pt-0 border-slate-100">
                    {/* Opportunity Fit Score */}
                    <div className="text-right">
                      <div className="flex items-baseline gap-1 justify-end">
                        <span className="num-mono text-base font-black text-emerald-600">
                          {lead.opportunityFit.total}
                        </span>
                        <span className="num-mono text-xs text-text-muted">/100</span>
                      </div>
                      <span className="text-[11px] font-medium text-slate-500 block">
                        {lead.opportunityFit.label || 'High Intent'}
                      </span>
                    </div>

                    {/* Status Pill */}
                    <StatusPill status={lead.status} />

                    {/* Open Drawer CTA */}
                    <div className="w-8 h-8 rounded-xl bg-slate-100 group-hover:bg-brand group-hover:text-slate-950 text-slate-500 flex items-center justify-center transition-all shrink-0">
                      <ChevronRight className="w-4 h-4 group-hover:translate-x-0.5 transition-transform" />
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right 1 Col: Key Actions & Recent Autonomous Call */}
        <div className="space-y-5">
          {/* Top Priority Outreach Card */}
          <div className="bg-surface border border-border-hairline rounded-3xl p-6 shadow-card space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <span className="text-xs font-bold text-text-muted uppercase tracking-wider flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5 text-accent" />
                Priority Outreach Action
              </span>
              <span className="text-[11px] font-bold bg-[#F4FDCE] text-slate-950 border border-brand/40 rounded-full px-2.5 py-0.5">
                High Intent
              </span>
            </div>

            <div className="space-y-2 text-xs">
              <div className="space-y-0.5">
                <h4 className="text-sm font-bold text-slate-900">
                  Elena Carter · Northstar Operations
                </h4>
                <p className="text-xs text-slate-500">
                  Explicit RFP for SharePoint Online migration & M365 setup.
                </p>
              </div>

              <div className="p-3.5 bg-slate-50 border border-border-hairline rounded-2xl space-y-1.5 text-xs">
                <div className="flex justify-between text-slate-500">
                  <span>Direct Phone:</span>
                  <span className="font-semibold text-slate-900">+1 (206) 555-0182</span>
                </div>
                <div className="flex justify-between text-slate-500">
                  <span>Contact Readiness:</span>
                  <span className="font-bold text-emerald-600">Verified (95%)</span>
                </div>
              </div>

              <div className="pt-2 flex items-center gap-2">
                <Button
                  variant="brand"
                  size="sm"
                  leftIcon={<PhoneCall className="w-3.5 h-3.5" />}
                  onClick={() => navigate('/campaigns')}
                  className="flex-1 text-xs font-bold rounded-xl shadow-xs"
                >
                  Launch Voice Call
                </Button>
                {topLead && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setSelectedLead(topLead)}
                    className="text-xs font-semibold rounded-xl bg-white border-border-hairline text-slate-700 hover:bg-slate-50"
                  >
                    Inspect File
                  </Button>
                )}
              </div>
            </div>
          </div>

          {/* Recent AI Voice Outcome Card */}
          <div className="bg-surface border border-border-hairline rounded-3xl p-6 shadow-card space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <h4 className="text-xs font-bold text-text-muted uppercase tracking-wider flex items-center gap-1.5">
                <PhoneCall className="w-3.5 h-3.5 text-emerald-600" />
                Recent AI Voice Outcome
              </h4>
              <span className="text-[11px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200/50 rounded-full px-2.5 py-0.5">
                Qualified
              </span>
            </div>

            <div className="space-y-2.5 text-xs">
              <div className="flex items-center justify-between font-semibold text-slate-900">
                <span className="text-sm font-bold">Elena Carter (Northstar)</span>
                <span className="num-mono text-xs text-slate-500 bg-slate-50 px-2 py-0.5 rounded-lg border border-slate-200/60">
                  2m 14s
                </span>
              </div>
              <p className="text-slate-500 text-xs leading-relaxed">
                Confirmed active requirement for SharePoint Online setup. Requested technical consultation for Thursday.
              </p>
              <div className="pt-2 border-t border-slate-100 flex items-center justify-between">
                <span className="text-xs text-text-muted flex items-center gap-1">
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                  CRM Payload Ready
                </span>
                <button
                  onClick={() => navigate('/calls/call_001')}
                  className="text-xs text-accent hover:text-accent-hover font-bold cursor-pointer transition-colors"
                >
                  View Transcript →
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Comprehensive Prospect Detail Drawer ("after selecting a particular person detail we can know him more") */}
      <LeadQuickViewDrawer
        isOpen={!!selectedLead}
        onClose={() => setSelectedLead(null)}
        lead={selectedLead}
        onLaunchCall={() => navigate('/campaigns')}
        onViewFullProfile={(lead) => navigate(`/leads/${lead.id}`)}
      />
    </div>
  );
};
