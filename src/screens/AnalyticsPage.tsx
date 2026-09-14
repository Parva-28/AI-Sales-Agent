import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Card } from '../components/ui/Card';
import { ErrorBanner, FitPill, FullPageSpinner, PageHeader, Stat, Tabs } from '../components/ui/Common';
import { api, errorText } from '../lib/api';
import type { AnalyticsOverview } from '../lib/types';
import { titleCase } from '../lib/format';

const Breakdown: React.FC<{ title: string; data: Record<string, number> }> = ({ title, data }) => {
  const entries = Object.entries(data).sort((a, b) => b[1] - a[1]);
  const total = entries.reduce((s, [, v]) => s + v, 0);
  return (
    <Card>
      <h2 className="text-sm font-semibold mb-3">{title}</h2>
      {entries.length === 0 ? (
        <p className="text-sm text-text-muted">No data yet.</p>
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
  const [days, setDays] = useState('30');
  const [data, setData] = useState<AnalyticsOverview | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setData(null);
    api.get<AnalyticsOverview>('/analytics/overview', { days }).then(setData).catch((e) => setError(errorText(e)));
  }, [days]);

  if (error) return <ErrorBanner message={error} />;
  const k = data?.kpis;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Analytics"
        subtitle="Discovery, qualification and calling performance — computed live from your workspace."
        actions={<Tabs tabs={[{ id: '7', label: '7 days' }, { id: '30', label: '30 days' }, { id: '90', label: '90 days' }]} active={days} onChange={setDays} />}
      />
      {!data || !k ? (
        <FullPageSpinner />
      ) : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-8 gap-3">
            <Stat label="Leads" value={k.leads} />
            <Stat label="High intent" value={k.highIntent} />
            <Stat label="Avg fit" value={k.avgFit} />
            <Stat label="Calls" value={k.calls} />
            <Stat label="Connect rate" value={k.phoneCalls ? `${k.connectRate}%` : '—'} hint={k.phoneCalls ? `${k.phoneCalls} phone calls` : 'no phone calls yet'} />
            <Stat label="Conversations" value={k.conversations} />
            <Stat label="Interested" value={k.interested} tone="text-emerald-600" />
            <Stat label="Avg talk" value={`${k.avgCallSeconds}s`} />
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            <Card>
              <h2 className="text-sm font-semibold mb-4">Conversion funnel</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.funnel} layout="vertical" margin={{ left: 40, right: 16 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#EAEFF5" />
                    <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
                    <YAxis type="category" dataKey="stage" width={130} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="value" name="Leads" fill="#8B5CF6" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
            <Card>
              <h2 className="text-sm font-semibold mb-4">Daily activity</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.series} margin={{ left: -20, right: 8 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#EAEFF5" />
                    <XAxis dataKey="date" tickFormatter={(d: string) => d.slice(5)} tick={{ fontSize: 11 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Line type="monotone" dataKey="leads" name="Leads" stroke="#8B5CF6" dot={false} strokeWidth={2} />
                    <Line type="monotone" dataKey="calls" name="Calls" stroke="#06B6D4" dot={false} strokeWidth={2} />
                    <Line type="monotone" dataKey="interested" name="Hot" stroke="#10B981" dot={false} strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          <div className="grid lg:grid-cols-3 gap-6">
            <Card className="lg:col-span-2" padding="none">
              <div className="px-5 py-4 border-b border-border-hairline">
                <h2 className="text-sm font-semibold">Source performance</h2>
              </div>
              {data.sources.length === 0 ? (
                <p className="p-6 text-sm text-text-muted">No leads in this period.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead className="text-left text-xs text-text-muted">
                      <tr>
                        <th className="px-5 py-2.5 font-medium">Source</th>
                        <th className="px-3 py-2.5 font-medium text-right">Leads</th>
                        <th className="px-3 py-2.5 font-medium text-right">Avg fit</th>
                        <th className="px-3 py-2.5 font-medium text-right">Hot</th>
                        <th className="px-5 py-2.5 font-medium text-right">Interested</th>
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
              <h2 className="text-sm font-semibold mb-4">Opportunity fit distribution</h2>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.fitDistribution} margin={{ left: -24 }}>
                    <XAxis dataKey="range" tick={{ fontSize: 10 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="count" name="Leads" fill="#06B6D4" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          <div className="grid md:grid-cols-3 gap-6">
            <Breakdown title="Call outcomes" data={data.callOutcomes} />
            <Breakdown title="Prospect interest" data={data.interestLevels} />
            <Breakdown title="Sentiment" data={data.sentiment} />
          </div>
        </>
      )}
    </div>
  );
};
