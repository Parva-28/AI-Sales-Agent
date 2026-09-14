import React from 'react';
import { clsx } from 'clsx';
import { AlertTriangle, ChevronLeft, ChevronRight, Loader2 } from 'lucide-react';
import { Badge } from './Badge';

export const Spinner: React.FC<{ className?: string }> = ({ className }) => (
  <Loader2 className={clsx('w-5 h-5 animate-spin text-accent', className)} />
);

export const FullPageSpinner: React.FC = () => (
  <div className="min-h-[60vh] flex items-center justify-center">
    <Spinner className="w-8 h-8" />
  </div>
);

export const PageHeader: React.FC<{
  title: React.ReactNode;
  subtitle?: React.ReactNode;
  actions?: React.ReactNode;
}> = ({ title, subtitle, actions }) => (
  <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
    <div className="min-w-0">
      <h1 className="text-xl sm:text-2xl font-bold text-text-primary tracking-tight">{title}</h1>
      {subtitle && <p className="text-sm text-text-secondary mt-1">{subtitle}</p>}
    </div>
    {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
  </div>
);

export const ErrorBanner: React.FC<{ message: string | null | undefined; className?: string }> = ({ message, className }) =>
  message ? (
    <div
      role="alert"
      className={clsx('flex items-start gap-2 p-3 text-sm bg-coral-tint text-rose-800 border border-rose-200 rounded-ctrl', className)}
    >
      <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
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
    info: 'bg-accent-tint/60 border-purple-200 text-purple-900',
    warning: 'bg-warning-tint border-amber-200 text-amber-900',
    success: 'bg-success-tint border-emerald-200 text-emerald-900'
  };
  return (
    <div className={clsx('flex flex-col sm:flex-row sm:items-center gap-3 p-3.5 text-sm border rounded-ctrl', tones[tone], className)}>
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
    {icon && <div className="w-12 h-12 rounded-2xl bg-canvas border border-border-hairline flex items-center justify-center text-text-muted mb-3">{icon}</div>}
    <h3 className="text-sm font-semibold text-text-primary">{title}</h3>
    {description && <p className="text-sm text-text-secondary mt-1 max-w-md">{description}</p>}
    {action && <div className="mt-4">{action}</div>}
  </div>
);

export const Stat: React.FC<{ label: string; value: React.ReactNode; hint?: React.ReactNode; tone?: string }> = ({
  label,
  value,
  hint,
  tone
}) => (
  <div className="bg-surface border border-border-hairline rounded-3xl p-4 shadow-card">
    <div className="text-[11px] font-semibold uppercase tracking-wider text-text-muted">{label}</div>
    <div className={clsx('num-mono text-2xl font-bold mt-1', tone || 'text-text-primary')}>{value}</div>
    {hint && <div className="text-xs text-text-secondary mt-1">{hint}</div>}
  </div>
);

export const Tabs: React.FC<{
  tabs: { id: string; label: React.ReactNode }[];
  active: string;
  onChange: (id: string) => void;
}> = ({ tabs, active, onChange }) => (
  <div className="flex gap-1 p-1 bg-surface border border-border-hairline rounded-2xl overflow-x-auto" role="tablist">
    {tabs.map((t) => (
      <button
        key={t.id}
        role="tab"
        aria-selected={active === t.id}
        onClick={() => onChange(t.id)}
        className={clsx(
          'px-3.5 py-1.5 text-sm rounded-xl whitespace-nowrap transition-colors cursor-pointer',
          active === t.id ? 'bg-darknav text-white font-semibold' : 'text-text-secondary hover:bg-canvas'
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
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (pages <= 1) return null;
  return (
    <div className="flex items-center justify-between text-sm text-text-secondary">
      <span>
        {(page - 1) * pageSize + 1}–{Math.min(page * pageSize, total)} of {total}
      </span>
      <div className="flex gap-1">
        <button
          disabled={page <= 1}
          onClick={() => onChange(page - 1)}
          className="p-1.5 rounded-lg border border-border-hairline disabled:opacity-40 hover:bg-canvas"
          aria-label="Previous page"
        >
          <ChevronLeft className="w-4 h-4" />
        </button>
        <button
          disabled={page >= pages}
          onClick={() => onChange(page + 1)}
          className="p-1.5 rounded-lg border border-border-hairline disabled:opacity-40 hover:bg-canvas"
          aria-label="Next page"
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
  draft: 'muted', scheduled: 'evidence', running: 'success', paused: 'warning', completed: 'outline',
  pending: 'muted', calling: 'accent', no_answer: 'warning', busy: 'warning', failed: 'danger', voicemail: 'evidence',
  callback_scheduled: 'warning', unreachable: 'danger', skipped: 'outline', queued: 'muted', ringing: 'accent',
  in_progress: 'accent', canceled: 'outline', hot: 'success', warm: 'warning', cold: 'muted',
  approved: 'success', rejected: 'danger', needs_review: 'warning', active: 'success', suspended: 'danger', trial: 'evidence',
  high: 'danger', medium: 'warning', low: 'muted', running_run: 'accent'
};

export const StatusBadge: React.FC<{ status: string | null | undefined; label?: string }> = ({ status, label }) => {
  if (!status) return null;
  return (
    <Badge size="sm" variant={STATUS_TONES[status] || 'muted'}>
      {label || status.replace(/_/g, ' ')}
    </Badge>
  );
};

export function fitTone(score: number): string {
  if (score >= 80) return 'text-emerald-600';
  if (score >= 60) return 'text-accent';
  if (score >= 40) return 'text-evidence-hover';
  return 'text-coral';
}

export const FitPill: React.FC<{ score: number }> = ({ score }) => (
  <span
    className={clsx(
      'inline-flex items-center justify-center min-w-[2.5rem] px-2 py-0.5 rounded-full text-xs font-bold num-mono border',
      score >= 80
        ? 'bg-success-tint text-emerald-700 border-emerald-200'
        : score >= 60
        ? 'bg-accent-tint text-accent border-purple-200'
        : score >= 40
        ? 'bg-evidence-tint text-cyan-700 border-cyan-200'
        : 'bg-coral-tint text-rose-700 border-rose-200'
    )}
  >
    {score}
  </span>
);
