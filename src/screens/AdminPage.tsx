import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Check, ShieldAlert, X } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Input, Select, Textarea } from '../components/ui/Field';
import { EmptyState, ErrorBanner, FullPageSpinner, Meter, PageHeader, StatusBadge, Tabs } from '../components/ui/Common';
import { api, errorText } from '../lib/api';
import type { AdminRecovery, AdminTenant, AuditEntry, BusinessProfile, FraudFlag, Tenant } from '../lib/types';
import { RecoveryFunnel } from '../components/shared/RecoveryFunnel';
import { fmtDate, fmtDateTime } from '../lib/format';
import { sinceText, useLiveData } from '../lib/useLiveData';
import { useI18n } from '../lib/i18n';

/** A framed terminal compartment with a titled header bar. */
const Panel: React.FC<{ title: string; meta?: React.ReactNode; children: React.ReactNode }> = ({ title, meta, children }) => (
  <Card padding="none">
    <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 border-b-[1.5px] border-ink bg-surface-dim">
      <span className="term-label">▪ {title}</span>
      {meta && <span className="term-label text-text-muted">{meta}</span>}
    </div>
    {children}
  </Card>
);

const Readout: React.FC<{
  label: string;
  value: React.ReactNode;
  hint?: React.ReactNode;
  meter?: number;
  meterTone?: 'auto' | 'brand' | 'accent' | 'coral';
  tone?: string;
}> = ({ label, value, hint, meter, meterTone = 'accent', tone }) => (
  <div className="p-3.5 space-y-1.5">
    <div className="term-label text-text-muted">{label}</div>
    <div className={`num-mono text-2xl font-bold ${tone || 'text-text-primary'}`}>{value}</div>
    {meter !== undefined && <Meter value={meter} tone={meterTone} />}
    {hint && <div className="text-[11px] text-text-secondary">{hint}</div>}
  </div>
);

interface SystemHealth {
  status: string;
  version: string;
  database: { ok: boolean; dialect: string; schemaRevision?: string | null; error?: string };
  scheduler_running: boolean;
  ai_configured: boolean;
  speech_configured: boolean;
  telephony_configured: boolean;
  payments_configured: boolean;
}

/** Whether this instance can actually do the work, not just how much it has done. */
const SystemStatusPanel: React.FC = () => {
  const { t } = useI18n();
  const { data, error, updatedAt, refresh } = useLiveData<SystemHealth>(() => api.get<SystemHealth>('/health'), 60000);
  if (!data) return error ? <ErrorBanner message={error} /> : null;
  const { database } = data;
  const missing = [
    !data.ai_configured && 'AI',
    !data.speech_configured && 'speech',
    !data.telephony_configured && 'telephony',
    !data.payments_configured && 'payments'
  ].filter(Boolean);
  return (
    <Panel
      title={t('SYSTEM STATUS')}
      meta={
        <button type="button" onClick={refresh} title={t('Refresh now')}>
          {updatedAt ? t('CHECKED {when}', { when: sinceText(updatedAt).toUpperCase() }) : ''}
        </button>
      }
    >
      <div className="grid grid-cols-2 lg:grid-cols-4 divide-x divide-y divide-ink/15">
        <Readout
          label={t('DATABASE')}
          value={database.ok ? 'UP' : 'DOWN'}
          tone={database.ok ? 'text-success' : 'text-danger'}
          hint={database.ok ? database.dialect : database.error || 'unreachable'}
        />
        <Readout
          label={t('SCHEMA')}
          value={database.schemaRevision || '—'}
          hint={t('migration this instance is on')}
        />
        <Readout
          label={t('BACKGROUND JOBS')}
          value={data.scheduler_running ? 'RUNNING' : 'OFF'}
          tone={data.scheduler_running ? 'text-success' : 'text-warning'}
          hint={data.scheduler_running ? t('campaigns, discovery, delivery') : t('RUN_SCHEDULER is false here')}
        />
        <Readout
          label={t('INTEGRATIONS')}
          value={missing.length ? `${4 - missing.length}/4` : 'ALL SET'}
          tone={missing.length ? 'text-warning' : 'text-success'}
          hint={missing.length ? t('not configured: {list}', { list: missing.join(', ') }) : t('AI, speech, telephony, payments')}
        />
      </div>
    </Panel>
  );
};

const OverviewTab: React.FC = () => {
  const { t } = useI18n();
  const [o, setO] = useState<Record<string, number> | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    api.get<Record<string, number>>('/admin/overview').then(setO).catch((e) => setError(errorText(e)));
  }, []);
  if (!o) return error ? <ErrorBanner message={error} /> : <FullPageSpinner />;

  const conversion = o.tenants ? (o.paying / o.tenants) * 100 : 0;
  const attention = o.pendingApprovals + o.openFraudFlags;

  return (
    <div className="space-y-5">
      <SystemStatusPanel />
      <Panel title={t('PLATFORM TELEMETRY // LIVE')} meta={t('{workspaces} WORKSPACES · {users} USERS', { workspaces: o.tenants, users: o.users })}>
        <div className="grid grid-cols-2 lg:grid-cols-4 divide-x divide-y divide-ink/15">
          <Readout label={t('WORKSPACES')} value={o.tenants} meter={Math.min(100, o.tenants * 5)} hint={t('{trials} on trial · {paying} paying', { trials: o.activeTrials, paying: o.paying })} />
          <Readout label={t('MRR')} value={`$${o.mrr}`} meter={conversion} hint={t('{pct}% paid conversion', { pct: Math.round(conversion) })} />
          <Readout label={t('USERS')} value={o.users} meter={Math.min(100, o.users * 5)} hint={t('{n} per workspace', { n: (o.users / Math.max(1, o.tenants)).toFixed(1) })} />
          <Readout
            label={t('SUSPENDED')}
            value={o.suspended}
            tone={o.suspended ? 'text-danger' : 'text-text-primary'}
            meterTone="coral"
            meter={o.tenants ? (o.suspended / o.tenants) * 100 : 0}
            hint={t('enforcement actions')}
          />
        </div>
      </Panel>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <Panel title={t('WORKLOAD // THIS MONTH')}>
          <div className="grid grid-cols-2 divide-x divide-ink/15">
            <Readout label={t('AI CALLS')} value={o.callsThisMonth} hint={t('{n} voice minutes', { n: o.voiceMinutesThisMonth })} />
            <Readout label={t('AI REQUESTS')} value={o.aiRequestsThisMonth} hint={t('analysis, qualification, agents')} />
          </div>
          <div className="px-3.5 pb-3.5">
            <Readout label={t('LEADS (ALL TIME)')} value={o.leadsTotal} hint={t('discovered, imported and API-created')} />
            <Readout
              label={t('CAMPAIGNS')}
              value={o.campaignsRunning}
              hint={t('{live} live of {total} total', { live: o.campaignsRunning, total: o.campaignsTotal })}
              tone={o.campaignsRunning > 0 ? 'text-success' : undefined}
            />
          </div>
        </Panel>

        <Panel title={t('NEEDS ATTENTION')} meta={attention ? t('ACTION REQUIRED') : t('ALL CLEAR')}>
          <div className="grid grid-cols-2 divide-x divide-ink/15">
            <Readout
              label={t('OFFERING APPROVALS')}
              value={o.pendingApprovals}
              tone={o.pendingApprovals ? 'text-warning' : 'text-text-primary'}
              hint={t('AI could not decide')}
            />
            <Readout
              label={t('OPEN FRAUD FLAGS')}
              value={o.openFraudFlags}
              tone={o.openFraudFlags ? 'text-danger' : 'text-text-primary'}
              hint={t('velocity, disposable email, call volume')}
            />
          </div>
          <p className="px-3.5 pb-3.5 text-[13px] text-text-secondary">
            {attention
              ? t('Queued items block customers from calling. Clear approvals first — AI calling stays locked until an offering is approved.')
              : t('No approvals waiting and no open flags. Rules keep running in the background.')}
          </p>
        </Panel>
      </div>
    </div>
  );
};

const TenantsTab: React.FC = () => {
  const { t } = useI18n();
  const [rows, setRows] = useState<AdminTenant[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = () => api.get<AdminTenant[]>('/admin/tenants').then(setRows).catch((e) => setError(errorText(e)));
  useEffect(() => {
    load();
  }, []);
  const patch = async (id: string, body: Record<string, unknown>) => {
    try {
      await api.patch<Tenant>(`/admin/tenants/${id}`, body);
      load();
    } catch (e) {
      setError(errorText(e));
    }
  };
  if (!rows) return error ? <ErrorBanner message={error} /> : <FullPageSpinner />;
  return (
    <Panel title={t('WORKSPACE REGISTRY')} meta={t('{n} RECORDS', { n: rows.length })}>
      <ErrorBanner message={error} className="m-4" />
      <div className="overflow-x-auto">
        <table className="w-full text-sm min-w-[980px]">
          <thead className="text-left text-text-muted border-b-[1.5px] border-ink bg-surface-dim">
            <tr>
              <th className="px-4 py-2.5">{t('Workspace')}</th>
              <th className="px-3 py-2.5">{t('Plan')}</th>
              <th className="px-3 py-2.5">{t('Validation')}</th>
              <th className="px-3 py-2.5">{t('Usage this month')}</th>
              <th className="px-3 py-2.5">{t('State')}</th>
              <th className="px-4 py-2.5 text-right">{t('Actions')}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-ink/15">
            {rows.map((w) => {
              const leadPct = w.leadQuota ? (w.usage.leads / w.leadQuota) * 100 : 0;
              const voicePct = w.voiceMinutesQuota ? (w.usage.voiceMinutes / w.voiceMinutesQuota) * 100 : 0;
              return (
                <tr key={w.id} className="hover:bg-surface-dim">
                  <td className="px-4 py-3">
                    <div className="font-semibold">{w.name}</div>
                    <div className="term-label text-text-muted mt-0.5">
                      {w.ownerEmail} · {w.accountType} · {t('SINCE {date}', { date: fmtDate(w.createdAt) })}
                    </div>
                  </td>
                  <td className="px-3 py-3 w-40">
                    <Select value={w.plan} onChange={(e) => patch(w.id, { plan: e.target.value })}>
                      {['trial', 'starter', 'growth', 'enterprise'].map((p) => (
                        <option key={p} value={p}>
                          {p}
                        </option>
                      ))}
                    </Select>
                    {w.plan === 'trial' && <div className="term-label text-text-muted mt-1">{t('ENDS {date}', { date: fmtDate(w.trialEndsAt) })}</div>}
                  </td>
                  <td className="px-3 py-3">
                    <StatusBadge status={w.validationStatus} />
                  </td>
                  <td className="px-3 py-3 w-56 space-y-1.5">
                    <div className="flex items-center justify-between term-label text-text-muted">
                      <span>{t('LEADS')}</span>
                      <span className="num-mono text-text-primary">
                        {w.usage.leads}/{w.leadQuota}
                      </span>
                    </div>
                    <Meter value={leadPct} tone={leadPct > 90 ? 'coral' : 'accent'} />
                    <div className="flex items-center justify-between term-label text-text-muted">
                      <span>{t('VOICE MIN')}</span>
                      <span className="num-mono text-text-primary">
                        {w.usage.voiceMinutes}/{w.voiceMinutesQuota}
                      </span>
                    </div>
                    <Meter value={voicePct} tone={voicePct > 90 ? 'coral' : 'accent'} />
                    <div className="term-label text-text-muted">{t('{n} AI REQUESTS', { n: w.usage.aiRequests })}</div>
                  </td>
                  <td className="px-3 py-3">
                    <StatusBadge status={w.status} />
                  </td>
                  <td className="px-4 py-3 text-right whitespace-nowrap space-x-2">
                    {w.plan === 'trial' && (
                      <Button size="sm" variant="ghost" onClick={() => patch(w.id, { extendTrialDays: 14 })}>
                        {t('+14d trial')}
                      </Button>
                    )}
                    <Button
                      size="sm"
                      variant={w.status === 'active' ? 'outline' : 'brand'}
                      onClick={() =>
                        w.status === 'active'
                          ? confirm(t('Suspend {name}?', { name: w.name })) && patch(w.id, { status: 'suspended' })
                          : patch(w.id, { status: 'active' })
                      }
                    >
                      {w.status === 'active' ? t('Suspend') : t('Reactivate')}
                    </Button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </Panel>
  );
};

const ApprovalsTab: React.FC = () => {
  const { t } = useI18n();
  const [rows, setRows] = useState<(BusinessProfile & { tenant: Tenant })[] | null>(null);
  const [notes, setNotes] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const load = () => api.get<(BusinessProfile & { tenant: Tenant })[]>('/admin/approvals').then(setRows).catch((e) => setError(errorText(e)));
  useEffect(() => {
    load();
  }, []);
  const decide = async (tenantId: string, decision: 'approve' | 'reject') => {
    try {
      await api.post(`/admin/approvals/${tenantId}`, { decision, note: notes[tenantId] || '' });
      load();
    } catch (e) {
      setError(errorText(e));
    }
  };
  if (!rows) return error ? <ErrorBanner message={error} /> : <FullPageSpinner />;
  if (rows.length === 0)
    return (
      <Panel title={t('APPROVAL QUEUE')} meta="EMPTY">
        <EmptyState icon={<Check className="w-5 h-5" />} title={t('NO OFFERINGS WAITING FOR REVIEW')} />
      </Panel>
    );
  return (
    <div className="space-y-4">
      <ErrorBanner message={error} />
      {rows.map((p) => (
        <Panel
          key={p.id}
          title={`${t('REVIEW')} // ${(p.companyName || p.tenant.name).toUpperCase()}`}
          meta={t('AI CONFIDENCE {pct}%', { pct: Math.round(p.validationConfidence * 100) })}
        >
          <div className="p-4 space-y-3">
            <div className="term-label text-text-muted">
              {p.website || t('NO WEBSITE')} · {p.industry || t('INDUSTRY N/A')} · {t('ANALYSED {date}', { date: fmtDateTime(p.analyzedAt) })}
            </div>
            <Meter value={Math.round(p.validationConfidence * 100)} />
            <p className="text-sm">{p.description}</p>
            <div className="text-sm text-text-secondary">
              <span className="term-label">{t('OFFERINGS:')}</span> {p.services.map((s) => s.name).join(', ') || '—'}
            </div>
            <div className="p-3 bg-warning-tint border border-ink text-sm">
              <span className="term-label">{t('AI NOTE:')}</span> {p.validationReason || '—'}
            </div>
            <Textarea
              rows={2}
              placeholder={t('Note to the customer (optional)')}
              value={notes[p.tenant.id] || ''}
              onChange={(e) => setNotes({ ...notes, [p.tenant.id]: e.target.value })}
            />
            <div className="flex justify-end gap-2">
              <Button variant="outline" leftIcon={<X className="w-4 h-4" />} onClick={() => decide(p.tenant.id, 'reject')}>
                {t('Reject')}
              </Button>
              <Button leftIcon={<Check className="w-4 h-4" />} onClick={() => decide(p.tenant.id, 'approve')}>
                {t('Approve for AI selling')}
              </Button>
            </div>
          </div>
        </Panel>
      ))}
    </div>
  );
};

const FraudTab: React.FC = () => {
  const { t } = useI18n();
  const [rows, setRows] = useState<FraudFlag[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = () => api.get<FraudFlag[]>('/admin/fraud').then(setRows).catch((e) => setError(errorText(e)));
  useEffect(() => {
    load();
  }, []);
  if (!rows) return error ? <ErrorBanner message={error} /> : <FullPageSpinner />;
  if (rows.length === 0)
    return (
      <Panel title={t('FRAUD MONITOR')} meta="NO OPEN FLAGS">
        <EmptyState
          icon={<ShieldAlert className="w-5 h-5" />}
          title={t('NO OPEN FRAUD FLAGS')}
          description={t('Signup velocity, disposable emails and abnormal call volume are monitored automatically.')}
        />
      </Panel>
    );
  return (
    <Panel title={t('FRAUD MONITOR')} meta={t('{n} OPEN', { n: rows.length })}>
      <ul className="divide-y divide-ink/15">
        {rows.map((f) => (
          <li key={f.id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
            <span className="min-w-0">
              <span className="flex items-center gap-2">
                <StatusBadge status={f.severity} />
                <span className="font-mono text-sm font-semibold uppercase tracking-wide">{f.rule.replace(/_/g, ' ')}</span>
              </span>
              <span className="block text-[13px] text-text-secondary mt-1">{f.detail}</span>
              <span className="block term-label text-text-muted mt-0.5">{fmtDateTime(f.createdAt)}</span>
            </span>
            <Button size="sm" variant="outline" onClick={() => api.post(`/admin/fraud/${f.id}/resolve`).then(load)}>
              {t('Resolve')}
            </Button>
          </li>
        ))}
      </ul>
    </Panel>
  );
};

interface PlatformCampaign {
  id: string;
  tenantName: string;
  name: string;
  status: string;
  mode: string;
  language: string;
  window: string;
  timezone: string;
  maxAttempts: number;
  recurrence: string;
  runCount: number;
  enrolled: number;
  callsPlaced: number;
  nextRunAt: string | null;
  createdAt: string | null;
}

/** Calling campaigns across every workspace — what is dialling, for whom, and when. */
const CampaignsTab: React.FC = () => {
  const { t } = useI18n();
  const [rows, setRows] = useState<PlatformCampaign[] | null>(null);
  const [filter, setFilter] = useState('');
  useEffect(() => {
    api.get<{ items: PlatformCampaign[] }>('/admin/campaigns', { limit: 200 }).then((r) => setRows(r.items));
  }, []);
  if (!rows) return <FullPageSpinner />;
  const visible = rows.filter((r) => !filter || `${r.name} ${r.tenantName} ${r.status}`.toLowerCase().includes(filter.toLowerCase()));
  const live = rows.filter((r) => r.status === 'running' || r.status === 'scheduled').length;
  return (
    <div className="space-y-3">
      <Input placeholder={t('Filter by campaign, workspace or status…')} value={filter} onChange={(e) => setFilter(e.target.value)} className="max-w-sm" />
      <Panel title={t('CAMPAIGN MONITOR')} meta={t('{shown} SHOWN · {live} LIVE', { shown: visible.length, live })}>
        {!visible.length ? (
          <EmptyState title={t('No campaigns yet')} description={t('Campaigns appear here as soon as any workspace creates one.')} />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm min-w-[900px]">
              <thead className="text-left text-text-muted border-b-[1.5px] border-ink bg-surface-dim">
                <tr>
                  <th className="px-4 py-2.5">{t('Campaign')}</th>
                  <th className="px-3 py-2.5">{t('Workspace')}</th>
                  <th className="px-3 py-2.5">{t('Status')}</th>
                  <th className="px-3 py-2.5">{t('Calling window')}</th>
                  <th className="px-3 py-2.5">{t('Leads')}</th>
                  <th className="px-3 py-2.5">{t('Calls')}</th>
                  <th className="px-4 py-2.5">{t('Next run')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-ink/15">
                {visible.map((r) => (
                  <tr key={r.id} className="hover:bg-surface-dim">
                    <td className="px-4 py-2">
                      <div className="font-semibold">{r.name}</div>
                      <div className="term-label text-text-muted mt-0.5">
                        {r.language.toUpperCase()} · {r.mode.replace(/_/g, ' ')}
                        {r.recurrence !== 'none' && ` · ${r.recurrence}`}
                        {r.runCount > 0 && ` · ${t('{n} runs', { n: r.runCount })}`}
                      </div>
                    </td>
                    <td className="px-3 py-2 text-xs">{r.tenantName}</td>
                    <td className="px-3 py-2"><StatusBadge status={r.status} /></td>
                    <td className="px-3 py-2 num-mono text-xs">
                      {r.window}
                      <div className="term-label text-text-muted mt-0.5">
                        {r.timezone === 'lead' ? t('prospect\'s time zone') : r.timezone} · {r.maxAttempts} attempts
                      </div>
                    </td>
                    <td className="px-3 py-2 num-mono text-xs">{r.enrolled}</td>
                    <td className="px-3 py-2 num-mono text-xs">{r.callsPlaced}</td>
                    <td className="px-4 py-2 num-mono text-xs text-text-muted">{r.nextRunAt ? fmtDateTime(r.nextRunAt) : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>
    </div>
  );
};

const AuditTab: React.FC = () => {
  const { t } = useI18n();
  const [rows, setRows] = useState<AuditEntry[] | null>(null);
  const [filter, setFilter] = useState('');
  useEffect(() => {
    api.get<AuditEntry[]>('/admin/audit', { limit: 300 }).then(setRows);
  }, []);
  if (!rows) return <FullPageSpinner />;
  const visible = rows.filter((r) => !filter || `${r.action} ${r.actorEmail} ${r.targetType}`.toLowerCase().includes(filter.toLowerCase()));
  return (
    <div className="space-y-3">
      <Input placeholder={t('Filter by action or user…')} value={filter} onChange={(e) => setFilter(e.target.value)} className="max-w-sm" />
      <Panel title={t('AUDIT STREAM')} meta={t('{shown} / {total} EVENTS', { shown: visible.length, total: rows.length })}>
        <div className="overflow-x-auto">
          <table className="w-full text-sm min-w-[760px]">
            <thead className="text-left text-text-muted border-b-[1.5px] border-ink bg-surface-dim">
              <tr>
                <th className="px-4 py-2.5">{t('When')}</th>
                <th className="px-3 py-2.5">{t('Actor')}</th>
                <th className="px-3 py-2.5">{t('Action')}</th>
                <th className="px-3 py-2.5">{t('Target')}</th>
                <th className="px-4 py-2.5">{t('IP')}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-ink/15">
              {visible.map((r) => (
                <tr key={r.id} className="hover:bg-surface-dim">
                  <td className="px-4 py-2 whitespace-nowrap num-mono text-xs">{fmtDateTime(r.createdAt)}</td>
                  <td className="px-3 py-2 text-xs">{r.actorEmail}</td>
                  <td className="px-3 py-2">
                    <span className="font-mono text-xs font-semibold">{r.action}</span>
                  </td>
                  <td className="px-3 py-2 term-label text-text-muted">{r.targetType ? `${r.targetType} ${r.targetId || ''}` : '—'}</td>
                  <td className="px-4 py-2 num-mono text-xs text-text-muted">{r.ip || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </div>
  );
};

/**
 * Call-drop recovery across every workspace.
 *
 * Operator questions only: is email actually configured, is anybody draining
 * the approval queue, and which tenant is seeing sends fail. The per-workspace
 * funnel lives in each workspace's own analytics; this is the rollup.
 */
const RecoveryTab: React.FC = () => {
  const { t } = useI18n();
  const [data, setData] = useState<AdminRecovery | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<AdminRecovery>('/admin/recovery', { days: 30 })
      .then(setData)
      .catch((e) => setError(errorText(e)));
  }, []);

  if (error) return <ErrorBanner message={error} />;
  if (!data) return <FullPageSpinner />;

  const stale = data.oldestPendingApprovalAt;
  return (
    <div className="space-y-5">
      {!data.emailConfigured && (
        <ErrorBanner message={t('No email provider is configured, so no recovery email can leave the platform.')} />
      )}
      {stale && (
        <Card>
          <p className="text-sm text-text-primary">
            {t('The oldest draft has been waiting for review since')}{' '}
            <span className="num-mono">{fmtDateTime(stale)}</span>{t('. Every sequence behind it is paused until somebody decides.')}
          </p>
        </Card>
      )}

      <RecoveryFunnel stats={data.totals} title={t('Platform recovery · last {days} days', { days: data.days })} />

      <Card padding="none">
        <div className="px-5 py-4 border-b border-border-hairline">
          <h2 className="text-sm font-semibold">{t('By workspace')}</h2>
        </div>
        {data.byTenant.length === 0 ? (
          <p className="p-6 text-sm text-text-muted">{t('No workspace has had a dropped call in this period.')}</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-xs text-text-muted">
                <tr>
                  <th className="px-5 py-2.5 font-medium">{t('Workspace')}</th>
                  <th className="px-3 py-2.5 font-medium text-right">{t('Drops')}</th>
                  <th className="px-3 py-2.5 font-medium text-right">{t('Sent')}</th>
                  <th className="px-3 py-2.5 font-medium text-right">{t('Replies')}</th>
                  <th className="px-3 py-2.5 font-medium text-right">{t('Recovered')}</th>
                  <th className="px-3 py-2.5 font-medium text-right">{t('Bounced')}</th>
                  <th className="px-3 py-2.5 font-medium text-right">{t('Failed')}</th>
                  <th className="px-5 py-2.5 font-medium text-right">{t('Awaiting review')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-hairline">
                {data.byTenant.map((r) => (
                  <tr key={r.tenantId}>
                    <td className="px-5 py-2.5">{r.tenantName}</td>
                    <td className="px-3 py-2.5 text-right num-mono">{r.immediateDrops}</td>
                    <td className="px-3 py-2.5 text-right num-mono">{r.emailsSent}</td>
                    <td className="px-3 py-2.5 text-right num-mono">{r.replies}</td>
                    <td className="px-3 py-2.5 text-right num-mono">
                      {r.recoveredLeads}
                      <span className="text-text-muted"> · {r.recoveryRate}%</span>
                    </td>
                    <td className="px-3 py-2.5 text-right num-mono">{r.bounced}</td>
                    <td className="px-3 py-2.5 text-right num-mono">{r.failedSends}</td>
                    <td className="px-5 py-2.5 text-right num-mono">{r.pendingApprovals}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
};

export const AdminPage: React.FC = () => {
  const { t } = useI18n();
  const [params, setParams] = useSearchParams();
  const tab = params.get('tab') || 'overview';
  return (
    <div className="space-y-5">
      <PageHeader
        title={t('Platform control')}
        subtitle={t('Workspaces, offering approvals, fraud monitoring and the full audit trail across every tenant.')}
      />
      <Tabs
        tabs={[
          { id: 'overview', label: t('Overview') },
          { id: 'tenants', label: t('Workspaces') },
          { id: 'approvals', label: t('Approvals') },
          { id: 'campaigns', label: t('Campaigns') },
          { id: 'fraud', label: t('Fraud') },
          { id: 'recovery', label: t('Recovery') },
          { id: 'audit', label: t('Audit log') }
        ]}
        active={tab}
        onChange={(id) => setParams({ tab: id })}
      />
      {tab === 'overview' && <OverviewTab />}
      {tab === 'tenants' && <TenantsTab />}
      {tab === 'approvals' && <ApprovalsTab />}
      {tab === 'campaigns' && <CampaignsTab />}
      {tab === 'fraud' && <FraudTab />}
      {tab === 'recovery' && <RecoveryTab />}
      {tab === 'audit' && <AuditTab />}
    </div>
  );
};
