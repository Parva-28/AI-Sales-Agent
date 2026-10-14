import React, { useState } from 'react';
import { clsx } from 'clsx';
import { PhoneForwarded, PhoneOff } from 'lucide-react';
import { api, errorText } from '../../lib/api';
import { useAuth } from '../../lib/auth';
import { useI18n } from '../../lib/i18n';
import type { Tenant } from '../../lib/types';

/**
 * "I'm taking live transfers" in one tap, shown where an AI call to a lead is placed
 * or running. When it is off, a caller who asks the AI for a person is promised a
 * call back instead of being put through. Only the owner sees it, and only once a
 * number to transfer to is set.
 */
export const TransferSwitch: React.FC<{ className?: string }> = ({ className }) => {
  const { user, tenant, setTenant } = useAuth();
  const { t } = useI18n();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  if (!tenant?.handoffConfigured || user?.role !== 'owner') return null;
  const on = !!tenant.handoffAvailable;
  const toggle = async () => {
    setBusy(true);
    setError(null);
    try {
      setTenant(await api.put<Tenant>('/workspace/handoff/availability', { available: !on }));
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };
  const Icon = on ? PhoneForwarded : PhoneOff;
  return (
    <div className={clsx('flex flex-wrap items-center gap-2', className)}>
      <button
        type="button"
        role="switch"
        aria-checked={on}
        disabled={busy}
        onClick={toggle}
        className={clsx(
          'flex items-center gap-1.5 h-9 px-2.5 border border-ink term-label focus-ring disabled:opacity-60',
          on ? 'bg-brand text-ink' : 'bg-surface text-text-secondary hover:bg-surface-dim',
          error && 'border-danger'
        )}
      >
        <Icon className="w-3.5 h-3.5" />
        {on ? t('Transfers on') : t('Transfers off')}
      </button>
      <span className={clsx('text-xs', error ? 'text-danger' : 'text-text-secondary')}>
        {error || (on ? t('You are taking live transfers. Tap to stop.') : t('Live transfers are off. Tap to take them.'))}
      </span>
    </div>
  );
};
