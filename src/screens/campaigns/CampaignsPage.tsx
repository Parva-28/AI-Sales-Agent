import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { PhoneCall, Plus, Repeat } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { EmptyState, ErrorBanner, FullPageSpinner, InfoBanner, PageHeader, StatusBadge } from '../../components/ui/Common';
import { api, errorText } from '../../lib/api';
import { useAuth } from '../../lib/auth';
import type { Campaign, TelephonyStatus } from '../../lib/types';
import { fmtDateTime } from '../../lib/format';
import { useI18n } from '../../lib/i18n';

export const CampaignsPage: React.FC = () => {
  const { t } = useI18n();
  const { tenant, validationStatus } = useAuth();
  const [campaigns, setCampaigns] = useState<Campaign[] | null>(null);
  const [telephony, setTelephony] = useState<TelephonyStatus | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.get<Campaign[]>('/campaigns'), api.get<TelephonyStatus>('/workspace/telephony')])
      .then(([c, t]) => {
        setCampaigns(c);
        setTelephony(t);
      })
      .catch((e) => setError(errorText(e)));
  }, []);

  if (error) return <ErrorBanner message={error} />;
  if (!campaigns) return <FullPageSpinner />;

  return (
    <div className="space-y-6">
      <PageHeader
        title={t('page.campaigns.title')}
        subtitle={t('Schedule multilingual AI calls by the prospect\'s time zone, with retries, callbacks and voicemail.')}
        actions={
          tenant?.callingEnabled && (
            <Link to="/campaigns/new">
              <Button leftIcon={<Plus className="w-4 h-4" />}>{t('New campaign')}</Button>
            </Link>
          )
        }
      />
      {!tenant?.callingEnabled && (
        <InfoBanner tone="warning" action={<Link to="/plans"><Button size="sm">{t('Enable AI Calling')}</Button></Link>}>
          {t('AI Calling isn\'t part of your subscription yet.')}
        </InfoBanner>
      )}
      {validationStatus !== 'approved' && (
        <InfoBanner tone="warning">{t('Campaigns can be prepared now, but they launch only after your offering is approved for AI selling.')}</InfoBanner>
      )}
      {telephony && !telephony.ready && (
        <InfoBanner tone="warning" action={<Link to="/settings?tab=calling"><Button size="sm" variant="outline">{t('Calling settings')}</Button></Link>}>
          {telephony.reason}
        </InfoBanner>
      )}

      {campaigns.length === 0 ? (
        <Card>
          <EmptyState
            icon={<PhoneCall className="w-5 h-5" />}
            title={t('No campaigns yet')}
            description={t('Pick leads (discovered or imported), choose a language and calling window, and let the AI agent qualify them.')}
            action={
              tenant?.callingEnabled && (
                <Link to="/campaigns/new">
                  <Button>{t('Create your first campaign')}</Button>
                </Link>
              )
            }
          />
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {campaigns.map((c) => (
            <Link key={c.id} to={`/campaigns/${c.id}`}>
              <Card className="h-full hover:shadow-elevated space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h3 className="text-base font-semibold truncate">{c.name}</h3>
                    <p className="text-xs text-text-muted">
                      {c.mode === 'leads_and_calling' ? t('Leads + Calling') : t('Calling only')} · {c.language} · {t('agent {name}', { name: c.agentName })}
                    </p>
                  </div>
                  <StatusBadge status={c.status} />
                </div>
                <div className="grid grid-cols-4 gap-2 text-center">
                  {[
                    ['Leads', c.stats.total || 0, ''],
                    ['Calls', c.stats.calls || 0, ''],
                    ['Interested', c.stats.handed_off || 0, 'text-success'],
                    ['Callbacks', c.stats.callback_scheduled || 0, 'text-warning']
                  ].map(([label, value, tone]) => (
                    <div key={label as string} className="p-2 bg-canvas rounded-xl">
                      <div className={`text-lg font-bold num-mono ${tone}`}>{value}</div>
                      <div className="text-[10px] text-text-muted">{label}</div>
                    </div>
                  ))}
                </div>
                <div className="flex items-center justify-between text-xs text-text-muted">
                  <span>
                    {c.windowStart}–{c.windowEnd} {c.respectLeadTimezone ? t('prospect time') : c.defaultTimezone}
                  </span>
                  {c.recurrence !== 'none' && (
                    <span className="flex items-center gap-1">
                      <Repeat className="w-3 h-3" /> {t(c.recurrence)}
                      {c.nextRunAt && ` · ${t('next {time}', { time: fmtDateTime(c.nextRunAt) })}`}
                    </span>
                  )}
                </div>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
};
