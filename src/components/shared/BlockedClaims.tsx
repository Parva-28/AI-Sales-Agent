import React from 'react';
import { ShieldAlert } from 'lucide-react';
import { useI18n } from '../../lib/i18n';

/** What the claim guard stopped the agent saying: a price, discount or guarantee
 *  the business never approved, dropped before it was spoken. */
export const BlockedClaims: React.FC<{ lines?: string[] }> = ({ lines }) => {
  const { t } = useI18n();
  if (!lines?.length) return null;
  return (
    <div className="mt-2 rounded-xl border border-rose-200 bg-coral-tint px-3 py-2 text-xs text-rose-700">
      <div className="flex items-center gap-1.5 font-semibold">
        <ShieldAlert className="w-3.5 h-3.5" />
        {t('Blocked before it was spoken: not in your approved profile')}
      </div>
      <ul className="mt-1 space-y-0.5">
        {lines.map((line) => (
          <li key={line} className="line-through decoration-rose-400">{line}</li>
        ))}
      </ul>
    </div>
  );
};
