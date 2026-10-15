import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { clsx } from 'clsx';
import {
  ArrowLeft, ExternalLink, Flame, Headphones, Lightbulb, PhoneCall, PhoneOutgoing, RefreshCw, Search, Send, Trash2,
  TrendingUp
} from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Badge } from '../../components/ui/Badge';
import { Modal } from '../../components/ui/Modal';
import { ScoreRing } from '../../components/ui/ScoreRing';
import { Input, Label, Select, Textarea } from '../../components/ui/Field';
import { ErrorBanner, FullPageSpinner, InfoBanner, StatusBadge } from '../../components/ui/Common';
import { ContactDiscovery } from '../../components/shared/ContactDiscovery';
import { AddToCampaignModal } from '../../components/shared/AddToCampaignModal';
import { RecoveryPanel } from '../../components/shared/RecoveryPanel';
import { BookingPanel } from '../../components/shared/BookingPanel';
import { FollowupPanel } from '../../components/shared/FollowupPanel';
import { TransferSwitch } from '../../components/shared/TransferSwitch';
import { LanguageSelect, SwitchingNote } from '../../components/shared/LanguageSelect';
import { api, errorText } from '../../lib/api';
import { useAuth } from '../../lib/auth';
import { OPPORTUNITY_LABELS } from '../../lib/persona';
import type { Call, CrmCard, IntegrationStatus, IntelEvidence, Lead } from '../../lib/types';
import { fmtDate, fmtDateTime, fmtDuration, hostname, titleCase } from '../../lib/format';
import { useI18n } from '../../lib/i18n';

const STATUSES = ['new', 'reviewed', 'in_campaign', 'contacted', 'callback', 'interested', 'not_interested', 'handed_off', 'do_not_call'];
const PROVENANCE: Record<string, string> = {
  source_post: 'from post',
  customer_import: 'imported',
  user: 'edited',
  inferred_from_location: 'inferred',
  company_directory_lookup: 'directory lookup',
  'web_search:tavily': 'web search',
  email_domain: 'from email domain'
};

// Contacts found after the lead was generated say who found them.
const provenanceLabel = (src?: string) =>
  src ? PROVENANCE[src] || (src.startsWith('company_website') ? 'scraped from company site'
    : src.startsWith('hunter_api') ? 'via Hunter API' : src) : null;

const FitBar: React.FC<{ label: string; weight: number; value: number }> = ({ label, weight, value }) => (
  <div>
    <div className="flex justify-between text-xs mb-1">
      <span className="font-medium">
        {label} <span className="text-text-muted">· {weight}%</span>
      </span>
      <span className="num-mono font-semibold">{value}</span>
    </div>
    <div className="h-2 bg-canvas rounded-full overflow-hidden">
      <div className={clsx('h-full rounded-full', value >= 70 ? 'bg-brand' : value >= 45 ? 'bg-accent' : 'bg-coral')} style={{ width: `${value}%` }} />
    </div>
  </div>
);

/** A signal's label, saying whether it was read from a real page or inferred. */
const SignalHeading: React.FC<{ label: string; evidence?: IntelEvidence }> = ({ label, evidence }) => (
  <div className="flex flex-wrap items-center gap-x-2 gap-y-1 mb-1.5">
    <span className="text-xs font-semibold text-text-muted">{label}</span>
    {evidence && (
      <span
        className={clsx(
          'text-[10px] font-mono font-bold uppercase tracking-wider px-1.5 py-0.5 border',
          evidence.basis === 'observed'
            ? 'border-success text-success bg-success-tint/40'
            : 'border-border-hairline text-text-muted'
        )}
      >
        {evidence.basis}
      </span>
    )}
    {evidence?.sources.map((source) => (
      <a
        key={source.url}
        href={source.url}
        target="_blank"
        rel="noreferrer"
        className="text-[11px] text-accent underline truncate max-w-[220px]"
        title={source.url}
      >
        {source.label}
      </a>
    ))}
  </div>
);

export const LeadDetailPage: React.FC = () => {
  const { t } = useI18n();
  const { leadId } = useParams<{ leadId: string }>();
  const navigate = useNavigate();
  const { tenant, validationStatus } = useAuth();
  const [lead, setLead] = useState<Lead | null>(null);
  const [form, setForm] = useState<Partial<Lead>>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [campaignOpen, setCampaignOpen] = useState(false);
  const [dialOpen, setDialOpen] = useState(false);
  const [dialLang, setDialLang] = useState('en');
  const [notice, setNotice] = useState<string | null>(null);
  const [crms, setCrms] = useState<CrmCard[]>([]);

  useEffect(() => {
    api.get<IntegrationStatus>('/integrations').then((s) => setCrms(s.crms.filter((c) => c.connected))).catch(() => undefined);
  }, []);

  const load = () =>
    api
      .get<Lead>(`/leads/${leadId}`)
      .then((l) => {
        setLead(l);
        setForm(l);
        if (l.preferredLanguage) setDialLang(l.preferredLanguage);
      })
      .catch((e) => setError(errorText(e)));

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [leadId]);

  const act = async (name: string, fn: () => Promise<Lead | void>) => {
    setBusy(name);
    setError(null);
    try {
      const res = await fn();
      if (res) setLead((prev) => ({ ...res, calls: prev?.calls }));
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(null);
    }
  };

  const save = () =>
    act('save', async () => {
      const updated = await api.patch<Lead>(`/leads/${leadId}`, {
        prospectName: form.prospectName ?? '',
        title: form.title ?? '',
        companyName: form.companyName ?? '',
        companyWebsite: form.companyWebsite ?? '',
        email: form.email ?? '',
        phone: form.phone ?? '',
        location: form.location ?? '',
        country: form.country ?? '',
        timezone: form.timezone ?? '',
        notes: form.notes ?? '',
        preferredLanguage: form.preferredLanguage ?? ''
      });
      setForm(updated);
      setNotice(t('Saved'));
      setTimeout(() => setNotice(null), 2000);
      return updated;
    });

  const dial = () =>
    act('dial', async () => {
      const call = await api.post<Call>('/calls/dial', { leadId, language: dialLang });
      setDialOpen(false);
      navigate(`/calls/${call.id}`);
    });

  const refreshEnrichment = async () => {
    try {
      const updated = await api.get<Lead>(`/leads/${leadId}`);
      setForm((current) => ({
        ...current,
        email: current.email === lead?.email ? updated.email : current.email,
        phone: current.phone === lead?.phone ? updated.phone : current.phone,
        companyWebsite: current.companyWebsite === lead?.companyWebsite ? updated.companyWebsite : current.companyWebsite,
      }));
      setLead(updated);
    } catch (e) { setError(errorText(e)); }
  };

  if (error && !lead) return <ErrorBanner message={error} />;
  if (!lead) return <FullPageSpinner />;

  const field = (key: keyof Lead, label: string, props: React.InputHTMLAttributes<HTMLInputElement> = {}) => (
    <div>
      <Label>
        {t(label)}
        {provenanceLabel(lead.fieldSources[key as string]) && !(key === 'phone' && lead.fieldSources.phone?.startsWith('hunter_api')) && (
          <span className="ml-1.5 text-[10px] font-medium px-1.5 py-0.5 rounded bg-canvas text-text-muted">{t(provenanceLabel(lead.fieldSources[key as string]) || '')}</span>
        )}
      </Label>
      <Input value={(form[key] as string) || ''} onChange={(e) => setForm({ ...form, [key]: e.target.value })} {...props} />
    </div>
  );

  const canCall = tenant?.callingEnabled && validationStatus === 'approved';

  return (
    <div className="space-y-6">
      <button onClick={() => navigate(-1)} className="text-sm text-text-secondary hover:text-text-primary inline-flex items-center gap-1">
        <ArrowLeft className="w-4 h-4" /> {t('Back')}
      </button>

      <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-4">
        <div className="min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <h1 className="text-2xl font-bold tracking-tight">{lead.prospectName || lead.companyName || t('Unnamed requester')}</h1>
            {lead.isHot && (
              <Badge variant="danger" icon={<Flame className="w-3 h-3" />}>
                {t('Hot')}
              </Badge>
            )}
            <StatusBadge status={lead.status} />
            {lead.opportunityType && <Badge variant="evidence">{t(OPPORTUNITY_LABELS[lead.opportunityType])}</Badge>}
          </div>
          <p className="text-sm text-text-secondary mt-1">{[lead.title, lead.companyName, lead.location].filter(Boolean).join(' · ') || lead.sourcePlatform}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Select
            value={lead.status}
            onChange={(e) => act('status', () => api.patch<Lead>(`/leads/${leadId}`, { status: e.target.value }))}
            className="w-44"
            aria-label={t('Lead status')}
          >
            {STATUSES.map((s) => (
              <option key={s} value={s}>
                {titleCase(s)}
              </option>
            ))}
          </Select>
          <Link to={`/test-call?leadId=${lead.id}`}>
            <Button variant="outline" leftIcon={<Headphones className="w-4 h-4" />}>
              {t('Test call in browser')}
            </Button>
          </Link>
          {crms.map((crm) => (
            <Button
              key={crm.id}
              variant="outline"
              leftIcon={<Send className="w-4 h-4" />}
              isLoading={busy === `crm-${crm.id}`}
              onClick={() => act(`crm-${crm.id}`, async () => {
                await api.post(`/integrations/crm/${crm.id}/push/${leadId}`);
                setNotice(t('Sent to {crm} with a note: the latest AI call summary, or the original post if there is no call yet.', { crm: crm.name }));
                setTimeout(() => setNotice(null), 4000);
              })}
            >
              {t('Send to {crm}', { crm: crm.name })}
            </Button>
          ))}
          {tenant?.callingEnabled && (
            <>
              <Button variant="outline" leftIcon={<PhoneCall className="w-4 h-4" />} onClick={() => setCampaignOpen(true)}>
                {t('Add to campaign')}
              </Button>
              <Button
                variant="secondary"
                leftIcon={<PhoneOutgoing className="w-4 h-4" />}
                disabled={!lead.phone || !canCall}
                title={!lead.phone ? t('Add a phone number first') : !canCall ? t('AI calling needs an approved offering') : ''}
                onClick={() => setDialOpen(true)}
              >
                {t('Call now with AI')}
              </Button>
            </>
          )}
        </div>
      </div>
      <ErrorBanner message={error} />
      {lead.status === 'interested' && (
        <InfoBanner tone="success" icon={<Flame className="w-4 h-4" />}>
          {t('This prospect responded positively — the AI has stopped contacting them. Your team owns the follow-up from here.')}
        </InfoBanner>
      )}
      {/* Public posts often carry no contact details at all. Rather than looking broken, the
          page says so and points at the one route that always works: the post itself. */}
      {!lead.email && !lead.phone && (
        <InfoBanner tone="warning">
          {t('No public email or phone was found for this prospect, so the AI cannot call them.')}
          {lead.companyWebsite || lead.companyName
            ? t(' Contact Discovery below searches their company website, or reach them ')
            : t(' Reach them ')}
          {lead.sourceUrl ? (
            <>
              on{' '}
              <a href={lead.sourceUrl} target="_blank" rel="noreferrer" className="underline font-semibold">
                {lead.sourcePlatform || t('the original post')}
              </a>
              {t(', where they published the requirement.')}
            </>
          ) : (
            t('through the platform where they published the requirement.')
          )}
        </InfoBanner>
      )}

      {/* Prominent on purpose: a lead that lacked an email or phone, and what was found afterwards. */}
      <ContactDiscovery leadId={lead.id} onLeadChanged={refreshEnrichment} />

      {/* grid-cols-1 is minmax(0, 1fr): a bare `grid` sizes its one column to the longest
          unwrapped line, so a truncated call summary widened the page past a phone screen. */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <Card className="space-y-4">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="text-[11px] font-semibold uppercase tracking-wider text-text-muted">{t('Requirement')}</div>
                <h2 className="text-base font-semibold mt-1">{lead.requirementTitle || t('Requirement')}</h2>
              </div>
              {lead.sourceUrl && (
                <a href={lead.sourceUrl} target="_blank" rel="noreferrer">
                  <Button size="sm" variant="outline" rightIcon={<ExternalLink className="w-3.5 h-3.5" />}>
                    {t('Original post')}
                  </Button>
                </a>
              )}
            </div>
            <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-text-secondary">
              <span>
                {t('Source:')} <strong>{lead.sourcePlatform}</strong>
              </span>
              {lead.sourceUrl && <span>{hostname(lead.sourceUrl)}</span>}
              <span>{t('Posted:')} {fmtDate(lead.sourcePostedAt)}</span>
              <span>{t('Found:')} {fmtDate(lead.createdAt)}</span>
              <span>{t('Data confidence:')} {lead.dataConfidence}</span>
            </div>
            {lead.evidenceSnippets.length > 0 && (
              <div className="space-y-1.5">
                {lead.evidenceSnippets.map((s, i) => (
                  <blockquote key={i} className="text-sm border-l-4 border-evidence bg-evidence-tint/60 px-3 py-2 rounded-r-xl">
                    “{s}”
                  </blockquote>
                ))}
              </div>
            )}
            <p className="text-sm text-text-secondary whitespace-pre-line max-h-64 overflow-y-auto">{lead.requirementText || t('No requirement text.')}</p>
          </Card>

          {lead.origin !== 'imported' && (
            <Card>
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-sm font-semibold">{t('Why this lead — opportunity fit')}</h2>
                <Button size="sm" variant="ghost" leftIcon={<RefreshCw className="w-3.5 h-3.5" />} isLoading={busy === 'rescore'} onClick={() => act('rescore', () => api.post<Lead>(`/leads/${leadId}/rescore`))}>
                  {t('Re-score')}
                </Button>
              </div>
              <div className="flex flex-col sm:flex-row gap-6 items-center">
                <ScoreRing score={lead.fit.total} size="lg" label={lead.fit.label} />
                <div className="flex-1 w-full space-y-3">
                  <FitBar label={t('Buying intent')} weight={35} value={lead.fit.intent} />
                  <FitBar label={t('Fits who you serve')} weight={30} value={lead.fit.icp} />
                  <FitBar label={t('Urgency')} weight={20} value={lead.fit.urgency} />
                  <FitBar label={t('Freshness')} weight={15} value={lead.fit.freshness} />
                </div>
              </div>
              {lead.fit.reasoning && <p className="text-sm text-text-secondary mt-4">{lead.fit.reasoning}</p>}
            </Card>
          )}

          <Card>
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-sm font-semibold flex items-center gap-1.5">
                <Lightbulb className="w-4 h-4 text-priority-text" /> {t('Recommended approach')}
              </h2>
              <Button size="sm" variant="outline" isLoading={busy === 'approach'} onClick={() => act('approach', () => api.post<Lead>(`/leads/${leadId}/approach`))}>
                {lead.recommendedApproach ? t('Regenerate') : t('Generate with AI')}
              </Button>
            </div>
            {lead.recommendedApproach ? (
              <div className="space-y-3 text-sm">
                <p className="p-3 bg-canvas rounded-xl">{lead.recommendedApproach.openingMessage}</p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <div className="text-xs font-semibold text-text-muted mb-1">{t('Questions to ask')}</div>
                    <ul className="list-disc pl-5 space-y-1">{lead.recommendedApproach.suggestedQuestions.map((q) => <li key={q}>{q}</li>)}</ul>
                  </div>
                  <div>
                    <div className="text-xs font-semibold text-text-muted mb-1">{t('Likely objections')}</div>
                    <ul className="list-disc pl-5 space-y-1">{lead.recommendedApproach.likelyObjections.map((q) => <li key={q}>{q}</li>)}</ul>
                  </div>
                </div>
                {(lead.recommendedApproach.nextAction || lead.recommendedApproach.bestContactTime) && (
                  <p>
                    {lead.recommendedApproach.nextAction && (
                      <>
                        <strong>{t('Next action:')}</strong> {lead.recommendedApproach.nextAction}
                      </>
                    )}
                    {lead.recommendedApproach.bestContactTime && (
                      <span className="text-text-muted">
                        {lead.recommendedApproach.nextAction ? ' · ' : ''}{t('best time:')} {lead.recommendedApproach.bestContactTime}
                      </span>
                    )}
                  </p>
                )}
              </div>
            ) : (
              <p className="text-sm text-text-muted">{t('Get an AI-written opening, questions and objection handling tailored to this requirement.')}</p>
            )}
          </Card>

          <Card>
            <h2 className="text-sm font-semibold flex items-center gap-1.5 mb-3">
              <TrendingUp className="w-4 h-4 text-priority-text" /> {t('Market intelligence')}
            </h2>
            {lead.marketIntelligence ? (
              <div className="space-y-3 text-sm">
                {lead.marketIntelligence.currentNeed && (
                  <p className="p-3 bg-canvas rounded-xl">{lead.marketIntelligence.currentNeed}</p>
                )}
                {lead.marketIntelligence.techStack.length > 0 && (
                  <div>
                    <SignalHeading label={t('Technology stack')} evidence={lead.marketIntelligence.evidence?.techStack} />
                    <div className="flex flex-wrap gap-1.5">
                      {lead.marketIntelligence.techStack.map((tech) => <Badge key={tech}>{tech}</Badge>)}
                    </div>
                  </div>
                )}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <SignalHeading label={t('Hiring signal')} evidence={lead.marketIntelligence.evidence?.hiringSignal} />
                    <p>{lead.marketIntelligence.hiringSignal || t('No signals detected')}</p>
                  </div>
                  <div>
                    <SignalHeading label={t('Funding signal')} evidence={lead.marketIntelligence.evidence?.fundingSignal} />
                    <p>{lead.marketIntelligence.fundingSignal || t('No signals detected')}</p>
                  </div>
                </div>
                {lead.marketIntelligence.competitorInsight.length > 0 && (
                  <div>
                    <SignalHeading label={t('Competitor insight')} evidence={lead.marketIntelligence.evidence?.competitorInsight} />
                    <ul className="list-disc pl-5 space-y-1">
                      {lead.marketIntelligence.competitorInsight.map((c) => <li key={c}>{c}</li>)}
                    </ul>
                  </div>
                )}
                <p className="text-xs text-text-muted">
                  <strong>{t('Observed')}</strong> {t('signals were read from the linked page just now.')}{' '}
                  <strong>{t('Inferred')}</strong> {t('ones are the AI\'s reading of this requirement — treat those as a lead to check, not a fact.')}
                </p>
              </div>
            ) : (
              <p className="text-sm text-text-muted">
                {t('Generate the recommended approach above. The same pass reads the prospect\'s own website and public job boards for their technology stack and hiring activity, and infers the rest.')}
              </p>
            )}
          </Card>

          {/* Renders itself away until the lead has been called. */}
          <FollowupPanel leadId={lead.id} />

          {/* Renders itself away unless the prospect asked for a person and got a booking link. */}
          <BookingPanel leadId={lead.id} />

          {/* Renders itself away unless a call was actually dropped for this lead. */}
          <RecoveryPanel leadId={lead.id} />

          <Card padding="none">
            <div className="px-5 py-4 border-b border-border-hairline">
              <h2 className="text-sm font-semibold">{t('Call history')}</h2>
            </div>
            {!lead.calls?.length ? (
              <p className="p-6 text-sm text-text-muted text-center">{t('No calls yet.')}</p>
            ) : (
              <ul className="divide-y divide-border-hairline">
                {lead.calls.map((c) => (
                  <li key={c.id}>
                    <Link to={`/calls/${c.id}`} className="flex items-center justify-between gap-3 px-5 py-3 hover:bg-canvas">
                      <span className="min-w-0">
                        <span className="flex items-center gap-2">
                          <StatusBadge status={c.status} />
                          {c.interestLevel && <StatusBadge status={c.interestLevel} />}
                          <span className="text-xs text-text-muted">{c.channel === 'web' ? t('Browser test') : c.direction}</span>
                        </span>
                        <span className="block text-xs text-text-secondary mt-1 truncate">{c.summary || c.error || '—'}</span>
                      </span>
                      <span className="text-xs text-text-muted whitespace-nowrap text-right">
                        {fmtDateTime(c.createdAt)}
                        <span className="block">{fmtDuration(c.durationSeconds)}</span>
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>

        <div className="space-y-6">
          <Card className="space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">{t('Contact & company')}</h2>
              <div className="flex gap-1">
                {(!lead.email || !lead.phone) && (
                  <Button size="sm" variant="ghost" leftIcon={<Search className="w-3.5 h-3.5" />}
                    onClick={() => document.getElementById('contact-discovery')?.scrollIntoView({ behavior: 'smooth', block: 'start' })}>
                    {t('Find missing contacts')}
                  </Button>
                )}
              </div>
            </div>
            {!lead.phone && !lead.email && lead.sourceUrl && (
              // Brief, note 4: without public contact details the prospect is reached where
              // they posted. Say so, rather than leave empty boxes that look like missing data.
              <div className="p-3 bg-accent-tint/60 border border-border-hairline text-sm space-y-2">
                <div className="font-semibold">{t('No public phone or email')}</div>
                <p className="text-xs text-text-secondary">
                  {t('This prospect published the requirement without contact details, so none are shown or invented. Reach them where they posted it. If you find a contact, add it below.')}
                </p>
                <a href={lead.sourceUrl} target="_blank" rel="noreferrer">
                  <Button size="sm" variant="outline" rightIcon={<ExternalLink className="w-3.5 h-3.5" />}>
                    {t('Contact on {platform}', { platform: lead.sourcePlatform ? lead.sourcePlatform.split(' (')[0] : t('the original post') })}
                  </Button>
                </a>
              </div>
            )}
            {field('prospectName', 'Name')}
            {field('title', 'Job title')}
            {field('companyName', 'Company')}
            {field('companyWebsite', 'Website')}
            {field('phone', 'Phone', { placeholder: '+91…' })}
            {field('email', 'Email', { type: 'email' })}
            <div className="grid grid-cols-2 gap-3">
              {field('location', 'Location')}
              {field('country', 'Country')}
            </div>
            {field('timezone', 'Time zone', { placeholder: t('e.g. Asia/Kolkata') })}
            <div>
              <Label>{t('Call language')}</Label>
              <LanguageSelect value={form.preferredLanguage || 'en'} onChange={(v) => setForm({ ...form, preferredLanguage: v })} />
            </div>
            <div>
              <Label>{t('Notes')}</Label>
              <Textarea rows={3} value={form.notes || ''} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
            </div>
            <div className="flex items-center justify-between pt-1">
              <button
                className="text-xs text-rose-600 hover:underline inline-flex items-center gap-1"
                onClick={() => confirm(t('Delete this lead?')) && act('delete', async () => {
                  await api.del(`/leads/${leadId}`);
                  navigate('/leads');
                })}
              >
                <Trash2 className="w-3.5 h-3.5" /> {t('Delete lead')}
              </button>
              <span className="flex items-center gap-2">
                {notice && <span className="text-xs text-success">{notice}</span>}
                <Button size="sm" isLoading={busy === 'save'} onClick={save}>
                  {t('Save')}
                </Button>
              </span>
            </div>
            <p className="text-[11px] text-text-muted">{t('Labels show where each value came from. Contact details are only kept when publicly available or provided by you.')}</p>
          </Card>
        </div>
      </div>

      <AddToCampaignModal open={campaignOpen} onClose={() => setCampaignOpen(false)} leadIds={[lead.id]} onDone={load} />
      <Modal isOpen={dialOpen} onClose={() => setDialOpen(false)} title={t('Call now with the AI agent')} subtitle={`${lead.phone}`} maxWidth="max-w-md">
        <div className="space-y-4">
          <div>
            <Label>{t('Starting language')}</Label>
            <LanguageSelect value={dialLang} onChange={setDialLang} />
            <SwitchingNote code={dialLang} />
          </div>
          <p className="text-xs text-text-secondary">
            {t('The AI will introduce itself as an assistant for your company, disclose recording, and hand the prospect to your team if they\'re interested.')}
          </p>
          {/* Whether a prospect who asks for a person is put through now or called back later. */}
          <TransferSwitch />
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setDialOpen(false)}>
              {t('Cancel')}
            </Button>
            <Button isLoading={busy === 'dial'} onClick={dial} leftIcon={<PhoneOutgoing className="w-4 h-4" />}>
              {t('Place call')}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
};
