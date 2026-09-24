import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { clsx } from 'clsx';
import { Check, Mail, PencilLine, ShieldCheck, X } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { Input, Label, Textarea } from '../components/ui/Field';
import { EmptyState, ErrorBanner, FullPageSpinner, PageHeader, Tabs } from '../components/ui/Common';
import { api, errorText } from '../lib/api';
import type { DraftQueue, EmailDraft } from '../lib/types';
import { fmtDateTime } from '../lib/format';

/**
 * The human approval queue.
 *
 * Everything here is one AI-written email waiting on a person. The reviewer can
 * read it, rewrite it, send it or throw it away — and until they do, nothing
 * leaves the platform, because the draft is the queue row the sender reads.
 *
 * The body is shown in full rather than truncated: somebody approving an email
 * that goes out under their company's name should not have to expand anything
 * to see what it actually says.
 */

const TYPE_LABEL: Record<string, string> = {
  recovery_initial: 'First recovery email',
  recovery_followup: 'Follow-up',
  recovery_reply: 'Reply asking for a time',
  recovery_faq_answer: 'Answer to their question',
  manual: 'Written by a person'
};

const Draft: React.FC<{
  draft: EmailDraft;
  busy: boolean;
  onApprove: (note: string) => void;
  onReject: (note: string) => void;
  onSave: (subject: string, body: string) => void;
}> = ({ draft, busy, onApprove, onReject, onSave }) => {
  const [editing, setEditing] = useState(false);
  const [subject, setSubject] = useState(draft.subject);
  const [body, setBody] = useState(draft.body);
  const [note, setNote] = useState('');

  // A refresh that brings new text in must not silently discard what the
  // reviewer has typed, so the form only resyncs when it is not being edited.
  useEffect(() => {
    if (!editing) {
      setSubject(draft.subject);
      setBody(draft.body);
    }
  }, [draft.subject, draft.body, editing]);

  const dirty = subject !== draft.subject || body !== draft.body;

  return (
    <Card padding="none">
      <div className="px-4 sm:px-5 py-3.5 border-b border-border-hairline space-y-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge size="sm" variant="accent">
            {TYPE_LABEL[draft.messageType] || draft.messageType}
          </Badge>
          {draft.authoredBy === 'user' && (
            <Badge size="sm" variant="muted">
              edited by a person
            </Badge>
          )}
          <span className="text-[11px] text-text-muted">{fmtDateTime(draft.createdAt)}</span>
        </div>
        <div className="min-w-0">
          <p className="text-sm font-semibold text-text-primary truncate">
            {draft.leadName || draft.toEmail}
            {draft.leadCompany && <span className="text-text-secondary"> · {draft.leadCompany}</span>}
          </p>
          <p className="text-[11px] text-text-muted truncate">To {draft.toEmail}</p>
        </div>
        {draft.answerSources.length > 0 && (
          <p className="text-[11px] text-text-secondary">
            <ShieldCheck className="inline h-3 w-3 mr-1 align-[-2px]" />
            Built only from your stored profile:{' '}
            <span className="num-mono">{draft.answerSources.join(', ')}</span>
          </p>
        )}
      </div>

      <div className="px-4 sm:px-5 py-4 space-y-3">
        {editing ? (
          <>
            <div>
              <Label htmlFor={`s-${draft.id}`}>Subject</Label>
              <Input
                id={`s-${draft.id}`}
                value={subject}
                maxLength={400}
                onChange={(e) => setSubject(e.target.value)}
              />
            </div>
            <div>
              <Label htmlFor={`b-${draft.id}`}>Message</Label>
              <Textarea
                id={`b-${draft.id}`}
                rows={12}
                value={body}
                maxLength={8000}
                onChange={(e) => setBody(e.target.value)}
              />
            </div>
          </>
        ) : (
          <>
            <p className="text-sm font-semibold text-text-primary">{draft.subject}</p>
            <p className="text-sm text-text-secondary whitespace-pre-wrap">{draft.body}</p>
          </>
        )}

        <div>
          <Label htmlFor={`n-${draft.id}`}>Note (optional, kept in the audit trail)</Label>
          <Input
            id={`n-${draft.id}`}
            value={note}
            maxLength={300}
            placeholder="Why you approved or rejected this"
            onChange={(e) => setNote(e.target.value)}
          />
        </div>
      </div>

      <div className="px-4 sm:px-5 py-3 border-t border-border-hairline flex flex-wrap gap-2">
        {editing ? (
          <>
            <Button size="sm" disabled={busy || !dirty} onClick={() => onSave(subject, body)}>
              Save changes
            </Button>
            <Button
              size="sm"
              variant="ghost"
              disabled={busy}
              onClick={() => {
                setSubject(draft.subject);
                setBody(draft.body);
                setEditing(false);
              }}
            >
              Cancel
            </Button>
          </>
        ) : (
          <>
            <Button size="sm" disabled={busy} onClick={() => onApprove(note)}>
              <Check className="h-3.5 w-3.5" /> Approve and send
            </Button>
            <Button size="sm" variant="secondary" disabled={busy} onClick={() => setEditing(true)}>
              <PencilLine className="h-3.5 w-3.5" /> Edit
            </Button>
            <Button size="sm" variant="danger" disabled={busy} onClick={() => onReject(note)}>
              <X className="h-3.5 w-3.5" /> Reject
            </Button>
          </>
        )}
      </div>
    </Card>
  );
};

export const ApprovalsPage: React.FC = () => {
  const [status, setStatus] = useState('pending');
  const [queue, setQueue] = useState<DraftQueue | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setQueue(await api.get<DraftQueue>('/recovery/approvals', { status }));
      setError(null);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setLoading(false);
    }
  }, [status]);

  useEffect(() => {
    setLoading(true);
    void load();
  }, [load]);

  const act = async (id: string, run: () => Promise<unknown>) => {
    setBusyId(id);
    setError(null);
    try {
      await run();
      await load();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusyId(null);
    }
  };

  const drafts = queue?.drafts ?? [];
  const subtitle = useMemo(
    () =>
      status === 'pending'
        ? 'Emails the AI has written and will not send until you say so.'
        : `Drafts you have already ${status}.`,
    [status]
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Approvals"
        subtitle={subtitle}
        actions={
          <Tabs
            tabs={[
              { id: 'pending', label: `Pending${queue?.pendingCount ? ` (${queue.pendingCount})` : ''}` },
              { id: 'approved', label: 'Approved' },
              { id: 'rejected', label: 'Rejected' }
            ]}
            active={status}
            onChange={setStatus}
          />
        }
      />
      {error && <ErrorBanner message={error} />}

      {loading ? (
        <FullPageSpinner />
      ) : drafts.length === 0 ? (
        <EmptyState
          icon={<Mail className="h-5 w-5" />}
          title={status === 'pending' ? 'Nothing waiting on you' : `No ${status} drafts`}
          description={
            status === 'pending'
              ? 'Drafts appear here only when a campaign is set to hold AI-written email for review.'
              : 'Nothing has been decided in this workspace yet.'
          }
        />
      ) : (
        <div className={clsx('grid gap-6', drafts.length > 1 && 'xl:grid-cols-2')}>
          {drafts.map((d) =>
            status === 'pending' ? (
              <Draft
                key={d.id}
                draft={d}
                busy={busyId === d.id}
                onApprove={(note) =>
                  act(d.id, () => api.post(`/recovery/approvals/${d.id}/approve`, { note }))
                }
                onReject={(note) =>
                  act(d.id, () => api.post(`/recovery/approvals/${d.id}/reject`, { note }))
                }
                onSave={(subject, body) =>
                  act(d.id, () => api.patch(`/recovery/approvals/${d.id}`, { subject, body }))
                }
              />
            ) : (
              <Card key={d.id}>
                <div className="flex flex-wrap items-center gap-2 mb-2">
                  <Badge size="sm" variant={d.approvalStatus === 'approved' ? 'brand' : 'muted'}>
                    {d.approvalStatus}
                  </Badge>
                  <span className="text-[11px] text-text-muted">{fmtDateTime(d.approvedAt)}</span>
                </div>
                <p className="text-sm font-semibold text-text-primary">{d.subject}</p>
                <p className="text-[11px] text-text-muted mb-2">
                  To {d.toEmail} · {d.deliveryStatus}
                </p>
                <p className="text-sm text-text-secondary whitespace-pre-wrap">{d.body}</p>
                {d.reviewNote && (
                  <p className="text-xs text-text-muted mt-3 pt-3 border-t border-border-hairline">
                    Note: {d.reviewNote}
                  </p>
                )}
              </Card>
            )
          )}
        </div>
      )}
    </div>
  );
};
