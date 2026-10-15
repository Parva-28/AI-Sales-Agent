import React, { useState } from 'react';
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Card } from '../components/ui/Card';
import { ErrorBanner, FitPill, FullPageSpinner, PageHeader, Stat, Tabs } from '../components/ui/Common';
import { api } from '../lib/api';
import type { AnalyticsOverview, RecoveryStats } from '../lib/types';
import { RecoveryFunnel } from '../components/shared/RecoveryFunnel';
import { titleCase } from '../lib/format';
import { sinceText, useLiveData } from '../lib/useLiveData';
import { useI18n } from '../lib/i18n';

const Breakdown: React.FC<{ title: string; data: Record<string, number> }> = ({ title, data }) => {
  const { t } = useI18n();
  const entries = Object.entries(data).sort((a, b) => b[1] - a[1]);
  const total = entries.reduce((s, [, v]) => s + v, 0);
  return (
    <Card>
      <h2 className="text-sm font-semibold mb-3">{title}</h2>
      {entries.length === 0 ? (
        <p className="text-sm text-text-muted">{t('No data yet.')}</p>
      ) : (
        <div className="space-y-2.5">
          {entries.map(([k, v]) => (
            <div key={k}>
              <div className="flex justify-between text-xs mb-1">
                <span>{titleCase(k)}</span>
                <span className="num-mono">
                  {v} · {Math.round((v / total) * 100)}%
                </span>
              </div>
              <div className="h-1.5 bg-canvas rounded-full overflow-hidden">
                <div className="h-full bg-accent rounded-full" style={{ width: `${(v / total) * 100}%` }} />
              </div>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
};

export const AnalyticsPage: React.FC = () => {
  const { t } = useI18n();
  const [days, setDays] = useState('30');
  // Refreshes itself every half minute while the tab is open, so a screen left
  // up during a campaign keeps up with the calls as they land.
  const { data, error, loading, refreshing, updatedAt, refresh } = useLiveData<AnalyticsOverview>(
    () => api.get<AnalyticsOverview>('/analytics/overview', { days }),
    30000
  );

  // The recovery funnel is its own endpoint and its own failure: a workspace
  // that has never had a dropped call should not see the whole page break.
  const { data: recovery } = useLiveData<RecoveryStats>(
    () => api.get<RecoveryStats>('/recovery/stats', { days }),
    60000
  );

  const k = data?.kpis;
  if (error && !data) return <ErrorBanner message={error} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title={t('Analytics')}
        subtitle={t('Discovery, qualification and calling performance — computed live from your workspace.')}
        actions={
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={refresh}
              className="text-xs text-text-muted hover:text-text-primary whitespace-nowrap"
              title={t('Refresh now')}
            >
              {refreshing ? t('Updating…') : updatedAt ? t('Updated {when}', { when: sinceText(updatedAt) }) : ''}
            </button>
            <Tabs tabs={[{ id: '7', label: t('7 days') }, { id: '30', label: t('30 days') }, { id: '90', label: t('90 days') }]} active={days} onChange={setDays} />
          </div>
        }
      />
      {error && data && <ErrorBanner message={t('Could not refresh: {error}', { error })} />}
      {loading || !data || !k ? (
        <FullPageSpinner />
      ) : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-8 gap-3">
            <Stat label={t('Leads')} value={k.leads} />
            <Stat label={t('High intent')} value={k.highIntent} />
            <Stat label={t('Avg fit')} value={k.avgFit} />
            <Stat label={t('Calls')} value={k.calls} />
            <Stat label={t('Connect rate')} value={k.phoneCalls ? `${k.connectRate}%` : '—'} hint={k.phoneCalls ? t('{n} phone calls', { n: k.phoneCalls }) : t('no phone calls yet')} />
            <Stat label={t('Conversations')} value={k.conversations} />
            <Stat label={t('Interested')} value={k.interested} tone="text-success" />
            <Stat label={t('Avg talk')} value={`${k.avgCallSeconds}s`} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <h2 className="text-sm font-semibold mb-4">{t('Conversion funnel')}</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.funnel} layout="vertical" margin={{ left: 40, right: 16 }}>
                    <CartesianGrid strokeDasharray="2 4" stroke="var(--color-border-soft)" />
                    <XAxis type="number" allowDecimals={false} stroke="var(--color-text-secondary)" tick={{ fontSize: 11 }} />
                    <YAxis type="category" dataKey="stage" width={130} stroke="var(--color-text-secondary)" tick={{ fontSize: 11 }} />
                    <Tooltip contentStyle={{ backgroundColor: 'var(--color-surface)', borderColor: 'var(--color-border-soft)', color: 'var(--color-ink)' }} />
                    <Bar dataKey="value" name="Leads" fill="var(--color-accent)" radius={[0, 0, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
            <Card>
              <h2 className="text-sm font-semibold mb-4">{t('Daily activity')}</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.series} margin={{ left: -20, right: 8 }}>
                    <CartesianGrid strokeDasharray="2 4" stroke="var(--color-border-soft)" />
                    <XAxis dataKey="date" tickFormatter={(d: string) => d.slice(5)} stroke="var(--color-text-secondary)" tick={{ fontSize: 11 }} />
                    <YAxis allowDecimals={false} stroke="var(--color-text-secondary)" tick={{ fontSize: 11 }} />
                    <Tooltip contentStyle={{ backgroundColor: 'var(--color-surface)', borderColor: 'var(--color-border-soft)', color: 'var(--color-ink)' }} />
                    <Line type="monotone" dataKey="leads" name="Leads" stroke="var(--color-accent)" dot={false} strokeWidth={2} />
                    <Line type="monotone" dataKey="calls" name="Calls" stroke="var(--color-ink)" dot={false} strokeWidth={2} />
                    <Line type="monotone" dataKey="interested" name="Hot" stroke="var(--color-success)" dot={false} strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <Card className="lg:col-span-2" padding="none">
              <div className="px-5 py-4 border-b border-border-hairline">
                <h2 className="text-sm font-semibold">{t('Source performance')}</h2>
              </div>
              {data.sources.length === 0 ? (
                <p className="p-6 text-sm text-text-muted">{t('No leads in this period.')}</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead className="text-left text-xs text-text-muted">
                      <tr>
                        <th className="px-5 py-2.5 font-medium">{t('Source')}</th>
                        <th className="px-3 py-2.5 font-medium text-right">{t('Leads')}</th>
                        <th className="px-3 py-2.5 font-medium text-right">{t('Avg fit')}</th>
                        <th className="px-3 py-2.5 font-medium text-right">{t('Hot')}</th>
                        <th className="px-5 py-2.5 font-medium text-right">{t('Interested')}</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border-hairline">
                      {data.sources.map((s) => (
                        <tr key={s.source}>
                          <td className="px-5 py-2.5">{s.source}</td>
                          <td className="px-3 py-2.5 text-right num-mono">{s.leads}</td>
                          <td className="px-3 py-2.5 text-right">
                            <FitPill score={s.avgFit} />
                          </td>
                          <td className="px-3 py-2.5 text-right num-mono">{s.hot}</td>
                          <td className="px-5 py-2.5 text-right num-mono">{s.interested}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Card>
            <Card>
              <h2 className="text-sm font-semibold mb-4">{t('Opportunity fit distribution')}</h2>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.fitDistribution} margin={{ left: -24 }}>
                    <XAxis dataKey="range" stroke="var(--color-text-secondary)" tick={{ fontSize: 10 }} />
                    <YAxis allowDecimals={false} stroke="var(--color-text-secondary)" tick={{ fontSize: 11 }} />
                    <Tooltip contentStyle={{ backgroundColor: 'var(--color-surface)', borderColor: 'var(--color-border-soft)', color: 'var(--color-ink)' }} />
                    <Bar dataKey="count" name="Leads" fill="var(--color-ink)" radius={[0, 0, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <Breakdown title={t('Call outcomes')} data={data.callOutcomes} />
            <Breakdown title={t('Prospect interest')} data={data.interestLevels} />
            <Breakdown title={t('Sentiment')} data={data.sentiment} />
          </div>

          {recovery && (
            <div className="space-y-4">
              <div className="border-b-[1.5px] border-ink pb-2">
                <h2 className="marker font-display text-base font-bold uppercase text-text-primary">
                  {t('Call-drop recovery')}
                </h2>
                <p className="text-sm text-text-secondary mt-1">
                  {t('Prospects who answered, said nothing and hung up — and what the follow-up email did about it.')}
                </p>
              </div>
              <RecoveryFunnel stats={recovery} />
            </div>
          )}
        </>
      )}
    </div>
  );
};
