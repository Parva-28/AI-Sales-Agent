import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { clsx } from 'clsx';
import { ArrowLeft, ArrowRight, Check, Compass, Eye, FileText, Globe, PhoneCall, Sparkles, Upload, X } from 'lucide-react';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { Input, Label, Textarea, Toggle } from '../components/ui/Field';
import { ErrorBanner, FullPageSpinner, InfoBanner } from '../components/ui/Common';
import { ProfileEditor, toDraft, type ProfileDraft } from '../components/shared/ProfileEditor';
import { ValidationCard } from '../components/shared/ValidationCard';
import { OpportunityPreview } from '../components/shared/OpportunityPreview';
import { api, errorText } from '../lib/api';
import { useAuth } from '../lib/auth';
import { usePersona } from '../lib/persona';
import { useI18n } from '../lib/i18n';
import type { BusinessProfile, DiscoveryRun, Plan, PlanChangeResult, Subscription, Tenant } from '../lib/types';

const ANALYZE_STEPS = [
  'Reading your website and documents…',
  'Identifying your products and services…',
  'Defining your ideal customer profile…',
  'Writing search phrases buyers use…',
  'Preparing call FAQs and validating your offering…'
];

const INDIVIDUAL_STEPS = [
  'Reading your profile, CV and portfolio…',
  'Identifying your skills and services…',
  'Working out who hires people like you…',
  'Writing search phrases clients use…',
  'Preparing FAQs and validating your offering…'
];

/** Puts a JSX element where a translated sentence has its single {placeholder}. */
const withSlot = (text: string, slot: React.ReactNode) => {
  const [before, after = ''] = text.split(/\{\w+\}/);
  return (
    <>
      {before}
      {slot}
      {after}
    </>
  );
};

export const OnboardingPage: React.FC = () => {
  const navigate = useNavigate();
  const { tenant, refresh, setTenant, logout } = useAuth();
  const { individual } = usePersona();
  const { t } = useI18n();
  const steps = individual ? INDIVIDUAL_STEPS : ANALYZE_STEPS;
  const [step, setStep] = useState<1 | 2 | 3 | 4>(1);
  const [profile, setProfile] = useState<BusinessProfile | null>(null);
  const [draft, setDraft] = useState<ProfileDraft | null>(null);
  const [loading, setLoading] = useState(true);
  const [website, setWebsite] = useState('');
  const [description, setDescription] = useState('');
  const [files, setFiles] = useState<File[]>([]);
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [products, setProducts] = useState({ leadGen: true, calling: true, continuous: true });
  // Individuals decide here whether companies may find them — never a hidden step later.
  const [visible, setVisible] = useState(true);
  const [previewRun, setPreviewRun] = useState<DiscoveryRun | null>(null);
  const [plans, setPlans] = useState<Plan[]>([]);
  const [payment, setPayment] = useState<Subscription['paymentProvider']>(null);
  const [plan, setPlan] = useState<string>('trial');
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    api
      .get<BusinessProfile>('/business/profile')
      .then((p) => {
        setProfile(p);
        setWebsite(p.website);
        if (p.analyzedAt) {
          setDraft(toDraft(p));
          setStep(2);
        }
      })
      .catch((e) => setError(errorText(e)))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (step !== 4 || plans.length) return;
    Promise.all([api.get<Plan[]>('/billing/plans'), api.get<Subscription>('/billing/subscription')])
      .then(([p, sub]) => {
        setPlans(p);
        setPayment(sub.paymentProvider);
        setPlan(sub.tenant.plan);
      })
      .catch((e) => setError(errorText(e)));
  }, [step, plans.length]);

  useEffect(() => {
    if (tenant) setProducts({ leadGen: tenant.leadGenEnabled, calling: tenant.callingEnabled, continuous: tenant.continuousDiscovery });
  }, [tenant]);

  const analyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    setProgress(0);
    const timer = setInterval(() => setProgress((p) => Math.min(p + 1, ANALYZE_STEPS.length - 1)), 4000);
    try {
      const fd = new FormData();
      fd.append('website', website);
      fd.append('description', description);
      files.forEach((f) => fd.append('files', f));
      const p = await api.post<BusinessProfile>('/business/analyze', fd);
      setProfile(p);
      setDraft(toDraft(p));
      setStep(2);
      if (p.fetchErrors?.length) setError(t("Some pages couldn't be read: {pages}", { pages: p.fetchErrors.slice(0, 2).join('; ') }));
    } catch (err) {
      setError(errorText(err));
    } finally {
      clearInterval(timer);
      setBusy(false);
    }
  };

  // AI Calling Only: someone bringing their own list needs no website crawl, and on a
  // server with no AI key /analyze cannot run at all. Their own words go in as written.
  const manualSetup = async () => {
    setError(null);
    setBusy(true);
    try {
      const p = await api.post<BusinessProfile>('/business/manual', {
        companyName: tenant?.name || '',
        description
      });
      setProfile(p);
      setDraft(toDraft(p));
      setStep(2);
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  };

  const saveProfile = async () => {
    if (!draft) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await api.put<BusinessProfile>('/business/profile', draft);
      if (updated.validationStatus !== profile?.validationStatus) await refresh();
      setProfile(updated);
      setStep(3);
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  };

  const finish = async () => {
    setBusy(true);
    setError(null);
    try {
      const updated = await api.put<Tenant>('/business/products', {
        leadGenEnabled: products.leadGen,
        callingEnabled: products.calling,
        continuousDiscovery: products.continuous
      });
      setTenant(updated);
      if (individual) {
        // Publishing needs a headline and at least one skill; if the AI could not fill
        // them the person still lands in the app and can publish from My profile.
        await api.put('/talent/me', { published: visible }).catch(() => undefined);
      }
      if (plan !== updated.plan && plan !== 'trial') {
        const res = await api.post<PlanChangeResult>('/billing/change-plan', { plan });
        if (res.checkoutUrl) {
          window.location.href = res.checkoutUrl;
          return;
        }
      }
      await refresh();
      const found = previewRun?.status === 'completed' && previewRun.leadsCreated > 0 ? previewRun.id : null;
      navigate(!products.leadGen ? '/leads/import' : found ? `/leads?runId=${found}` : '/discover', { replace: true });
    } catch (err) {
      setError(errorText(err));
      setBusy(false);
    }
  };

  if (loading) return <FullPageSpinner />;
  return (
    <div className="min-h-screen bg-canvas pt-[env(safe-area-inset-top)]">
      <header className="h-16 px-4 sm:px-8 flex items-center justify-between border-b border-border-hairline bg-surface">
        <span className="font-display text-base font-bold tracking-tight">
          {t('KHOJ.AI')} <span className="script-indic">{t('खोज.AI')}</span>
        </span>
        <div className="flex items-center gap-4">
          <ol className="hidden sm:flex items-center gap-2 text-xs">
            {[individual ? t('Your profile') : t('Your business'), t('Review'), t('Opportunities'), t('Plan')].map((label, i) => (
              <li
                key={label}
                className={clsx(
                  'px-3 py-1 rounded-full',
                  step === i + 1 ? 'bg-darknav text-white font-semibold' : step > i + 1 ? 'bg-success-tint text-success' : 'text-text-muted'
                )}
              >
                {i + 1}. {label}
              </li>
            ))}
          </ol>
          <button onClick={logout} className="text-xs text-text-muted hover:text-text-primary">
            {t('common.signOut')}
          </button>
        </div>
      </header>

      <div className="max-w-3xl mx-auto p-4 sm:p-8 space-y-6">
        <ErrorBanner message={error} />

        {step === 1 && (
          <form onSubmit={analyze} className="space-y-6">
            <div>
              <h1 className="text-2xl font-bold tracking-tight">{individual ? t('Teach the AI about your work') : t('Teach the AI about your business')}</h1>
              <p className="text-sm text-text-secondary mt-1">
                {individual
                  ? t('Share your portfolio or personal website, a short description of what you do, or your CV. The AI works out your skills, who hires people like you, and where clients post projects, contracts and roles.')
                  : t('Share your website, a short description, or documents (brochures, service decks, price lists). The AI works out what you sell, who buys it and where they post their requirements.')}
              </p>
            </div>
            <Card className="space-y-5">
              <div>
                <Label htmlFor="website">
                  <Globe className="w-3.5 h-3.5 inline mr-1 -mt-0.5" />
                  {individual ? t('Portfolio or personal website') : t('Company website')}
                </Label>
                <Input id="website" value={website} onChange={(e) => setWebsite(e.target.value)} placeholder={individual ? 'https://yourportfolio.com' : 'https://yourcompany.com'} />
              </div>
              <div>
                <Label htmlFor="desc" hint={t('optional if you give a website')}>
                  {individual ? t('Describe your skills and services') : t('Describe your products / services')}
                </Label>
                <Textarea
                  id="desc"
                  rows={5}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder={
                    individual
                      ? t("e.g. Freelance Power BI and SQL developer with 6 years' experience. I build dashboards and data models for startups and SMEs, remote, 20 hours a week. You can paste your LinkedIn About and Experience sections here.")
                      : t('e.g. We are an IT company specialising in Microsoft 365 and SharePoint: migrations, intranets, Power Automate workflows, for mid-size companies in India and the UK.')
                  }
                />
              </div>
              <div>
                <Label hint={t('PDF, DOCX, TXT, CSV, XLSX · up to 5 files, 10 MB each')}>{individual ? t('CV, portfolio or service sheet') : t('Business documents')}</Label>
                <input
                  ref={fileRef}
                  type="file"
                  multiple
                  accept=".pdf,.docx,.txt,.md,.csv,.xlsx"
                  className="hidden"
                  onChange={(e) => setFiles([...files, ...Array.from(e.target.files || [])].slice(0, 5))}
                />
                <button
                  type="button"
                  onClick={() => fileRef.current?.click()}
                  className="w-full flex flex-col items-center gap-1.5 p-5 border-2 border-dashed border-border-hairline rounded-2xl hover:bg-canvas text-sm text-text-secondary"
                >
                  <Upload className="w-5 h-5 text-accent" />
                  {t('Choose files')}
                </button>
                {files.length > 0 && (
                  <ul className="mt-3 space-y-1.5">
                    {files.map((f, i) => (
                      <li key={i} className="flex items-center justify-between gap-2 text-sm px-3 py-2 bg-canvas rounded-xl">
                        <span className="flex items-center gap-2 truncate">
                          <FileText className="w-4 h-4 text-text-muted shrink-0" />
                          {f.name}
                        </span>
                        <button type="button" onClick={() => setFiles(files.filter((_, idx) => idx !== i))} aria-label={t('Remove {name}', { name: f.name })}>
                          <X className="w-4 h-4 text-text-muted" />
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </Card>
            {busy && (
              <InfoBanner icon={<Sparkles className="w-4 h-4 animate-pulse" />}>
                <strong>{t(steps[progress])}</strong> {t('This usually takes 20–40 seconds.')}
              </InfoBanner>
            )}
            <div className="flex flex-wrap items-center justify-between gap-3">
              {profile?.analyzedAt ? (
                <Button type="button" variant="ghost" onClick={() => setStep(2)} leftIcon={<ArrowLeft className="w-4 h-4" />}>
                  {t('Back to review')}
                </Button>
              ) : (
                <span />
              )}
              <div className="flex flex-wrap items-center gap-3">
                <Button type="button" variant="outline" isLoading={busy} disabled={!description.trim()} onClick={manualSetup}>
                  {t('Continue without AI')}
                </Button>
                <Button
                  type="submit"
                  size="lg"
                  isLoading={busy}
                  disabled={!website.trim() && !description.trim() && files.length === 0}
                  leftIcon={<Sparkles className="w-4 h-4" />}
                >
                  {individual ? t('Analyze my profile') : t('Analyze my business')}
                </Button>
              </div>
            </div>
            <p className="text-xs text-text-secondary">
              {withSlot(
                t('Bringing your own list for AI calling? Write what you sell above and choose {button}. Your description is saved as you wrote it, and an administrator reviews the offering before calling is enabled.'),
                <strong>{t('Continue without AI')}</strong>
              )}
            </p>
          </form>
        )}

        {step === 2 && draft && profile && (
          <div className="space-y-6">
            <div>
              <h1 className="text-2xl font-bold tracking-tight">{t("Here's what the AI understood")}</h1>
              <p className="text-sm text-text-secondary mt-1">{t("Correct anything that's off — this drives lead discovery, scoring and every AI call.")}</p>
            </div>
            <ValidationCard profile={profile} onChange={setProfile} />
            {profile.sourceDocuments.length > 0 && (
              <p className="text-xs text-text-muted">
                {t('Read from:')}{' '}
                {profile.sourceDocuments
                  .map((d) => d.title || d.filename || d.url)
                  .filter(Boolean)
                  .slice(0, 6)
                  .join(' · ')}
              </p>
            )}
            <ProfileEditor value={draft} onChange={setDraft} individual={individual} />
            <div className="flex justify-between sticky bottom-0 py-4 bg-canvas/95 backdrop-blur">
              <Button variant="ghost" onClick={() => setStep(1)} leftIcon={<ArrowLeft className="w-4 h-4" />}>
                {t('Re-analyze')}
              </Button>
              <Button size="lg" isLoading={busy} onClick={saveProfile} rightIcon={<ArrowRight className="w-4 h-4" />}>
                {t('Save & continue')}
              </Button>
            </div>
          </div>
        )}

        {step === 3 && profile && (
          <div className="space-y-6">
            <div>
              <h1 className="text-2xl font-bold tracking-tight">{individual ? t('Opportunities for you, right now') : t('Opportunities for your business, right now')}</h1>
              <p className="text-sm text-text-secondary mt-1">
                {individual
                  ? t('The AI worked out where clients who need your skills post. Press Run discovery to search there. You get real, public posts, each linked to the original.')
                  : t('The AI worked out where buyers of what you sell post their requirements. Press Run discovery to search there. You get real, public posts, each linked to the original.')}
              </p>
            </div>
            <OpportunityPreview profile={profile} individual={individual} onProfile={setProfile} onRun={setPreviewRun} />
            <div className="flex justify-between sticky bottom-0 py-4 bg-canvas/95 backdrop-blur">
              <Button variant="ghost" onClick={() => setStep(2)} leftIcon={<ArrowLeft className="w-4 h-4" />}>
                {t('Back')}
              </Button>
              <Button size="lg" onClick={() => setStep(4)} rightIcon={<ArrowRight className="w-4 h-4" />}>
                {previewRun?.status === 'running' ? t('Continue while it searches') : t('Choose your plan')}
              </Button>
            </div>
          </div>
        )}

        {step === 4 && (
          <div className="space-y-6">
            <div>
              <h1 className="text-2xl font-bold tracking-tight">{t('What do you want the AI to do?')}</h1>
              <p className="text-sm text-text-secondary mt-1">{t('You can change this any time in Plans.')}</p>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {[
                {
                  key: 'leadGen' as const,
                  icon: Compass,
                  title: t('Lead Generation'),
                  body: individual
                    ? t('Find freelance projects, contract and remote roles, tenders and requests that match your skills, each with its source link.')
                    : t('Continuously discover public requirements, enrich and qualify prospects with source links.')
                },
                {
                  key: 'calling' as const,
                  icon: PhoneCall,
                  title: t('AI Calling'),
                  body: individual
                    ? t('A multilingual AI voice agent calls your own client list, qualifies interest and books calls for you.')
                    : t('Multilingual AI voice agent calls your leads (or your uploaded list), qualifies them and books follow-ups.')
                }
              ].map((p) => (
                <button
                  key={p.key}
                  type="button"
                  onClick={() => setProducts({ ...products, [p.key]: !products[p.key] })}
                  className={clsx(
                    'p-5 text-left rounded-3xl border-2 transition-colors',
                    products[p.key] ? 'border-accent bg-accent-tint/40' : 'border-border-hairline bg-surface hover:bg-canvas'
                  )}
                  aria-pressed={products[p.key]}
                >
                  <p.icon className="w-5 h-5 text-accent" />
                  <div className="text-base font-semibold mt-2">{p.title}</div>
                  <p className="text-sm text-text-secondary mt-1">{p.body}</p>
                  <div className="text-xs font-semibold mt-3 text-accent">{products[p.key] ? t('✓ Included') : t('Not included')}</div>
                </button>
              ))}
            </div>
            <p className="text-sm text-text-secondary">
              {products.leadGen && products.calling
                ? t('Leads + Calling: the AI discovers leads and calls the best ones automatically.')
                : products.calling
                ? t('Calling only: upload your own leads (CSV/Excel) and let the AI call them.')
                : products.leadGen
                ? t('Lead generation only: discover, qualify and export leads.')
                : t('Choose at least one product.')}
            </p>
            {products.leadGen && (
              <Card padding="sm">
                <Toggle
                  checked={products.continuous}
                  onChange={(v) => setProducts({ ...products, continuous: v })}
                  label={t('Continuous discovery')}
                  description={t('Re-scan public sources automatically — daily on the free trial, more often on larger plans — and notify you about new opportunities.')}
                />
              </Card>
            )}
            {individual && (
              <Card padding="sm">
                <Toggle
                  checked={visible}
                  onChange={setVisible}
                  label={t('Let companies find me')}
                  description={t('Companies searching for your skills can reach your AI agent. Your email and phone are never shown — you decide whether to meet. You can switch this off any time.')}
                />
                {visible && (
                  <p className="text-xs text-text-secondary mt-2 flex items-start gap-1.5">
                    <Eye className="w-3.5 h-3.5 mt-0.5 shrink-0 text-accent" />
                    {t('Your name, headline, skills and availability become visible to companies on this platform.')}
                  </p>
                )}
              </Card>
            )}
            {plans.length > 0 && (
              <div className="space-y-2">
                <h2 className="text-sm font-semibold">{t('Plan')}</h2>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {plans.map((p) => {
                    const blocked = p.id !== 'trial' && !payment;
                    return (
                      <button
                        key={p.id}
                        type="button"
                        disabled={blocked}
                        onClick={() => setPlan(p.id)}
                        aria-pressed={plan === p.id}
                        className={clsx(
                          'p-4 text-left rounded-2xl border-2 transition-colors disabled:opacity-50',
                          plan === p.id ? 'border-accent bg-accent-tint/40' : 'border-border-hairline bg-surface hover:bg-canvas'
                        )}
                      >
                        <div className="flex items-baseline justify-between gap-2">
                          <span className="font-semibold">{t(p.name)}</span>
                          <span className="num-mono text-sm">{p.priceMonthly ? `$${p.priceMonthly}/mo` : t('Free')}</span>
                        </div>
                        <div className="text-xs text-text-secondary mt-1">
                          {t('{leads} leads · {minutes} voice minutes a month', { leads: p.leads.toLocaleString(), minutes: p.voiceMinutes.toLocaleString() })}
                        </div>
                        {plan === p.id && (
                          <div className="text-xs font-semibold text-accent mt-2 inline-flex items-center gap-1">
                            <Check className="w-3.5 h-3.5" /> {t('Selected')}
                          </div>
                        )}
                      </button>
                    );
                  })}
                </div>
                <p className="text-xs text-text-muted">
                  {payment === 'stripe'
                    ? t('Paid plans go to secure card checkout. The free trial needs no card.')
                    : payment === 'invoice'
                      ? t('Paid plans apply straight away and are billed by invoice. No card is charged here.')
                      : t('Paid plans need payment processing, which this server has not set up. Start on the free trial; you can upgrade later under Plans.')}
                </p>
              </div>
            )}
            <div className="flex justify-between">
              <Button variant="ghost" onClick={() => setStep(3)} leftIcon={<ArrowLeft className="w-4 h-4" />}>
                {t('Back')}
              </Button>
              <Button size="lg" isLoading={busy} disabled={!products.leadGen && !products.calling} onClick={finish} rightIcon={<ArrowRight className="w-4 h-4" />}>
                {t('Go to my workspace')}
              </Button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
