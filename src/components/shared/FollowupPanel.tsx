import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarClock, Mail, MessageSquareText, PhoneMissed, X } from 'lucide-react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';
import { Input } from '../ui/Field';
import { ErrorBanner } from '../ui/Common';
import { api, errorText } from '../../lib/api';
import type { ContactOutcome, FollowupState, FollowupView } from '../../lib/types';
import { useI18n } from '../../lib/i18n';

type Tone = 'success' | 'accent' | 'danger' | 'warning' | 'muted';

export const OUTCOME_LABEL: Record<ContactOutcome, { label: string; tone: Tone }> = {
  conversation: { label: 'Conversation', tone: 'success' },
  busy: { label: 'Busy', tone: 'warning' },
  unreachable: { label: 'Unreachable (reason unconfirmed)', tone: 'warning' },
  no_answer: { label: 'No answer', tone: 'warning' },
  voicemail: { label: 'Voicemail', tone: 'accent' },
  ended_before_conversation: { label: 'Ended before conversation', tone: 'warning' },
  conversation_interrupted: { label: 'Conversation interrupted', tone: 'warning' },
  callback_requested: { label: 'Callback requested', tone: 'accent' },
  invalid_number: { label: 'Invalid / wrong number', tone: 'danger' },
  technical_failure: { label: 'Technical failure', tone: 'danger' },
  not_interested: { label: 'Not interested / do not contact', tone: 'muted' }
};

const STATE_LABEL: Record<FollowupState, string> = {
  idle: 'Nothing scheduled',
  retry_scheduled: 'Retry scheduled',
  callback_scheduled: 'Callback booked',
  dialing: 'Calling now',
  awaiting_reply: 'Waiting for their reply',
  awaiting_confirmation: 'Waiting for them to confirm a time',
  email_only: 'Email only — calls paused',
  done: 'Reached',
  cancelled: 'Cancelled',
  stopped: 'Stopped'
};

const SOURCE_LABEL: Record<string, string> = {
  automatic: 'Automatic retry',
  lead_requested: 'Requested by the lead',
  manual: 'Scheduled by your team'
};

const REASON_LABEL: Record<string, string> = {
  busy: 'line was busy',
  no_answer: 'no answer',
  unreachable: 'call did not connect',
  voicemail: 'reached voicemail',
  failed: 'call could not be connected',
  technical_failure: 'technical failure',
  ended_before_conversation: 'ended before any conversation',
  callback_requested: 'they asked for this time on the call',
  lead_requested: 'they asked for this time by SMS',
  email_reply: 'they asked for this time by email',
  rescheduled: 'your team chose this time',
  lead_asked_later: 'they asked to talk later',
  awaiting_confirmation: 'waiting for them to confirm'
};

const MSG_LABEL: Record<string, string> = {
  queued: 'Queued',
  sending: 'Sending',
  processed: 'Accepted by the gateway phone',
  sent: 'Accepted by the provider',
  delivered: 'Delivered',
  failed: 'Failed',
  bounced: 'Bounced',
  complained: 'Marked as spam'
};

/** A moment in the calling time zone, e.g. "Sat, 26 Sep, 4:30 pm IST". */
const fmtIn = (iso: string | null | undefined, tz: string) => {
  if (!iso) return '—';
  const text = new Intl.DateTimeFormat('en-IN', {
    timeZone: tz,
    weekday: 'short',
    day: '2-digit',
    month: 'short',
    hour: 'numeric',
    minute: '2-digit'
  }).format(new Date(iso));
  return `${text} ${tz === 'Asia/Kolkata' ? 'IST' : `(${tz})`}`;
};

/** The value a datetime-local input needs, in the calling time zone. */
const localInput = (iso: string | null, tz: string) => {
  const when = iso ? new Date(iso) : new Date(Date.now() + 60 * 60 * 1000);
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat('en-GB', {
      timeZone: tz,
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      hourCycle: 'h23'
    })
      .formatToParts(when)
      .map((p) => [p.type, p.value])
  );
  return `${parts.year}-${parts.month}-${parts.day}T${parts.hour}:${parts.minute}`;
};

const Row: React.FC<{ label: string; children: React.ReactNode }> = ({ label, children }) => (
  <div className="flex flex-col sm:flex-row sm:items-start gap-0.5 sm:gap-3 text-sm">
    <span className="sm:w-36 shrink-0 text-text-muted">{label}</span>
    <div className="min-w-0 break-words">{children}</div>
  </div>
);

/** Latest contact outcome, the next attempt and its reason, and how the email and SMS fared. */
export const FollowupPanel: React.FC<{ leadId: string }> = ({ leadId }) => {
  const { t } = useI18n();
  const [view, setView] = useState<FollowupView | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [when, setWhen] = useState('');

  const load = useCallback(
    () =>
      api
        .get<FollowupView>(`/leads/${leadId}/followup`)
        .then(setView)
        .catch((e) => setError(errorText(e))),
    [leadId]
  );

  useEffect(() => {
    load();
    const timer = setInterval(load, 15000);
    return () => clearInterval(timer);
  }, [load]);

  if (!view) return error ? <ErrorBanner message={error} /> : null;
  if (!view.latestCallId && view.state === 'idle') return null;

  const tz = view.timezone;
  const outcome = view.latestOutcome ? OUTCOME_LABEL[view.latestOutcome] : null;
  const pending = !!view.nextAttemptAt || ['awaiting_reply', 'awaiting_confirmation', 'callback_scheduled'].includes(view.state);

  const act = async (label: string, run: () => Promise<FollowupView>) => {
    setBusy(label);
    setError(null);
    try {
      setView(await run());
      setEditing(false);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(null);
    }
  };

  const email = view.email.latest;
  const sms = view.sms.latest;

  return (
    <Card className="space-y-4">
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <h2 className="text-sm font-semibold flex items-center gap-2">
          <PhoneMissed className="w-4 h-4 text-accent" />
          {t('Follow-up')}
        </h2>
        <Badge variant={view.state === 'stopped' ? 'danger' : view.state === 'done' ? 'success' : 'accent'}>
          {t(STATE_LABEL[view.state] || view.state)}
        </Badge>
      </div>

      {error && <ErrorBanner message={error} />}
      {view.automaticCallsPaused && (
        <p className="text-xs text-warning">
          {t('Automatic calling is paused on this server. No retry or callback is dialled until it is resumed; anything overdue by more than an hour is dropped, not saved up.')}
        </p>
      )}

      <div className="space-y-2">
        <Row label={t('Latest outcome')}>
          {outcome ? (
            <Badge variant={outcome.tone}>{t(outcome.label)}</Badge>
          ) : (
            <span className="text-text-muted">{view.latestProviderStatus || '—'}</span>
          )}
          {view.latestCallId && (
            <Link to={`/calls/${view.latestCallId}`} className="ml-2 text-xs text-accent font-semibold hover:underline">
              {t('Open call')}
            </Link>
          )}
        </Row>
        <Row label={t('Last attempt')}>{fmtIn(view.lastAttemptAt, tz)}</Row>
        <Row label={t('Next attempt')}>
          {view.nextAttemptAt ? (
            <>
              <span className="font-semibold">{fmtIn(view.nextAttemptAt, tz)}</span>
              <span className="block text-xs text-text-secondary">
                {t(SOURCE_LABEL[view.nextSource || ''] || view.nextSource || '')}
                {view.retryReason && ` · ${t(REASON_LABEL[view.retryReason] || view.retryReason)}`}
              </span>
            </>
          ) : view.state === 'awaiting_confirmation' && view.proposedAt ? (
            <span>{t('Offered {time}; waiting for YES', { time: fmtIn(view.proposedAt, tz) })}</span>
          ) : (
            <span className="text-text-muted">{t('None scheduled')}</span>
          )}
        </Row>
        <Row label={t('Attempts')}>
          {t('Attempt {n} · {today} of {max} automatic calls today', {
            n: String(view.attemptNumber || 0),
            today: String(view.attemptsToday),
            max: String(view.maxAttemptsPerDay)
          })}
          <span className="block text-xs text-text-muted">{t('Calling hours {hours}', { hours: view.callingHours })}</span>
        </Row>
        <Row label={t('Email')}>
          <span className="inline-flex items-center gap-1.5">
            <Mail className="w-3.5 h-3.5 text-text-muted" />
            {email ? t(MSG_LABEL[email.status] || email.status) : view.email.available ? t('None sent for this lead yet') : t('Unavailable')}
          </span>
          {email && (
            <span className="block text-xs text-text-secondary">
              {email.kind === 'recovery' ? t('Call-drop recovery email') : t('Missed-call email')} · {email.to}
              {email.sentAt && ` · ${fmtIn(email.sentAt, tz)}`}
            </span>
          )}
          {email?.error && <span className="block text-xs text-danger">{email.error}</span>}
          {!email && view.email.reason && <span className="block text-xs text-text-muted">{view.email.reason}</span>}
          {view.email.warning && <span className="block text-xs text-warning">{view.email.warning}</span>}
        </Row>
        <Row label={t('SMS')}>
          <span className="inline-flex items-center gap-1.5">
            <MessageSquareText className="w-3.5 h-3.5 text-text-muted" />
            {sms ? t(MSG_LABEL[sms.status] || sms.status) : view.sms.available ? t('Not sent yet') : t('Unavailable')}
          </span>
          {sms?.error && <span className={`block text-xs ${sms.status === 'failed' ? 'text-danger' : 'text-warning'}`}>{sms.error}</span>}
          {!sms && view.sms.reason && <span className="block text-xs text-text-muted">{view.sms.reason}</span>}
          {sms && !view.sms.available && view.sms.reason && <span className="block text-xs text-text-muted">{view.sms.reason}</span>}
        </Row>
        {view.smsThread.length > 0 && (
          <div className="space-y-2 pt-1">
            <p className="text-sm text-text-muted">{t('SMS conversation')}</p>
            <ul className="space-y-2 max-h-80 overflow-y-auto pr-1">
              {view.smsThread.map((m) => {
                const theirs = m.direction === 'inbound';
                return (
                  <li key={m.id} className={`flex ${theirs ? 'justify-start' : 'justify-end'}`}>
                    <div
                      className={`max-w-[85%] rounded-lg border px-3 py-2 text-sm break-words ${
                        theirs ? 'bg-canvas border-border-hairline' : 'bg-accent-tint border-accent/30'
                      }`}
                    >
                      <p className="whitespace-pre-wrap">{m.body}</p>
                      <p className="mt-1 text-[11px] text-text-muted">
                        {theirs ? t('Lead') : t('Us')} · {fmtIn(m.at, tz)}
                        {!theirs && ` · ${t(MSG_LABEL[m.status] || m.status)}`}
                      </p>
                      {m.error && m.status === 'failed' && <p className="text-[11px] text-danger">{m.error}</p>}
                    </div>
                  </li>
                );
              })}
            </ul>
          </div>
        )}
        {view.note && <p className="text-xs text-text-secondary">{view.note}</p>}
      </div>

      {editing ? (
        <div className="flex flex-col sm:flex-row sm:items-center gap-2">
          <Input type="datetime-local" value={when} onChange={(e) => setWhen(e.target.value)} aria-label={t('Callback time (IST)')} />
          <div className="flex gap-2">
            <Button
              size="sm"
              isLoading={busy === 'reschedule'}
              disabled={!when}
              onClick={() => act('reschedule', () => api.post<FollowupView>(`/leads/${leadId}/followup/reschedule`, { at: when }))}
            >
              {t('Save')}
            </Button>
            <Button size="sm" variant="ghost" onClick={() => setEditing(false)}>
              {t('Close')}
            </Button>
          </div>
        </div>
      ) : (
        view.state !== 'stopped' && (
          <div className="flex flex-wrap gap-2">
            <Button
              size="sm"
              variant="outline"
              leftIcon={<CalendarClock className="w-3.5 h-3.5" />}
              onClick={() => {
                setWhen(localInput(view.nextAttemptAt, tz));
                setEditing(true);
              }}
            >
              {t('Reschedule')}
            </Button>
            {pending && (
              <Button
                size="sm"
                variant="ghost"
                leftIcon={<X className="w-3.5 h-3.5" />}
                isLoading={busy === 'cancel'}
                onClick={() => act('cancel', () => api.post<FollowupView>(`/leads/${leadId}/followup/cancel`))}
              >
                {t('Cancel next attempt')}
              </Button>
            )}
          </div>
        )
      )}
    </Card>
  );
};
