import React, { useEffect, useRef, useState } from 'react';
import { clsx } from 'clsx';
import { CheckCircle2, ExternalLink, Globe, MapPin, Radar, XCircle } from 'lucide-react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { ErrorBanner, FitPill, InfoBanner, Spinner } from '../ui/Common';
import { AgentAvatar } from '../ui/AgentAvatar';
import { api, errorText } from '../../lib/api';
import { timeAgo } from '../../lib/format';
import { useI18n } from '../../lib/i18n';
import type { BusinessProfile, DiscoveryRun, Lead, SourceInfo } from '../../lib/types';

const PREVIEW_LEADS = 6;

/**
 * Journey steps 3 and 4 in onboarding: the AI says where this business's buyers post,
 * searches there, and the customer sees real opportunities before choosing a plan.
 * Nothing here is sample data: it is the workspace's first discovery run.
 */
export const OpportunityPreview: React.FC<{
  profile: BusinessProfile;
  individual: boolean;
  onProfile: (p: BusinessProfile) => void;
  onRun: (run: DiscoveryRun | null) => void;
}> = ({ profile, individual, onProfile, onRun }) => {
  const { t } = useI18n();
  const [sources, setSources] = useState<SourceInfo[]>([]);
  const [run, setRun] = useState<DiscoveryRun | null>(null);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);
  const poll = useRef<number | null>(null);
  // Manual setup ("Continue without AI") leaves nothing to search for.
  const searchable = profile.services.length > 0 || profile.searchQueries.length > 0;

  const finished = async (r: DiscoveryRun) => {
    const [page, p, s] = await Promise.all([
      r.leadsCreated > 0
        ? api.get<{ items: Lead[] }>(`/leads?runId=${r.id}&sort=fit&pageSize=${PREVIEW_LEADS}`)
        : Promise.resolve({ items: [] as Lead[] }),
      api.get<BusinessProfile>('/business/profile'),
      api.get<SourceInfo[]>('/discovery/sources')
    ]);
    setLeads(page.items);
    onProfile(p);
    setSources(s);
  };

  const track = (r: DiscoveryRun) => {
    setRun(r);
    onRun(r);
    if (r.status !== 'running') {
      finished(r).catch((e) => setError(errorText(e)));
      return;
    }
    if (poll.current) window.clearInterval(poll.current);
    poll.current = window.setInterval(async () => {
      try {
        const next = await api.get<DiscoveryRun>(`/discovery/runs/${r.id}`);
        setRun(next);
        onRun(next);
        if (next.status !== 'running') {
          if (poll.current) window.clearInterval(poll.current);
          await finished(next);
        }
      } catch {
        /* keep polling */
      }
    }, 2500);
  };

  const start = async () => {
    setError(null);
    setStarting(true);
    try {
      // Every source this server can search, as on the Discover page.
      const all = sources.filter((s) => s.available).map((s) => s.id);
      track(await api.post<DiscoveryRun>('/discovery/run', { onboarding: true, minFit: 50, sources: all }));
    } catch (e) {
      // A run already in progress is this workspace's own search: follow it.
      const running = await api
        .get<DiscoveryRun[]>('/discovery/runs')
        .then((runs) => runs.find((r) => r.status === 'running'))
        .catch(() => undefined);
      if (running) track(running);
      else setError(errorText(e));
    } finally {
      setStarting(false);
    }
  };

  const began = useRef(false);
  useEffect(() => {
    // Effects run twice in development; a second start would only meet the first run.
    if (began.current) return;
    began.current = true;
    Promise.all([api.get<SourceInfo[]>('/discovery/sources'), api.get<DiscoveryRun[]>('/discovery/runs')])
      .then(([s, runs]) => {
        setSources(s);
        // Coming back to this step shows the run already made. Nothing starts on its own:
        // the search begins when the customer presses Run discovery.
        const previous = runs.find((r) => r.trigger === 'onboarding') || runs.find((r) => r.status === 'running');
        if (previous) track(previous);
      })
      .catch((e) => setError(errorText(e)));
    return () => {
      if (poll.current) window.clearInterval(poll.current);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const name = (id: string) => t(sources.find((s) => s.id === id)?.name || id);
  const plan = profile.buyerChannels;
  const running = run?.status === 'running';
  const searched = run?.sources.length ? run.sources : sources.filter((s) => s.available).map((s) => s.id);

  if (!searchable) {
    return (
      <InfoBanner>
        {t('You set up your profile without AI analysis, so there is nothing to search for yet. Continue to choose your plan; you can add services later under Settings to start discovering.')}
      </InfoBanner>
    );
  }

  return (
    <div className="space-y-5">
      <ErrorBanner message={error} />

      <Card className="space-y-4">
        <div className="flex items-center gap-2">
          <Radar className="w-4 h-4 text-accent" />
          <h2 className="text-sm font-semibold">{individual ? t('Where your clients post') : t('Where your buyers post')}</h2>
        </div>
        {plan && (plan.sources.length > 0 || plan.sites.length > 0) ? (
          <ul className="space-y-2.5">
            {plan.sources.map((s) => (
              <li key={s.id} className="text-sm">
                <span className="font-semibold">{name(s.id)}</span>
                {s.reason && <span className="block text-xs text-text-secondary">{s.reason}</span>}
              </li>
            ))}
            {plan.sites.map((s) => (
              <li key={s.domain} className="text-sm">
                <span className="font-semibold inline-flex items-center gap-1">
                  <Globe className="w-3.5 h-3.5 text-text-muted" />
                  {s.domain}
                </span>
                {s.reason && <span className="block text-xs text-text-secondary">{s.reason}</span>}
              </li>
            ))}
          </ul>
        ) : running && !run?.sources.length ? (
          <p className="text-sm text-text-secondary flex items-center gap-2">
            <Spinner className="w-4 h-4" /> {t('Working out where your buyers post…')}
          </p>
        ) : searched.length ? (
          <p className="text-sm text-text-secondary">
            {t('Searching: {list}', { list: searched.map(name).join(', ') })}
          </p>
        ) : null}
        {run && Object.keys(run.sourceStats).some((k) => !k.startsWith('_')) && (
          <div className="flex flex-wrap gap-2">
            {Object.entries(run.sourceStats)
              .filter(([id]) => !id.startsWith('_'))
              .map(([id, s]) => (
                <span
                  key={id}
                  title={s.errors.join('\n')}
                  className={clsx('text-xs px-2.5 py-1 rounded-full border', s.errors.length ? 'border-rose-200 bg-coral-tint text-rose-700' : 'border-border-hairline bg-canvas')}
                >
                  {name(id)}: {t('{n} posts', { n: s.fetched })}
                </span>
              ))}
          </div>
        )}
      </Card>

      <Card className={clsx(running && 'border-accent/40')}>
        <div className="flex items-center gap-3">
          {running || starting ? (
            <AgentAvatar className="w-9 h-9" label={t('Discovery running')} />
          ) : !run ? (
            <Radar className="w-6 h-6 text-accent" />
          ) : run.status === 'completed' ? (
            <CheckCircle2 className="w-6 h-6 text-success" />
          ) : (
            <XCircle className="w-6 h-6 text-danger" />
          )}
          <div className="flex-1">
            <div className="text-sm font-semibold">
              {running || starting
                ? t('Searching public sources and qualifying posts with AI…')
                : !run
                  ? t('Press Run discovery to search every source for opportunities.')
                  : run.status === 'completed'
                    ? t('{n} opportunities found', { n: run.leadsCreated })
                    : t('Discovery failed')}
            </div>
            {run && (
              <div className="text-xs text-text-secondary">
                {t('{scanned} posts scanned · {relevant} relevant', { scanned: run.recordsScanned, relevant: run.relevantFound })}
                {running ? ` · ${t('this usually takes two to three minutes')}` : ''}
              </div>
            )}
            {run?.error && <div className="text-xs text-rose-700 mt-1">{run.error}</div>}
          </div>
          {!running && !starting && !run && (
            <Button size="sm" onClick={start} disabled={!sources.length}>
              {t('Run discovery')}
            </Button>
          )}
          {!running && !starting && run?.status === 'failed' && (
            <Button size="sm" variant="outline" onClick={start}>
              {t('Try again')}
            </Button>
          )}
        </div>

        {leads.length > 0 && (
          <ul className="mt-4 divide-y divide-border-hairline">
            {leads.map((l) => (
              <li key={l.id} className="py-3 flex gap-3">
                <FitPill score={l.fit.total} />
                <div className="min-w-0 flex-1">
                  <div className="text-sm font-semibold break-words">{l.requirementTitle || l.requirementText.slice(0, 120)}</div>
                  <div className="text-xs text-text-secondary mt-0.5 flex flex-wrap gap-x-2">
                    {l.companyName && <span>{l.companyName}</span>}
                    <span>{l.sourcePlatform}</span>
                    {l.sourcePostedAt && <span>{timeAgo(l.sourcePostedAt)}</span>}
                    {l.location && (
                      <span className="inline-flex items-center gap-0.5">
                        <MapPin className="w-3 h-3" />
                        {l.location}
                      </span>
                    )}
                  </div>
                  {l.fit.reasoning && <p className="text-xs text-text-muted mt-1 line-clamp-2">{l.fit.reasoning}</p>}
                </div>
                {l.sourceUrl && (
                  <a href={l.sourceUrl} target="_blank" rel="noreferrer" className="shrink-0 text-accent" aria-label={t('Open the original post')}>
                    <ExternalLink className="w-4 h-4" />
                  </a>
                )}
              </li>
            ))}
          </ul>
        )}
        {run?.status === 'completed' && run.leadsCreated === 0 && (
          <p className="text-sm text-text-secondary mt-3">
            {t('No matching posts from the last 30 days in these sources right now. Run discovery again later from Lead Discovery.')}
          </p>
        )}
        {run?.status === 'completed' && run.leadsCreated > leads.length && leads.length > 0 && (
          <p className="text-xs text-text-muted mt-2">
            {t('Showing the best {n} of {total}. All of them are in your workspace.', { n: leads.length, total: run.leadsCreated })}
          </p>
        )}
      </Card>
    </div>
  );
};
