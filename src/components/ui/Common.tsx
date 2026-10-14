import React from 'react';
import { clsx } from 'clsx';
import { AlertTriangle, ChevronLeft, ChevronRight, Loader2 } from 'lucide-react';
import { Badge } from './Badge';
import { AgentAvatar } from './AgentAvatar';
import { useI18n } from '../../lib/i18n';

export const Spinner: React.FC<{ className?: string }> = ({ className }) => (
  <Loader2 className={clsx('w-5 h-5 animate-spin text-accent', className)} />
);

export const FullPageSpinner: React.FC = () => {
  const { t } = useI18n();
  return (
    <div className="min-h-[60vh] flex flex-col items-center justify-center gap-4">
      <AgentAvatar className="w-16 h-16" />
      <span className="term-label text-text-muted">{t('Loading module…')}</span>
    </div>
  );
};

export const PageHeader: React.FC<{
  title: React.ReactNode;
  subtitle?: React.ReactNode;
  actions?: React.ReactNode;
}> = ({ title, subtitle, actions }) => (
  <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3 border-b-[1.5px] border-ink pb-3">
    <div className="min-w-0">
      <h1 className="marker font-display text-xl sm:text-2xl font-bold uppercase text-text-primary">{title}</h1>
      {subtitle && <p className="text-sm text-text-secondary mt-1.5">{subtitle}</p>}
    </div>
    {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
  </div>
);

export const ErrorBanner: React.FC<{ message: string | null | undefined; className?: string }> = ({ message, className }) =>
  message ? (
    <div
      role="alert"
      className={clsx('flex items-start gap-2 p-3 text-sm bg-coral-tint text-ink border-[1.5px] border-ink shadow-xs', className)}
    >
      <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0 text-danger" />
      <span>{message}</span>
    </div>
  ) : null;

export const InfoBanner: React.FC<{
  tone?: 'info' | 'warning' | 'success';
  icon?: React.ReactNode;
  children: React.ReactNode;
  action?: React.ReactNode;
  className?: string;
}> = ({ tone = 'info', icon, children, action, className }) => {
  const tones = {
    info: 'bg-accent-tint text-ink',
    warning: 'bg-warning-tint text-ink',
    success: 'bg-brand-tint text-ink'
  };
  return (
    <div className={clsx('flex flex-col sm:flex-row sm:items-center gap-3 p-3.5 text-sm border-[1.5px] border-ink', tones[tone], className)}>
      <div className="flex items-start gap-2 flex-1">
        {icon && <span className="mt-0.5 shrink-0">{icon}</span>}
        <div>{children}</div>
      </div>
      {action}
    </div>
  );
};

export const EmptyState: React.FC<{
  icon?: React.ReactNode;
  title: string;
  description?: React.ReactNode;
  action?: React.ReactNode;
}> = ({ icon, title, description, action }) => (
  <div className="flex flex-col items-center justify-center text-center py-12 px-6">
    {icon ? (
      <div className="w-12 h-12 bg-surface-dim border-[1.5px] border-ink flex items-center justify-center text-text-muted mb-3">{icon}</div>
    ) : (
      <AgentAvatar className="w-12 h-12 mb-3" />
    )}
    <h3 className="font-display text-base font-semibold text-text-primary">{title}</h3>
    {description && <p className="text-sm text-text-secondary mt-1.5 max-w-md">{description}</p>}
    {action && <div className="mt-4">{action}</div>}
  </div>
);

/** Telemetry readout: mono value over an uppercase diagnostic label. */
export const Stat: React.FC<{ label: string; value: React.ReactNode; hint?: React.ReactNode; tone?: string }> = ({
  label,
  value,
  hint,
  tone
}) => (
  <div className="bg-surface border-[1.5px] border-ink p-3.5">
    <div className="term-label text-text-muted">{label}</div>
    <div className={clsx('num-mono text-2xl font-bold mt-1.5', tone || 'text-text-primary')}>{value}</div>
    {hint && <div className="text-[11px] text-text-secondary mt-1">{hint}</div>}
  </div>
);

/** Horizontal impact meter — the terminal's primary gauge. */
export const Meter: React.FC<{ value: number; max?: number; tone?: 'auto' | 'brand' | 'accent' | 'coral'; className?: string }> = ({
  value,
  max = 100,
  tone = 'auto',
  className
}) => {
  const { t } = useI18n();
  const pct = Math.max(0, Math.min(100, (value / max) * 100));
  // Explicit classes: Tailwind cannot see dynamically built names.
  const FILLS = { brand: 'bg-brand', accent: 'bg-accent', coral: 'bg-coral' } as const;
  const fill = tone === 'auto' ? (value >= 80 ? FILLS.brand : value >= 60 ? FILLS.accent : FILLS.coral) : FILLS[tone];
  return (
    <div className={clsx('meter', className)} role="img" aria-label={t('{value} of {max}', { value, max })}>
      <span className={fill} style={{ width: `${pct}%` }} />
    </div>
  );
};

/** Contiguous segmented control: shared internal strokes, active segment floods blue. */
export const Tabs: React.FC<{
  tabs: { id: string; label: React.ReactNode }[];
  active: string;
  onChange: (id: string) => void;
}> = ({ tabs, active, onChange }) => (
  <div className="flex bg-surface border-[1.5px] border-ink overflow-x-auto" role="tablist">
    {tabs.map((t, i) => (
      <button
        key={t.id}
        role="tab"
        data-tour={`tab.${t.id}`}
        aria-selected={active === t.id}
        onClick={() => onChange(t.id)}
        className={clsx(
          'px-3.5 py-2 font-mono text-[11px] font-semibold uppercase tracking-term whitespace-nowrap transition-colors cursor-pointer',
          i > 0 && 'border-l border-ink',
          active === t.id ? 'bg-accent text-white' : 'text-text-secondary hover:bg-surface-dim'
        )}
      >
        {t.label}
      </button>
    ))}
  </div>
);

export const Pagination: React.FC<{ page: number; pageSize: number; total: number; onChange: (p: number) => void }> = ({
  page,
  pageSize,
  total,
  onChange
}) => {
  const { t } = useI18n();
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (pages <= 1) return null;
  return (
    <div className="flex items-center justify-between term-label text-text-secondary">
      <span className="num-mono">
        {(page - 1) * pageSize + 1}–{Math.min(page * pageSize, total)} / {total}
      </span>
      <div className="flex">
        <button
          disabled={page <= 1}
          onClick={() => onChange(page - 1)}
          className="p-1.5 border-[1.5px] border-ink bg-surface disabled:opacity-40 hover:bg-surface-dim"
          aria-label={t('Previous page')}
        >
          <ChevronLeft className="w-4 h-4" />
        </button>
        <button
          disabled={page >= pages}
          onClick={() => onChange(page + 1)}
          className="p-1.5 border-[1.5px] border-l-0 border-ink bg-surface disabled:opacity-40 hover:bg-surface-dim"
          aria-label={t('Next page')}
        >
          <ChevronRight className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
};

type Tone = 'brand' | 'accent' | 'evidence' | 'success' | 'warning' | 'danger' | 'muted' | 'outline';

const STATUS_TONES: Record<string, Tone> = {
  new: 'muted', reviewed: 'outline', in_campaign: 'accent', contacted: 'evidence', callback: 'warning',
  interested: 'success', handed_off: 'success', not_interested: 'danger', do_not_call: 'danger',
  draft: 'muted', scheduled: 'warning', running: 'success', paused: 'warning', completed: 'outline',
  pending: 'warning', calling: 'accent', no_answer: 'warning', busy: 'warning', failed: 'danger', voicemail: 'evidence',
  callback_scheduled: 'warning', unreachable: 'danger', skipped: 'outline', queued: 'warning', ringing: 'accent',
  in_progress: 'accent', canceled: 'outline', hot: 'danger', warm: 'warning', cold: 'muted',
  approved: 'success', rejected: 'danger', needs_review: 'warning', active: 'success', suspended: 'danger', trial: 'evidence',
  high: 'danger', medium: 'warning', low: 'muted', running_run: 'accent',
  // talent marketplace
  agent_talked: 'accent', meeting_proposed: 'warning', meeting_confirmed: 'success', declined: 'danger', closed: 'outline',
  proposed: 'warning', confirmed: 'success', cancelled: 'outline', available: 'success', open: 'accent', unavailable: 'muted'
};

export const StatusBadge: React.FC<{ status: string | null | undefined; label?: string }> = ({ status, label }) => {
  const { t } = useI18n();
  if (!status) return null;
  // The status value stays as the API sent it; only its displayed wording is translated.
  return (
    <Badge size="sm" variant={STATUS_TONES[status] || 'muted'}>
      {label || t(status.replace(/_/g, ' '))}
    </Badge>
  );
};

export function fitTone(score: number): string {
  if (score >= 80) return 'text-success';
  if (score >= 60) return 'text-accent';
  if (score >= 40) return 'text-evidence';
  return 'text-danger';
}

export const FitPill: React.FC<{ score: number }> = ({ score }) => (
  <span
    className={clsx(
      'inline-flex items-center justify-center min-w-[2.5rem] px-2 py-0.5 text-[11px] font-bold num-mono border border-ink',
      score >= 80 ? 'bg-brand text-ink' : score >= 60 ? 'bg-accent text-white' : score >= 40 ? 'bg-evidence-tint text-ink' : 'bg-coral text-ink'
    )}
  >
    {score}
  </span>
);
