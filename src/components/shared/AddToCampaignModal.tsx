import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Plus } from 'lucide-react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { ErrorBanner, Spinner, StatusBadge } from '../ui/Common';
import { api, errorText } from '../../lib/api';
import type { Campaign } from '../../lib/types';
import { useI18n } from '../../lib/i18n';

export const AddToCampaignModal: React.FC<{ leadIds: string[]; open: boolean; onClose: () => void; onDone?: () => void }> = ({
  leadIds,
  open,
  onClose,
  onDone
}) => {
  const { t } = useI18n();
  const navigate = useNavigate();
  const [campaigns, setCampaigns] = useState<Campaign[] | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setResult(null);
    setError(null);
    api.get<Campaign[]>('/campaigns').then(setCampaigns).catch((e) => setError(errorText(e)));
  }, [open]);

  const add = async (c: Campaign) => {
    setBusy(c.id);
    setError(null);
    try {
      const res = await api.post<{ added: number; skipped: { reason: string }[] }>(`/campaigns/${c.id}/leads`, { leadIds });
      setResult(
        `Added ${res.added} lead(s) to "${c.name}".` + (res.skipped.length ? ` ${res.skipped.length} skipped: ${[...new Set(res.skipped.map((item) => item.reason))].join('; ')}.` : '')
      );
      onDone?.();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(null);
    }
  };

  return (
    <Modal isOpen={open} onClose={onClose} title={t('Add to campaign')} subtitle={t('{n} lead(s) selected', { n: leadIds.length })} maxWidth="max-w-lg">
      <div className="space-y-3">
        <ErrorBanner message={error} />
        {result && <div className="p-3 text-sm bg-success-tint text-success rounded-ctrl">{result}</div>}
        <Button
          variant="secondary"
          className="w-full"
          leftIcon={<Plus className="w-4 h-4" />}
          onClick={() => navigate(`/campaigns/new?leadIds=${leadIds.join(',')}`)}
        >
          {t('Create a new campaign with these leads')}
        </Button>
        {campaigns === null ? (
          <div className="flex justify-center py-6">
            <Spinner />
          </div>
        ) : campaigns.length === 0 ? (
          <p className="text-sm text-text-muted text-center py-4">{t('No campaigns yet.')}</p>
        ) : (
          <div className="divide-y divide-border-hairline border border-border-hairline rounded-2xl">
            {campaigns.map((c) => (
              <div key={c.id} className="flex items-center justify-between gap-3 p-3">
                <div className="min-w-0">
                  <div className="text-sm font-medium truncate">{c.name}</div>
                  <div className="flex items-center gap-2 mt-0.5">
                    <StatusBadge status={c.status} />
                    <span className="text-xs text-text-muted">{c.stats.total || 0} leads</span>
                  </div>
                </div>
                <Button size="sm" variant="outline" isLoading={busy === c.id} onClick={() => add(c)}>
                  {t('Add')}
                </Button>
              </div>
            ))}
          </div>
        )}
      </div>
    </Modal>
  );
};
