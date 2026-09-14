import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Check, ShieldAlert, X } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Input, Select, Textarea } from '../components/ui/Field';
import { EmptyState, ErrorBanner, FullPageSpinner, PageHeader, Stat, StatusBadge, Tabs } from '../components/ui/Common';
import { api, errorText } from '../lib/api';
import type { AdminTenant, AuditEntry, BusinessProfile, FraudFlag, Tenant } from '../lib/types';
import { fmtDate, fmtDateTime } from '../lib/format';

const OverviewTab: React.FC = () => {
  const [o, setO] = useState<Record<string, number> | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    api.get<Record<string, number>>('/admin/overview').then(setO).catch((e) => setError(errorText(e)));
  }, []);
  if (!o) return error ? <ErrorBanner message={error} /> : <FullPageSpinner />;
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
      <Stat label="Workspaces" value={o.tenants} hint={`${o.activeTrials} on trial · ${o.paying} paying`} />
      <Stat label="MRR" value={`$${o.mrr}`} />
      <Stat label="Users" value={o.users} />
      <Stat label="Suspended" value={o.suspended} tone="text-coral" />
      <Stat label="Leads (all time)" value={o.leadsTotal} />
      <Stat label="Calls this month" value={o.callsThisMonth} hint={`${o.voiceMinutesThisMonth} voice minutes`} />
      <Stat label="AI requests (month)" value={o.aiRequestsThisMonth} />
      <Stat label="Needs attention" value={o.pendingApprovals + o.openFraudFlags} hint={`${o.pendingApprovals} approvals · ${o.openFraudFlags} fraud flags`} tone="text-amber-600" />
    </div>
  );
};

const TenantsTab: React.FC = () => {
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
    <Card padding="none">
      <ErrorBanner message={error} className="m-4" />
      <div className="overflow-x-auto">
        <table className="w-full text-sm min-w-[900px]">
          <thead className="text-left text-xs text-text-muted border-b border-border-hairline">
            <tr>
              <th className="px-5 py-3 font-medium">Workspace</th>
              <th className="px-3 py-3 font-medium">Plan</th>
              <th className="px-3 py-3 font-medium">Validation</th>
              <th className="px-3 py-3 font-medium">Usage (month)</th>
              <th className="px-3 py-3 font-medium">Status</th>
              <th className="px-5 py-3 font-medium text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border-hairline">
            {rows.map((t) => (
              <tr key={t.id}>
                <td className="px-5 py-3">
                  <div className="font-medium">{t.name}</div>
                  <div className="text-xs text-text-muted">
                    {t.ownerEmail} · {t.accountType} · since {fmtDate(t.createdAt)}
                  </div>
                </td>
                <td className="px-3 py-3 w-40">
                  <Select value={t.plan} onChange={(e) => patch(t.id, { plan: e.target.value })}>
                    {['trial', 'starter', 'growth', 'enterprise'].map((p) => (
                      <option key={p} value={p}>
                        {p}
                      </option>
                    ))}
                  </Select>
                  {t.plan === 'trial' && <div className="text-[11px] text-text-muted mt-1">ends {fmtDate(t.trialEndsAt)}</div>}
                </td>
                <td className="px-3 py-3">
                  <StatusBadge status={t.validationStatus} />
                </td>
                <td className="px-3 py-3 text-xs">
                  {t.usage.leads}/{t.leadQuota} leads · {t.usage.voiceMinutes}/{t.voiceMinutesQuota} min · {t.usage.aiRequests} AI
                </td>
                <td className="px-3 py-3">
                  <StatusBadge status={t.status} />
                </td>
                <td className="px-5 py-3 text-right whitespace-nowrap space-x-2">
                  {t.plan === 'trial' && (
                    <Button size="sm" variant="ghost" onClick={() => patch(t.id, { extendTrialDays: 14 })}>
                      +14d trial
                    </Button>
                  )}
                  <Button
                    size="sm"
                    variant={t.status === 'active' ? 'outline' : 'brand'}
                    onClick={() => (t.status === 'active' ? confirm(`Suspend ${t.name}?`) && patch(t.id, { status: 'suspended' }) : patch(t.id, { status: 'active' }))}
                  >
                    {t.status === 'active' ? 'Suspend' : 'Reactivate'}
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
};

const ApprovalsTab: React.FC = () => {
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
  if (rows.length === 0) return <Card><EmptyState icon={<Check className="w-5 h-5" />} title="No offerings waiting for review" /></Card>;
  return (
    <div className="space-y-4">
      <ErrorBanner message={error} />
      {rows.map((p) => (
        <Card key={p.id} className="space-y-3">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h3 className="text-base font-semibold">{p.companyName || p.tenant.name}</h3>
              <p className="text-xs text-text-muted">
                {p.website || 'no website'} · {p.industry} · analysed {fmtDateTime(p.analyzedAt)}
              </p>
            </div>
            <span className="text-xs text-amber-700">AI confidence {Math.round(p.validationConfidence * 100)}%</span>
          </div>
          <p className="text-sm">{p.description}</p>
          <div className="text-sm text-text-secondary">
            <strong>Offerings:</strong> {p.services.map((s) => s.name).join(', ') || '—'}
          </div>
          <div className="p-3 bg-warning-tint rounded-xl text-sm">
            <strong>AI note:</strong> {p.validationReason || '—'}
          </div>
          <Textarea rows={2} placeholder="Note to the customer (optional)" value={notes[p.tenant.id] || ''} onChange={(e) => setNotes({ ...notes, [p.tenant.id]: e.target.value })} />
          <div className="flex justify-end gap-2">
            <Button variant="outline" leftIcon={<X className="w-4 h-4" />} onClick={() => decide(p.tenant.id, 'reject')}>
              Reject
            </Button>
            <Button leftIcon={<Check className="w-4 h-4" />} onClick={() => decide(p.tenant.id, 'approve')}>
              Approve for AI selling
            </Button>
          </div>
        </Card>
      ))}
    </div>
  );
};

const FraudTab: React.FC = () => {
  const [rows, setRows] = useState<FraudFlag[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = () => api.get<FraudFlag[]>('/admin/fraud').then(setRows).catch((e) => setError(errorText(e)));
  useEffect(() => {
    load();
  }, []);
  if (!rows) return error ? <ErrorBanner message={error} /> : <FullPageSpinner />;
  if (rows.length === 0) return <Card><EmptyState icon={<ShieldAlert className="w-5 h-5" />} title="No open fraud flags" description="Signup velocity, disposable emails and abnormal call volume are monitored automatically." /></Card>;
  return (
    <Card padding="none">
      <ul className="divide-y divide-border-hairline">
        {rows.map((f) => (
          <li key={f.id} className="flex items-center justify-between gap-3 px-5 py-3">
            <span>
              <span className="flex items-center gap-2">
                <StatusBadge status={f.severity} />
                <span className="text-sm font-medium">{f.rule.replace(/_/g, ' ')}</span>
              </span>
              <span className="block text-xs text-text-muted mt-0.5">
                {f.detail} · {fmtDateTime(f.createdAt)}
              </span>
            </span>
            <Button size="sm" variant="outline" onClick={() => api.post(`/admin/fraud/${f.id}/resolve`).then(load)}>
              Resolve
            </Button>
          </li>
        ))}
      </ul>
    </Card>
  );
};

const AuditTab: React.FC = () => {
  const [rows, setRows] = useState<AuditEntry[] | null>(null);
  const [filter, setFilter] = useState('');
  useEffect(() => {
    api.get<AuditEntry[]>('/admin/audit', { limit: 300 }).then(setRows);
  }, []);
  if (!rows) return <FullPageSpinner />;
  const visible = rows.filter((r) => !filter || `${r.action} ${r.actorEmail} ${r.targetType}`.toLowerCase().includes(filter.toLowerCase()));
  return (
    <div className="space-y-3">
      <Input placeholder="Filter by action or user…" value={filter} onChange={(e) => setFilter(e.target.value)} className="max-w-sm" />
      <Card padding="none">
        <div className="overflow-x-auto">
          <table className="w-full text-sm min-w-[760px]">
            <thead className="text-left text-xs text-text-muted border-b border-border-hairline">
              <tr>
                <th className="px-5 py-2.5 font-medium">When</th>
                <th className="px-3 py-2.5 font-medium">Actor</th>
                <th className="px-3 py-2.5 font-medium">Action</th>
                <th className="px-3 py-2.5 font-medium">Target</th>
                <th className="px-5 py-2.5 font-medium">IP</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-hairline">
              {visible.map((r) => (
                <tr key={r.id}>
                  <td className="px-5 py-2 whitespace-nowrap text-xs">{fmtDateTime(r.createdAt)}</td>
                  <td className="px-3 py-2 text-xs">{r.actorEmail}</td>
                  <td className="px-3 py-2">
                    <code className="text-xs">{r.action}</code>
                  </td>
                  <td className="px-3 py-2 text-xs text-text-muted">{r.targetType ? `${r.targetType} ${r.targetId || ''}` : '—'}</td>
                  <td className="px-5 py-2 text-xs text-text-muted">{r.ip || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};

export const AdminPage: React.FC = () => {
  const [params, setParams] = useSearchParams();
  const tab = params.get('tab') || 'overview';
  return (
    <div className="space-y-6">
      <PageHeader title="Platform administration" subtitle="Workspaces, offering approvals, fraud monitoring and audit trail." />
      <Tabs
        tabs={[
          { id: 'overview', label: 'Overview' },
          { id: 'tenants', label: 'Workspaces' },
          { id: 'approvals', label: 'Approvals' },
          { id: 'fraud', label: 'Fraud' },
          { id: 'audit', label: 'Audit log' }
        ]}
        active={tab}
        onChange={(id) => setParams({ tab: id })}
      />
      {tab === 'overview' && <OverviewTab />}
      {tab === 'tenants' && <TenantsTab />}
      {tab === 'approvals' && <ApprovalsTab />}
      {tab === 'fraud' && <FraudTab />}
      {tab === 'audit' && <AuditTab />}
    </div>
  );
};
