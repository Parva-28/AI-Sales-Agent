import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { clsx } from 'clsx';
import { ArrowRight, Bot, Building2, CalendarClock, Eye, EyeOff, Radar } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Select } from '../../components/ui/Field';
import { Badge } from '../../components/ui/Badge';
import { EmptyState, ErrorBanner, FullPageSpinner, Meter, PageHeader, StatusBadge } from '../../components/ui/Common';
import { api, errorText } from '../../lib/api';
import { useAuth } from '../../lib/auth';
import { useI18n } from '../../lib/i18n';
import { AVAILABILITY_LABELS, MATCH_STATUS_LABELS, OPPORTUNITY_LABELS } from '../../lib/persona';
import type { Availability, Lead, Match, Meeting, Paginated, TalentProfile } from '../../lib/types';
import { fmtDateTime, timeAgo } from '../../lib/format';

/** What each opportunity type means for a person looking for work. */
const TAXONOMY: { code: string; type: keyof typeof OPPORTUNITY_LABELS; title: string; body: string; play: string }[] = [
  {
    code: '01',
    type: 'project',
    title: 'FREELANCE PROJECT',
    body: 'A client posted a paid piece of work with a defined scope. Fastest to win and the shortest decision chain.',
    play: 'PITCH: SCOPE + RATE'
  },
  {
    code: '02',
    type: 'job',
    title: 'JOB / CONTRACT ROLE',
    body: 'A company is hiring for your exact skills. Remote and contract roles can often be delivered as a contractor.',
    play: 'PITCH: AVAILABILITY'
  },
  {
    code: '03',
    type: 'tender',
    title: 'PUBLIC TENDER',
    body: 'A public body published a requirement. Small lots suit a sole trader; large multi-year lots rarely do.',
    play: 'CHECK: LOT SIZE'
  },
  {
    code: '04',
    type: 'post',
    title: 'PUBLIC REQUEST',
    body: 'Someone asked a community for help or a recommendation with a problem you solve.',
    play: 'REPLY: BE USEFUL'
  }
];

export const IndividualDashboard: React.FC = () => {
  const { user } = useAuth();
  const { t } = useI18n();
  const [profile, setProfile] = useState<TalentProfile | null>(null);
  const [matches, setMatches] = useState<Match[]>([]);
  const [meetings, setMeetings] = useState<Meeting[]>([]);
  const [leads, setLeads] = useState<Paginated<Lead> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    Promise.all([
      api.get<TalentProfile>('/talent/me'),
      api.get<{ items: Match[] }>('/matches'),
      api.get<{ items: Meeting[] }>('/meetings', { upcoming: true }),
      api.get<Paginated<Lead>>('/leads', { pageSize: 6, sort: 'fit' })
    ])
      .then(([p, m, mt, l]) => {
        setProfile(p);
        setMatches(m.items);
        setMeetings(mt.items);
        setLeads(l);
      })
      .catch((e) => setError(errorText(e)));
  }, []);

  const patch = async (body: Partial<TalentProfile>) => {
    setBusy(true);
    setError(null);
    try {
      setProfile(await api.put<TalentProfile>('/talent/me', body));
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  if (error && !profile) return <ErrorBanner message={error} />;
  if (!profile || !leads) return <FullPageSpinner />;

  const waiting = matches.filter((m) => m.status === 'meeting_proposed').length;
  const spokeTo = matches.filter((m) => m.sessions.length > 0).length;
  const readiness = [profile.hasResumeContext, profile.skills.length > 0, profile.headline.length > 0, profile.published].filter(
    Boolean
  ).length;

  return (
    <div className="space-y-5">
      <PageHeader
        title={t('Work radar // {name}', { name: user?.name.split(' ')[0] ?? '' })}
        subtitle={t('Opportunities matched to your skills, companies that asked for you, and everything your agent said on your behalf.')}
        actions={
          <>
            <Link to="/discover">
              <Button leftIcon={<Radar className="w-4 h-4" />}>{t('Scan for work')}</Button>
            </Link>
            <Link to="/my-profile">
              <Button variant="outline">{t('My profile')}</Button>
            </Link>
          </>
        }
      />
      <ErrorBanner message={error} />

      {/* ── signal status bar ── */}
      <Card padding="none" className={clsx(profile.published ? 'border-ink' : 'border-coral')}>
        <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 border-b border-ink bg-surface-dim">
          <span className="term-label flex items-center gap-2">
            {profile.published ? <Eye className="w-3.5 h-3.5 text-success" /> : <EyeOff className="w-3.5 h-3.5 text-danger" />}
            ▪ {profile.published ? t('SIGNAL STATUS // BROADCASTING') : t('SIGNAL STATUS // HIDDEN')}
          </span>
          <div className="flex items-center gap-2">
            <Select
              value={profile.availability}
              aria-label={t('Availability')}
              className="w-44"
              onChange={(e) => patch({ availability: e.target.value as Availability })}
            >
              {(Object.keys(AVAILABILITY_LABELS) as Availability[]).map((a) => (
                <option key={a} value={a}>
                  {t(AVAILABILITY_LABELS[a])}
                </option>
              ))}
            </Select>
            <Button variant={profile.published ? 'outline' : 'brand'} isLoading={busy} onClick={() => patch({ published: !profile.published })}>
              {profile.published ? t('Go hidden') : t('Go visible')}
            </Button>
          </div>
        </div>
        <p className="px-4 py-2.5 text-sm text-text-secondary">
          {profile.published
            ? t('Companies searching your skills can reach your agent. Your email and phone stay private until you accept a meeting.')
            : t('You are not in company search results. Publish your profile to start receiving requests.')}
        </p>
      </Card>

      {/* ── telemetry ── */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="bg-surface border-[1.5px] border-ink p-3.5">
          <div className="term-label text-text-muted">{t('OPPORTUNITY QUEUE')}</div>
          <div className="num-mono text-2xl font-bold mt-1.5">{leads.total}</div>
          <Meter value={Math.min(100, leads.total * 4)} tone="brand" className="mt-2" />
          <div className="text-[11px] text-text-secondary mt-1.5">{t('matched to your skills')}</div>
        </div>
        <div className="bg-surface border-[1.5px] border-ink p-3.5">
          <div className="term-label text-text-muted">{t('COMPANIES INTERESTED')}</div>
          <div className="num-mono text-2xl font-bold mt-1.5">{matches.length}</div>
          <Meter value={matches.length ? (spokeTo / matches.length) * 100 : 0} tone="accent" className="mt-2" />
          <div className="text-[11px] text-text-secondary mt-1.5">{t('{n} spoke to your agent', { n: spokeTo })}</div>
        </div>
        <div className="bg-surface border-[1.5px] border-ink p-3.5">
          <div className="term-label text-text-muted">{t('MEETINGS')}</div>
          <div className="num-mono text-2xl font-bold mt-1.5 text-success">{meetings.length}</div>
          <Meter value={meetings.length ? 100 : 0} tone="accent" className="mt-2" />
          <div className="text-[11px] text-text-secondary mt-1.5">{t('{n} awaiting your answer', { n: waiting })}</div>
        </div>
        <div className="bg-surface border-[1.5px] border-ink p-3.5">
          <div className="term-label text-text-muted">{t('PROFILE READINESS')}</div>
          <div className="num-mono text-2xl font-bold mt-1.5">{readiness * 25}%</div>
          <Meter value={readiness * 25} className="mt-2" />
          <div className="text-[11px] text-text-secondary mt-1.5">
            {readiness === 4 ? t('CV, skills, headline, visible') : t('complete it in My profile')}
          </div>
        </div>
      </div>

      {/* ── opportunity signal feed ── */}
      <Card padding="none">
        <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 border-b-[1.5px] border-ink">
          <h2 className="font-display text-base font-bold uppercase">▪ {t('Opportunity signal feed')}</h2>
          <span className="term-label text-text-muted">
            {t('SHOWING {shown} / {total} · SORTED BY FIT', { shown: leads.items.length, total: leads.total })}
          </span>
        </div>
        {leads.items.length === 0 ? (
          <EmptyState
            title={t('NO SIGNALS YET')}
            description={t('Run a scan and the AI finds projects, contract roles and public requests that match your skills.')}
            action={
              <Link to="/discover">
                <Button size="sm">{t('Scan for work')}</Button>
              </Link>
            }
          />
        ) : (
          <ul className="divide-y divide-ink/15">
            {leads.items.map((l, i) => (
              <li key={l.id}>
                <Link to={`/leads/${l.id}`} className="grid grid-cols-1 md:grid-cols-[1fr_auto] gap-3 px-4 py-3.5 hover:bg-surface-dim">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="term-label text-text-muted">OPP-{String(i + 1).padStart(3, '0')}</span>
                      <span className="term-label text-text-muted">{timeAgo(l.createdAt)}</span>
                      {l.opportunityType && (
                        <Badge size="sm" variant={l.opportunityType === 'post' ? 'muted' : 'evidence'}>
                          {t(OPPORTUNITY_LABELS[l.opportunityType])}
                        </Badge>
                      )}
                    </div>
                    <p className="font-semibold mt-1 truncate">{l.requirementTitle || l.companyName || t('Opportunity')}</p>
                    <p className="text-sm text-text-secondary truncate">
                      {l.companyName ? `${l.companyName} // ` : ''}
                      {l.sourcePlatform}
                      {l.location ? ` // ${l.location}` : ''}
                    </p>
                  </div>
                  <div className="md:w-56 shrink-0">
                    <div className="flex items-center justify-between term-label text-text-muted">
                      <span>{t('FIT METER')}</span>
                      <span className="num-mono text-text-primary">{l.fit.total} / 100</span>
                    </div>
                    <Meter value={l.fit.total} className="mt-1.5" />
                    <div className="term-label text-text-muted mt-1.5">{t('CONFIDENCE: {level}', { level: t(l.dataConfidence?.toUpperCase() || 'MEDIUM') })}</div>
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* ── companies ── */}
        <Card padding="none">
          <div className="flex items-center justify-between px-4 py-3 border-b-[1.5px] border-ink">
            <h2 className="font-display text-base font-bold uppercase flex items-center gap-2">
              <Building2 className="w-4 h-4 text-accent" /> {t('Companies interested')}
            </h2>
            <Link to="/matches" className="term-label text-accent hover:underline">
              {t('VIEW ALL')}
            </Link>
          </div>
          {matches.length === 0 ? (
            <EmptyState
              title={t('NO INBOUND YET')}
              description={profile.published ? t('Companies that search your skills land here.') : t('Go visible so companies can find you.')}
            />
          ) : (
            <ul className="divide-y divide-ink/15">
              {matches.slice(0, 5).map((m) => (
                <li key={m.id}>
                  <Link to={`/matches/${m.id}`} className="flex items-center justify-between gap-3 px-4 py-3 hover:bg-surface-dim">
                    <span className="min-w-0">
                      <span className="block font-semibold truncate">{m.companyName}</span>
                      <span className="block text-xs text-text-secondary truncate">{m.roleTitle}</span>
                    </span>
                    <span className="flex items-center gap-2 shrink-0">
                      {m.fit.total > 0 && <span className="num-mono text-sm font-bold">{m.fit.total}</span>}
                      <StatusBadge status={m.status} label={t(MATCH_STATUS_LABELS[m.status])} />
                      <ArrowRight className="w-3.5 h-3.5 text-text-muted" />
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>

        {/* ── meetings + agent ── */}
        <div className="space-y-5">
          <Card padding="none">
            <div className="flex items-center justify-between px-4 py-3 border-b-[1.5px] border-ink">
              <h2 className="font-display text-base font-bold uppercase flex items-center gap-2">
                <CalendarClock className="w-4 h-4 text-accent" /> {t('Meetings')}
              </h2>
              <Link to="/meetings" className="term-label text-accent hover:underline">
                {t('VIEW ALL')}
              </Link>
            </div>
            {meetings.length === 0 ? (
              <EmptyState title={t('NONE SCHEDULED')} description={t('Invitations from companies appear here for you to accept or decline.')} />
            ) : (
              <ul className="divide-y divide-ink/15">
                {meetings.slice(0, 4).map((m) => (
                  <li key={m.id}>
                    <Link to={`/matches/${m.matchId}`} className="block px-4 py-3 hover:bg-surface-dim">
                      <span className="flex items-center justify-between gap-2">
                        <span className="font-semibold truncate">{m.withName || m.title}</span>
                        <StatusBadge status={m.status} label={t(m.status)} />
                      </span>
                      <span className="term-label text-text-muted block mt-1">
                        {fmtDateTime(m.startAt)} · {t('{n} MIN', { n: m.durationMinutes })}
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </Card>

          <Card padding="none">
            <div className="px-4 py-3 border-b-[1.5px] border-ink">
              <h2 className="font-display text-base font-bold uppercase flex items-center gap-2">
                <Bot className="w-4 h-4 text-accent" /> {t('Your agent // {name}', { name: profile.agentName })}
              </h2>
            </div>
            <div className="px-4 py-3.5 space-y-2.5">
              <p className="text-sm text-text-secondary">
                {t('It answers companies from your profile and CV only — never inventing experience, and never agreeing a rate or start date.')}
              </p>
              <div className="grid grid-cols-2 gap-2 term-label">
                <span className="border border-ink px-2 py-1.5">
                  {t('RATE:')} <span className="num-mono normal-case text-text-primary">{profile.rateExpectation || t('not set')}</span>
                </span>
                <span className="border border-ink px-2 py-1.5">
                  {t('NOTICE:')} <span className="num-mono normal-case text-text-primary">{profile.noticePeriod || t('not set')}</span>
                </span>
                <span className="border border-ink px-2 py-1.5">
                  {t('HOURS:')} <span className="num-mono normal-case text-text-primary">{t('{n}/week', { n: profile.hoursPerWeek || '—' })}</span>
                </span>
                <span className="border border-ink px-2 py-1.5">
                  {t('CV:')} <span className="normal-case text-text-primary">{profile.hasResumeContext ? t('loaded') : t('missing')}</span>
                </span>
              </div>
              <Link to="/my-profile">
                <Button size="sm" variant="outline" className="w-full">
                  {t('Edit what it may say')}
                </Button>
              </Link>
            </div>
          </Card>
        </div>
      </div>

      {/* ── taxonomy ── */}
      <Card padding="none">
        <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 border-b-[1.5px] border-ink">
          <h2 className="font-display text-base font-bold uppercase">▪ {t('Opportunity taxonomy // how to play each one')}</h2>
          <span className="term-label text-text-muted">{t('4 SIGNAL CLASSES')}</span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 divide-y sm:divide-y-0 sm:divide-x divide-ink/15">
          {TAXONOMY.map((tx) => (
            <div key={tx.code} className="p-4 space-y-2">
              <div className="flex items-center justify-between">
                <Badge size="sm" variant={tx.type === 'post' ? 'muted' : 'evidence'}>
                  {t(OPPORTUNITY_LABELS[tx.type])}
                </Badge>
                <span className="term-label text-text-muted">{t('CLASS {code}', { code: tx.code })}</span>
              </div>
              <h3 className="font-display text-sm font-bold uppercase">{t(tx.title)}</h3>
              <p className="text-[13px] text-text-secondary leading-snug">{t(tx.body)}</p>
              <p className="term-label text-accent pt-1">{t(tx.play)}</p>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
};
