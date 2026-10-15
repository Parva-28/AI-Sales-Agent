import React, { useCallback, useEffect, useRef, useState } from 'react';
import { clsx } from 'clsx';
import {
  Building2, CircleCheck, ExternalLink, Globe, History, Layers, Loader2, Mail, Phone, ScanSearch, ShieldAlert,
  TriangleAlert, UserRound
} from 'lucide-react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';
import { Input } from '../ui/Field';
import { ErrorBanner } from '../ui/Common';
import { api, errorText } from '../../lib/api';
import { fmtDateTime, hostname } from '../../lib/format';
import { useI18n } from '../../lib/i18n';
import type { ContactDiscoveryView, ContactEvidence, DiscoveredContact, DiscoveryEvent } from '../../lib/types';

type Tone = 'brand' | 'accent' | 'evidence' | 'success' | 'warning' | 'danger' | 'muted' | 'outline';
type Field = 'email' | 'phone';

export const PROVIDER_LABELS: Record<string, string> = {
  website_contact_scraper: 'Website Contact Scraper',
  hunter: 'Hunter API'
};
const TOOL_LABELS: Record<string, string> = {
  ...PROVIDER_LABELS,
  tavily_search: 'Tavily web search',
  clearbit_autocomplete: 'Clearbit company autocomplete',
  website: 'Website check',
  system: 'Contact discovery'
};
const METHOD_LABELS: Record<string, string> = { website_scraping: 'Website scraping', provider_api: 'Provider API' };
const PAGE_LABELS: Record<string, string> = {
  contact: 'Company contact page',
  home: 'Company homepage',
  about: 'Company about page',
  team: 'Company team page',
  other: 'Company website page',
  provider: 'Hunter API'
};
const EXTRACTION_LABELS: Record<string, string> = {
  mailto: 'email link',
  tel: 'phone link',
  visible_text: 'page text',
  structured_data: 'structured data (schema.org)',
  embedded_data: 'data embedded in the page',
  hunter_domain_search: 'Hunter Domain Search',
  hunter_email_finder: 'Hunter Email Finder'
};
const WEBSITE_SOURCE: Record<string, string> = {
  lead: 'the website that came with this lead',
  user: 'the website you supplied',
  email_domain: "the domain of this lead's company email address",
  web_search: 'found by Tavily web search, then checked against the company name and location',
  company_directory: 'found by Clearbit company autocomplete, then checked against the company name and location'
};
const VERIFICATION: Record<string, { label: string; tone: Tone }> = {
  not_verified: { label: 'Not verified', tone: 'muted' },
  format_checked: { label: 'Format checked only', tone: 'muted' },
  provider_reported_valid: { label: 'Hunter-reported: valid', tone: 'evidence' },
  provider_reported_accept_all: { label: 'Hunter: accept-all domain', tone: 'warning' }
};
const EVENT_TONES: Record<string, Tone> = {
  found: 'success', none: 'muted', blocked: 'danger', error: 'danger', quota: 'warning', skipped: 'outline',
  cached: 'evidence', running: 'accent', queued: 'warning', retrying: 'warning', done: 'outline', unreadable: 'warning'
};
const ACTIVE = ['queued', 'running', 'retrying'];
const NEEDS_WEBSITE = ['website_not_found', 'website_discovery_unconfigured', 'website_ambiguous', 'website_uncertain',
  'website_unreachable', 'website_js_rendered', 'insufficient_identity'];

/** Every tool that found this contact. Hunter answers email questions only, so it is never credited with a phone. */
const findersOf = (c: DiscoveredContact) =>
  [...new Set([c.provider, ...c.providers])].filter((p) => c.kind === 'email' || p !== 'hunter');
const METHOD_OF: Record<string, string> = { website_contact_scraper: 'website_scraping', hunter: 'provider_api' };

/** host plus path, for a compact link label; the URL itself when it cannot be parsed. */
const shortUrl = (url: string) => {
  try {
    const u = new URL(url);
    return u.hostname.replace(/^www\./, '') + (u.pathname !== '/' ? u.pathname : '');
  } catch {
    return url;
  }
};

const FieldIcon: React.FC<{ kind: Field; className?: string }> = ({ kind, className }) =>
  kind === 'email' ? <Mail className={className} /> : <Phone className={className} />;

export const ContactDiscovery: React.FC<{ leadId: string; onLeadChanged?: () => void }> = ({ leadId, onLeadChanged }) => {
  const { t } = useI18n();
  const [view, setView] = useState<ContactDiscoveryView | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [website, setWebsite] = useState('');
  const changed = useRef(onLeadChanged);
  changed.current = onLeadChanged;
  const lastStatus = useRef<string | undefined>(undefined);

  const load = useCallback(async () => {
    try {
      const next = await api.get<ContactDiscoveryView>(`/enrichment/leads/${leadId}`);
      const status = next.job ? `${next.job.status}:${next.job.finishedAt ?? ''}` : 'none';
      // A run that just finished may have filled the lead's fields: the page reloads them.
      if (lastStatus.current !== undefined && status !== lastStatus.current) changed.current?.();
      lastStatus.current = status;
      setView(next);
      setError(null);
    } catch (e) {
      setError(errorText(e));
    }
  }, [leadId]);

  useEffect(() => {
    lastStatus.current = undefined;
    void load();
  }, [load]);

  const active = !!view?.job && ACTIVE.includes(view.job.status);
  useEffect(() => {
    if (!active) return;
    const timer = setInterval(() => void load(), 3000);
    return () => clearInterval(timer);
  }, [active, load]);

  const act = async (name: string, fn: () => Promise<ContactDiscoveryView>) => {
    setBusy(name);
    setError(null);
    try {
      const next = await fn();
      setView(next);
      lastStatus.current = next.job ? `${next.job.status}:${next.job.finishedAt ?? ''}` : 'none';
      changed.current?.();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(null);
    }
  };
  const run = (site?: string) =>
    act('run', () => api.post<ContactDiscoveryView>(`/enrichment/leads/${leadId}/run`, site ? { website: site } : {}));

  if (!view) {
    return (
      <Card className="space-y-2" id="contact-discovery">
        <Heading />
        <ErrorBanner message={error} />
      </Card>
    );
  }

  const job = view.job;
  const original = view.originalMissing;
  const kinds = (list: Field[]) => list.map((k) => t(k)).join(t(' and '));
  // What is on the lead first and in full; everything else the site listed stays one click away.
  const onLead = view.contacts.filter((c) => c.onLead && c.status !== 'dismissed');
  const alternates = [...view.contacts.filter((c) => !c.onLead && (c.status === 'applied' || c.status === 'alternate'))];
  // Review matters only while the field is still empty; otherwise the candidate waits in the list below.
  const review = view.contacts.filter((c) => c.status === 'candidate' && view.missingNow.includes(c.kind));
  const parked = view.contacts.filter((c) => c.status === 'candidate' && !view.missingNow.includes(c.kind));
  const dismissed = view.contacts.filter((c) => c.status === 'dismissed');
  const filledNow = (['email', 'phone'] as Field[]).filter((k) => original.includes(k) && !view.missingNow.includes(k)
    && view.contacts.some((c) => c.kind === k && c.onLead));
  const stillMissing = view.missingNow;
  const flags = job?.flags || [];
  const hunterQuota = flags.includes('hunter_quota_exhausted');
  const jsPartly = flags.includes('js_rendered') && job?.outcome !== 'website_js_rendered';
  // Only tools that actually ran: one that was skipped (not configured, not needed) is not named here.
  const toolsUsed = [...new Set((job?.events || []).filter((e) => e.status !== 'skipped' && e.tool !== 'system')
    .map((e) => e.tool))];
  const canRun = stillMissing.length > 0 && !active && view.identity.sufficient;
  // A typed website never replaces one that worked; it is offered only when the lead has
  // none, or its website could not be found, confirmed or read.
  const showWebsiteForm = !active && stillMissing.length > 0 && (
    !view.identity.sufficient || !view.leadWebsite || (!!job?.outcome && NEEDS_WEBSITE.includes(job.outcome)));

  return (
    <Card className="space-y-4" id="contact-discovery">
      <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
        <Heading />
        {stillMissing.length > 0 && (
          <Button
            size="sm"
            leftIcon={active ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <ScanSearch className="w-3.5 h-3.5" />}
            isLoading={busy === 'run'}
            disabled={!canRun}
            title={!view.identity.sufficient ? view.identity.reason : undefined}
            onClick={() => run()}
          >
            {active ? t('Searching…') : job ? t('Search again') : t('Find missing contacts')}
          </Button>
        )}
      </div>
      <ErrorBanner message={error} />

      <ToolsList config={view.config} />

      {/* What the lead lacked when it was generated. */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="term-label text-text-muted">{t('Original lead')}</span>
        {(['email', 'phone'] as Field[]).map((k) => original.includes(k) ? (
          <Badge key={k} variant="warning" icon={<FieldIcon kind={k} className="w-3 h-3" />}>
            {k === 'email' ? t('Email missing') : t('Phone missing')}
          </Badge>
        ) : (
          <Badge key={k} variant="outline" icon={<FieldIcon kind={k} className="w-3 h-3" />}>
            {k === 'email' ? t('Email came with the lead') : t('Phone came with the lead')}
          </Badge>
        ))}
      </div>

      <Headline view={view} filledNow={filledNow} kinds={kinds} />

      {hunterQuota && (
        <p className="text-xs flex items-start gap-1.5"><TriangleAlert className="w-3.5 h-3.5 mt-0.5 shrink-0 text-warning" />
          {t("Hunter's free credits are used up for this month, so the email fallback did not run. Website scraping still ran.")}
        </p>
      )}
      {jsPartly && (
        <p className="text-xs flex items-start gap-1.5"><TriangleAlert className="w-3.5 h-3.5 mt-0.5 shrink-0 text-warning" />
          {t('Could not inspect this JavaScript-rendered website fully, so other contacts may exist that were not seen.')}
        </p>
      )}

      {job?.website && (
        <p className="text-xs text-text-secondary flex items-start gap-1.5 min-w-0">
          <Globe className="w-3.5 h-3.5 mt-0.5 shrink-0" />
          <span className="min-w-0">
            {t('Website read:')}{' '}
            <a href={job.website} target="_blank" rel="noreferrer" className="text-accent underline break-all">{hostname(job.website)}</a>
            {job.websiteSource && <> — {t(WEBSITE_SOURCE[job.websiteSource] || job.websiteSource)}</>}
          </span>
        </p>
      )}

      {onLead.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {onLead.map((c) => (
            <ContactCard key={c.id} contact={c} original={original} suppressed={view.suppressed} />
          ))}
        </div>
      )}

      {alternates.length + parked.length > 0 && (
        <details>
          <summary className="text-xs font-semibold cursor-pointer">
            {t('Other contacts found on the company website ({n})', { n: alternates.length + parked.length })}
          </summary>
          <p className="text-xs text-text-secondary mt-1">
            {t('Also published by the company. Not written to the lead, because only missing fields are filled.')}
          </p>
          <ul className="mt-2 divide-y divide-border-hairline border-y border-border-hairline">
            {alternates.map((c) => <AlternateRow key={c.id} contact={c} />)}
            {parked.map((c) => <AlternateRow key={c.id} contact={c} />)}
          </ul>
        </details>
      )}

      {review.length > 0 && (
        <div className="space-y-2">
          <h3 className="text-xs font-semibold flex items-center gap-1.5">
            <ShieldAlert className="w-3.5 h-3.5 text-warning" /> {t('Needs review — not written to the lead')}
          </h3>
          {review.map((c) => (
            <div key={c.id} className="border border-border-hairline bg-warning-tint/40 p-3 space-y-1.5 text-sm">
              <div className="flex flex-wrap items-center gap-2">
                <FieldIcon kind={c.kind} className="w-4 h-4 shrink-0" />
                <span className="font-mono break-all">{c.kind === 'phone' ? c.displayValue || c.value : c.value}</span>
                <Badge size="sm" variant="evidence">{scopeText(c, t)}</Badge>
                <Badge size="sm" variant={(VERIFICATION[c.verificationStatus] || VERIFICATION.not_verified).tone}>
                  {t((VERIFICATION[c.verificationStatus] || VERIFICATION.not_verified).label)}</Badge>
              </div>
              <p className="text-xs text-text-secondary">{c.reviewReason}</p>
              <FoundBy contact={c} />
              <SourceLine contact={c} />
              <div className="flex flex-wrap gap-2 pt-1">
                <Button size="sm" variant="outline" isLoading={busy === `accept-${c.id}`} disabled={!stillMissing.includes(c.kind)}
                  title={!stillMissing.includes(c.kind) ? t('This lead already has one. Clear it first.') : undefined}
                  onClick={() => act(`accept-${c.id}`, () => api.post<ContactDiscoveryView>(`/enrichment/contacts/${c.id}/accept`))}>
                  {c.kind === 'email' ? t('Use this email') : t('Use this phone')}
                </Button>
                <Button size="sm" variant="ghost" isLoading={busy === `dismiss-${c.id}`}
                  onClick={() => act(`dismiss-${c.id}`, () => api.post<ContactDiscoveryView>(`/enrichment/contacts/${c.id}/dismiss`))}>
                  {t('Dismiss')}
                </Button>
              </div>
            </div>
          ))}
        </div>
      )}

      {!!job?.websiteCandidates.length && job.outcome && ['website_ambiguous', 'website_uncertain'].includes(job.outcome) && (
        <div className="space-y-2">
          <h3 className="text-xs font-semibold">{t('Which of these is the company’s website?')}</h3>
          {job.websiteCandidates.map((w) => (
            <div key={w.url} className="border border-border-hairline p-3 text-sm flex flex-col sm:flex-row sm:items-center gap-2 justify-between">
              <div className="min-w-0">
                <a href={w.url} target="_blank" rel="noreferrer" className="font-mono text-accent underline break-all">{w.domain}</a>
                {w.title && <span className="text-xs text-text-secondary"> — {w.title}</span>}
                <p className="text-xs text-text-muted">
                  {w.reasons.length ? w.reasons.join('; ') : t('Nothing on the homepage ties it to this company.')}
                  {' · '}{w.via.map((v) => TOOL_LABELS[v] || v).join(', ')}
                </p>
              </div>
              <Button size="sm" variant="outline" disabled={busy !== null} onClick={() => run(w.url)}>{t('Use this website')}</Button>
            </div>
          ))}
        </div>
      )}

      {showWebsiteForm && (
        <form
          className="space-y-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (website.trim()) void run(website.trim());
          }}
        >
          <p className="text-xs text-text-secondary">
            {view.leadWebsite
              ? t('Enter the correct company website to search it instead.')
              : t('This lead has no company website. Enter it to search it.')}
          </p>
          <div className="flex flex-col sm:flex-row gap-2">
            <Input value={website} onChange={(e) => setWebsite(e.target.value)} placeholder={t('Company website, e.g. acme.co.in')}
              aria-label={t('Company website')} />
            <Button type="submit" variant="outline" disabled={!website.trim()} isLoading={busy === 'run'}>
              {t('Use website and search')}
            </Button>
          </div>
        </form>
      )}

      {dismissed.length > 0 && (
        <p className="text-xs text-text-muted">{t('{n} dismissed contact(s) will not be suggested again.', { n: dismissed.length })}</p>
      )}

      {job && (
        <details className="border-t border-border-hairline pt-3">
          <summary className="text-xs font-semibold cursor-pointer flex flex-wrap items-center gap-x-1.5 gap-y-0.5">
            <History className="w-3.5 h-3.5" /> {t('Discovery activity')}
            <span className="font-normal text-text-muted basis-full sm:basis-auto">
              ({toolsUsed.map((tool) => TOOL_LABELS[tool] || tool).join(' · ') || t('not started')})
            </span>
          </summary>
          <ol className="mt-3 space-y-2">
            {job.events.map((e, i) => <EventRow key={`${e.at}-${i}`} event={e} />)}
          </ol>
          <p className="text-[11px] text-text-muted mt-3">
            {t('Attempts {n}/{max}.', { n: job.attempts, max: job.maxAttempts })}
          </p>
        </details>
      )}
    </Card>
  );
};

const Heading: React.FC = () => {
  const { t } = useI18n();
  return (
    <div className="min-w-0">
      <h2 className="text-sm font-semibold flex items-center gap-1.5">
        <ScanSearch className="w-4 h-4 text-accent" /> {t('Contact Discovery')}
      </h2>
      <p className="text-xs text-text-secondary mt-1">
        {t("Finds a missing email or phone on the company's own public website after the lead was generated. Only missing fields are filled; nothing is sent or dialled.")}
      </p>
    </div>
  );
};

const Headline: React.FC<{ view: ContactDiscoveryView; filledNow: Field[]; kinds: (l: Field[]) => string }> = ({ view, filledNow, kinds }) => {
  const { t } = useI18n();
  const job = view.job;
  const box = (tone: 'success' | 'warning' | 'info', icon: React.ReactNode, text: React.ReactNode, detail?: string) => (
    <div role="status" className={clsx('flex items-start gap-2.5 p-3.5 border-[1.5px] border-ink',
      tone === 'success' ? 'bg-brand-tint' : tone === 'warning' ? 'bg-warning-tint' : 'bg-accent-tint')}>
      <span className="mt-0.5 shrink-0">{icon}</span>
      <div className="min-w-0">
        <p className={clsx('font-semibold', tone === 'success' ? 'text-base' : 'text-sm')}>{text}</p>
        {detail && <p className="text-xs text-text-secondary mt-1 break-words">{detail}</p>}
      </div>
    </div>
  );
  if (!view.originalMissing.length) {
    return box('info', <CircleCheck className="w-4 h-4" />, t('This lead came with both an email and a phone; nothing to discover.'));
  }
  if (!view.identity.sufficient && !job) {
    return box('warning', <TriangleAlert className="w-4 h-4" />, t('Not enough identity to search'), view.identity.reason);
  }
  if (!job) {
    return box('info', <ScanSearch className="w-4 h-4" />, t('Not searched yet.'),
      t('Find missing contacts reads the company website for the missing {fields}.', { fields: kinds(view.missingNow) }));
  }
  if (job.status === 'queued' && !view.config.workerEnabled) {
    return box('warning', <TriangleAlert className="w-4 h-4" />, t('Queued, but background processing is disabled on this server.'),
      t('Start the backend with RUN_SCHEDULER=true (or IN_PROCESS_WORK=true) so queued searches run.'));
  }
  if (['queued', 'running'].includes(job.status)) {
    return box('info', <Loader2 className="w-4 h-4 animate-spin" />,
      job.status === 'queued' ? t('Queued — waiting for the background worker.') : t('Searching for contacts…'), job.message);
  }
  if (job.status === 'retrying') {
    return box('warning', <Loader2 className="w-4 h-4" />, t('Website could not be reached; retrying automatically.'),
      `${job.message} ${t('Next attempt: {at}', { at: fmtDateTime(job.nextAttemptAt) })}`);
  }
  const missing = view.missingNow;
  if (filledNow.length && !missing.length) {
    return box('success', <CircleCheck className="w-5 h-5 text-success" />,
      t('Contact enriched: {fields} discovered after lead generation.', { fields: kinds(filledNow) }));
  }
  if (filledNow.length) {
    return box('success', <CircleCheck className="w-5 h-5 text-success" />,
      t('Contact partially enriched: {found} found; {missing} still missing.', { found: kinds(filledNow), missing: kinds(missing) }),
      job.outcome === 'partially_enriched' ? undefined : job.message);
  }
  const titles: Record<string, string> = {
    needs_review: 'Possible contacts found — review them before use.',
    website_ambiguous: 'Several websites could be this company — choose one.',
    website_uncertain: 'A possible website was found but not confirmed — confirm it.',
    no_public_contact: 'No public contact found on the company website.',
    website_blocked: 'Website blocked automated reading — nothing was bypassed.',
    website_js_rendered: 'Could not inspect this JavaScript-rendered website',
    website_unreachable: 'The company website could not be read.',
    website_not_found: 'No official website could be confirmed.',
    website_discovery_unconfigured: 'Automatic website discovery needs configuration.',
    insufficient_identity: 'Not enough identity to search',
    already_complete: 'Nothing missing any more.'
  };
  return box('warning', <TriangleAlert className="w-4 h-4" />, t(titles[job.outcome || ''] || job.message), job.message);
};

const pageLabel = (e: ContactEvidence) =>
  e.pageKind === 'home' && e.section === 'footer' ? 'Company homepage footer' : PAGE_LABELS[e.pageKind] || 'Company website page';

const SourceLine: React.FC<{ contact: DiscoveredContact }> = ({ contact }) => {
  const { t } = useI18n();
  const first = contact.evidence.find((e) => e.provider === contact.provider) || contact.evidence[0];
  if (contact.provider === 'hunter') {
    const pages = contact.evidence.flatMap((e) => e.hunterSources || []);
    return (
      <p className="text-xs text-text-secondary break-words">
        {t('Source: Hunter API (provider data, not read by our scraper).')}{' '}
        {pages.length > 0 && <>{t('Hunter says it was seen on:')}{' '}
          {pages.slice(0, 3).map((u, i) => (
            <React.Fragment key={u}>{i > 0 && ', '}<a href={u} target="_blank" rel="noreferrer" className="text-accent underline break-all">{hostname(u)}</a></React.Fragment>
          ))}</>}
      </p>
    );
  }
  return (
    <p className="text-xs text-text-secondary break-words">
      {t('Source:')} {t(first ? pageLabel(first) : 'Company website page')}
      {contact.sourceUrl && (
        <> — <a href={contact.sourceUrl} target="_blank" rel="noreferrer" className="text-accent underline inline-flex items-center gap-0.5">
          {t('View evidence')} <ExternalLink className="w-3 h-3" /></a></>
      )}
    </p>
  );
};

const scopeText = (c: DiscoveredContact, t: (key: string) => string) =>
  c.scope === 'person'
    ? (c.kind === 'email' ? t('Direct email') : t('Direct phone')) + (c.personName ? ` · ${c.personName}` : '')
    : c.kind === 'email' ? t('Company email') : t('Company phone');

/** Each tool that found the contact, with the method it used: never a single blended source. */
const FoundBy: React.FC<{ contact: DiscoveredContact }> = ({ contact }) => {
  const { t } = useI18n();
  return (
    <p className="text-xs">
      <span className="text-text-muted">{t('Found by:')}</span>{' '}
      {findersOf(contact).map((p, i) => (
        <React.Fragment key={p}>
          {i > 0 && ' + '}
          <strong>{PROVIDER_LABELS[p] || p}</strong>
          <span className="text-text-secondary"> ({t(METHOD_LABELS[METHOD_OF[p]] || METHOD_OF[p] || '')})</span>
        </React.Fragment>
      ))}
    </p>
  );
};

/** Which tools this server has. The scraper needs nothing; the others are optional and say so. */
const ToolsList: React.FC<{ config: ContactDiscoveryView['config'] }> = ({ config }) => {
  const { t } = useI18n();
  const row = (on: boolean, name: string, state: string) => (
    <li className="flex items-start gap-1.5">
      <span className={clsx('mt-1 w-2 h-2 rounded-full shrink-0 border border-ink', on ? 'bg-brand' : 'bg-surface-dim')} aria-hidden />
      <span><strong>{name}</strong> — {state}</span>
    </li>
  );
  return (
    <ul className="text-xs text-text-secondary grid sm:grid-cols-3 gap-x-4 gap-y-1">
      {row(true, 'Website Contact Scraper', t('built in, no key needed'))}
      {row(config.websiteSearch, 'Tavily web search',
        config.websiteSearch ? t('configured (finds the website)') : t('not configured (TAVILY_API_KEY)'))}
      {row(config.hunter, 'Hunter API', config.hunter ? t('configured (email only)') : t('not configured (HUNTER_API_KEY)'))}
    </ul>
  );
};

const ContactCard: React.FC<{ contact: DiscoveredContact; original: Field[]; suppressed: ContactDiscoveryView['suppressed'] }> = ({ contact: c, original, suppressed }) => {
  const { t } = useI18n();
  const kindLabel = c.kind === 'email' ? t('Email') : t('Phone');
  const scopeLabel = c.scope === 'person'
    ? (c.kind === 'email' ? t('Direct email') : t('Direct phone')) + (c.personName ? ` · ${c.personName}` : '')
    : c.kind === 'email' ? t('Company email') : t('Company phone');
  const verification = VERIFICATION[c.verificationStatus] || VERIFICATION.not_verified;
  const byHunter = c.provider === 'hunter' && c.kind === 'email';
  return (
    <div className={clsx('border-[1.5px] p-3 sm:p-4 space-y-2', c.onLead ? 'border-ink bg-brand-tint/40' : 'border-border-soft')}>
      <div className="flex flex-wrap items-center gap-2">
        <FieldIcon kind={c.kind} className="w-4 h-4 shrink-0" />
        <span className="font-mono text-base font-semibold break-all">{c.kind === 'phone' ? c.displayValue || c.value : c.value}</span>
        {c.kind === 'phone' && c.displayValue && c.displayValue !== c.value && <span className="font-mono text-xs text-text-muted">{c.value}</span>}
      </div>
      <div className="flex flex-wrap gap-1.5">
        {c.onLead && original.includes(c.kind) && <Badge size="sm" variant="warning">{t('Missing in original lead')}</Badge>}
        <Badge size="sm" variant={c.scope === 'person' ? 'accent' : 'evidence'}
          icon={c.scope === 'person' ? <UserRound className="w-3 h-3" /> : <Building2 className="w-3 h-3" />}>{scopeLabel}</Badge>
        {c.onLead ? <Badge size="sm" variant="success">{t('On lead')}</Badge> : <Badge size="sm" variant="outline">{t('Also found')}</Badge>}
        {c.multipleSources && <Badge size="sm" variant="muted" icon={<Layers className="w-3 h-3" />}>{t('Found in multiple sources')}</Badge>}
        {c.pagesSeen > 1 && <Badge size="sm" variant="outline">{t('Seen on {n} pages', { n: c.pagesSeen })}</Badge>}
        {c.onLead && suppressed[c.kind] && (
          <Badge size="sm" variant="danger">{c.kind === 'phone' ? t('On Do-Not-Call list') : t('Email suppressed')}</Badge>
        )}
      </div>
      <p className="text-sm">
        <strong>
          {byHunter
            ? t('{kind} found via Hunter API.', { kind: kindLabel })
            : t('{kind} discovered using Website Contact Scraper.', { kind: kindLabel })}
        </strong>
      </p>
      <dl className="grid grid-cols-1 sm:grid-cols-2 gap-x-4 gap-y-1 text-xs">
        <div className="sm:col-span-2"><FoundBy contact={c} /></div>
        <div><dt className="inline text-text-muted">{t('Contact type:')} </dt><dd className="inline">{scopeLabel}</dd></div>
        <div><dt className="inline text-text-muted">{t('Discovered:')} </dt><dd className="inline">{fmtDateTime(c.foundAt)}</dd></div>
        <div className="sm:col-span-2"><SourceLine contact={c} /></div>
        <div className="sm:col-span-2 flex flex-wrap items-center gap-1.5">
          <dt className="text-text-muted">{t('Verification:')}</dt>
          <dd className="flex flex-wrap items-center gap-1.5"><Badge size="sm" variant={verification.tone}>{t(verification.label)}</Badge>
            <span className="text-text-secondary">{c.verificationNote}</span></dd>
        </div>
      </dl>
      {c.reviewReason && <p className="text-xs text-text-secondary">{c.reviewReason}</p>}
      <details>
        <summary className="text-xs cursor-pointer text-accent">{t('View evidence ({n})', { n: c.evidence.length })}</summary>
        <ul className="mt-2 space-y-2">
          {c.evidence.map((e, i) => (
            <li key={i} className="text-xs border-l-4 border-evidence bg-evidence-tint/60 px-3 py-2">
              <div className="flex flex-wrap gap-x-2 gap-y-0.5 font-semibold">
                <span>{PROVIDER_LABELS[e.provider] || e.provider}</span>
                <span className="text-text-muted font-normal">· {t(METHOD_LABELS[e.method] || e.method)} · {t(EXTRACTION_LABELS[e.extraction] || e.extraction)}</span>
              </div>
              {e.snippet && <p className="mt-1 break-words">“{e.snippet}”</p>}
              <p className="mt-1 text-text-muted break-all">
                {e.sourceUrl ? <a href={e.sourceUrl} target="_blank" rel="noreferrer" className="text-accent underline">{e.sourceUrl}</a> : t(pageLabel(e))}
                {' · '}{fmtDateTime(e.at)}
              </p>
            </li>
          ))}
        </ul>
      </details>
    </div>
  );
};

const AlternateRow: React.FC<{ contact: DiscoveredContact }> = ({ contact: c }) => {
  const { t } = useI18n();
  const verification = VERIFICATION[c.verificationStatus] || VERIFICATION.not_verified;
  const scope = scopeText(c, t);
  return (
    <li className="py-2 text-xs flex flex-col sm:flex-row sm:items-center gap-1.5 sm:gap-3">
      <span className="flex items-center gap-1.5 min-w-0 sm:w-64 shrink-0">
        <FieldIcon kind={c.kind} className="w-3.5 h-3.5 shrink-0" />
        <span className="font-mono break-all">{c.kind === 'phone' ? c.displayValue || c.value : c.value}</span>
      </span>
      <span className="flex flex-wrap items-center gap-1.5 min-w-0">
        <Badge size="sm" variant="evidence">{scope}</Badge>
        <Badge size="sm" variant={verification.tone}>{t(verification.label)}</Badge>
        <span className="text-text-muted">
          {t('Found by {tools}', { tools: findersOf(c).map((p) => PROVIDER_LABELS[p] || p).join(' + ') })} · {fmtDateTime(c.foundAt)}
        </span>
        {c.sourceUrl && <a href={c.sourceUrl} target="_blank" rel="noreferrer" className="text-accent underline">{t('View evidence')}</a>}
        {c.status === 'candidate' && c.reviewReason && <span className="text-text-secondary basis-full">{c.reviewReason}</span>}
      </span>
    </li>
  );
};

const EventRow: React.FC<{ event: DiscoveryEvent }> = ({ event: e }) => {
  const { t } = useI18n();
  return (
    <li className="text-xs flex flex-col sm:flex-row sm:items-start gap-1 sm:gap-2">
      <span className="text-text-muted font-mono whitespace-nowrap">{fmtDateTime(e.at)}</span>
      <span className="flex flex-wrap items-center gap-1.5 min-w-0">
        <Badge size="sm" variant={EVENT_TONES[e.status] || 'outline'}>{t(e.status)}</Badge>
        <span className="font-semibold">{TOOL_LABELS[e.tool] || e.tool}</span>
        <span className="text-text-secondary break-words min-w-0">{e.message}</span>
        {e.url && <a href={e.url} target="_blank" rel="noreferrer" className="text-accent underline break-all">{shortUrl(e.url)}</a>}
      </span>
    </li>
  );
};
