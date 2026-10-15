import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarClock, Check, Copy, Flame, Mail, Phone } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { EmptyState, ErrorBanner, FullPageSpinner, PageHeader, StatusBadge } from '../components/ui/Common';
import { api, errorText } from '../lib/api';
import type { Call, Lead, Paginated } from '../lib/types';
import { fmtDateTime, timeAgo } from '../lib/format';
import { useI18n } from '../lib/i18n';

export const ProspectsPage: React.FC = () => {
  const { t } = useI18n();
  const [interested, setInterested] = useState<Lead[] | null>(null);
  const [callbacks, setCallbacks] = useState<Lead[]>([]);
  const [latestCall, setLatestCall] = useState<Record<string, Call>>({});
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState<string | null>(null);

  const load = () =>
    Promise.all([
      api.get<Paginated<Lead>>('/leads', { status: 'interested', sort: 'interest', pageSize: 100 }),
      api.get<Paginated<Lead>>('/leads', { status: 'callback', sort: 'interest', pageSize: 100 }),
      api.get<Paginated<Call>>('/calls', { interest: 'hot,warm', pageSize: 200 })
    ])
      .then(([i, cb, calls]) => {
        setInterested(i.items);
        setCallbacks(cb.items);
        const map: Record<string, Call> = {};
        calls.items.forEach((c) => {
          if (c.leadId && !map[c.leadId]) map[c.leadId] = c;
        });
        setLatestCall(map);
      })
      .catch((e) => setError(errorText(e)));

  useEffect(() => {
    load();
  }, []);

  const markHandled = async (lead: Lead) => {
    try {
      await api.patch(`/leads/${lead.id}`, { status: 'handed_off' });
      load();
    } catch (e) {
      setError(errorText(e));
    }
  };

  const copy = async (value: string) => {
    await navigator.clipboard.writeText(value);
    setCopied(value);
    setTimeout(() => setCopied(null), 1500);
  };

  if (error) return <ErrorBanner message={error} />;
  if (!interested) return <FullPageSpinner />;

  const ProspectCard: React.FC<{ lead: Lead }> = ({ lead }) => {
    const { t } = useI18n();
    const call = latestCall[lead.id];
    return (
      <Card className="space-y-3">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <Link to={`/leads/${lead.id}`} className="text-base font-semibold hover:underline flex items-center gap-1.5">
              {lead.isHot && <Flame className="w-4 h-4 text-danger" />}
              {lead.prospectName || lead.companyName || t('Prospect')}
            </Link>
            <p className="text-xs text-text-muted truncate">{[lead.title, lead.companyName, lead.location].filter(Boolean).join(' · ')}</p>
          </div>
          <div className="text-right">
            <div className="text-xl font-bold num-mono text-success">{lead.interestScore}</div>
            <div className="text-[10px] text-text-muted">interest</div>
          </div>
        </div>
        {call?.nextBestAction && (
          <div className="p-3 bg-accent-tint/60 rounded-xl text-sm">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-accent block">{t('Next-best action')}</span>
            {call.nextBestAction}
          </div>
        )}
        {call?.summary && <p className="text-sm text-text-secondary line-clamp-3">{call.summary}</p>}
        {call?.callbackRequestedAt && lead.status === 'callback' && (
          <p className="text-sm text-warning flex items-center gap-1.5">
            <CalendarClock className="w-4 h-4" /> {t('AI will call back {time}', { time: fmtDateTime(call.callbackRequestedAt) })}
          </p>
        )}
        <div className="flex flex-wrap gap-2 text-sm">
          {lead.phone && (
            <button onClick={() => copy(lead.phone!)} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-canvas border border-border-hairline">
              <Phone className="w-3.5 h-3.5" /> {lead.phone} {copied === lead.phone ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />}
            </button>
          )}
          {lead.email && (
            <a href={`mailto:${lead.email}`} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-canvas border border-border-hairline">
              <Mail className="w-3.5 h-3.5" /> {lead.email}
            </a>
          )}
        </div>
        <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
          <span className="text-xs text-text-muted">
            <StatusBadge status={lead.status} /> · {t('updated {when}', { when: timeAgo(lead.updatedAt) })}
          </span>
          <div className="flex flex-wrap gap-2">
            {call && (
              <Link to={`/calls/${call.id}`}>
                <Button size="sm" variant="outline">
                  {t('Call details')}
                </Button>
              </Link>
            )}
            {lead.status === 'interested' && (
              <Button size="sm" onClick={() => markHandled(lead)} leftIcon={<Check className="w-3.5 h-3.5" />}>
                {t('Mark followed up')}
              </Button>
            )}
          </div>
        </div>
      </Card>
    );
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title={t('Interested prospects')}
        subtitle={t('Prospects who responded positively on an AI call. The AI has stopped contacting them — follow up personally.')}
      />
      {interested.length === 0 ? (
        <Card>
          <EmptyState icon={<Flame className="w-5 h-5" />} title={t('No interested prospects yet')} description={t('When a prospect asks for a meeting, proposal or pricing on an AI call, they show up here instantly.')} />
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {interested.map((l) => (
            <ProspectCard key={l.id} lead={l} />
          ))}
        </div>
      )}
      {callbacks.length > 0 && (
        <>
          <h2 className="text-base font-semibold pt-2">{t('Callbacks scheduled by the AI')}</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {callbacks.map((l) => (
              <ProspectCard key={l.id} lead={l} />
            ))}
          </div>
        </>
      )}
    </div>
  );
};
