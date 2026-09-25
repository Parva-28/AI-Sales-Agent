import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarCheck, Check, Video, X } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { EmptyState, ErrorBanner, FullPageSpinner, PageHeader, StatusBadge } from '../components/ui/Common';
import { api, errorText } from '../lib/api';
import { usePersona } from '../lib/persona';
import type { Meeting, SalesMeeting } from '../lib/types';
import { fmtDateTime } from '../lib/format';

const clock = (iso: string) => new Date(iso).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });

/**
 * Meetings prospects booked through the link the AI texted them. Time, meeting
 * link and cancellations are read from Calendly, which owns the calendar.
 */
const SalesMeetings: React.FC = () => {
  const [items, setItems] = useState<SalesMeeting[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<{ items: SalesMeeting[] }>('/bookings/meetings')
      .then((r) => setItems(r.items))
      .catch((e) => {
        setItems([]);
        setError(errorText(e));
      });
  }, []);

  const now = Date.now();
  const isUpcoming = (m: SalesMeeting) =>
    m.status === 'scheduled' && !!m.startAt && new Date(m.endAt || m.startAt).getTime() >= now;
  const upcoming = (items || []).filter(isUpcoming).sort((a, b) => (a.startAt || '').localeCompare(b.startAt || ''));
  const earlier = (items || []).filter((m) => !isUpcoming(m));

  const row = (m: SalesMeeting) => {
    const live = isUpcoming(m);
    return (
      <li key={m.inviteId} className="py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <p className="text-sm font-medium break-words">
            {m.leadName}
            {m.companyName && m.companyName !== m.leadName ? (
              <span className="text-text-muted font-normal"> · {m.companyName}</span>
            ) : null}
          </p>
          <p className="text-xs text-text-muted">
            {m.startAt ? fmtDateTime(m.startAt) : 'Time not known'}
            {m.endAt ? ` – ${clock(m.endAt)}` : ''} · {m.title}
          </p>
          {!m.detailsAvailable && (
            <p className="text-xs text-text-muted">The meeting link is in Calendly's confirmation email.</p>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <Badge variant={m.status === 'cancelled' ? 'muted' : live ? 'success' : 'muted'} size="sm">
            {m.status === 'cancelled' ? 'Cancelled in Calendly' : live ? 'Upcoming' : 'Done'}
          </Badge>
          {live && m.joinUrl && (
            <a href={m.joinUrl} target="_blank" rel="noreferrer">
              <Button size="sm" variant="secondary" leftIcon={<Video className="w-3.5 h-3.5" />}>
                Join
              </Button>
            </a>
          )}
          <Link to={`/leads/${m.leadId}`} className="text-xs text-accent hover:underline">
            Lead
          </Link>
          <Link to={`/calls/${m.sourceCallId}`} className="text-xs text-accent hover:underline">
            Call
          </Link>
        </div>
      </li>
    );
  };

  return (
    <Card className="space-y-2">
      <div>
        <h2 className="text-sm font-semibold flex items-center gap-1.5">
          <CalendarCheck className="w-4 h-4 text-success" /> Sales meetings
        </h2>
        <p className="text-xs text-text-secondary">
          Booked by prospects through the link the AI texted them. Times, meeting links and cancellations come from
          Calendly.
        </p>
      </div>
      <ErrorBanner message={error} />
      {!items ? (
        <p className="text-sm text-text-muted py-3">Loading…</p>
      ) : items.length === 0 ? (
        <p className="text-sm text-text-muted py-3">
          No bookings yet. When a prospect asks for a person on a call and books through the texted link, the meeting
          appears here.
        </p>
      ) : (
        <>
          <h3 className="term-label text-text-secondary pt-2">Upcoming</h3>
          {upcoming.length === 0 ? (
            <p className="text-sm text-text-muted py-2">Nothing upcoming.</p>
          ) : (
            <ul className="divide-y divide-border-hairline">{upcoming.map(row)}</ul>
          )}
          {earlier.length > 0 && (
            <>
              <h3 className="term-label text-text-secondary pt-2">Past and cancelled</h3>
              <ul className="divide-y divide-border-hairline">{earlier.map(row)}</ul>
            </>
          )}
        </>
      )}
    </Card>
  );
};

export const MeetingsPage: React.FC = () => {
  const { individual } = usePersona();
  const [meetings, setMeetings] = useState<Meeting[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = () =>
    api
      .get<{ items: Meeting[] }>('/meetings')
      .then((r) => setMeetings(r.items))
      .catch((e) => setError(errorText(e)));

  useEffect(() => {
    load();
  }, []);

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

  if (error && !meetings) return <ErrorBanner message={error} />;
  if (!meetings) return <FullPageSpinner />;

  const now = Date.now();
  const upcoming = meetings.filter((m) => new Date(m.startAt).getTime() >= now && m.status !== 'declined' && m.status !== 'cancelled');
  const past = meetings.filter((m) => !upcoming.includes(m));

  const row = (m: Meeting) => {
    const canDecide = m.status === 'proposed' && m.proposedBy !== m.side;
    return (
      <li key={m.id} className="py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <p className="text-sm font-medium truncate">
            {m.withName} {m.roleTitle ? <span className="text-text-muted font-normal">· {m.roleTitle}</span> : null}
          </p>
          <p className="text-xs text-text-muted">
            {fmtDateTime(m.startAt)} · {m.durationMinutes} min · proposed by {m.proposedBy === m.side ? 'you' : m.withName}
          </p>
          {m.agenda && <p className="text-sm text-text-secondary mt-1">{m.agenda}</p>}
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <StatusBadge status={m.status} />
          {canDecide && (
            <>
              <Button size="sm" isLoading={busy} leftIcon={<Check className="w-3.5 h-3.5" />} onClick={() => decide(m, true)}>
                Accept
              </Button>
              <Button size="sm" variant="outline" isLoading={busy} leftIcon={<X className="w-3.5 h-3.5" />} onClick={() => decide(m, false)}>
                Decline
              </Button>
            </>
          )}
          {m.status === 'confirmed' && (
            <a href={m.joinUrl} target="_blank" rel="noreferrer">
              <Button size="sm" variant="secondary" leftIcon={<Video className="w-3.5 h-3.5" />}>
                Join
              </Button>
            </a>
          )}
          <Link to={`/matches/${m.matchId}`} className="text-xs text-accent hover:underline">
            Open
          </Link>
        </div>
      </li>
    );
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Meetings"
        subtitle={
          individual
            ? 'Interviews and intro calls companies proposed after talking to your agent.'
            : 'Sales meetings prospects booked through the AI, and intro calls with people your team spoke to through their agent.'
        }
      />
      <ErrorBanner message={error} />

      {!individual && <SalesMeetings />}
      {!individual && <h2 className="text-sm font-semibold pt-2">Talent meetings</h2>}

      {meetings.length === 0 ? (
        <EmptyState
          title="No meetings yet"
          description={
            individual
              ? 'When a company wants to meet you, the invitation appears here for you to accept or decline.'
              : 'After talking to someone’s agent, propose a meeting from the match page.'
          }
        />
      ) : (
        <>
          <Card>
            <h2 className="text-sm font-semibold mb-2">Upcoming</h2>
            {upcoming.length === 0 ? (
              <p className="text-sm text-text-muted py-3">Nothing scheduled.</p>
            ) : (
              <ul className="divide-y divide-border-hairline">{upcoming.map(row)}</ul>
            )}
          </Card>
          {past.length > 0 && (
            <Card>
              <h2 className="text-sm font-semibold mb-2">Past and declined</h2>
              <ul className="divide-y divide-border-hairline">{past.map(row)}</ul>
            </Card>
          )}
        </>
      )}
    </div>
  );
};
