import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { clsx } from 'clsx';
import { CheckCircle2, Compass, ExternalLink, Globe, Globe2, Lock, Radar, RefreshCw, ShieldCheck, Sparkles, XCircle } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { ChipsInput, Label, Toggle } from '../components/ui/Field';
import { ErrorBanner, FullPageSpinner, InfoBanner, PageHeader, StatusBadge } from '../components/ui/Common';
import { ProgressRing } from '../components/ui/ProgressRing';
import { api, errorText } from '../lib/api';
import { useAuth } from '../lib/auth';
import { usePersona } from '../lib/persona';
import type { BusinessProfile, DiscoveryRun, DiscoverySchedule, SourceInfo, Tenant } from '../lib/types';
import { fmtDateTime } from '../lib/format';
import { useI18n } from '../lib/i18n';

// Values the server sends for a run; the English here is the translation key for display.
const RUN_STATUS_LABELS: Record<string, string> = { running: 'Running', completed: 'Completed', failed: 'Failed' };
const RUN_TRIGGER_LABELS: Record<string, string> = { manual: 'Manual', scheduled: 'Scheduled', onboarding: 'Onboarding' };

/** Puts a node where a translated sentence has {slot}, so the words around it stay one string. */
const place = (text: string, slot: string, node: React.ReactNode) => {
  const [before, after = ''] = text.split(`{${slot}}`);
  return <>{before}{node}{after}</>;
};

const recommendedOf = (list: SourceInfo[]) => list.filter((x) => x.available && x.recommended).map((x) => x.id);
// The page opens with every source this server can search ticked.
const availableOf = (list: SourceInfo[]) => list.filter((x) => x.available).map((x) => x.id);
// A provider's own reason ("Tavily: search credits used up") when it is short enough for a chip.
const chipError = (errors: string[]) => (errors[0] && errors[0].length <= 60 ? errors[0] : '');

export const DiscoverPage: React.FC = () => {
  const { t } = useI18n();
  const { tenant, setTenant } = useAuth();
  const { individual } = usePersona();
  const [sources, setSources] = useState<SourceInfo[]>([]);
  const [profile, setProfile] = useState<BusinessProfile | null>(null);
  const [runs, setRuns] = useState<DiscoveryRun[]>([]);
  const [schedule, setSchedule] = useState<DiscoverySchedule | null>(null);
  const [keywords, setKeywords] = useState<string[]>([]);
  const [industries, setIndustries] = useState<string[]>([]);
  const [locations, setLocations] = useState<string[]>([]);
  const [globalSearch, setGlobalSearch] = useState(false);
  const [selected, setSelected] = useState<string[]>([]);
  const [minFit, setMinFit] = useState(50);
  const [active, setActive] = useState<DiscoveryRun | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [replanning, setReplanning] = useState(false);
  const poll = useRef<number | null>(null);

  const loadSchedule = () => api.get<DiscoverySchedule>('/discovery/schedule').then(setSchedule).catch(() => setSchedule(null));
  const loadRuns = () => Promise.all([api.get<DiscoveryRun[]>('/discovery/runs').then(setRuns), loadSchedule()]);

  useEffect(() => {
    Promise.all([api.get<SourceInfo[]>('/discovery/sources'), api.get<BusinessProfile>('/business/profile'), loadRuns()])
      .then(([s, p]) => {
        setSources(s);
        setSelected(availableOf(s));
        setProfile(p);
        setIndustries(p.icp.target_industries || []);
        setLocations(p.icp.locations || []);
      })
      .catch((e) => setError(errorText(e)))
      .finally(() => setLoading(false));
    return () => {
      if (poll.current) window.clearInterval(poll.current);
    };
  }, []);

  const track = (run: DiscoveryRun) => {
    setActive(run);
    if (poll.current) window.clearInterval(poll.current);
    poll.current = window.setInterval(async () => {
      try {
        const r = await api.get<DiscoveryRun>(`/discovery/runs/${run.id}`);
        setActive(r);
        if (r.status !== 'running') {
          if (poll.current) window.clearInterval(poll.current);
          loadRuns();
        }
      } catch {
        /* keep polling */
      }
    }, 2500);
  };

  useEffect(() => {
    const running = runs.find((r) => r.status === 'running');
    if (running && !active) track(running);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [runs]);

  // Leaving the AI's choice untouched sends no sources, so the server searches the
  // channel plan as it stands — and continuous discovery keeps following it.
  const recommended = recommendedOf(sources);
  const aiChoice = selected.length === recommended.length && recommended.every((id) => selected.includes(id));

  const replan = async () => {
    setError(null);
    setReplanning(true);
    try {
      setProfile(await api.post<BusinessProfile>('/business/channels'));
      const s = await api.get<SourceInfo[]>('/discovery/sources');
      setSources(s);
      setSelected(recommendedOf(s));
    } catch (e) {
      setError(errorText(e));
    } finally {
      setReplanning(false);
    }
  };

  const start = async () => {
    setError(null);
    setStarting(true);
    try {
      track(
        await api.post<DiscoveryRun>('/discovery/run', {
          keywords,
          industries,
          locations,
          sources: aiChoice ? [] : selected,
          minFit,
          globalSearch
        })
      );
    } catch (e) {
      setError(errorText(e));
    } finally {
      setStarting(false);
    }
  };

  const toggleContinuous = async (v: boolean) => {
    try {
      setTenant(
        await api.put<Tenant>('/business/products', {
          leadGenEnabled: true,
          callingEnabled: tenant?.callingEnabled ?? true,
          continuousDiscovery: v
        })
      );
      await loadSchedule();
    } catch (e) {
      setError(errorText(e));
    }
  };

  if (loading) return <FullPageSpinner />;
  if (tenant && !tenant.leadGenEnabled) {
    return (
      <InfoBanner tone="warning" action={<Link to="/plans"><Button size="sm">{t('Enable Lead Generation')}</Button></Link>}>
        {place(
          t("Lead Generation isn't part of your subscription. You can still {link} for AI calling."),
          'link',
          <Link to="/leads/import" className="underline">{t('import your own leads')}</Link>
        )}
      </InfoBanner>
    );
  }
  const running = active?.status === 'running';
  const byCategory = sources.reduce<Record<string, SourceInfo[]>>((acc, s) => ({ ...acc, [s.category]: [...(acc[s.category] || []), s] }), {});
  const scheduleText = !schedule
    ? t('Re-scans automatically with your last search criteria.')
    : !schedule.enabled
      ? t('Off. Turn on to re-scan every {hours} hours with your last search criteria.', { hours: schedule.intervalHours })
      : schedule.pausedReason
        ? t('Paused: {reason}', { reason: t(schedule.pausedReason) })
        : t('Re-scans every {hours} hours with your last search criteria. Next scan around {time}.', {
            hours: schedule.intervalHours,
            time: schedule.nextRunAt ? fmtDateTime(schedule.nextRunAt) : '—'
          });

  return (
    <div className="space-y-6">
      <PageHeader
        title={t('page.discover.title')}
        subtitle={
          individual
            ? t('The AI searches public sources for freelance projects, contract and remote roles, tenders and requests that match your skills.')
            : t('The AI searches public sources for organisations posting requirements that match what you sell.')
        }
      />
      <InfoBanner icon={<ShieldCheck className="w-4 h-4" />}>
        {t("Only publicly available posts and official APIs are used. Every lead links to its original post, and contact details are kept only when they appear in the post or on the company's public website.")}
      </InfoBanner>
      <ErrorBanner message={error} />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2 space-y-5">
          <div>
            <Label hint={t("leave empty to use your profile's search phrases")}>{t('Keywords')}</Label>
            <ChipsInput value={keywords} onChange={setKeywords} placeholder={t('e.g. SharePoint migration, Power Automate')} />
            {keywords.length === 0 && profile?.searchQueries.length ? (
              <div className="flex flex-wrap gap-1.5 mt-2">
                {profile.searchQueries.slice(0, 6).map((q) => (
                  <button key={q} onClick={() => setKeywords([...keywords, q])} className="text-xs px-2.5 py-1 rounded-full bg-canvas border border-border-hairline hover:border-accent">
                    + {q}
                  </button>
                ))}
              </div>
            ) : null}
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <Label>{t('Target industries')}</Label>
              <ChipsInput value={industries} onChange={setIndustries} placeholder={t('Any industry')} />
            </div>
            <div>
              <Label>{t('Locations')}</Label>
              <div className={clsx(globalSearch && 'opacity-50 pointer-events-none')}>
                <ChipsInput value={locations} onChange={setLocations} placeholder={t('Any location')} />
              </div>
              <div className="mt-2">
                <Toggle checked={globalSearch} onChange={setGlobalSearch} label={<span className="text-xs">{t('Global search (ignore locations)')}</span>} />
              </div>
            </div>
          </div>
          <div>
            <Label>{t('Minimum opportunity fit: {n}', { n: minFit })}</Label>
            <input type="range" min={30} max={90} step={5} value={minFit} onChange={(e) => setMinFit(Number(e.target.value))} className="w-full accent-accent" />
          </div>
          <div className="flex justify-end">
            <Button size="lg" isLoading={starting} disabled={running || selected.length === 0} onClick={start} leftIcon={<Compass className="w-4 h-4" />}>
              {running ? t('Discovery running…') : t('Run discovery')}
            </Button>
          </div>
        </Card>

        <Card className="space-y-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-semibold">{t('Sources')}</h2>
            {!aiChoice && recommended.length > 0 && (
              <button onClick={() => setSelected(recommended)} className="text-xs text-accent hover:underline inline-flex items-center gap-1">
                <Sparkles className="w-3 h-3" /> {t("Use the AI's choice")}
              </button>
            )}
          </div>
          {Object.entries(byCategory).map(([cat, list]) => (
            <div key={cat}>
              <div className="text-[11px] font-semibold uppercase tracking-wider text-text-muted mb-1.5">{t(cat)}</div>
              {list.map((s) => (
                <label key={s.id} className={clsx('flex items-start gap-2 py-1.5 text-sm', !s.available && 'opacity-60')}>
                  <input
                    type="checkbox"
                    className="mt-0.5 accent-accent"
                    disabled={!s.available}
                    checked={selected.includes(s.id)}
                    onChange={(e) => setSelected(e.target.checked ? [...selected, s.id] : selected.filter((x) => x !== s.id))}
                  />
                  <span>
                    {t(s.name)}
                    {s.recommended && s.available && (
                      <span className="ml-1.5 text-[10px] font-semibold uppercase tracking-wider text-accent">{t('AI pick')}</span>
                    )}
                    {s.reason && <span className="block text-[11px] text-text-secondary">{s.reason}</span>}
                    {!s.available && (
                      <span className="block text-[11px] text-ink">
                        <Lock className="w-3 h-3 inline -mt-0.5" /> {t('Needs {key} on the server', { key: s.requires ?? '' })}
                      </span>
                    )}
                  </span>
                </label>
              ))}
            </div>
          ))}
          <div className="pt-3 border-t border-border-hairline">
            <Toggle
              checked={!!tenant?.continuousDiscovery}
              onChange={toggleContinuous}
              label={<span className="text-sm">{t('Continuous discovery')}</span>}
              description={scheduleText}
            />
          </div>
        </Card>
      </div>

      <Card className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Radar className="w-4 h-4 text-accent" />
            <h2 className="text-sm font-semibold">{individual ? t('Where your clients post') : t('Where your buyers post')}</h2>
          </div>
          <Button size="sm" variant="outline" isLoading={replanning} onClick={replan} leftIcon={<RefreshCw className="w-3.5 h-3.5" />}>
            {profile?.buyerChannels ? t('Ask the AI again') : t('Work it out')}
          </Button>
        </div>
        {profile?.buyerChannels ? (
          <>
            <p className="text-xs text-text-secondary">
              {t('Chosen by the AI from your business profile. The ticked sources and these sites are searched on every run and every automatic re-scan.')}
            </p>
            {profile.buyerChannels.sites.length > 0 ? (
              <ul className="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-2">
                {profile.buyerChannels.sites.map((site) => (
                  <li key={site.domain} className="text-sm">
                    <span className="font-semibold inline-flex items-center gap-1">
                      <Globe className="w-3.5 h-3.5 text-text-muted" />
                      {site.domain}
                    </span>
                    {site.reason && <span className="block text-xs text-text-secondary">{site.reason}</span>}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-text-muted">{t('No extra sites beyond the sources on the right.')}</p>
            )}
          </>
        ) : (
          <p className="text-xs text-text-secondary">
            {t('The AI has not planned this yet. It does so on your next run, or now if you ask.')}
          </p>
        )}
      </Card>

      {active && (
        <Card className={clsx(running && 'border-accent/40')}>
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              {running ? (
                <ProgressRing value={active.progress ?? 0} />
              ) : active.status === 'completed' ? (
                <CheckCircle2 className="w-6 h-6 text-success" />
              ) : (
                <XCircle className="w-6 h-6 text-danger" />
              )}
              <div>
                <div className="text-sm font-semibold">
                  {running
                    ? active.phase === 'qualifying'
                      ? t('Qualifying posts with AI…')
                      : active.phase === 'finalising'
                      ? t('Scoring and saving your new leads…')
                      : t('Searching public sources…')
                    : active.status === 'completed'
                    ? t('{n} new opportunities found', { n: active.leadsCreated })
                    : t('Discovery failed')}
                </div>
                <div className="text-xs text-text-secondary">
                  {t('{scanned} posts scanned · {relevant} relevant · {known} already known', {
                    scanned: active.recordsScanned,
                    relevant: active.relevantFound,
                    known: active.duplicatesSkipped
                  })}
                  {active.sourceStats._recency?.dropped ? ` · ${t('{n} too old or undated', { n: active.sourceStats._recency.dropped })}` : ''}
                  {active.sourceStats._targeting?.dropped ? ` · ${t('{n} outside your target industries or locations', { n: active.sourceStats._targeting.dropped })}` : ''}
                  {active.criteria.queries?.length ? ` · ${t('queries: {list}', { list: active.criteria.queries.join(', ') })}` : ''}
                </div>
                {active.error && <div className="text-xs text-rose-700 mt-1">{active.error}</div>}
              </div>
            </div>
            {active.status === 'completed' && active.leadsCreated > 0 && (
              <Link to={`/leads?runId=${active.id}`}>
                <Button>{t('View new leads')}</Button>
              </Link>
            )}
          </div>
          {Object.keys(active.sourceStats).length > 0 && (
            <div className="flex flex-wrap gap-2 mt-4">
              {Object.entries(active.sourceStats)
                .filter(([id]) => !id.startsWith('_'))
                .map(([id, s]) => (
                  <span key={id} className={clsx('text-xs px-2.5 py-1 rounded-full border', s.errors.length ? 'border-rose-200 bg-coral-tint text-rose-700' : 'border-border-hairline bg-canvas')} title={s.errors.join('\n')}>
                    {sources.find((x) => x.id === id)?.name || id}: {t('{n} posts', { n: s.fetched })}{s.errors.length ? ` · ${chipError(s.errors) || t('error')}` : ''}
                  </span>
                ))}
            </div>
          )}
        </Card>
      )}

      <Card padding="none">
        <div className="px-5 py-4 border-b border-border-hairline flex items-center gap-2">
          <Globe2 className="w-4 h-4 text-text-muted" />
          <h2 className="text-sm font-semibold">{t('Discovery history')}</h2>
        </div>
        {runs.length === 0 ? (
          <p className="p-8 text-center text-sm text-text-muted">{t('Your discovery runs will appear here.')}</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-xs text-text-muted">
                <tr>
                  <th className="px-5 py-2.5 font-medium">{t('Started')}</th>
                  <th className="px-3 py-2.5 font-medium">{t('Trigger')}</th>
                  <th className="px-3 py-2.5 font-medium">{t('Status')}</th>
                  <th className="px-3 py-2.5 font-medium text-right">{t('Scanned')}</th>
                  <th className="px-3 py-2.5 font-medium text-right">{t('New leads')}</th>
                  <th className="px-5 py-2.5" />
                </tr>
              </thead>
              <tbody className="divide-y divide-border-hairline">
                {runs.map((r) => (
                  <tr key={r.id}>
                    <td className="px-5 py-2.5 whitespace-nowrap">{fmtDateTime(r.startedAt)}</td>
                    <td className="px-3 py-2.5 capitalize">{t(RUN_TRIGGER_LABELS[r.trigger] ?? r.trigger)}</td>
                    <td className="px-3 py-2.5">
                      <StatusBadge status={r.status === 'running' ? 'running_run' : r.status} label={t(RUN_STATUS_LABELS[r.status] ?? r.status)} />
                    </td>
                    <td className="px-3 py-2.5 text-right num-mono">{r.recordsScanned}</td>
                    <td className="px-3 py-2.5 text-right num-mono font-semibold">{r.leadsCreated}</td>
                    <td className="px-5 py-2.5 text-right">
                      {r.leadsCreated > 0 && (
                        <Link to={`/leads?runId=${r.id}`} className="text-accent text-xs inline-flex items-center gap-1 hover:underline">
                          {t('Leads')} <ExternalLink className="w-3 h-3" />
                        </Link>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
};
