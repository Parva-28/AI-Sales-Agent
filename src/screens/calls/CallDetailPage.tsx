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
import { SwitchingNote, useLanguageName } from '../../components/shared/LanguageSelect';
import { api, errorText } from '../../lib/api';
import type { Call, LanguageEvent } from '../../lib/types';
import { fmtDateTime, fmtDuration, titleCase } from '../../lib/format';

const LIVE = ['queued', 'ringing', 'in_progress'];

/** System events of the booking-link exchange, shown as dividers in the transcript. */
const BOOKING_EVENTS: Record<string, string> = {
  booking_consent: 'text-success',
  booking_declined: 'text-text-secondary',
  booking_unavailable: 'text-warning'
};

export const CallDetailPage: React.FC = () => {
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
  useEffect(() => {
    if (!waiting) return;
    // During a live call a new turn lands every few seconds and how fast it shows up is
    // what people watch; once the call ends only the analysis is still to come.
    const id = setInterval(load, live ? 1000 : 3000);
    return () => clearInterval(id);
  }, [waiting, live, load]);

  const lastTurn = useRef<HTMLDivElement>(null);
  const turnCount = call?.transcript?.length ?? 0;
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
  const switchesAt = new Map<number, LanguageEvent[]>();
  for (const e of call.languageEvents || []) switchesAt.set(e.turn, [...(switchesAt.get(e.turn) || []), e]);

  return (
    <div className="space-y-6">
      <Link to="/calls" className="text-sm text-text-secondary hover:text-text-primary inline-flex items-center gap-1">
        <ArrowLeft className="w-4 h-4" /> Calls
      </Link>
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 flex-wrap">
            <h1 className="text-2xl font-bold tracking-tight">Call with {name}</h1>
            <StatusBadge status={call.status} />
            {call.interestLevel && <StatusBadge status={call.interestLevel} label={`${titleCase(call.interestLevel)} lead`} />}
          </div>
          <p className="text-sm text-text-secondary mt-1">
            {call.channel === 'web' ? 'Browser test call' : `${titleCase(call.direction)} phone call`} ·{' '}
            {switched ? `started in ${languageName(call.initialLanguage)}, now ${languageName(call.language)}` : languageName(call.language)} ·{' '}
            {fmtDateTime(call.startedAt || call.createdAt)} ·{' '}
            {fmtDuration(call.durationSeconds)}
            {call.answeredBy && ` · answered by ${call.answeredBy.replace(/_/g, ' ')}`}
          </p>
        </div>
        <div className="flex gap-2">
          {call.leadId && (
            <Link to={`/leads/${call.leadId}`}>
              <Button variant="outline">Open lead</Button>
            </Link>
          )}
          {call.transcript && call.transcript.length > 0 && !LIVE.includes(call.status) && (
            <Button variant="ghost" leftIcon={<RefreshCw className="w-4 h-4" />} isLoading={busy === 'analyze'} onClick={reanalyze}>
              Re-analyze
            </Button>
          )}
        </div>
      </div>
      <ErrorBanner message={error || call.error} />
      {/* Only 'in_progress' means audio is actually flowing; queued and ringing
          keep the plain banner so the waveform never implies a conversation. */}
      {call.status === 'in_progress' && (
        <Card>
          <CallWaveform label="Call in progress" />
          <p className="text-xs text-text-secondary mt-2">
            Speaking <strong className="text-text-primary">{languageName(call.language)}</strong>
          </p>
          {call.channel === 'phone' && <SwitchingNote code={call.language} />}
        </Card>
      )}
      {waiting && (
        <InfoBanner icon={<Loader2 className="w-4 h-4 animate-spin" />}>
          {LIVE.includes(call.status) ? 'The call is in progress — the transcript updates live.' : 'The AI is analysing the conversation…'}
        </InfoBanner>
      )}

      {/* Nobody answered. Say what happens next, and let someone stop it. */}
      {(call.nextRetryAt || call.retryCancelled || call.voicemailLeft) && (
        <Card className="space-y-3">
          <h2 className="text-sm font-semibold flex items-center gap-1.5">
            {call.voicemailLeft ? <Voicemail className="w-4 h-4 text-accent" /> : <PhoneMissed className="w-4 h-4 text-text-muted" />}
            {call.voicemailLeft ? 'Voicemail left' : 'Not answered'}
          </h2>
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
            <span className="text-text-secondary">
              Attempt <strong className="num-mono text-text-primary">{call.attemptNumber}</strong>
            </span>
            {call.nextRetryAt ? (
              <span className="flex items-center gap-1.5 text-text-secondary">
                <CalendarClock className="w-4 h-4 text-accent" />
                Calling again automatically at{' '}
                <strong className="text-text-primary">{fmtDateTime(call.nextRetryAt)}</strong>
              </span>
            ) : call.retryCancelled ? (
              <span className="text-text-muted">Automatic retry cancelled — no further calls will be placed.</span>
            ) : (
              <span className="text-text-muted">No further automatic attempts.</span>
            )}
            {call.nextRetryAt && (
              <Button size="sm" variant="outline" isLoading={busy === 'cancel-retry'} onClick={cancelRetry}>
                Cancel retry
              </Button>
            )}
          </div>
          {call.voicemailLeft && (
            <p className="text-xs text-text-muted">
              The AI left a spoken message summarising why it called. It appears in the transcript below, marked
              “AI agent · voicemail”.
            </p>
          )}
        </Card>
      )}

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          {call.analyzed && call.summary && (
            <Card className="space-y-4">
              <div className="flex items-start gap-5">
                {call.interestLevel && <ScoreRing score={call.interestScore} size="md" label="Interest" />}
                <div className="flex-1 space-y-2">
                  <h2 className="text-sm font-semibold flex items-center gap-1.5">
                    <Sparkles className="w-4 h-4 text-accent" /> AI summary
                  </h2>
                  <p className="text-sm text-text-secondary">{call.summary}</p>
                  {call.sentiment && <p className="text-xs text-text-muted">Sentiment: {call.sentiment}</p>}
                </div>
              </div>
              {call.nextBestAction && (
                <div className="p-4 bg-accent-tint/60 border border-accent rounded-2xl">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-accent">Next-best action</div>
                  <p className="text-sm font-semibold mt-1">{call.nextBestAction}</p>
                  {call.nextBestActionReason && <p className="text-xs text-text-secondary mt-1">{call.nextBestActionReason}</p>}
                </div>
              )}
              {call.callbackRequestedAt && (
                <p className="text-sm flex items-center gap-2 text-warning">
                  <CalendarClock className="w-4 h-4" /> Callback requested for {fmtDateTime(call.callbackRequestedAt)}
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
                  Play recording
                </Button>
              )}
            </Card>
          )}

          <BookingPanel callId={call.id} />

          <Card>
            <h2 className="text-sm font-semibold mb-4">Transcript</h2>
            {!call.transcript?.length ? (
              <p className="text-sm text-text-muted">No conversation was recorded for this call.</p>
            ) : (
              <div className="space-y-3">
                {call.transcript.map((t, i) => (
                  <React.Fragment key={i}>
                  {t.kind === 'transfer' ? (
                  <div key={i} ref={i === turnCount - 1 ? lastTurn : undefined}
                       className="flex items-center gap-3 text-xs font-semibold text-success">
                    <span className="h-px flex-1 bg-border-soft" />
                    Call transferred to a person · {t.text.replace(/^Transferred to /, '')}
                    <span className="h-px flex-1 bg-border-soft" />
                  </div>
                ) : t.speaker === 'system' && BOOKING_EVENTS[t.kind || ''] ? (
                  <div key={i} ref={i === turnCount - 1 ? lastTurn : undefined}
                       className={clsx('flex items-center gap-3 text-xs font-semibold text-center', BOOKING_EVENTS[t.kind || ''])}>
                    <span className="h-px flex-1 bg-border-soft" />
                    {t.text}
                    <span className="h-px flex-1 bg-border-soft" />
                  </div>
                ) : (
                  <div key={i} ref={i === turnCount - 1 ? lastTurn : undefined}
                       className={clsx('flex', t.speaker === 'agent' ? 'justify-start' : 'justify-end')}>
                    <div
                      className={clsx(
                        'max-w-[85%] px-4 py-2.5 rounded-2xl text-sm',
                        t.speaker === 'agent' ? 'bg-accent-tint/60 rounded-tl-sm' : t.objection ? 'bg-warning-tint rounded-tr-sm' : 'bg-canvas border border-border-hairline rounded-tr-sm'
                      )}
                    >
                      <div className="text-[11px] font-semibold text-text-muted mb-0.5">
                        {t.speaker === 'agent'
                          ? t.kind === 'voicemail'
                            ? 'AI agent · voicemail'
                            : t.kind === 'booking_offer'
                            ? 'AI agent · asked to text a booking link'
                            : t.kind === 'language_clarify'
                            ? 'AI agent · asked which language'
                            : 'AI agent'
                          : t.speaker === 'system'
                          ? 'Answering machine'
                          : name}
                      </div>
                      {t.text}
                    </div>
                  </div>
                  )}
                  {(switchesAt.get(i) || []).map((e) => (
                    <div key={`${i}-${e.to}`} className="flex items-center gap-3 text-xs font-semibold text-accent text-center">
                      <span className="h-px flex-1 bg-border-soft" />
                      Switched to {languageName(e.to)} · {e.reason === 'explicit' ? 'the prospect asked' : 'heard in their speech'}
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
                <h2 className="text-sm font-semibold">Qualification</h2>
                <p className="text-xs text-text-muted">What the AI learned about need, budget, who decides and timing.</p>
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
                  <div className="text-xs font-semibold text-text-muted mb-1">Objections</div>
                  <ul className="list-disc pl-5 space-y-1">{call.objections.map((o) => <li key={o}>{o}</li>)}</ul>
                </div>
              )}
              {call.questionsAsked.length > 0 && (
                <div>
                  <div className="text-xs font-semibold text-text-muted mb-1">Prospect asked</div>
                  <ul className="list-disc pl-5 space-y-1">{call.questionsAsked.map((o) => <li key={o}>{o}</li>)}</ul>
                </div>
              )}
            </Card>
          )}
          {call.followUpEmail && (
            <Card className="space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold flex items-center gap-1.5">
                  <Mail className="w-4 h-4 text-accent" /> Follow-up email draft
                </h2>
                <Button size="sm" variant="ghost" leftIcon={<Copy className="w-3.5 h-3.5" />} onClick={copyEmail}>
                  {copied ? 'Copied' : 'Copy'}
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
