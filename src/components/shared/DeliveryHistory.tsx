/**
 * What happened to each event sent to this workspace's webhook and CRM.
 *
 * Events are stored before they are sent and retried with a growing wait, so a
 * receiver that was down does not lose anything. This panel shows whether an
 * event landed, why it did not, and lets an owner try a given-up one again.
 */
import React, { useCallback, useEffect, useState } from 'react';
import { api, errorText } from '../../lib/api';
import { useI18n } from '../../lib/i18n';
import { Button } from '../ui/Button';
import { Card } from '../ui/Card';
import { ErrorBanner, InfoBanner } from '../ui/Common';

interface DeliveryRow {
  id: string;
  target: 'webhook' | 'hubspot' | string;
  event: string;
  status: 'pending' | 'delivered' | 'failed' | string;
  attempts: number;
  endpoint: string;
  lastError: string;
  nextAttemptAt: string | null;
  deliveredAt: string | null;
  createdAt: string;
}

interface DeliveryList {
  deliveries: DeliveryRow[];
  counts: { pending: number; delivered: number; failed: number };
  schedulerRunning: boolean;
}

const STATUS_TONE: Record<string, string> = {
  delivered: 'text-success',
  failed: 'text-danger',
  pending: 'text-text-secondary'
};

function when(iso: string | null): string {
  if (!iso) return '';
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? '' : date.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
}

type Translate = ReturnType<typeof useI18n>['t'];

function describe(row: DeliveryRow, t: Translate): string {
  const reason = row.lastError || t('no reason recorded');
  if (row.status === 'delivered') return t('Delivered {when}', { when: when(row.deliveredAt) });
  if (row.status === 'failed') return t('Gave up after {n} attempts — {reason}', { n: row.attempts, reason });
  if (row.attempts === 0) return t('Waiting to be sent');
  return t('Attempt {n} failed ({reason}) — next try {when}', { n: row.attempts, reason, when: when(row.nextAttemptAt) });
}

/** Puts a React node where `{name}` sits in a translated sentence, so markup never splits the sentence. */
function withNode(text: string, name: string, node: React.ReactNode): React.ReactNode {
  const [before, after = ''] = text.split(`{${name}}`);
  return (
    <>
      {before}
      {node}
      {after}
    </>
  );
}

export const DeliveryHistory: React.FC = () => {
  const { t } = useI18n();
  const [data, setData] = useState<DeliveryList | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setData(await api.get<DeliveryList>('/integrations/deliveries'));
      setError(null);
    } catch (err) {
      setError(errorText(err));
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const retry = async (row: DeliveryRow) => {
    setBusy(row.id);
    setError(null);
    try {
      await api.post(`/integrations/deliveries/${row.id}/retry`);
      await load();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(null);
    }
  };

  if (!data) return null;
  const { counts } = data;

  return (
    <Card className="space-y-3">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold">{t('Delivery history')}</h3>
          <p className="text-xs text-text-secondary mt-1">
            {t(
              '{delivered} delivered · {pending} waiting · {failed} gave up. Events are kept until they are delivered, so a receiver that was briefly down still gets them.',
              { delivered: counts.delivered, pending: counts.pending, failed: counts.failed }
            )}
          </p>
        </div>
        <Button size="sm" variant="ghost" onClick={load}>{t('Refresh')}</Button>
      </div>
      <ErrorBanner message={error} />
      {!data.schedulerRunning && (
        <InfoBanner tone="warning">
          {withNode(
            t('Background sending is turned off on this server ({setting}), so queued events wait.'),
            'setting',
            <code>{t('RUN_SCHEDULER=false')}</code>
          )}
        </InfoBanner>
      )}
      {data.deliveries.length === 0 ? (
        <p className="text-xs text-text-muted">
          {t('No events yet. Interested prospects, analysed calls and completed discovery runs appear here once a webhook or HubSpot is connected.')}
        </p>
      ) : (
        <ul className="divide-y divide-border-hairline">
          {data.deliveries.map((row) => (
            <li key={row.id} className="py-2.5 flex items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="text-sm text-text-primary truncate">
                  <span className="font-medium">{row.event}</span>
                  <span className="text-text-muted"> → {row.target === 'hubspot' ? 'HubSpot' : row.endpoint}</span>
                </p>
                <p className={`text-xs mt-0.5 ${STATUS_TONE[row.status] || 'text-text-muted'}`}>{describe(row, t)}</p>
              </div>
              {row.status !== 'delivered' && (
                <Button size="sm" variant="outline" isLoading={busy === row.id} onClick={() => retry(row)}>
                  {t('Retry now')}
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
};
