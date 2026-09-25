import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Users } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Badge } from '../../components/ui/Badge';
import { EmptyState, ErrorBanner, FullPageSpinner, PageHeader, StatusBadge } from '../../components/ui/Common';
import { api, errorText } from '../../lib/api';
import { MATCH_STATUS_LABELS, usePersona } from '../../lib/persona';
import type { Match } from '../../lib/types';
import { fmtDateTime, timeAgo } from '../../lib/format';
import { useI18n } from '../../lib/i18n';

export const MatchesPage: React.FC = () => {
  const { t } = useI18n();
  const { individual } = usePersona();
  const [matches, setMatches] = useState<Match[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<{ items: Match[] }>('/matches')
      .then((r) => setMatches(r.items))
      .catch((e) => setError(errorText(e)));
  }, []);

  if (error && !matches) return <ErrorBanner message={error} />;
  if (!matches) return <FullPageSpinner />;

  return (
    <div className="space-y-6">
      <PageHeader
        title={individual ? t('Companies interested in you') : t('People you are talking to')}
        subtitle={
          individual
            ? t('Every company that opened a conversation with your agent, and where each one stands.')
            : t('Every conversation your team started with someone, and where each one stands.')
        }
        actions={
          !individual && (
            <Link to="/talent">
              <Button leftIcon={<Users className="w-4 h-4" />}>{t('Find people')}</Button>
            </Link>
          )
        }
      />
      <ErrorBanner message={error} />

      {matches.length === 0 ? (
        <EmptyState
          title={individual ? t('No companies yet') : t('No conversations yet')}
          description={
            individual
              ? t('Publish your profile and companies searching for your skills will reach your agent here.')
              : t('Find someone under Find people and talk to their AI agent.')
          }
          action={
            <Link to={individual ? '/my-profile' : '/talent'}>
              <Button size="sm">{individual ? t('My profile') : t('Find people')}</Button>
            </Link>
          }
        />
      ) : (
        <div className="grid gap-3">
          {matches.map((m) => {
            const nextMeeting = m.meetings.find((x) => x.status === 'confirmed' || x.status === 'proposed');
            return (
              <Link key={m.id} to={`/matches/${m.id}`}>
                <Card className="hover:border-accent transition-colors">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="font-semibold truncate">{individual ? m.companyName : m.talentName}</h3>
                        <StatusBadge status={m.status} label={MATCH_STATUS_LABELS[m.status]} />
                        {m.companyInterest && m.companyInterest !== 'none' && (
                          <Badge size="sm" variant={m.companyInterest === 'high' ? 'success' : 'muted'}>
                            {m.companyInterest} interest
                          </Badge>
                        )}
                      </div>
                      <p className="text-sm text-text-secondary mt-0.5">{m.roleTitle}</p>
                      {m.sessions.length > 0 && m.sessions[m.sessions.length - 1].summary && (
                        <p className="text-sm text-text-muted mt-1.5 line-clamp-2">{m.sessions[m.sessions.length - 1].summary}</p>
                      )}
                      <p className="text-xs text-text-muted mt-2">
                        {t(m.sessions.length === 1 ? '{n} agent conversation' : '{n} agent conversations', { n: m.sessions.length })}
                        {nextMeeting ? ` · ${t('meeting {time}', { time: fmtDateTime(nextMeeting.startAt) })}` : ''} · {t('updated {when}', { when: timeAgo(m.updatedAt) })}
                      </p>
                    </div>
                    <div className="flex items-center gap-3 shrink-0">
                      {m.fit.total > 0 && (
                        <span className="text-right">
                          <span className="block text-lg font-bold num-mono">{m.fit.total}</span>
                          <span className="block text-[10px] text-text-muted uppercase tracking-wide">fit</span>
                        </span>
                      )}
                      <ArrowRight className="w-4 h-4 text-text-muted" />
                    </div>
                  </div>
                </Card>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
};
