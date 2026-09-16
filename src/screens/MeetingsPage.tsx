import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Check, Video, X } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { EmptyState, ErrorBanner, FullPageSpinner, PageHeader, StatusBadge } from '../components/ui/Common';
import { api, errorText } from '../lib/api';
import { usePersona } from '../lib/persona';
import type { Meeting } from '../lib/types';
import { fmtDateTime } from '../lib/format';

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
            : 'Intro calls with people your team spoke to through their agent.'
        }
      />
      <ErrorBanner message={error} />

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
