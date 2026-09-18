import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, errorText } from '../../lib/api';
import { Button } from '../ui/Button';
import { Card } from '../ui/Card';
import { ErrorBanner, InfoBanner } from '../ui/Common';

interface Job { id: string; leadId: string; name: string; status: string; attempts: number; message: string }
interface Progress { counts: Record<string, number>; workerEnabled: boolean; items: Job[] }
export interface QueueResult { queued: number; alreadyPending: number; skipped: number; workerEnabled: boolean }
export const queueMessage = (r: QueueResult) => `${r.queued} queued, ${r.alreadyPending} already pending, ${r.skipped} skipped (no company details, contacts already present, or previously checked).`;

export const EnrichmentPanel: React.FC<{ leadId?: string; refreshKey?: number; onUpdated?: () => void }> = ({ leadId, refreshKey, onUpdated }) => {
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
    <h2 className="text-sm font-semibold">{leadId ? 'Enrichment progress' : 'Workspace enrichment'}</h2>
    <p className="text-xs text-text-secondary">Reads public company websites for missing email and phone fields. Existing contacts are kept; published contacts are not independently verified.</p>
    <ErrorBanner message={error} />
    {notice && <p className="text-xs text-text-secondary" role="status">{notice}</p>}
    {progress && !progress.workerEnabled && <InfoBanner tone="warning">Background processing is disabled on this server. Queued jobs are saved and will wait until it is enabled.</InfoBanner>}
    {progress && <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs" role="status">
      {Object.entries(progress.counts).map(([status, count]) => <span key={status}>{status.replace(/_/g, ' ')}: <strong>{count}</strong></span>)}
      {!progress.items.length && <span>No enrichment jobs yet.</span>}
    </div>}
    {!!progress?.items.length && <details><summary className="text-xs cursor-pointer">Recent outcomes</summary><ul className="mt-2 space-y-3">
      {progress.items.map((job) => <li key={job.id} className="text-xs border-t border-border-hairline pt-2">
        <div className="flex flex-wrap items-center justify-between gap-2"><Link className="text-accent break-all" to={`/leads/${job.leadId}`}>{job.name}</Link><span>{job.status.replace(/_/g, ' ')} · attempts {job.attempts}/3</span></div>
        <p className="text-text-secondary mt-1">{job.message}</p>
        {['failed', 'no_contacts', 'completed'].includes(job.status) && <Button size="sm" variant="ghost" disabled={busy !== null} onClick={() => retry(job.leadId)}>Retry enrichment</Button>}
      </li>)}
    </ul></details>}
  </Card>;
};
