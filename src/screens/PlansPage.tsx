import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { clsx } from 'clsx';
import { Check } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Toggle } from '../components/ui/Field';
import { ErrorBanner, FullPageSpinner, InfoBanner, PageHeader } from '../components/ui/Common';
import { api, errorText } from '../lib/api';
import { useAuth } from '../lib/auth';
import type { Plan, PlanChangeResult, Subscription, Tenant } from '../lib/types';
import { daysLeft } from '../lib/format';
import { useI18n } from '../lib/i18n';

const Usage: React.FC<{ label: string; used: number; total: number; tone?: 'accent' | 'schedule' }> = ({ label, used, total, tone = 'accent' }) => {
  const pct = total ? Math.min(100, (used / total) * 100) : 0;
  return (
    <div>
      <div className="flex justify-between text-sm mb-1">
        <span>{label}</span>
        <span className="num-mono">
          {used} / {total}
        </span>
      </div>
      <div className="h-2 bg-canvas rounded-full overflow-hidden">
        <div className={clsx('h-full rounded-full', pct > 90 ? 'bg-coral' : tone === 'schedule' ? 'bg-schedule' : 'bg-accent')} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
};

export const PlansPage: React.FC = () => {
  const { t } = useI18n();
  const { setTenant } = useAuth();
  const [params, setParams] = useSearchParams();
  const [plans, setPlans] = useState<Plan[]>([]);
  const [sub, setSub] = useState<Subscription | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = () =>
    Promise.all([api.get<Plan[]>('/billing/plans'), api.get<Subscription>('/billing/subscription')]).then(([p, s]) => {
      setPlans(p);
      setSub(s);
    });

  useEffect(() => {
    const sessionId = params.get('session_id');
    const confirm = sessionId
      ? api.post<Tenant>(`/billing/confirm?session_id=${encodeURIComponent(sessionId)}`).then((ten) => {
          setTenant(ten);
          setNotice(t('Payment received — your plan is active.'));
          setParams({});
        })
      : Promise.resolve();
    confirm.catch((e) => setError(errorText(e))).finally(() => load().catch((e) => setError(errorText(e))));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const choose = async (plan: Plan) => {
    setBusy(plan.id);
    setError(null);
    try {
      const res = await api.post<PlanChangeResult>('/billing/change-plan', { plan: plan.id });
      if (res.tenant) {
        setTenant(res.tenant);
        setNotice(t('You\'re on {plan}. It is billed by invoice; no card was charged.', { plan: plan.name }));
        await load();
        return;
      }
      if (!res.checkoutUrl) throw new Error('Checkout is unavailable. Your current plan has not changed.');
      window.location.href = res.checkoutUrl;
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(null);
    }
  };

  const setProducts = async (patch: Partial<{ leadGenEnabled: boolean; callingEnabled: boolean; continuousDiscovery: boolean }>) => {
    if (!sub) return;
    const ten = sub.tenant;
    try {
      const updated = await api.put<Tenant>('/business/products', {
        leadGenEnabled: ten.leadGenEnabled,
        callingEnabled: ten.callingEnabled,
        continuousDiscovery: ten.continuousDiscovery,
        ...patch
      });
      setTenant(updated);
      setSub({ ...sub, tenant: updated });
    } catch (e) {
      setError(errorText(e));
    }
  };

  if (!sub) return error ? <ErrorBanner message={error} /> : <FullPageSpinner />;
  const ten = sub.tenant;

  return (
    <div className="space-y-6">
      <PageHeader title={t('page.plans.title')} subtitle={t('page.plans.subtitle')} />
      <ErrorBanner message={error} />
      {notice && <InfoBanner tone="success">{notice}</InfoBanner>}
      {sub.trialExpired && <InfoBanner tone="warning">{t('Your free trial has ended. Choose a plan to keep discovering and calling.')}</InfoBanner>}
      {sub.paymentProvider === 'invoice' && (
        <InfoBanner>{t('Card payments are not connected. A plan you choose applies straight away and is billed by invoice; no card is charged here.')}</InfoBanner>
      )}
      {!sub.paymentProvider && (
        <InfoBanner>{t('Paid plan changes are unavailable because payment processing is not configured. Contact the platform administrator. Your current plan and usage limits have not changed.')}</InfoBanner>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="space-y-4">
          <div>
            <div className="text-[11px] font-semibold uppercase tracking-wider text-text-muted">{t('Current plan')}</div>
            <div className="text-xl font-bold mt-1">{t(sub.plan.name)}</div>
            {ten.plan === 'trial' && <div className="text-sm text-text-secondary">{t('{n} days left', { n: daysLeft(ten.trialEndsAt) })}</div>}
          </div>
          <Usage label={t('Leads this month')} used={sub.usage.leads} total={ten.leadQuota} />
          <Usage label={t('Voice minutes this month')} used={sub.usage.voiceMinutes} total={ten.voiceMinutesQuota} tone="schedule" />
          <p className="text-xs text-text-muted">
            {t('{ai} AI requests · {runs} discovery runs · {api} API calls this month', { ai: sub.usage.aiRequests, runs: sub.usage.discoveryRuns, api: sub.usage.apiRequests })}
          </p>
        </Card>
        <Card className="lg:col-span-2 space-y-4">
          <h2 className="text-sm font-semibold">{t('Products')}</h2>
          <Toggle checked={ten.leadGenEnabled} onChange={(v) => setProducts({ leadGenEnabled: v })} label={t('Lead Generation')} description={t('Discover, enrich and qualify public requirements with source links.')} />
          <Toggle checked={ten.callingEnabled} onChange={(v) => setProducts({ callingEnabled: v })} label={t('AI Calling')} description={t('Multilingual AI voice agent for outbound and inbound qualification calls.')} />
          <Toggle
            checked={ten.continuousDiscovery}
            disabled={!sub.plan.continuousDiscovery || !ten.leadGenEnabled}
            onChange={(v) => setProducts({ continuousDiscovery: v })}
            label={t('Continuous discovery')}
            description={sub.plan.continuousDiscovery ? t('Automatic re-scans every {n} hours with your last search criteria.', { n: sub.plan.discoveryIntervalHours }) : t('Available on Growth and above.')}
          />
        </Card>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        {plans.map((p) => {
          const current = p.id === ten.plan;
          return (
            <Card key={p.id} className={clsx('flex flex-col', current && 'border-accent ring-2 ring-accent/20')}>
              <div className="text-sm font-semibold">{t(p.name)}</div>
              <div className="mt-2">
                <span className="text-3xl font-black num-mono">${p.priceMonthly}</span>
                <span className="text-sm text-text-muted">{t('/mo')}</span>
              </div>
              <ul className="mt-4 space-y-2 text-sm flex-1">
                {p.features.map((f) => (
                  <li key={f} className="flex gap-2">
                    <Check className="w-4 h-4 text-success shrink-0 mt-0.5" />
                    {t(f)}
                  </li>
                ))}
              </ul>
              <div className="mt-5">
                {current ? (
                  <Button variant="outline" className="w-full" disabled>
                    {t('Current plan')}
                  </Button>
                ) : p.id === 'trial' ? null : (
                  <Button variant="upgrade" className="w-full" disabled={!sub.paymentProvider || busy !== null} isLoading={busy === p.id} onClick={() => choose(p)}>
                    {sub.paymentProvider ? t('Choose {plan}', { plan: t(p.name) }) : t('Payment unavailable')}
                  </Button>
                )}
              </div>
            </Card>
          );
        })}
      </div>
    </div>
  );
};
