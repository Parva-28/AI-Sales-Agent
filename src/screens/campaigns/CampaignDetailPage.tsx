import React, { useCallback, useEffect, useState } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Pause, Play, Repeat, Rocket, Trash2, X } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { ErrorBanner, FullPageSpinner, InfoBanner, Stat, StatusBadge } from '../../components/ui/Common';
import { api, errorText } from '../../lib/api';
import type { CampaignDetail } from '../../lib/types';
import { fmtDateTime, fmtDuration } from '../../lib/format';

/** "120" -> "2 hours", so the retry rule reads as a sentence rather than a number. */
const formatInterval = (minutes: number): string => {
  if (minutes < 60) return `${minutes} min`;
  const hours = minutes / 60;
  const rounded = Number.isInteger(hours) ? hours : Math.round(hours * 10) / 10;
  return `${rounded} hour${rounded === 1 ? '' : 's'}`;
};

export const CampaignDetailPage: React.FC = () => {
  const { campaignId } = useParams<{ campaignId: string }>();
  const navigate = useNavigate();
  const location = useLocation();
  const enrollmentNotice = (location.state as { enrollmentNotice?: string } | null)?.enrollmentNotice;
  const [c, setC] = useState<CampaignDetail | null>(null);
  const [error, setError] = useState<string | null>((location.state as { launchError?: string } | null)?.launchError || null);
  const [busy, setBusy] = useState<string | null>(null);

  const load = useCallback(() => api.get<CampaignDetail>(`/campaigns/${campaignId}`).then(setC).catch((e) => setError(errorText(e))), [campaignId]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (c?.status !== 'running') return;
    const id = setInterval(load, 10000);
    return () => clearInterval(id);
  }, [c?.status, load]);

  const action = async (name: string) => {
    setBusy(name);
    setError(null);
    try {
      if (name === 'delete') {
        if (!confirm('Delete this campaign? Call history is kept.')) return;
        await api.del(`/campaigns/${campaignId}`);
        navigate('/campaigns');
        return;
      }
      await api.post(`/campaigns/${campaignId}/${name}`);
      await load();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(null);
    }
  };

  const removeLead = async (leadId: string) => {
    try {
      await api.del(`/campaigns/${campaignId}/leads/${leadId}`);
      load();
    } catch (e) {
      setError(errorText(e));
    }
  };

  if (!c) return error ? <ErrorBanner message={error} /> : <FullPageSpinner />;
  const s = c.stats;

  return (
    <div className="space-y-6">
      <Link to="/campaigns" className="text-sm text-text-secondary hover:text-text-primary inline-flex items-center gap-1">
        <ArrowLeft className="w-4 h-4" /> Campaigns
      </Link>
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 flex-wrap">
            <h1 className="text-2xl font-bold tracking-tight">{c.name}</h1>
            <StatusBadge status={c.status} />
          </div>
          <p className="text-sm text-text-secondary mt-1">
            {c.mode === 'leads_and_calling' ? `Leads + Calling (auto-enrol fit ≥ ${c.autoEnrollMinFit})` : 'Calling only'} · {c.language} · agent {c.agentName} · run #{c.runCount || 0}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {c.status === 'draft' && (
            <Button isLoading={busy === 'launch'} onClick={() => action('launch')} leftIcon={<Rocket className="w-4 h-4" />}>
              Launch
            </Button>
          )}
          {(c.status === 'running' || c.status === 'scheduled') && (
            <Button variant="outline" isLoading={busy === 'pause'} onClick={() => action('pause')} leftIcon={<Pause className="w-4 h-4" />}>
              Pause
            </Button>
          )}
          {c.status === 'paused' && (
            <Button isLoading={busy === 'resume'} onClick={() => action('resume')} leftIcon={<Play className="w-4 h-4" />}>
              Resume
            </Button>
          )}
          {c.status === 'completed' && (
            <Button isLoading={busy === 'repeat'} onClick={() => action('repeat')} leftIcon={<Repeat className="w-4 h-4" />}>
              Run again
            </Button>
          )}
          {c.status !== 'running' && (
            <Button variant="ghost" isLoading={busy === 'delete'} onClick={() => action('delete')} leftIcon={<Trash2 className="w-4 h-4" />}>
              Delete
            </Button>
          )}
        </div>
      </div>
      <ErrorBanner message={error && error !== c.telephony.reason ? error : null} />
      {enrollmentNotice && <InfoBanner tone="warning">{enrollmentNotice}</InfoBanner>}
      {!c.telephony.ready && (
        <InfoBanner tone="warning" action={<Link to="/settings?tab=calling"><Button size="sm" variant="outline">Calling settings</Button></Link>}>
          Phone calls can't be placed yet: {c.telephony.reason}
        </InfoBanner>
      )}

      <InfoBanner>Repeat runs retry only prospects who have not responded. Your team handles conversations after a response, except for an explicit callback requested by the prospect.</InfoBanner>
      <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-8 gap-3">
        <Stat label="Leads" value={s.total || 0} />
        <Stat label="Waiting" value={(s.pending || 0) + (s.no_answer || 0) + (s.busy || 0) + (s.failed || 0) + (s.voicemail || 0)} />
        <Stat label="On a call" value={s.calling || 0} tone="text-accent" />
        <Stat label="Interested" value={s.handed_off || 0} tone="text-success" />
        <Stat label="Callbacks" value={s.callback_scheduled || 0} tone="text-warning" />
        <Stat label="Completed" value={s.completed || 0} />
        <Stat label="Unreachable" value={s.unreachable || 0} tone="text-danger" />
        <Stat label="Talk time" value={fmtDuration(s.talkSeconds || 0)} hint={`${s.calls || 0} calls`} />
      </div>

      <Card padding="sm" className="text-sm text-text-secondary flex flex-wrap gap-x-6 gap-y-1">
        <span>
          Window: <strong>{c.windowStart}–{c.windowEnd}</strong> {c.respectLeadTimezone ? "in each prospect's time zone" : c.defaultTimezone} (weekdays)
        </span>
        <span>
          Unanswered: retry every <strong>{formatInterval(c.retryIntervalMinutes)}</strong>, up to{' '}
          <strong>{c.maxAttempts}</strong> attempt{c.maxAttempts === 1 ? '' : 's'}
        </span>
        <span>
          Voicemail:{' '}
          <strong>{c.voicemailEnabled ? (c.voicemailMessage ? 'your own message' : 'AI-written message') : 'off'}</strong>
        </span>
        <span>Repeat: {c.recurrence === 'monthly' ? `Monthly (calendar month, ${c.defaultTimezone})` : c.recurrence}</span>
        {c.startAt && <span>Start: {fmtDateTime(c.startAt)}</span>}
        {c.nextRunAt && <span>Next run: {fmtDateTime(c.nextRunAt)}</span>}
      </Card>

      <Card padding="none">
        <div className="px-5 py-4 border-b border-border-hairline flex items-center justify-between">
          <h2 className="text-sm font-semibold">Prospects in this campaign</h2>
          <Link to="/leads" className="text-xs text-accent hover:underline">
            Add more from Leads
          </Link>
        </div>
        {c.enrollments.length === 0 ? (
          <p className="p-8 text-center text-sm text-text-muted">
            {c.mode === 'leads_and_calling' ? 'New qualifying leads will be enrolled automatically while the campaign runs.' : 'No leads enrolled.'}
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm min-w-[760px]">
              <thead className="text-left text-xs text-text-muted">
                <tr>
                  <th className="px-5 py-2.5 font-medium">Prospect</th>
                  <th className="px-3 py-2.5 font-medium">Status</th>
                  <th className="px-3 py-2.5 font-medium text-right">Attempts</th>
                  <th className="px-3 py-2.5 font-medium">Next / callback</th>
                  <th className="px-3 py-2.5 font-medium">Last call</th>
                  <th className="px-5 py-2.5" />
                </tr>
              </thead>
              <tbody className="divide-y divide-border-hairline">
                {c.enrollments.map((e) => (
                  <tr key={e.id}>
                    <td className="px-5 py-2.5">
                      <Link to={`/leads/${e.leadId}`} className="font-medium hover:underline">
                        {e.lead?.prospectName || e.lead?.companyName || 'Lead'}
                      </Link>
                      <div className="text-xs text-text-muted">
                        {e.lead?.phone} · {e.lead?.timezone || 'default zone'}
                      </div>
                    </td>
                    <td className="px-3 py-2.5">
                      <StatusBadge status={e.status} />
                      {e.skipReason && <div className="text-[11px] text-text-muted mt-0.5">{e.skipReason}</div>}
                    </td>
                    <td className="px-3 py-2.5 text-right num-mono">
                      {e.attempts}/{c.maxAttempts}
                    </td>
                    <td className="px-3 py-2.5 text-xs">
                      {e.callbackAt ? (
                        <span className="text-accent">Callback {fmtDateTime(e.callbackAt)}</span>
                      ) : e.nextAttemptAt ? (
                        <>
                          {fmtDateTime(e.nextAttemptAt)}
                          <div className="text-[11px] text-text-muted">retrying — nobody answered</div>
                        </>
                      ) : (
                        <span className="text-text-muted">—</span>
                      )}
                    </td>
                    <td className="px-3 py-2.5 text-xs">
                      {e.lastCallId ? (
                        <Link to={`/calls/${e.lastCallId}`} className="text-accent hover:underline">
                          View call
                        </Link>
                      ) : (
                        '—'
                      )}
                    </td>
                    <td className="px-5 py-2.5 text-right">
                      {e.status !== 'calling' && (
                        <button onClick={() => removeLead(e.leadId)} className="p-1 text-text-muted hover:text-danger" aria-label="Remove from campaign">
                          <X className="w-4 h-4" />
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {c.calls.length > 0 && (
        <Card padding="none">
          <div className="px-5 py-4 border-b border-border-hairline">
            <h2 className="text-sm font-semibold">Recent calls</h2>
          </div>
          <ul className="divide-y divide-border-hairline">
            {c.calls.map((call) => (
              <li key={call.id}>
                <Link to={`/calls/${call.id}`} className="flex items-center justify-between gap-3 px-5 py-3 hover:bg-canvas text-sm">
                  <span className="flex items-center gap-2 min-w-0">
                    <StatusBadge status={call.status} />
                    {call.interestLevel && <StatusBadge status={call.interestLevel} />}
                    <span className="truncate text-text-secondary">{call.summary || call.error || call.toNumber}</span>
                  </span>
                  <span className="text-xs text-text-muted whitespace-nowrap">{fmtDateTime(call.createdAt)}</span>
                </Link>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
};
