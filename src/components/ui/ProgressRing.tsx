import React from 'react';
import { clsx } from 'clsx';

/** A circular progress loader: the arc fills to `value` (0-100) with the
 *  percentage in the middle, and a faint arc keeps turning while `spinning`,
 *  so a long wait on one step still looks alive. */
export const ProgressRing: React.FC<{ value: number; size?: number; spinning?: boolean; className?: string }> = ({
  value,
  size = 72,
  spinning = true,
  className
}) => {
  const pct = Math.max(0, Math.min(100, Math.round(value)));
  const stroke = Math.max(5, Math.round(size / 11));
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  return (
    <div className={clsx('relative shrink-0', className)} style={{ width: size, height: size }}
         role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--color-border-soft)" strokeWidth={stroke} />
        <circle
          cx={size / 2} cy={size / 2} r={r} fill="none"
          stroke="var(--color-accent)" strokeWidth={stroke} strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c * (1 - pct / 100)}
          style={{ transition: 'stroke-dashoffset 600ms ease-out' }}
        />
      </svg>
      {spinning && pct < 100 && (
        <svg width={size} height={size} className="absolute inset-0 animate-spin" style={{ animationDuration: '1.6s' }}>
          <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--color-accent)" strokeOpacity={0.25}
                  strokeWidth={stroke} strokeLinecap="round" strokeDasharray={`${c * 0.12} ${c}`} />
        </svg>
      )}
      <div className="absolute inset-0 flex items-center justify-center">
        <span className="text-sm font-bold num-mono">{pct}%</span>
      </div>
    </div>
  );
};
