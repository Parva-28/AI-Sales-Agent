import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { clsx } from 'clsx';
import { CheckCircle2, Circle, Compass, Flame, PhoneCall, Upload } from 'lucide-react';
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { ErrorBanner, FitPill, FullPageSpinner, PageHeader, Stat } from '../components/ui/Common';
import { AgentAvatar } from '../components/ui/AgentAvatar';
import { api, errorText } from '../lib/api';
import { useAuth } from '../lib/auth';
import { useI18n } from '../lib/i18n';
import type { AnalyticsOverview, Campaign, DiscoveryRun, Paginated, Lead, TelephonyStatus } from '../lib/types';
import { timeAgo } from '../lib/format';

export const DashboardPage: React.FC = () => {
  const { user, tenant, validationStatus } = useAuth();
  const { t } = useI18n();
  const [data, setData] = useState<{
    overview: AnalyticsOverview;
    runs: DiscoveryRun[];
    campaigns: Campaign[];
    telephony: TelephonyStatus;
    leadCount: number;
  } | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      api.get<AnalyticsOverview>('/analytics/overview', { days: 30 }),
      api.get<DiscoveryRun[]>('/discovery/runs'),
      api.get<Campaign[]>('/campaigns'),
      api.get<TelephonyStatus>('/workspace/telephony'),
      api.get<Paginated<Lead>>('/leads', { pageSize: 1 })
    ])
      .then(([overview, runs, campaigns, telephony, leads]) => setData({ overview, runs, campaigns, telephony, leadCount: leads.total }))
      .catch((e) => setError(errorText(e)));
  }, []);

  if (error) return <ErrorBanner message={error} />;
  if (!data) return <FullPageSpinner />;
  const { overview, runs, campaigns, telephony, leadCount } = data;
  const k = overview.kpis;

  const checklist = [
    { done: true, label: 'Business profile analyzed', link: '/settings?tab=business' },
    { done: validationStatus === 'approved', label: 'Offering approved for AI selling', link: '/settings?tab=business' },
    {
      done: leadCount > 0,
      label: tenant?.leadGenEnabled ? 'Discover your first leads' : 'Import your lead list',
      link: tenant?.leadGenEnabled ? '/discover' : '/leads/import'
    },
    ...(tenant?.callingEnabled
      ? [
          { done: telephony.ready, label: 'Calling infrastructure ready', link: '/settings?tab=calling' },
          { done: campaigns.some((c) => c.status !== 'draft'), label: 'Launch your first AI calling campaign', link: '/campaigns/new' }
        ]
      : [])
  ];
  const remaining = checklist.filter((c) => !c.done).length;

  return (
    <div className="space-y-6">
      <PageHeader
        title={`${t('dash.title')}, ${user?.name.split(' ')[0]}`}
        subtitle={t('dash.subtitle')}
        actions={
          <>
            {tenant?.leadGenEnabled && (
              <Link to="/discover">
                <Button leftIcon={<Compass className="w-4 h-4" />}>Discover leads</Button>
              </Link>
            )}
            <Link to="/leads/import">
              <Button variant="outline" leftIcon={<Upload className="w-4 h-4" />}>
                Import leads
              </Button>
            </Link>
            {tenant?.callingEnabled && (
              <Link to="/campaigns/new">
                <Button variant="secondary" leftIcon={<PhoneCall className="w-4 h-4" />}>
                  New campaign
                </Button>
              </Link>
            )}
          </>
        }
      />

      {remaining > 0 && (
        <Card>
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2.5">
              <AgentAvatar className="w-8 h-8" />
              <h2 className="text-sm font-semibold">Get set up</h2>
            </div>
            <span className="text-xs text-text-muted">
              {checklist.length - remaining}/{checklist.length} done
            </span>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2">
            {checklist.map((c) => (
              <Link
                key={c.label}
                to={c.link}
                className={clsx('flex items-center gap-2 p-3 rounded-2xl border text-sm', c.done ? 'border-success bg-success-tint/50 text-success' : 'border-border-hairline hover:bg-canvas')}
              >
                {c.done ? <CheckCircle2 className="w-4 h-4 text-success shrink-0" /> : <Circle className="w-4 h-4 text-text-muted shrink-0" />}
                {c.label}
              </Link>
            ))}
          </div>
        </Card>
      )}

      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3">
        <Stat label="Leads (30d)" value={k.leads} hint={`${k.highIntent} high-intent`} />
        <Stat label="AI calls" value={k.calls} hint={k.phoneCalls ? `${k.connectRate}% connect rate` : 'browser tests only'} />
        <Stat label="Conversations" value={k.conversations} hint={`avg ${k.avgCallSeconds}s`} />
        <Stat label="Interested" value={k.interested} tone="text-success" hint="handed to your team" />
        <Stat label="Callbacks" value={k.callbacks} tone="text-warning" hint="scheduled by the AI" />
        <Stat
          label="Voice minutes"
          value={`${overview.usage.voiceMinutesUsed}/${overview.usage.voiceMinutesQuota}`}
          hint={`${overview.usage.leadsUsed}/${overview.usage.leadQuota} leads used`}
        />
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2">
          <h2 className="text-sm font-semibold mb-4">Activity — last 30 days</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={overview.series} margin={{ left: -20, right: 8 }}>
                <CartesianGrid strokeDasharray="2 4" stroke="var(--color-border-soft)" />
                <XAxis dataKey="date" tickFormatter={(d: string) => d.slice(5)} stroke="var(--color-text-secondary)" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} stroke="var(--color-text-secondary)" tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: 'var(--color-surface)', borderColor: 'var(--color-border-soft)', color: 'var(--color-ink)' }} />
                <Area type="monotone" dataKey="leads" name="Leads" stroke="var(--color-accent)" fill="var(--color-accent)" fillOpacity={0.18} />
                <Area type="monotone" dataKey="calls" name="Calls" stroke="var(--color-ink)" fill="var(--color-ink)" fillOpacity={0.12} />
                <Area type="monotone" dataKey="interested" name="Hot" stroke="var(--color-success)" fill="var(--color-brand)" fillOpacity={0.3} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold flex items-center gap-1.5">
              <Flame className="w-4 h-4 text-danger" /> Interested prospects
            </h2>
            <Link to="/prospects" className="text-xs text-accent hover:underline">
              View all
            </Link>
          </div>
          {overview.hotProspects.length === 0 ? (
            <p className="text-sm text-text-muted py-6 text-center">Interested prospects from AI calls appear here for follow-up.</p>
          ) : (
            <ul className="divide-y divide-border-hairline">
              {overview.hotProspects.slice(0, 6).map((l) => (
                <li key={l.id}>
                  <Link to={`/leads/${l.id}`} className="flex items-center justify-between gap-2 py-2.5 hover:bg-canvas -mx-2 px-2 rounded-xl">
                    <span className="min-w-0">
                      <span className="block text-sm font-medium truncate">{l.prospectName || l.companyName || 'Prospect'}</span>
                      <span className="block text-xs text-text-muted truncate">{l.companyName || l.requirementTitle}</span>
                    </span>
                    <span className="text-xs font-bold text-success num-mono">{l.interestScore}</span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <Card>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold">Recent discovery runs</h2>
            <Link to="/discover" className="text-xs text-accent hover:underline">
              Discover
            </Link>
          </div>
          {runs.length === 0 ? (
            <p className="text-sm text-text-muted py-6 text-center">No discovery runs yet.</p>
          ) : (
            <ul className="divide-y divide-border-hairline">
              {runs.slice(0, 5).map((r) => (
                <li key={r.id} className="flex items-center justify-between py-2.5 text-sm">
                  <span>
                    {r.status === 'running' ? 'Running…' : `${r.leadsCreated} new leads from ${r.recordsScanned} posts`}
                    <span className="text-xs text-text-muted ml-2">{r.trigger === 'scheduled' ? 'auto' : 'manual'}</span>
                  </span>
                  <span className="text-xs text-text-muted">{timeAgo(r.startedAt)}</span>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold">Top sources</h2>
            <Link to="/analytics" className="text-xs text-accent hover:underline">
              Analytics
            </Link>
          </div>
          {overview.sources.length === 0 ? (
            <p className="text-sm text-text-muted py-6 text-center">Sources appear once you have leads.</p>
          ) : (
            <ul className="divide-y divide-border-hairline">
              {overview.sources.slice(0, 5).map((s) => (
                <li key={s.source} className="flex items-center justify-between py-2.5 text-sm gap-3">
                  <span className="truncate">{s.source}</span>
                  <span className="flex items-center gap-3 shrink-0">
                    <span className="text-xs text-text-muted">{s.leads} leads</span>
                    <FitPill score={s.avgFit} />
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
};
