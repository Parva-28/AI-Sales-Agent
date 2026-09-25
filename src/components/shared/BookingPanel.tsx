import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { clsx } from 'clsx';
import { CalendarCheck, Check, Circle, Copy, Loader2, MessageSquareText, Send, StopCircle, X } from 'lucide-react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';
import { ErrorBanner } from '../ui/Common';
import { api, errorText } from '../../lib/api';
import type { BookingInvite, BookingStage, SmsRecord } from '../../lib/types';
import { fmtDateTime } from '../../lib/format';

const STAGE: Record<BookingStage, { label: string; tone: 'success' | 'accent' | 'danger' | 'warning' | 'muted' }> = {
  waiting: { label: 'Waiting for booking', tone: 'accent' },
  followup_scheduled: { label: 'Follow-up scheduled', tone: 'accent' },
  followup_calling: { label: 'Follow-up call in progress', tone: 'accent' },
  followup_completed: { label: 'Follow-up completed', tone: 'muted' },
  booked: { label: 'Booked', tone: 'success' },
  paused: { label: 'Follow-up paused', tone: 'warning' },
  stopped: { label: 'Stopped', tone: 'muted' },
  expired: { label: 'Link expired', tone: 'muted' }
};

const STOP_REASON: Record<string, string> = {
  manual: 'stopped by your team',
  opted_out: 'they replied STOP',
  do_not_call: 'the number is on your Do-Not-Call list',
  not_interested: 'they said they are not interested',
  expired: 'the link expired'
};

const SMS_LABEL: Record<SmsRecord['status'], string> = {
  queued: 'SMS queued',
  processed: 'SMS picked up by the gateway phone',
  sent: 'SMS sent',
  delivered: 'SMS delivered',
  failed: 'SMS failed',
  received: 'Reply received'
};

const FINAL_STAGES: BookingStage[] = ['booked', 'stopped', 'expired', 'followup_completed'];

type StepState = 'done' | 'pending' | 'failed' | 'idle';

const Step: React.FC<{ state: StepState; title: string; detail?: React.ReactNode }> = ({ state, title, detail }) => (
  <li className="flex gap-3">
    <span
      className={clsx(
        'mt-0.5 w-5 h-5 shrink-0 rounded-full border-[1.5px] flex items-center justify-center',
        state === 'done' && 'bg-success border-success text-white',
        state === 'failed' && 'bg-danger border-danger text-white',
        state === 'pending' && 'border-accent text-accent',
        state === 'idle' && 'border-border-hairline text-text-muted'
      )}
    >
      {state === 'done' ? (
        <Check className="w-3 h-3" />
      ) : state === 'failed' ? (
        <X className="w-3 h-3" />
      ) : state === 'pending' ? (
        <Loader2 className="w-3 h-3 animate-spin" />
      ) : (
        <Circle className="w-2 h-2" />
      )}
    </span>
    <div className="min-w-0">
      <p className={clsx('text-sm font-semibold', state === 'idle' && 'text-text-muted', state === 'failed' && 'text-danger')}>
        {title}
      </p>
      {detail && <div className="text-xs text-text-secondary break-words">{detail}</div>}
    </div>
  </li>
);

const smsStep = (sms: SmsRecord | undefined): { state: StepState; title: string; detail?: React.ReactNode } => {
  if (!sms) return { state: 'idle', title: 'SMS not queued' };
  const when = sms.deliveredAt || sms.sentAt || sms.createdAt;
  if (sms.status === 'failed') return { state: 'failed', title: SMS_LABEL.failed, detail: sms.lastError || 'The gateway reported a failure.' };
  if (sms.status === 'sent' || sms.status === 'delivered')
    return { state: 'done', title: SMS_LABEL[sms.status], detail: `${fmtDateTime(when)} · to ${sms.recipient}` };
  return {
    state: 'pending',
    title: SMS_LABEL[sms.status],
    detail: (
      <>
        {`To ${sms.recipient}`}
        {sms.lastError && <span className="block text-warning">{sms.lastError}</span>}
      </>
    )
  };
};

const InviteCard: React.FC<{ invite: BookingInvite; onChanged: () => void }> = ({ invite, onChanged }) => {
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const stage = STAGE[invite.stage];
  const texts = invite.sms.filter((m) => m.direction !== 'inbound');
  const replies = invite.sms.filter((m) => m.direction === 'inbound');
  const latestSms = texts[texts.length - 1];
  const open = invite.status === 'waiting' || invite.status === 'paused';
  const followupPending = open && !invite.followupsOff && invite.followupCount < invite.maxFollowupCalls;

  const act = async (label: string, run: () => Promise<unknown>) => {
    setBusy(label);
    setError(null);
    try {
      await run();
      onChanged();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(null);
    }
  };

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(invite.bookingUrl);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      setError('Could not copy. The link is: ' + invite.bookingUrl);
    }
  };

  const sms = smsStep(latestSms);
  const followup: { state: StepState; title: string; detail?: React.ReactNode } = (() => {
    const call = invite.lastFollowupCall;
    const callLink = call ? (
      <Link to={`/calls/${call.id}`} className="text-accent font-semibold hover:underline">
        Open the follow-up call
      </Link>
    ) : null;
    switch (invite.stage) {
      case 'followup_scheduled':
        return { state: 'pending', title: 'Follow-up scheduled', detail: `The AI calls again at ${fmtDateTime(invite.nextFollowupAt)} if they have not booked.` };
      case 'followup_calling':
        return { state: 'pending', title: 'Follow-up call in progress', detail: callLink };
      case 'followup_completed':
        return { state: 'done', title: 'Follow-up completed', detail: callLink };
      case 'paused':
        return { state: 'failed', title: 'Follow-up paused', detail: invite.error || 'Calendly could not be checked. The AI will not call until it can.' };
      case 'stopped':
        return { state: 'idle', title: 'Stopped', detail: `No follow-up call: ${STOP_REASON[invite.stopReason || ''] || invite.stopReason || 'stopped'}.` };
      case 'expired':
        return { state: 'idle', title: 'Link expired', detail: fmtDateTime(invite.expiresAt) };
      case 'booked':
        return { state: 'idle', title: 'No follow-up needed', detail: callLink };
      default:
        if (invite.followupsOff) return { state: 'idle', title: 'Automatic follow-up is off', detail: invite.followupsOff };
        if (invite.maxFollowupCalls === 0)
          return { state: 'idle', title: 'No follow-up call', detail: 'Follow-up calls are set to none in Settings → Calling.' };
        if (invite.error) return { state: 'idle', title: 'No follow-up call', detail: invite.error };
        return {
          state: 'idle',
          title: 'Follow-up not scheduled yet',
          detail: 'The clock starts when the gateway confirms the text was sent.'
        };
    }
  })();

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs text-text-secondary">
          Asked for a person on the{' '}
          <Link to={`/calls/${invite.sourceCallId}`} className="text-accent font-semibold hover:underline">
            call
          </Link>{' '}
          · link valid until {fmtDateTime(invite.expiresAt)}
        </p>
        <Badge variant={stage.tone}>{stage.label}</Badge>
      </div>

      <ErrorBanner message={error} />

      <ol className="space-y-3">
        <Step
          state={invite.consentRecordedAt ? 'done' : 'idle'}
          title="Consent received"
          detail={invite.consentRecordedAt ? `${fmtDateTime(invite.consentRecordedAt)} · agreed to a text at ${invite.phone}` : undefined}
        />
        <Step {...sms} />
        <Step
          state={invite.firstOpenedAt ? 'done' : 'idle'}
          title={invite.firstOpenedAt ? 'Link opened' : 'Link not opened yet'}
          detail={invite.firstOpenedAt ? fmtDateTime(invite.firstOpenedAt) : undefined}
        />
        {invite.status === 'booked' ? (
          <Step
            state="done"
            title={`Booked for ${fmtDateTime(invite.meetingStartAt)}`}
            detail={`Confirmed with Calendly${invite.matchMethod && invite.matchMethod !== 'token' ? ` (matched by ${invite.matchMethod})` : ''} · ${fmtDateTime(invite.bookedAt)}`}
          />
        ) : (
          <Step
            state={open ? 'pending' : 'idle'}
            title="Waiting for booking"
            detail="Shown as booked only once Calendly confirms it."
          />
        )}
        <Step {...followup} />
      </ol>

      {replies.length > 0 && (
        <div className="border-[1.5px] border-ink bg-canvas p-3 space-y-1">
          <p className="term-label text-text-secondary">Their replies</p>
          {replies.map((m) => (
            <p key={m.id} className="text-sm">
              “{m.body}” <span className="text-xs text-text-muted">· {fmtDateTime(m.createdAt)}</span>
            </p>
          ))}
        </div>
      )}

      {texts.length > 1 && (
        <details className="text-xs text-text-secondary">
          <summary className="cursor-pointer">All texts ({texts.length})</summary>
          <ul className="mt-2 space-y-1">
            {texts.map((m) => (
              <li key={m.id}>
                {fmtDateTime(m.createdAt)} · {m.purpose === 'resend' ? 'resent' : 'first text'} · {SMS_LABEL[m.status]}
                {m.lastError && m.status === 'failed' ? ` — ${m.lastError}` : ''}
              </li>
            ))}
          </ul>
        </details>
      )}

      <div className="flex flex-wrap gap-2">
        <Button
          variant="outline"
          size="sm"
          leftIcon={<Send className="w-4 h-4" />}
          isLoading={busy === 'resend'}
          disabled={!open}
          onClick={() => act('resend', () => api.post(`/bookings/${invite.id}/resend`))}
        >
          Resend link
        </Button>
        {followupPending && (
          <Button
            variant="danger"
            size="sm"
            leftIcon={<StopCircle className="w-4 h-4" />}
            isLoading={busy === 'stop'}
            onClick={() => act('stop', () => api.post(`/bookings/${invite.id}/stop`))}
          >
            Stop follow-up
          </Button>
        )}
        <Button variant="ghost" size="sm" leftIcon={<Copy className="w-4 h-4" />} onClick={copy}>
          {copied ? 'Copied' : 'Copy booking link'}
        </Button>
      </div>
    </div>
  );
};

/**
 * The booking link texted when a prospect asked for a person: consent, the SMS,
 * whether they opened and booked, and the follow-up call.
 *
 * Renders nothing when no link was ever sent for this lead or call.
 */
export const BookingPanel: React.FC<{ leadId?: string; callId?: string }> = ({ leadId, callId }) => {
  const [items, setItems] = useState<BookingInvite[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const path = leadId ? `/bookings/leads/${leadId}` : `/bookings/calls/${callId}`;

  const load = useCallback(
    () =>
      api
        .get<{ items: BookingInvite[] }>(path)
        .then((r) => {
          setItems(r.items);
          setError(null);
        })
        .catch((e) => setError(errorText(e))),
    [path]
  );

  useEffect(() => {
    load();
  }, [load]);

  // Keep watching while something can still change: a text in flight, a
  // booking not yet made, a follow-up call due.
  const live = !!items?.some(
    (i) =>
      !FINAL_STAGES.includes(i.stage) ||
      i.sms.some((m) => m.direction === 'outbound' && !['delivered', 'failed', 'sent'].includes(m.status))
  );
  useEffect(() => {
    if (!live) return;
    const id = window.setInterval(load, 10000);
    return () => window.clearInterval(id);
  }, [live, load]);

  if (error && !items) return <ErrorBanner message={error} />;
  if (!items || items.length === 0) return null;

  return (
    <Card className="space-y-4">
      <h2 className="text-sm font-semibold flex items-center gap-1.5">
        {items[0].status === 'booked' ? (
          <CalendarCheck className="w-4 h-4 text-success" />
        ) : (
          <MessageSquareText className="w-4 h-4 text-accent" />
        )}
        Booking link
      </h2>
      {items.map((invite, i) => (
        <div key={invite.id} className={clsx(i > 0 && 'border-t-[1.5px] border-ink pt-4')}>
          <InviteCard invite={invite} onChanged={load} />
        </div>
      ))}
    </Card>
  );
};
