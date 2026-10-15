import React, { useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { clsx } from 'clsx';
import { ArrowLeft, CalendarPlus, Check, MessagesSquare, Send, Video, X } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Badge } from '../../components/ui/Badge';
import { Input, Label, Select, Textarea } from '../../components/ui/Field';
import { ErrorBanner, FullPageSpinner, InfoBanner, PageHeader, StatusBadge } from '../../components/ui/Common';
import { ScoreRing } from '../../components/ui/ScoreRing';
import { LanguageSelect } from '../../components/shared/LanguageSelect';
import { api, errorText } from '../../lib/api';
import { AVAILABILITY_LABELS, ENGAGEMENT_LABELS, MATCH_STATUS_LABELS, usePersona } from '../../lib/persona';
import type { AgentSession, AgentTranscriptLine, Match, Meeting } from '../../lib/types';
import { fmtDateTime } from '../../lib/format';
import { useI18n } from '../../lib/i18n';

const AgentChat: React.FC<{ match: Match; onFinished: () => void }> = ({ match, onFinished }) => {
  const { t } = useI18n();
  const [language, setLanguage] = useState('en');
  const [session, setSession] = useState<AgentSession | null>(null);
  const [lines, setLines] = useState<AgentTranscriptLine[]>([]);
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [ended, setEnded] = useState(false);
  const [result, setResult] = useState<AgentSession | null>(null);
  const [error, setError] = useState<string | null>(null);
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: 'smooth' });
  }, [lines]);

  const start = async () => {
    setBusy(true);
    setError(null);
    try {
      const r = await api.post<{ session: AgentSession; reply: string }>(`/matches/${match.id}/sessions`, { language });
      setSession(r.session);
      setLines([{ speaker: 'agent', text: r.reply, at: new Date().toISOString() }]);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  const send = async () => {
    const value = text.trim();
    if (!value || !session) return;
    setText('');
    setLines((l) => [...l, { speaker: 'company', text: value, at: new Date().toISOString() }]);
    setBusy(true);
    try {
      const r = await api.post<{ reply: string; ended: boolean }>(`/matches/${match.id}/sessions/${session.id}/turn`, { text: value });
      setLines((l) => [...l, { speaker: 'agent', text: r.reply, at: new Date().toISOString() }]);
      if (r.ended) setEnded(true);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  const finish = async () => {
    if (!session) return;
    setBusy(true);
    try {
      setResult(await api.post<AgentSession>(`/matches/${match.id}/sessions/${session.id}/end`, {}));
      onFinished();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  if (result) {
    return (
      <Card className="space-y-3">
        <h2 className="text-sm font-semibold">{t('What the agent told you')}</h2>
        <p className="text-sm">{result.summary}</p>
        {result.openPoints.length > 0 && (
          <div>
            <p className="text-xs text-text-muted mb-1">{t('{name} needs to confirm:', { name: match.talentName })}</p>
            <ul className="text-sm list-disc pl-5 space-y-0.5">
              {result.openPoints.map((p, i) => (
                <li key={i}>{p}</li>
              ))}
            </ul>
          </div>
        )}
        {result.nextStep && <p className="text-sm"><strong>{t('Next step:')}</strong> {result.nextStep}</p>}
      </Card>
    );
  }

  return (
    <Card className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-sm font-semibold flex items-center gap-1.5">
          <MessagesSquare className="w-4 h-4 text-accent" />
          {session ? t('Talking to {agent}', { agent: match.talent?.agentName || t('the agent') }) : t('Talk to {name}\'s agent', { name: match.talentName })}
        </h2>
        {!session && <LanguageSelect value={language} onChange={setLanguage} />}
      </div>
      <ErrorBanner message={error} />

      {!session ? (
        <>
          <p className="text-sm text-text-secondary">
            {t('Ask about experience, availability, rate or fit. The agent answers only from {name}\'s profile and CV, and books a meeting when you want to move forward.', { name: match.talentName })}
          </p>
          <Button isLoading={busy} onClick={start}>
            {t('Start the conversation')}
          </Button>
        </>
      ) : (
        <>
          <div className="max-h-96 overflow-y-auto space-y-2 p-3 bg-canvas rounded-2xl">
            {lines.map((l, i) => (
              <div key={i} className={clsx('flex', l.speaker === 'agent' ? 'justify-start' : 'justify-end')}>
                <p
                  className={clsx(
                    'max-w-[80%] px-3 py-2 rounded-2xl text-sm',
                    l.speaker === 'agent' ? 'bg-surface border border-border-hairline' : 'bg-accent text-white'
                  )}
                >
                  {l.text}
                </p>
              </div>
            ))}
            <div ref={bottom} />
          </div>
          {ended ? (
            <InfoBanner tone="success">{t('The agent closed the conversation. End it to get the summary.')}</InfoBanner>
          ) : (
            <div className="flex gap-2">
              <Input
                value={text}
                placeholder={t('Ask about experience, availability, rate…')}
                onChange={(e) => setText(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && !busy && send()}
              />
              <Button isLoading={busy} onClick={send} leftIcon={<Send className="w-4 h-4" />}>
                {t('Send')}
              </Button>
            </div>
          )}
          <div className="flex justify-end">
            <Button variant="outline" isLoading={busy} onClick={finish}>
              {t('End and summarise')}
            </Button>
          </div>
        </>
      )}
    </Card>
  );
};

const ProposeMeeting: React.FC<{ match: Match; onDone: () => void }> = ({ match, onDone }) => {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const [startAt, setStartAt] = useState('');
  const [duration, setDuration] = useState(30);
  const [agenda, setAgenda] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const propose = async () => {
    if (!startAt) return;
    setBusy(true);
    setError(null);
    try {
      await api.post<Meeting>(`/matches/${match.id}/meetings`, {
        startAt: new Date(startAt).toISOString(),
        durationMinutes: duration,
        agenda,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC'
      });
      setOpen(false);
      setStartAt('');
      setAgenda('');
      onDone();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  if (!open)
    return (
      <Button variant="secondary" leftIcon={<CalendarPlus className="w-4 h-4" />} onClick={() => setOpen(true)}>
        {t('Propose a meeting')}
      </Button>
    );

  return (
    <Card className="space-y-3">
      <h2 className="text-sm font-semibold">{t('Propose a meeting')}</h2>
      <ErrorBanner message={error} />
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <div>
          <Label hint={t('your local time')}>{t('When')}</Label>
          <Input type="datetime-local" value={startAt} onChange={(e) => setStartAt(e.target.value)} />
        </div>
        <div>
          <Label>{t('Length')}</Label>
          <Select value={duration} onChange={(e) => setDuration(Number(e.target.value))}>
            {[15, 30, 45, 60].map((d) => (
              <option key={d} value={d}>
                {d} minutes
              </option>
            ))}
          </Select>
        </div>
      </div>
      <div>
        <Label hint="optional">{t('What you want to cover')}</Label>
        <Textarea rows={2} value={agenda} onChange={(e) => setAgenda(e.target.value)} />
      </div>
      <div className="flex justify-end gap-2">
        <Button variant="ghost" onClick={() => setOpen(false)}>
          {t('Cancel')}
        </Button>
        <Button isLoading={busy} disabled={!startAt} onClick={propose}>
          {t('Send invitation')}
        </Button>
      </div>
    </Card>
  );
};

export const MatchDetailPage: React.FC = () => {
  const { t } = useI18n();
  const { matchId } = useParams();
  const { individual } = usePersona();
  const [match, setMatch] = useState<Match | null>(null);
  const [transcript, setTranscript] = useState<AgentSession | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = () =>
    api
      .get<Match>(`/matches/${matchId}`)
      .then(setMatch)
      .catch((e) => setError(errorText(e)));

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [matchId]);

  const decide = async (meeting: Meeting, accept: boolean) => {
    setBusy(true);
    setError(null);
    try {
      await api.post<Meeting>(`/meetings/${meeting.id}/decision`, { accept });
      await load();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  const openTranscript = async (session: AgentSession) => {
    try {
      setTranscript(await api.get<AgentSession>(`/matches/${matchId}/sessions/${session.id}`));
    } catch (e) {
      setError(errorText(e));
    }
  };

  if (error && !match) return <ErrorBanner message={error} />;
  if (!match) return <FullPageSpinner />;

  const other = individual ? match.companyName : match.talentName;
  const card = match.talent;

  return (
    <div className="space-y-6">
      <Link to="/matches" className="inline-flex items-center gap-1.5 text-sm text-text-muted hover:text-text-primary">
        <ArrowLeft className="w-4 h-4" /> {t('All matches')}
      </Link>

      <PageHeader
        title={other}
        subtitle={match.roleTitle}
        actions={
          <>
            <StatusBadge status={match.status} label={MATCH_STATUS_LABELS[match.status]} />
            <ProposeMeeting match={match} onDone={load} />
          </>
        }
      />
      <ErrorBanner message={error} />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          {!individual && <AgentChat match={match} onFinished={load} />}

          {match.meetings.length > 0 && (
            <Card className="space-y-3">
              <h2 className="text-sm font-semibold">{t('Meetings')}</h2>
              <ul className="divide-y divide-border-hairline">
                {match.meetings.map((m) => {
                  const mySide = individual ? 'talent' : 'company';
                  const canDecide = m.status === 'proposed' && m.proposedBy !== mySide;
                  return (
                    <li key={m.id} className="py-3 flex flex-wrap items-center justify-between gap-3">
                      <div className="min-w-0">
                        <p className="text-sm font-medium">{m.title}</p>
                        <p className="text-xs text-text-muted">
                          {fmtDateTime(m.startAt)} · {t('{n} min · proposed by {who}', { n: m.durationMinutes, who: m.proposedBy === 'company' ? match.companyName : match.talentName })}
                        </p>
                        {m.agenda && <p className="text-sm text-text-secondary mt-1">{m.agenda}</p>}
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        <StatusBadge status={m.status} />
                        {canDecide && (
                          <>
                            <Button size="sm" isLoading={busy} leftIcon={<Check className="w-3.5 h-3.5" />} onClick={() => decide(m, true)}>
                              {t('Accept')}
                            </Button>
                            <Button size="sm" variant="outline" isLoading={busy} leftIcon={<X className="w-3.5 h-3.5" />} onClick={() => decide(m, false)}>
                              {t('Decline')}
                            </Button>
                          </>
                        )}
                        {m.status === 'confirmed' && (
                          <a href={m.joinUrl} target="_blank" rel="noreferrer">
                            <Button size="sm" variant="secondary" leftIcon={<Video className="w-3.5 h-3.5" />}>
                              {t('Join')}
                            </Button>
                          </a>
                        )}
                      </div>
                    </li>
                  );
                })}
              </ul>
            </Card>
          )}

          <Card className="space-y-3">
            <h2 className="text-sm font-semibold">
              {individual ? t('What your agent said on your behalf') : t('Conversations with the agent')}
            </h2>
            {match.sessions.length === 0 ? (
              <p className="text-sm text-text-muted">{t('No conversation yet.')}</p>
            ) : (
              <ul className="divide-y divide-border-hairline">
                {match.sessions.map((s) => (
                  <li key={s.id} className="py-3">
                    <div className="flex items-center justify-between gap-3">
                      <p className="text-xs text-text-muted">
                        {fmtDateTime(s.startedAt)} · {s.turnCount} turns
                        {s.outcome ? ` · ${s.outcome.replace(/_/g, ' ')}` : ''}
                      </p>
                      <Button size="sm" variant="ghost" onClick={() => openTranscript(s)}>
                        {t('Read transcript')}
                      </Button>
                    </div>
                    {s.summary && <p className="text-sm mt-1">{s.summary}</p>}
                    {s.openPoints.length > 0 && (
                      <p className="text-xs text-warning mt-1">{t('To confirm:')} {s.openPoints.join(' · ')}</p>
                    )}
                  </li>
                ))}
              </ul>
            )}
            {transcript?.transcript && (
              <div className="mt-2 p-3 bg-canvas rounded-2xl space-y-2 max-h-96 overflow-y-auto">
                {transcript.transcript.map((l, i) => (
                  <div key={i} className={clsx('flex', l.speaker === 'agent' ? 'justify-start' : 'justify-end')}>
                    <p
                      className={clsx(
                        'max-w-[80%] px-3 py-2 rounded-2xl text-sm',
                        l.speaker === 'agent' ? 'bg-surface border border-border-hairline' : 'bg-accent-tint'
                      )}
                    >
                      <span className="block text-[10px] uppercase tracking-wide text-text-muted mb-0.5">
                        {l.speaker === 'agent' ? t('Agent') : match.companyName}
                      </span>
                      {l.text}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>

        <div className="space-y-6">
          {match.fit.total > 0 && (
            <Card className="space-y-3">
              <h2 className="text-sm font-semibold">{t('Role fit')}</h2>
              <div className="flex items-center gap-4">
                <ScoreRing score={match.fit.total} size="md" />
                <div className="text-sm space-y-0.5">
                  <div>{t('Skills')} <strong className="num-mono">{match.fit.skills}</strong></div>
                  <div>{t('Experience')} <strong className="num-mono">{match.fit.experience}</strong></div>
                  <div>{t('Availability')} <strong className="num-mono">{match.fit.availability}</strong></div>
                </div>
              </div>
              {match.fit.reasoning && <p className="text-sm text-text-secondary">{match.fit.reasoning}</p>}
              {match.evidence.length > 0 && (
                <ul className="text-xs text-text-muted space-y-1">
                  {match.evidence.map((e, i) => (
                    <li key={i} className="pl-3 border-l-2 border-evidence-tint">“{e}”</li>
                  ))}
                </ul>
              )}
              {match.gaps.length > 0 && <p className="text-xs text-warning">{t('Gaps:')} {match.gaps.join(' · ')}</p>}
            </Card>
          )}

          {card && (
            <Card className="space-y-2">
              <h2 className="text-sm font-semibold">{individual ? t('Your profile as they see it') : match.talentName}</h2>
              <p className="text-sm font-medium">{card.headline}</p>
              <p className="text-sm text-text-secondary">{card.summary}</p>
              <div className="flex flex-wrap gap-1.5 pt-1">
                {card.skills.slice(0, 12).map((s) => (
                  <Badge key={s} size="sm" variant="muted">
                    {s}
                  </Badge>
                ))}
              </div>
              <p className="text-xs text-text-muted pt-1">
                {t(AVAILABILITY_LABELS[card.availability])}
                {card.engagement.length ? ` · ${card.engagement.map((e) => t(ENGAGEMENT_LABELS[e])).join(', ')}` : ''}
                {card.yearsExperience ? ` · ${t('{n} years', { n: card.yearsExperience })}` : ''}
                {card.rateExpectation ? ` · ${card.rateExpectation}` : ''}
              </p>
            </Card>
          )}

          {match.roleDescription && (
            <Card className="space-y-2">
              <h2 className="text-sm font-semibold">{t('The role')}</h2>
              <p className="text-sm text-text-secondary whitespace-pre-wrap">{match.roleDescription}</p>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
};
