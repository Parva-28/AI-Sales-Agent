import React, { useState } from 'react';
import { CheckCircle2, Clock, ShieldAlert } from 'lucide-react';
import type { BusinessProfile } from '../../lib/types';
import { Button } from '../ui/Button';
import { api, errorText } from '../../lib/api';
import { useI18n } from '../../lib/i18n';

export const ValidationCard: React.FC<{ profile: BusinessProfile; onChange?: (p: BusinessProfile) => void }> = ({ profile, onChange }) => {
  const { t } = useI18n();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const status = profile.validationStatus;

  const requestReview = async () => {
    setBusy(true);
    try {
      onChange?.(await api.post<BusinessProfile>('/business/request-review'));
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  const tone =
    status === 'approved'
      ? { box: 'bg-success-tint border-success', icon: <CheckCircle2 className="w-5 h-5 text-success" />, title: t('Approved for AI selling') }
      : status === 'rejected'
      ? { box: 'bg-coral-tint border-rose-200', icon: <ShieldAlert className="w-5 h-5 text-rose-600" />, title: t('Not approved for AI calling') }
      : status === 'needs_review'
      ? { box: 'bg-warning-tint border-warning', icon: <Clock className="w-5 h-5 text-warning" />, title: t('Waiting for administrator review') }
      : { box: 'bg-canvas border-border-hairline', icon: <Clock className="w-5 h-5 text-text-muted" />, title: t('Not validated yet') };

  return (
    <div className={`p-4 rounded-2xl border ${tone.box} space-y-2`}>
      <div className="flex items-center gap-2">
        {tone.icon}
        <span className="text-sm font-semibold">{tone.title}</span>
        {profile.validationConfidence > 0 && (
          <span className="text-xs text-text-muted">· {t('AI confidence {n}%', { n: Math.round(profile.validationConfidence * 100) })}</span>
        )}
      </div>
      {profile.validationReason && <p className="text-sm text-text-secondary">{profile.validationReason}</p>}
      {status === 'needs_review' && (
        <p className="text-xs text-text-secondary">{t('You can discover and import leads now. AI calling unlocks once an administrator approves.')}</p>
      )}
      {status === 'rejected' && (
        <div className="flex items-center gap-3">
          <Button size="sm" variant="outline" isLoading={busy} onClick={requestReview}>
            {t('Request manual review')}
          </Button>
          {error && <span className="text-xs text-rose-700">{error}</span>}
        </div>
      )}
      {profile.reviewedBy && <p className="text-[11px] text-text-muted">{t('Reviewed by {name}', { name: profile.reviewedBy })}</p>}
    </div>
  );
};
