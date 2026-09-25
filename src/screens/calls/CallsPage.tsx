import React, { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Globe, PhoneForwarded, PhoneIncoming, PhoneOutgoing } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Label, Select } from '../../components/ui/Field';
import { EmptyState, ErrorBanner, PageHeader, Pagination, Spinner, StatusBadge } from '../../components/ui/Common';
import { CallWaveform } from '../../components/ui/CallWaveform';
import { api, errorText } from '../../lib/api';
import type { Call, Paginated } from '../../lib/types';
import { fmtDateTime, fmtDuration } from '../../lib/format';
import { useI18n } from '../../lib/i18n';

const PAGE_SIZE = 25;

export const CallsPage: React.FC = () => {
  const { t } = useI18n();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const [data, setData] = useState<Paginated<Call> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const interest = params.get('interest') || '';
  const status = params.get('status') || '';
  const page = Number(params.get('page') || 1);

  const setFilter = (k: string, v: string | number) => {
    const next = new URLSearchParams(params);
    if (v) next.set(k, String(v));
    else next.delete(k);
    if (k !== 'page') next.delete('page');
    setParams(next);
  };

  useEffect(() => {
    setData(null);
    api
      .get<Paginated<Call>>('/calls', { interest, status, page, pageSize: PAGE_SIZE })
      .then(setData)
      .catch((e) => setError(errorText(e)));
  }, [interest, status, page]);

  const live = data?.items.filter((c) => c.status === 'in_progress').length ?? 0;

  return (
    <div className="space-y-6">
      <PageHeader title={t('page.calls.title')} subtitle={t('page.calls.subtitle')} />
      <ErrorBanner message={error} />

      {/* Driven by the loaded rows, so it appears only when a call really is connected. */}
      {live > 0 && (
        <Card className="space-y-2">
          <p className="term-label text-text-secondary text-center">
            {live} {live === 1 ? 'call' : 'calls'} in progress
          </p>
          <CallWaveform label={`${live} call${live === 1 ? '' : 's'} in progress`} />
        </Card>
      )}
      <Card padding="sm" className="flex flex-wrap gap-3">
        <div className="w-44">
          <Label>Interest</Label>
          <Select value={interest} onChange={(e) => setFilter('interest', e.target.value)}>
            <option value="">All</option>
            <option value="hot">Hot</option>
            <option value="warm">Warm</option>
            <option value="cold">Cold</option>
            <option value="not_interested">Not interested</option>
          </Select>
        </div>
        <div className="w-44">
          <Label>Status</Label>
          <Select value={status} onChange={(e) => setFilter('status', e.target.value)}>
            <option value="">All</option>
            {['completed', 'in_progress', 'no_answer', 'busy', 'voicemail', 'failed'].map((s) => (
              <option key={s} value={s}>
                {s.replace(/_/g, ' ')}
              </option>
            ))}
          </Select>
        </div>
      </Card>
      <Card padding="none">
        {!data ? (
          <div className="flex justify-center py-16">
            <Spinner />
          </div>
        ) : data.items.length === 0 ? (
          <EmptyState icon={<PhoneForwarded className="w-5 h-5" />} title="No calls yet" description="Launch a campaign, call a lead now, or try a test call in your browser." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm min-w-[760px]">
              <thead className="text-left text-xs text-text-muted border-b border-border-hairline">
                <tr>
                  <th className="px-5 py-3 font-medium">When</th>
                  <th className="px-3 py-3 font-medium">Prospect</th>
                  <th className="px-3 py-3 font-medium">Status</th>
                  <th className="px-3 py-3 font-medium">Interest</th>
                  <th className="px-3 py-3 font-medium">Summary</th>
                  <th className="px-5 py-3 font-medium text-right">Duration</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-hairline">
                {data.items.map((c) => (
                  <tr key={c.id} className="hover:bg-canvas cursor-pointer" onClick={() => navigate(`/calls/${c.id}`)}>
                    <td className="px-5 py-3 whitespace-nowrap text-xs">
                      <span className="flex items-center gap-1.5">
                        {c.channel === 'web' ? (
                          <Globe className="w-3.5 h-3.5 text-text-muted" />
                        ) : c.direction === 'inbound' ? (
                          <PhoneIncoming className="w-3.5 h-3.5 text-evidence" />
                        ) : (
                          <PhoneOutgoing className="w-3.5 h-3.5 text-accent" />
                        )}
                        {fmtDateTime(c.createdAt)}
                      </span>
                    </td>
                    <td className="px-3 py-3">
                      <div className="font-medium">{c.lead?.prospectName || c.lead?.companyName || c.toNumber || c.fromNumber || '—'}</div>
                      <div className="text-xs text-text-muted">
                        {c.initialLanguage && c.initialLanguage !== c.language ? `${c.initialLanguage} → ${c.language}` : c.language}
                      </div>
                    </td>
                    <td className="px-3 py-3">
                      <StatusBadge status={c.status} />
                    </td>
                    <td className="px-3 py-3">{c.interestLevel ? <StatusBadge status={c.interestLevel} /> : <span className="text-xs text-text-muted">—</span>}</td>
                    <td className="px-3 py-3 max-w-md">
                      <span className="line-clamp-2 text-text-secondary">{c.summary || c.error || '—'}</span>
                    </td>
                    <td className="px-5 py-3 text-right num-mono">{fmtDuration(c.durationSeconds)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {data && (
          <div className="px-5 py-3 border-t border-border-hairline">
            <Pagination page={page} pageSize={PAGE_SIZE} total={data.total} onChange={(p) => setFilter('page', p)} />
          </div>
        )}
      </Card>
    </div>
  );
};
