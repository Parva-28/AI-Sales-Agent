import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { clsx } from 'clsx';
import { ArrowLeft, CalendarClock, Copy, Loader2, Mail, PhoneMissed, Play, RefreshCw, Sparkles, Voicemail } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { ScoreRing } from '../../components/ui/ScoreRing';
import { ErrorBanner, FullPageSpinner, InfoBanner, StatusBadge } from '../../components/ui/Common';
import { CallWaveform } from '../../components/ui/CallWaveform';
import { BookingPanel } from '../../components/shared/BookingPanel';
import { FollowupPanel, OUTCOME_LABEL } from '../../components/shared/FollowupPanel';
import { Badge } from '../../components/ui/Badge';
import { BlockedClaims } from '../../components/shared/BlockedClaims';
import { TransferSwitch } from '../../components/shared/TransferSwitch';
import { CallMoments } from '../../components/shared/CallMoments';
import { callMoments } from '../../lib/moments';
import { SwitchingNote, useLanguageName } from '../../components/shared/LanguageSelect';
import { api, errorText } from '../../lib/api';
import type { Call, LanguageEvent, TranscriptLine } from '../../lib/types';
import { fmtDateTime, fmtDuration, titleCase } from '../../lib/format';
import { useI18n } from '../../lib/i18n';

const LIVE = ['queued', 'ringing', 'in_progress'];

/** System events of the booking-link exchange, shown as dividers in the transcript. */
const BOOKING_EVENTS: Record<string, string> = {
  booking_consent: 'text-success',
  booking_declined: 'text-text-secondary',
  booking_unavailable: 'text-warning'
};

/** The steps of a live transfer to a person, also shown as dividers. */
const TRANSFER_EVENTS: Record<string, string> = {
  transfer: 'text-accent',
  transfer_connected: 'text-success',
  transfer_failed: 'text-warning'
};

const TRANSFER_REASON: Record<string, string> = {
  declined: '1 was not pressed',
  not_answered: 'no answer',
  busy: 'line busy',
  failed: 'number could not be reached'
};

export const CallDetailPage: React.FC = () => {
  const { t } = useI18n();
  const { callId } = useParams<{ callId: string }>();
  const [call, setCall] = useState<Call | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const languageName = useLanguageName();

  const load = useCallback(() => api.get<Call>(`/calls/${callId}`).then(setCall).catch((e) => setError(errorText(e))), [callId]);

  useEffect(() => {
    load();
  }, [load]);

  const live = !!call && LIVE.includes(call.status);
  const waiting = live || (!!call && call.status === 'completed' && !call.analyzed);

  const transferText = (turn: TranscriptLine) => {
    const who = turn.to || t('A person');
    if (turn.kind === 'transfer') {
      // Calls from before transfers were screened carry only "Transferred to <number>".
      if (!turn.to) return `${t('Call transferred to a person')} · ${turn.text.replace(/^Transferred to /, '')}`;
      const ended = !live && call?.transferStatus === 'ringing';
      return `${t('Putting the call through to {who}…', { who })}${ended ? ` · ${t('the call ended during the transfer')}` : ''}`;
    }
    if (turn.kind === 'transfer_connected') return t('{who} took the call. The AI stepped out.', { who });
    const reason = turn.reason && TRANSFER_REASON[turn.reason];
    return `${t('{who} could not take the call. The AI came back on the line.', { who })}${reason ? ` (${t(reason)})` : ''}`;
  };
  useEffect(() => {
    if (!waiting) return;
    // During a live call a new turn lands every few seconds and how fast it shows up is
    // what people watch; once the call ends only the analysis is still to come.
    const id = setInterval(load, live ? 1000 : 3000);
    return () => clearInterval(id);
  }, [waiting, live, load]);

  const lastTurn = useRef<HTMLDivElement>(null);
  const turnCount = call?.transcript?.length ?? 0;
  // Key moments: choosing one scrolls the transcript to it and makes its lines flash.
  const lineEls = useRef<(HTMLDivElement | null)[]>([]);
  const lineRef = (i: number) => (el: HTMLDivElement | null) => {
    lineEls.current[i] = el;
    if (i === turnCount - 1) lastTurn.current = el;
  };
  const [moment, setMoment] = useState<number | null>(null);
  const [flash, setFlash] = useState<{ lines: number[]; at: number } | null>(null);
  const flashes = useRef(0); // a new number each time, so choosing the same moment again flashes again
  useEffect(() => {
    if (!flash) return;
    const id = setTimeout(() => setFlash(null), 2600);
    return () => clearTimeout(id);
  }, [flash]);
  useEffect(() => {
    // Follow the conversation while it is happening. 'nearest' leaves the page alone
    // when the newest line is already on screen, so reading earlier lines isn't yanked.
    if (live && turnCount) lastTurn.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }, [live, turnCount]);

  useEffect(() => () => {
    if (audioUrl) URL.revokeObjectURL(audioUrl);
  }, [audioUrl]);

  const loadRecording = async () => {
    setBusy('rec');
    try {
      setAudioUrl(URL.createObjectURL(await api.blob(`/calls/${callId}/recording`)));
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(null);
    }
  };

  const cancelRetry = async () => {
    setBusy('cancel-retry');
    try {
      await api.post(`/calls/${callId}/cancel-retry`);
      await load();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(null);
    }
  };

  const reanalyze = async () => {
    setBusy('analyze');
    try {
      await api.post(`/calls/${callId}/analyze`);
      await load();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(null);
    }
  };

  const copyEmail = async () => {
    if (!call?.followUpEmail) return;
    await navigator.clipboard.writeText(call.followUpEmail);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  if (!call) return error ? <ErrorBanner message={error} /> : <FullPageSpinner />;
  const name = call.lead?.prospectName || call.lead?.companyName || call.toNumber || 'Prospect';
  const switched = !!call.initialLanguage && call.initialLanguage !== call.language;
  // Language switches are drawn under the prospect line that caused them.
  const moments = callMoments(call, languageName);
  const switchesAt = new Map<number, LanguageEvent[]>();
  for (const e of call.languageEvents || []) switchesAt.set(e.turn, [...(switchesAt.get(e.turn) || []), e]);

  return (
    <div className="space-y-6">
      <Link to="/calls" className="text-sm text-text-secondary hover:text-text-primary inline-flex items-center gap-1">
        <ArrowLeft className="w-4 h-4" /> {t('Calls')}
      </Link>
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 flex-wrap">
            <h1 className="text-2xl font-bold tracking-tight">{t('Call with {name}', { name })}</h1>
            <StatusBadge status={call.status} />
            {/* The provider's status above; what the attempt achieved with the person here. */}
            {call.contactOutcome && OUTCOME_LABEL[call.contactOutcome] && (
              <Badge variant={OUTCOME_LABEL[call.contactOutcome].tone}>{t(OUTCOME_LABEL[call.contactOutcome].label)}</Badge>
            )}
            {call.interestLevel && <StatusBadge status={call.interestLevel} label={t('{level} lead', { level: titleCase(t(call.interestLevel)) })} />}
          </div>
          <p className="text-sm text-text-secondary mt-1">
            {call.channel === 'web' ? t('Browser test call') : t('{direction} phone call', { direction: titleCase(t(call.direction)) })} ·{' '}
            {switched
              ? t('started in {from}, now {to}', { from: languageName(call.initialLanguage), to: languageName(call.language) })
              : languageName(call.language)} ·{' '}
            {fmtDateTime(call.startedAt || call.createdAt)} ·{' '}
            {fmtDuration(call.durationSeconds)}
            {call.answeredBy && ` · ${t('answered by {who}', { who: t(call.answeredBy.replace(/_/g, ' ')) })}`}
          </p>
        </div>
        <div className="flex gap-2">
          {call.leadId && (
            <Link to={`/leads/${call.leadId}`}>
              <Button variant="outline">{t('Open lead')}</Button>
            </Link>
          )}
          {call.transcript && call.transcript.length > 0 && !LIVE.includes(call.status) && (
            <Button variant="ghost" leftIcon={<RefreshCw className="w-4 h-4" />} isLoading={busy === 'analyze'} onClick={reanalyze}>
              {t('Re-analyze')}
            </Button>
          )}
        </div>
      </div>
      <ErrorBanner message={error || call.error} />
      {/* Only 'in_progress' means audio is actually flowing; queued and ringing
          keep the plain banner so the waveform never implies a conversation. */}
      {call.status === 'in_progress' && (
        <Card>
          <CallWaveform label={t('Call in progress')} />
          <p className="text-xs text-text-secondary mt-2">
            {t('Speaking')} <strong className="text-text-primary">{languageName(call.language)}</strong>
          </p>
          {call.channel === 'phone' && <SwitchingNote code={call.language} />}
          {call.channel === 'phone' && !call.transferStatus && <TransferSwitch className="mt-3" />}
        </Card>
      )}
      {waiting && (
        <InfoBanner icon={<Loader2 className="w-4 h-4 animate-spin" />}>
          {LIVE.includes(call.status) ? t('The call is in progress — the transcript updates live.') : t('The AI is analysing the conversation…')}
        </InfoBanner>
      )}

      {/* Nobody answered. Say what happens next, and let someone stop it. */}
      {(call.nextRetryAt || call.retryCancelled || call.voicemailLeft) && (
        <Card className="space-y-3">
          <h2 className="text-sm font-semibold flex items-center gap-1.5">
            {call.voicemailLeft ? <Voicemail className="w-4 h-4 text-accent" /> : <PhoneMissed className="w-4 h-4 text-text-muted" />}
            {call.voicemailLeft ? t('Voicemail left') : t('Not answered')}
          </h2>
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
            <span className="text-text-secondary">
              {t('Attempt')} <strong className="num-mono text-text-primary">{call.attemptNumber}</strong>
            </span>
            {call.nextRetryAt ? (
              <span className="flex items-center gap-1.5 text-text-secondary">
                <CalendarClock className="w-4 h-4 text-accent" />
                {t('Calling again automatically at')}{' '}
                <strong className="text-text-primary">{fmtDateTime(call.nextRetryAt)}</strong>
              </span>
            ) : call.retryCancelled ? (
              <span className="text-text-muted">{t('Automatic retry cancelled — no further calls will be placed.')}</span>
            ) : (
              <span className="text-text-muted">{t('No further automatic attempts.')}</span>
            )}
            {call.nextRetryAt && (
              <Button size="sm" variant="outline" isLoading={busy === 'cancel-retry'} onClick={cancelRetry}>
                {t('Cancel retry')}
              </Button>
            )}
          </div>
          {call.voicemailLeft && (
            <p className="text-xs text-text-muted">
              {t('The AI left a spoken message summarising why it called. It appears in the transcript below, marked “AI agent · voicemail”.')}
            </p>
          )}
        </Card>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          {call.analyzed && call.summary && (
            <Card className="space-y-4">
              <div className="flex items-start gap-5">
                {call.interestLevel && <ScoreRing score={call.interestScore} size="md" label={t('Interest')} />}
                <div className="flex-1 space-y-2">
                  <h2 className="text-sm font-semibold flex items-center gap-1.5">
                    <Sparkles className="w-4 h-4 text-accent" /> {t('AI summary')}
                  </h2>
                  <p className="text-sm text-text-secondary">{call.summary}</p>
                  {call.sentiment && <p className="text-xs text-text-muted">{t('Sentiment:')} {call.sentiment}</p>}
                </div>
              </div>
              {call.nextBestAction && (
                <div className="p-4 bg-accent-tint/60 border border-accent rounded-2xl">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-accent">{t('Next-best action')}</div>
                  <p className="text-sm font-semibold mt-1">{call.nextBestAction}</p>
                  {call.nextBestActionReason && <p className="text-xs text-text-secondary mt-1">{call.nextBestActionReason}</p>}
                </div>
              )}
              {call.callbackRequestedAt && (
                <p className="text-sm flex items-center gap-2 text-warning">
                  <CalendarClock className="w-4 h-4" /> {t('Callback requested for {time}', { time: fmtDateTime(call.callbackRequestedAt) })}
                  {call.channel === 'web' && <span className="text-text-muted">· {t('practice call, so no call is placed')}</span>}
                </p>
              )}
            </Card>
          )}

          {call.hasRecording && (
            <Card padding="sm" className="flex items-center gap-3">
              {audioUrl ? (
                <audio controls src={audioUrl} className="w-full" />
              ) : (
                <Button variant="outline" leftIcon={<Play className="w-4 h-4" />} isLoading={busy === 'rec'} onClick={loadRecording}>
                  {t('Play recording')}
                </Button>
              )}
            </Card>
          )}

          {call.leadId && call.direction === 'outbound' && call.channel === 'phone' && <FollowupPanel leadId={call.leadId} />}

          <BookingPanel callId={call.id} />

          {!live && moments.length > 0 && (
            <CallMoments
              moments={moments}
              lines={call.transcript || []}
              active={moment}
              onPick={(i) => {
                const m = moments[i];
                setMoment(i);
                lineEls.current[m.line]?.scrollIntoView({ block: 'center', behavior: 'smooth' });
                setFlash({ lines: m.reply !== undefined ? [m.line, m.reply] : [m.line], at: ++flashes.current });
              }}
            />
          )}

          <Card>
            <h2 className="text-sm font-semibold mb-4">{t('Transcript')}</h2>
            {!call.transcript?.length ? (
              <p className="text-sm text-text-muted">{t('No conversation was recorded for this call.')}</p>
            ) : (
              <div className="space-y-3">
                {call.transcript.map((turn, i) => (
                  <React.Fragment key={i}>
                  {turn.speaker === 'system' && TRANSFER_EVENTS[turn.kind || ''] ? (
                  <div key={i} ref={lineRef(i)}
                       className={clsx('flex items-center gap-3 text-xs font-semibold text-center', TRANSFER_EVENTS[turn.kind || ''], flash?.lines.includes(i) && 'moment-flash')}>
                    <span className="h-px flex-1 bg-border-soft" />
                    {transferText(turn)}
                    <span className="h-px flex-1 bg-border-soft" />
                  </div>
                ) : turn.speaker === 'system' && BOOKING_EVENTS[turn.kind || ''] ? (
                  <div key={i} ref={lineRef(i)}
                       className={clsx('flex items-center gap-3 text-xs font-semibold text-center', BOOKING_EVENTS[turn.kind || ''], flash?.lines.includes(i) && 'moment-flash')}>
                    <span className="h-px flex-1 bg-border-soft" />
                    {turn.text}
                    <span className="h-px flex-1 bg-border-soft" />
                  </div>
                ) : (
                  <div key={i} ref={lineRef(i)}
                       className={clsx('flex', turn.speaker === 'agent' ? 'justify-start' : 'justify-end')}>
                    <div
                      key={flash?.lines.includes(i) ? flash.at : undefined}
                      className={clsx(
                        'max-w-[85%] px-4 py-2.5 rounded-2xl text-sm',
                        flash?.lines.includes(i) && 'moment-flash',
                        turn.speaker === 'agent' ? 'bg-accent-tint/60 rounded-tl-sm' : turn.objection ? 'bg-warning-tint rounded-tr-sm' : 'bg-canvas border border-border-hairline rounded-tr-sm'
                      )}
                    >
                      <div className="text-[11px] font-semibold text-text-muted mb-0.5">
                        {turn.speaker === 'agent'
                          ? turn.kind === 'voicemail'
                            ? t('AI agent · voicemail')
                            : turn.kind === 'booking_offer'
                            ? t('AI agent · asked to text a booking link')
                            : turn.kind === 'language_clarify'
                            ? t('AI agent · asked which language')
                            : t('AI agent')
                          : turn.speaker === 'system'
                          ? t('Answering machine')
                          : name}
                      </div>
                      {turn.text}
                      <BlockedClaims lines={turn.blocked} />
                    </div>
                  </div>
                  )}
                  {(switchesAt.get(i) || []).map((e) => (
                    <div key={`${i}-${e.to}`} className="flex items-center gap-3 text-xs font-semibold text-accent text-center">
                      <span className="h-px flex-1 bg-border-soft" />
                      {t('Switched to {language}', { language: languageName(e.to) })} ·{' '}
                      {e.reason === 'explicit' ? t('the prospect asked') : t('heard in their speech')}
                      <span className="h-px flex-1 bg-border-soft" />
                    </div>
                  ))}
                  </React.Fragment>
                ))}
              </div>
            )}
          </Card>
        </div>

        <div className="space-y-6">
          {call.analyzed && Object.keys(call.qualification).length > 0 && (
            <Card className="space-y-3">
              <div>
                <h2 className="text-sm font-semibold">{t('Qualification')}</h2>
                <p className="text-xs text-text-muted">{t('What the AI learned about need, budget, who decides and timing.')}</p>
              </div>
              {Object.entries(call.qualification).map(([k, v]) => (
                <div key={k}>
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-text-muted">{titleCase(k)}</div>
                  <div className={clsx('text-sm', v === 'Not discussed' && 'text-text-muted')}>{v}</div>
                </div>
              ))}
            </Card>
          )}
          {(call.objections.length > 0 || call.questionsAsked.length > 0) && (
            <Card className="space-y-3 text-sm">
              {call.objections.length > 0 && (
                <div>
                  <div className="text-xs font-semibold text-text-muted mb-1">{t('Objections')}</div>
                  <ul className="list-disc pl-5 space-y-1">{call.objections.map((o) => <li key={o}>{o}</li>)}</ul>
                </div>
              )}
              {call.questionsAsked.length > 0 && (
                <div>
                  <div className="text-xs font-semibold text-text-muted mb-1">{t('Prospect asked')}</div>
                  <ul className="list-disc pl-5 space-y-1">{call.questionsAsked.map((o) => <li key={o}>{o}</li>)}</ul>
                </div>
              )}
            </Card>
          )}
          {call.followUpEmail && (
            <Card className="space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold flex items-center gap-1.5">
                  <Mail className="w-4 h-4 text-accent" /> {t('Follow-up email draft')}
                </h2>
                <Button size="sm" variant="ghost" leftIcon={<Copy className="w-3.5 h-3.5" />} onClick={copyEmail}>
                  {copied ? t('Copied') : t('Copy')}
                </Button>
              </div>
              <pre className="text-xs whitespace-pre-wrap font-sans text-text-secondary bg-canvas p-3 rounded-xl max-h-80 overflow-y-auto">{call.followUpEmail}</pre>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
};
