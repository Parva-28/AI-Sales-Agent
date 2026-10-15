import React, { useCallback, useEffect, useState } from 'react';
import { clsx } from 'clsx';
import { CalendarClock, Mail, PauseCircle, PlayCircle, Send, ShieldOff, XCircle } from 'lucide-react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';
import { Input, Label, Textarea } from '../ui/Field';
import { ErrorBanner, Spinner } from '../ui/Common';
import { api, errorText } from '../../lib/api';
import type { LeadRecovery, RecoveryMessage, RecoveryStatus } from '../../lib/types';
import { fmtDateTime } from '../../lib/format';
import { useI18n } from '../../lib/i18n';

/** Plain words for each state, so nobody has to learn the enum. */
const STATUS_LABEL: Record<RecoveryStatus, string> = {
  pending_email: 'Writing the first email',
  awaiting_approval: 'Waiting for your approval',
  email_sent: 'Email sent',
  waiting_reply: 'Waiting for a reply',
  replied: 'They replied',
  callback_scheduled: 'Callback booked',
  needs_human: 'Needs you',
  no_response: 'No response',
  bounced: 'Email bounced',
  opted_out: 'Opted out',
  completed: 'Finished',
  cancelled: 'Cancelled'
};

const HANDOVER_LABEL: Record<string, string> = {
  negative_response: 'They said no',
  no_response_after_recovery: 'No reply after every follow-up',
  email_bounced: 'The address does not work',
  ai_low_confidence: 'The AI was not sure enough to act',
  prospect_requested_human: 'They asked for a person',
  complex_question: 'They asked something the AI must not answer',
  manual_review: 'Handed over manually'
};

const TONE: Partial<Record<RecoveryStatus, 'brand' | 'accent' | 'danger' | 'warning' | 'muted'>> = {
  callback_scheduled: 'brand',
  replied: 'brand',
  waiting_reply: 'accent',
  pending_email: 'accent',
  awaiting_approval: 'warning',
  needs_human: 'warning',
  bounced: 'danger',
  opted_out: 'muted',
  no_response: 'muted',
  cancelled: 'muted',
  completed: 'muted'
};

const Field: React.FC<{ label: string; children: React.ReactNode }> = ({ label, children }) => (
  <div>
    <p className="term-label text-text-secondary">{label}</p>
    <p className="text-sm text-text-primary mt-0.5">{children}</p>
  </div>
);

const Message: React.FC<{ m: RecoveryMessage }> = ({ m }) => {
  const { t } = useI18n();
  const inbound = m.direction === 'inbound';
  const who = inbound ? 'Prospect' : m.authoredBy === 'user' ? 'You' : 'AI';
  return (
    <div className={clsx('flex', inbound ? 'justify-end' : 'justify-start')}>
      <div
        className={clsx(
          'max-w-[85%] border-[1.5px] border-ink p-3 space-y-1.5',
          inbound ? 'bg-canvas' : 'bg-accent-tint/60'
        )}
      >
        <div className="flex flex-wrap items-center gap-2">
          <span className="term-label text-text-primary">{who}</span>
          {!inbound && m.followupNumber > 0 && (
            <span className="term-label text-text-secondary">follow-up {m.followupNumber}</span>
          )}
          <span className="text-[11px] text-text-muted">
            {fmtDateTime(m.sentAt || m.receivedAt || m.createdAt)}
          </span>
          <Badge size="sm" variant={m.deliveryStatus === 'bounced' || m.deliveryStatus === 'failed' ? 'danger' : 'muted'}>
            {m.deliveryStatus}
          </Badge>
        </div>
        <p className="text-sm font-semibold">{m.subject}</p>
        <p className="text-sm text-text-secondary whitespace-pre-wrap">{m.body}</p>
        {m.lastError && <p className="text-xs text-danger">{m.lastError}</p>}
        {m.analysis && (
          <div className="border-t border-border-soft pt-1.5 mt-1.5 space-y-0.5">
            <p className="term-label text-text-secondary">
              {t('AI read this as {intent} · {pct}% confident', { intent: m.analysis.intent, pct: Math.round(m.analysis.confidence * 100) })}
            </p>
            {m.analysis.summary && <p className="text-xs text-text-secondary">{m.analysis.summary}</p>}
            {m.analysis.requestedTimeText && (
              <p className="text-xs text-text-secondary">
                {t('Time they asked for: “{time}”', { time: m.analysis.requestedTimeText })}
                {m.analysis.resolvedCallbackAt && ` → ${fmtDateTime(m.analysis.resolvedCallbackAt)}`}
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

/**
 * Recovery & Engagement for one lead.
 *
 * Renders nothing at all when no call was ever dropped — most leads never enter
 * this workflow, and an empty panel on every lead page would be noise.
 */
export const RecoveryPanel: React.FC<{ leadId: string }> = ({ leadId }) => {
  const { t } = useI18n();
  const [data, setData] = useState<LeadRecovery | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [replyOpen, setReplyOpen] = useState(false);
  const [reply, setReply] = useState({ subject: '', body: '' });
  const [callbackAt, setCallbackAt] = useState('');

  const load = useCallback(
    () =>
      api
        .get<LeadRecovery>(`/recovery/leads/${leadId}`)
        .then(setData)
        .catch((e) => setError(errorText(e))),
    [leadId]
  );

  useEffect(() => {
    load();
  }, [load]);

  const act = async (label: string, run: () => Promise<unknown>) => {
    setBusy(label);
    setError(null);
    try {
      await run();
      await load();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(null);
    }
  };

  if (!data) return null;
  const { workflow, messages } = data;
  if (!workflow && messages.length === 0) return null;

  const live = workflow && !['no_response', 'opted_out', 'bounced', 'cancelled', 'completed'].includes(workflow.status);

  return (
    <Card className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-sm font-semibold flex items-center gap-1.5">
          <Mail className="w-4 h-4 text-accent" /> {t('Recovery & engagement')}
        </h2>
        {workflow && (
          <Badge variant={TONE[workflow.status] || 'muted'}>
            {workflow.paused ? t('Paused') : STATUS_LABEL[workflow.status]}
          </Badge>
        )}
      </div>

      <ErrorBanner message={error} />

      {workflow && (
        <>
          <p className="text-sm text-text-secondary">
            {t('They answered the AI call and hung up after')}{' '}
            <strong className="num-mono text-ink">{workflow.disconnectSeconds}s</strong> {t('without speaking, so the conversation moved to email.')}
          </p>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            <Field label={t('First email')}>
              {workflow.initialEmailSentAt ? fmtDateTime(workflow.initialEmailSentAt) : t('Not sent yet')}
            </Field>
            <Field label={t('Follow-ups sent')}>{workflow.followupCount}</Field>
            <Field label={t('Next follow-up')}>
              {workflow.paused
                ? t('Paused')
                : workflow.nextFollowupAt
                  ? fmtDateTime(workflow.nextFollowupAt)
                  : t('None scheduled')}
            </Field>
            <Field label={t('Last reply')}>
              {workflow.lastReplyAt ? fmtDateTime(workflow.lastReplyAt) : t('No reply yet')}
            </Field>
            <Field label={t('AI read the reply as')}>
              {workflow.replyIntent
                ? `${workflow.replyIntent} · ${Math.round(workflow.replyConfidence * 100)}%`
                : '—'}
            </Field>
            <Field label={t('Callback')}>
              {workflow.callbackAt
                ? `${fmtDateTime(workflow.callbackAt)}${workflow.callbackTimezone ? ` (${workflow.callbackTimezone})` : ''}`
                : t('Not booked')}
            </Field>
          </div>

          {workflow.handoverReason && (
            <div className="border-[1.5px] border-ink bg-warning-tint p-3 text-sm">
              <strong>{t('Back with you:')}</strong>{' '}
              {HANDOVER_LABEL[workflow.handoverReason] || workflow.handoverReason}
              {workflow.replySummary && <span className="block mt-1 text-text-secondary">{workflow.replySummary}</span>}
            </div>
          )}

          {data.emailSuppressed && (
            <div className="border-[1.5px] border-ink bg-coral-tint p-3 text-sm">
              {t('This address is on your do-not-email list. Nothing further will be sent to it.')}
            </div>
          )}

          <div className="flex flex-wrap gap-2">
            {live && (
              <>
                <Button
                  variant="outline"
                  size="sm"
                  isLoading={busy === 'pause'}
                  leftIcon={workflow.paused ? <PlayCircle className="w-4 h-4" /> : <PauseCircle className="w-4 h-4" />}
                  onClick={() =>
                    act('pause', () =>
                      api.post(`/recovery/workflows/${workflow.id}/pause`, { paused: !workflow.paused })
                    )
                  }
                >
                  {workflow.paused ? t('Resume') : t('Pause')}
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  isLoading={busy === 'followup'}
                  leftIcon={<Send className="w-4 h-4" />}
                  onClick={() => act('followup', () => api.post(`/recovery/workflows/${workflow.id}/send-followup`))}
                >
                  {workflow.initialEmailSentAt ? t('Send follow-up now') : t('Send first email now')}
                </Button>
                <Button
                  variant="danger"
                  size="sm"
                  isLoading={busy === 'cancel'}
                  leftIcon={<XCircle className="w-4 h-4" />}
                  onClick={() => act('cancel', () => api.post(`/recovery/workflows/${workflow.id}/cancel`))}
                >
                  {t('Stop recovery')}
                </Button>
              </>
            )}
            <Button variant="outline" size="sm" onClick={() => setReplyOpen((v) => !v)}>
              {t('Write a reply')}
            </Button>
            <Button
              variant="outline"
              size="sm"
              isLoading={busy === 'suppress'}
              leftIcon={<ShieldOff className="w-4 h-4" />}
              onClick={() => act('suppress', () => api.post(`/recovery/leads/${leadId}/do-not-email`, { reason: 'manual' }))}
            >
              {t('Do not email')}
            </Button>
          </div>

          {replyOpen && (
            <div className="border-[1.5px] border-ink p-3 space-y-3">
              <div>
                <Label>{t('Subject')}</Label>
                <Input
                  value={reply.subject}
                  onChange={(e) => setReply({ ...reply, subject: e.target.value })}
                  placeholder={t('Re: your requirement')}
                />
              </div>
              <div>
                <Label>{t('Message')}</Label>
                <Textarea
                  rows={5}
                  value={reply.body}
                  onChange={(e) => setReply({ ...reply, body: e.target.value })}
                  placeholder={t('Write to the prospect in your own words…')}
                />
              </div>
              <p className="text-xs text-text-muted">
                {t('This goes into the same email thread, and stops the automated follow-ups.')}
              </p>
              <Button
                size="sm"
                isLoading={busy === 'reply'}
                disabled={!reply.subject.trim() || !reply.body.trim()}
                onClick={() =>
                  act('reply', async () => {
                    await api.post(`/recovery/workflows/${workflow.id}/reply`, reply);
                    setReply({ subject: '', body: '' });
                    setReplyOpen(false);
                  })
                }
              >
                {t('Send')}
              </Button>
            </div>
          )}

          <div className="flex flex-wrap items-end gap-2 border-t border-border-soft pt-3">
            <div className="w-56">
              <Label hint={t('the prospect\'s local time')}>{t('Book or move the callback')}</Label>
              <Input
                value={callbackAt}
                onChange={(e) => setCallbackAt(e.target.value)}
                placeholder="2026-09-25 15:00"
              />
            </div>
            <Button
              variant="outline"
              size="sm"
              isLoading={busy === 'callback'}
              disabled={!callbackAt.trim()}
              leftIcon={<CalendarClock className="w-4 h-4" />}
              onClick={() =>
                act('callback', async () => {
                  await api.post(`/recovery/workflows/${workflow.id}/callback`, {
                    at: callbackAt.trim(),
                    timezone: workflow.callbackTimezone || 'UTC'
                  });
                  setCallbackAt('');
                })
              }
            >
              {t('Set callback')}
            </Button>
          </div>
        </>
      )}

      {messages.length > 0 && (
        <div className="space-y-3 border-t-[1.5px] border-ink pt-3">
          <h3 className="term-label text-text-secondary">{t('Email conversation')}</h3>
          {messages.map((m) => (
            <Message key={m.id} m={m} />
          ))}
        </div>
      )}

      {busy && <Spinner className="w-4 h-4" />}
    </Card>
  );
};
