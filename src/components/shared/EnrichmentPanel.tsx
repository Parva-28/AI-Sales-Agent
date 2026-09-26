import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, errorText } from '../../lib/api';
import { Button } from '../ui/Button';
import { Card } from '../ui/Card';
import { ErrorBanner, InfoBanner } from '../ui/Common';
import { useI18n } from '../../lib/i18n';

interface Job { id: string; leadId: string; name: string; status: string; outcome: string | null; attempts: number; message: string }
interface Discovered {
  leadsEnriched: number; emails: number; phones: number; toReview: number;
  byProvider: Record<string, { emails: number; phones: number }>;
}
interface Progress { counts: Record<string, number>; workerEnabled: boolean; discovered?: Discovered; items: Job[] }
const PROVIDERS: Record<string, string> = { website_contact_scraper: 'Website Contact Scraper', hunter: 'Hunter API' };
const ACTIVE = ['queued', 'running', 'retrying'];
export interface QueueResult { queued: number; alreadyPending: number; skipped: number; workerEnabled: boolean }
export const queueMessage = (r: QueueResult) => `${r.queued} queued, ${r.alreadyPending} already pending, ${r.skipped} skipped (no company details, contacts already present, or previously checked).`;

export const EnrichmentPanel: React.FC<{ leadId?: string; refreshKey?: number; onUpdated?: () => void }> = ({ leadId, refreshKey, onUpdated }) => {
  const { t } = useI18n();
  const [progress, setProgress] = useState<Progress | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [notice, setNotice] = useState('');
  const callback = useRef(onUpdated);
  callback.current = onUpdated;
  useEffect(() => {
    let active = true;
    let previous: string | undefined;
    const load = () => api.get<Progress>('/enrichment', { leadId }).then((result) => {
      if (!active) return;
      setProgress(result); setError(null);
      const signature = JSON.stringify(result.items.map((job) => [job.id, job.status]));
      if (previous !== undefined && signature !== previous) callback.current?.();
      previous = signature;
    }).catch((e) => active && setError(errorText(e)));
    load(); const timer = setInterval(load, 5000);
    return () => { active = false; clearInterval(timer); };
  }, [leadId, refreshKey]);
  const retry = async (id: string) => {
    setBusy(id);
    try {
      const result = await api.post<QueueResult>('/enrichment', { leadIds: [id], retry: true });
      setNotice(queueMessage(result));
      setProgress(await api.get<Progress>('/enrichment', { leadId })); setError(null);
    } catch (e) { setError(errorText(e)); } finally { setBusy(null); }
  };
  return <Card padding="sm" className="space-y-2">
    <h2 className="text-sm font-semibold">{leadId ? t('Enrichment progress') : t('Workspace enrichment')}</h2>
    <p className="text-xs text-text-secondary">{t('Reads public company websites for missing email and phone fields. Existing contacts are kept; published contacts are not independently verified.')}</p>
    {!!progress?.discovered?.leadsEnriched && (
      <p className="text-xs" role="status">
        <strong>{t('Found after lead generation:')}</strong>{' '}
        {t('{e} email(s) and {p} phone(s) on {n} lead(s)', { e: progress.discovered.emails, p: progress.discovered.phones, n: progress.discovered.leadsEnriched })}
        {' — '}{Object.entries(progress.discovered.byProvider).map(([provider, n]) =>
          `${PROVIDERS[provider] || provider}: ${[n.emails ? t('{n} email(s)', { n: n.emails }) : '', n.phones ? t('{n} phone(s)', { n: n.phones }) : '']
            .filter(Boolean).join(', ')}`).join(' · ')}
        {progress.discovered.toReview > 0 && <> · {t('{n} to review', { n: progress.discovered.toReview })}</>}
      </p>
    )}
    <ErrorBanner message={error} />
    {notice && <p className="text-xs text-text-secondary" role="status">{notice}</p>}
    {progress && !progress.workerEnabled && <InfoBanner tone="warning">{t('Background processing is disabled on this server. Queued jobs are saved and will wait until it is enabled.')}</InfoBanner>}
    {progress && <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs" role="status">
      {Object.entries(progress.counts).map(([status, count]) => <span key={status}>{status.replace(/_/g, ' ')}: <strong>{count}</strong></span>)}
      {!progress.items.length && <span>{t('No enrichment jobs yet.')}</span>}
    </div>}
    {!!progress?.items.length && <details><summary className="text-xs cursor-pointer">{t('Recent outcomes')}</summary><ul className="mt-2 space-y-3">
      {progress.items.map((job) => <li key={job.id} className="text-xs border-t border-border-hairline pt-2">
        <div className="flex flex-wrap items-center justify-between gap-2"><Link className="text-accent break-all" to={`/leads/${job.leadId}`}>{job.name}</Link><span>{t(job.status.replace(/_/g, ' '))} · {t('attempts {n}/3', { n: job.attempts })}</span></div>
        <p className="text-text-secondary mt-1">{job.message}</p>
        {!ACTIVE.includes(job.status) && <Button size="sm" variant="ghost" disabled={busy !== null} onClick={() => retry(job.leadId)}>{t('Retry enrichment')}</Button>}
      </li>)}
    </ul></details>}
  </Card>;
};
