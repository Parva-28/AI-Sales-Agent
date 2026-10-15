import React, { lazy, Suspense, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Compass, Flame, PhoneCall, Upload } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { ErrorBanner, FitPill, FullPageSpinner, PageHeader, Stat } from '../components/ui/Common';
import { JourneyTracker } from '../components/shared/JourneyTracker';
import { api, errorText } from '../lib/api';
import { useAuth } from '../lib/auth';
import { useI18n } from '../lib/i18n';

// The chart library is the app's largest dependency; the page shows without waiting for it.
const ActivityChart = lazy(() => import('../components/shared/ActivityChart'));
import type { AnalyticsOverview, DiscoveryRun } from '../lib/types';
import { timeAgo } from '../lib/format';

export const DashboardPage: React.FC = () => {
  const { user, tenant } = useAuth();
  const { t } = useI18n();
  const [data, setData] = useState<{
    overview: AnalyticsOverview;
    runs: DiscoveryRun[];
  } | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      api.get<AnalyticsOverview>('/analytics/overview', { days: 30 }),
      api.get<DiscoveryRun[]>('/discovery/runs')
    ])
      .then(([overview, runs]) => setData({ overview, runs }))
      .catch((e) => setError(errorText(e)));
  }, []);

  if (error) return <ErrorBanner message={error} />;
  if (!data) return <FullPageSpinner />;
  const { overview, runs } = data;
  const k = overview.kpis;

  return (
    <div className="space-y-6">
      <PageHeader
        title={`${t('dash.title')}, ${user?.name.split(' ')[0]}`}
        subtitle={t('dash.subtitle')}
        actions={
          <>
            {tenant?.leadGenEnabled && (
              <Link to="/discover" data-tour="dash.discover">
                <Button leftIcon={<Compass className="w-4 h-4" />}>{t('Discover leads')}</Button>
              </Link>
            )}
            <Link to="/leads/import" data-tour="dash.import">
              <Button variant="outline" leftIcon={<Upload className="w-4 h-4" />}>
                {t('Import leads')}
              </Button>
            </Link>
            {tenant?.callingEnabled && (
              <Link to="/campaigns/new" data-tour="dash.campaign">
                <Button variant="secondary" leftIcon={<PhoneCall className="w-4 h-4" />}>
                  {t('New campaign')}
                </Button>
              </Link>
            )}
          </>
        }
      />

      {/* Where they are in the journey the tour taught, and the one thing to do next. */}
      <JourneyTracker />

      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3">
        <Stat label={t('Leads (30d)')} value={k.leads} hint={t('{n} high-intent', { n: k.highIntent })} />
        <Stat label={t('AI calls')} value={k.calls} hint={k.phoneCalls ? t('{n}% connect rate', { n: k.connectRate }) : t('browser tests only')} />
        <Stat label={t('Conversations')} value={k.conversations} hint={t('avg {n}s', { n: k.avgCallSeconds })} />
        <Stat label={t('Interested')} value={k.interested} tone="text-success" hint={t('handed to your team')} />
        <Stat label={t('Callbacks')} value={k.callbacks} tone="text-warning" hint={t('scheduled by the AI')} />
        <Stat
          label={t('Voice minutes')}
          value={`${overview.usage.voiceMinutesUsed}/${overview.usage.voiceMinutesQuota}`}
          hint={t('{used}/{total} leads used', { used: overview.usage.leadsUsed, total: overview.usage.leadQuota })}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2">
          <h2 className="text-sm font-semibold mb-4">{t('Activity — last 30 days')}</h2>
          <div className="h-64">
            <Suspense fallback={null}>
              <ActivityChart series={overview.series} labels={{ leads: t('Leads'), calls: t('Calls'), hot: t('Hot') }} />
            </Suspense>
          </div>
        </Card>

        <Card>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold flex items-center gap-1.5">
              <Flame className="w-4 h-4 text-danger" /> {t('Interested prospects')}
            </h2>
            <Link to="/prospects" className="text-xs text-accent hover:underline">
              {t('View all')}
            </Link>
          </div>
          {overview.hotProspects.length === 0 ? (
            <p className="text-sm text-text-muted py-6 text-center">{t('Interested prospects from AI calls appear here for follow-up.')}</p>
          ) : (
            <ul className="divide-y divide-border-hairline">
              {overview.hotProspects.slice(0, 6).map((l) => (
                <li key={l.id}>
                  <Link to={`/leads/${l.id}`} className="flex items-center justify-between gap-2 py-2.5 hover:bg-canvas -mx-2 px-2 rounded-xl">
                    <span className="min-w-0">
                      <span className="block text-sm font-medium truncate">{l.prospectName || l.companyName || t('Prospect')}</span>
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

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold">{t('Recent discovery runs')}</h2>
            <Link to="/discover" className="text-xs text-accent hover:underline">
              {t('Discover')}
            </Link>
          </div>
          {runs.length === 0 ? (
            <p className="text-sm text-text-muted py-6 text-center">{t('No discovery runs yet.')}</p>
          ) : (
            <ul className="divide-y divide-border-hairline">
              {runs.slice(0, 5).map((r) => (
                <li key={r.id} className="flex items-center justify-between py-2.5 text-sm">
                  <span>
                    {r.status === 'running' ? t('Running…') : t('{leads} new leads from {posts} posts', { leads: r.leadsCreated, posts: r.recordsScanned })}
                    <span className="text-xs text-text-muted ml-2">{r.trigger === 'scheduled' ? t('auto') : t('manual')}</span>
                  </span>
                  <span className="text-xs text-text-muted">{timeAgo(r.startedAt)}</span>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold">{t('Top sources')}</h2>
            <Link to="/analytics" className="text-xs text-accent hover:underline">
              {t('Analytics')}
            </Link>
          </div>
          {overview.sources.length === 0 ? (
            <p className="text-sm text-text-muted py-6 text-center">{t('Sources appear once you have leads.')}</p>
          ) : (
            <ul className="divide-y divide-border-hairline">
              {overview.sources.slice(0, 5).map((s) => (
                <li key={s.source} className="flex items-center justify-between py-2.5 text-sm gap-3">
                  <span className="truncate min-w-0" title={s.source}>{s.source}</span>
                  <span className="flex items-center gap-3 shrink-0">
                    <span className="text-xs text-text-muted">{t('{n} leads', { n: s.leads })}</span>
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
