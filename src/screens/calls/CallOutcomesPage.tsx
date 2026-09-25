import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { clsx } from 'clsx';
import { CalendarCheck, CalendarClock, PhoneMissed, Radio, ThumbsDown, ThumbsUp, MessageSquare, RotateCcw } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { EmptyState, ErrorBanner, PageHeader, Spinner } from '../../components/ui/Common';
import { api, errorText } from '../../lib/api';
import type { CallOutcome, CallVerdict } from '../../lib/types';
import { fmtDuration } from '../../lib/format';
import { useI18n } from '../../lib/i18n';

const REFRESH_MS = 15000;

const VERDICTS: Record<CallVerdict, { label: string; tone: string; icon: React.ComponentType<{ className?: string }> }> = {
  // A time said on the call is what the prospect asked for; only Calendly confirms a booking.
  meeting: { label: 'Meeting requested', tone: 'bg-success-tint text-success border-success/40', icon: CalendarCheck },
  interested: { label: 'Interested', tone: 'bg-success-tint text-success border-success/40', icon: ThumbsUp },
  callback: { label: 'Callback scheduled', tone: 'bg-accent-tint text-accent border-accent/40', icon: CalendarClock },
  missed: { label: 'Missed call', tone: 'bg-warning-tint text-ink border-warning/50', icon: PhoneMissed },
  not_qualified: { label: 'Not qualified', tone: 'bg-coral-tint text-rose-700 border-rose-200', icon: ThumbsDown },
  talked: { label: 'Talked, no decision', tone: 'bg-canvas text-text-secondary border-border-hairline', icon: MessageSquare },
  in_progress: { label: 'On a call now', tone: 'bg-accent-tint text-accent border-accent/40', icon: Radio }
};

const TABS: ('' | CallVerdict)[] = ['', 'meeting', 'interested', 'callback', 'missed', 'not_qualified', 'talked', 'in_progress'];

const MISSED_REASON: Record<string, string> = {
  no_answer: 'No answer',
  busy: 'Line busy',
  voicemail: 'Went to voicemail',
  immediate_disconnect: 'Hung up straight away',
  technical_failure: 'Call failed to connect',
  failed: 'Call failed to connect',
  canceled: 'Call cancelled'
};

/** "Tue 29 Sep, 3:00 pm", in the viewer's time zone, or in `timeZone` when given. */
const when = (iso: string, timeZone?: string | null) => {
  try {
    return new Date(iso).toLocaleString(undefined, {
      weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit', ...(timeZone ? { timeZone } : {})
    });
  } catch {
    return new Date(iso).toLocaleString();
  }
};

const Moment: React.FC<{ iso: string; tz?: string | null }> = ({ iso, tz }) => {
  const { t } = useI18n();
  const mine = when(iso);
  const theirs = tz ? when(iso, tz) : null;
  return (
    <span>
      <strong>{mine}</strong>
      {theirs && theirs !== mine && <span className="text-text-muted"> · {t('{time} their time', { time: theirs })}</span>}
    </span>
  );
};

const Headline: React.FC<{ o: CallOutcome }> = ({ o }) => {
  const { t } = useI18n();
  const tz = o.lead?.timezone;
  switch (o.verdict) {
    case 'meeting':
      return <span>{t('Asked to meet at')}: {o.meetingAt && <Moment iso={o.meetingAt} tz={tz} />} · {t('not yet on a calendar')}</span>;
    case 'interested':
      return <span>{t('Handed to your team. No meeting time was given on the call, so your team arranges it.')}</span>;
    case 'callback':
      return <span>{t('The AI will call back')}: {o.callbackAt && <Moment iso={o.callbackAt} tz={tz} />}</span>;
    case 'missed': {
      const why = MISSED_REASON[o.outcomeClass || ''] || MISSED_REASON[o.status] || 'Not answered';
      const attempts = o.maxAttempts ? t('attempt {n} of {max}', { n: o.attempt, max: o.maxAttempts }) : t('attempt {n}', { n: o.attempt });
      return (
        <span>
          {t(why)}
          {o.voicemailLeft ? ` · ${t('voicemail left')}` : ''} · {attempts} ·{' '}
          {o.nextTryAt ? (
            <>
              <RotateCcw className="w-3.5 h-3.5 inline -mt-0.5" /> {t('next try')}: <Moment iso={o.nextTryAt} tz={tz} />
            </>
          ) : (
            t('no more retries')
          )}
        </span>
      );
    }
    case 'not_qualified':
      return <span>{t('Not a fit')}{o.reason ? `: ${o.reason}` : '.'}</span>;
    case 'in_progress':
      return <span>{t('The AI is talking to this prospect right now.')}</span>;
    default:
      return <span>{t('They spoke with the AI but made no decision yet.')}</span>;
  }
};

export const CallOutcomesPage: React.FC = () => {
  const { t } = useI18n();
  const [verdict, setVerdict] = useState<'' | CallVerdict>('');
  const [data, setData] = useState<{ items: CallOutcome[]; counts: Record<CallVerdict, number> } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [updated, setUpdated] = useState<Date | null>(null);

  const load = useCallback(() => {
    api
      .get<{ items: CallOutcome[]; counts: Record<CallVerdict, number> }>('/calls/outcomes', { verdict })
      .then((d) => {
        setData(d);
        setUpdated(new Date());
        setError(null);
      })
      .catch((e) => setError(errorText(e)));
  }, [verdict]);

  useEffect(() => {
    setData(null);
    load();
    const timer = window.setInterval(load, REFRESH_MS);
    return () => window.clearInterval(timer);
  }, [load]);

  const total = data ? Object.values(data.counts).reduce((a, b) => a + b, 0) : 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title={t('Call outcomes')}
        subtitle={t('What happened on every AI call: meetings requested, callbacks, missed calls and when the AI tries again, and prospects who were not a fit.')}
      />
      <ErrorBanner message={error} />

      <div className="flex gap-2 overflow-x-auto pb-1">
        {TABS.map((v) => {
          const count = v ? data?.counts[v] ?? 0 : total;
          if (v && !count && v !== verdict) return null;
          return (
            <button
              key={v || 'all'}
              onClick={() => setVerdict(v)}
              className={clsx(
                'shrink-0 px-3 py-1.5 text-xs font-semibold border rounded-full',
                verdict === v ? 'bg-darknav text-white border-darknav' : 'bg-surface border-border-hairline hover:bg-canvas'
              )}
            >
              {v ? t(VERDICTS[v].label) : t('All calls')} <span className="num-mono opacity-80">{count}</span>
            </button>
          );
        })}
      </div>

      {!data ? (
        <div className="flex justify-center py-16"><Spinner className="w-6 h-6" /></div>
      ) : data.items.length === 0 ? (
        <EmptyState
          title={t('No calls here yet')}
          description={t('Outcomes appear here as soon as the AI finishes a call from a campaign or a "Call now".')}
        />
      ) : (
        <div className="space-y-3">
          {data.items.map((o) => {
            const V = VERDICTS[o.verdict];
            const who = o.lead?.prospectName || o.lead?.companyName || o.toNumber || t('Unknown prospect');
            return (
              <Card key={o.callId} padding="sm" className="space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className={clsx('inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-semibold border rounded-full', V.tone)}>
                    <V.icon className={clsx('w-3.5 h-3.5', o.verdict === 'in_progress' && 'animate-pulse')} />
                    {t(V.label)}
                  </span>
                  <span className="text-xs text-text-muted">
                    {o.calledAt && when(o.calledAt)}
                    {o.durationSeconds ? ` · ${fmtDuration(o.durationSeconds)}` : ''}
                    {o.campaign ? ` · ${o.campaign.name}` : ` · ${t('Call now')}`}
                  </span>
                </div>
                <div>
                  <div className="text-sm font-semibold break-words">
                    {who}
                    {o.lead?.companyName && o.lead.prospectName ? <span className="font-normal text-text-secondary"> · {o.lead.companyName}</span> : null}
                  </div>
                  {o.lead?.requirementTitle && <div className="text-xs text-text-secondary break-words">{o.lead.requirementTitle}</div>}
                </div>
                <div className="text-sm">
                  <Headline o={o} />
                </div>
                {o.summary && <p className="text-xs text-text-secondary line-clamp-3">{o.summary}</p>}
                {o.nextBestAction && o.verdict !== 'missed' && (
                  <p className="text-xs"><span className="font-semibold">{t('Next best action')}:</span> {o.nextBestAction}</p>
                )}
                <div className="flex flex-wrap gap-4 text-xs pt-1">
                  <Link to={`/calls/${o.callId}`} className="text-accent font-semibold hover:underline">{t('Transcript & recording')}</Link>
                  {o.lead && <Link to={`/leads/${o.lead.id}`} className="text-accent font-semibold hover:underline">{t('Open lead')}</Link>}
                  {o.lead?.phone && <span className="text-text-muted">{o.lead.phone}</span>}
                </div>
              </Card>
            );
          })}
        </div>
      )}
      {updated && (
        <p className="text-[11px] text-text-muted flex items-center gap-1.5">
          <Radio className="w-3 h-3 text-success animate-pulse" />
          {t('Live: refreshes every 15 seconds. Last updated {time}.', { time: updated.toLocaleTimeString() })}
        </p>
      )}
    </div>
  );
};
