import React from 'react';
import { clsx } from 'clsx';
import { Card } from '../ui/Card';
import { Stat } from '../ui/Common';
import type { RecoveryStats } from '../../lib/types';
import { useI18n } from '../../lib/i18n';

/**
 * The call-drop recovery funnel.
 *
 * Presentational on purpose: the workspace screen and the admin console read
 * different endpoints but show the same numbers, so both hand their stats here
 * rather than each growing its own version that could drift.
 *
 * Every outcome is shown, including the ones that went nowhere. A recovery rate
 * printed without the refusals, bounces and opt-outs beside it would flatter the
 * feature, and the point of this panel is to be trusted.
 */

const STAGES: { key: keyof RecoveryStats; label: string; hint: string }[] = [
  { key: 'immediateDrops', label: 'Immediate drops', hint: 'Answered, said nothing, hung up' },
  { key: 'emailsSent', label: 'Recovery emails', hint: 'Accepted by the provider' },
  { key: 'replies', label: 'Replies', hint: 'Anything back from the prospect' },
  { key: 'positiveReplies', label: 'Positive replies', hint: 'Interested, however phrased' },
  { key: 'callbacksScheduled', label: 'Callbacks booked', hint: 'A time they actually gave' },
  { key: 'recoveredLeads', label: 'Recovered leads', hint: 'Back in the pipeline' }
];

const ENDINGS: { key: keyof RecoveryStats; label: string; tone: string }[] = [
  { key: 'noResponse', label: 'No response', tone: 'text-text-muted' },
  { key: 'optedOut', label: 'Opted out', tone: 'text-text-muted' },
  { key: 'bounced', label: 'Bounced', tone: 'text-danger' },
  { key: 'needsHuman', label: 'Needs a person', tone: 'text-warning' }
];

const Row: React.FC<{ label: string; hint: string; value: number; of: number }> = ({
  label,
  hint,
  value,
  of
}) => {
  const pct = of > 0 ? Math.round((value / of) * 100) : 0;
  return (
    <div>
      <div className="flex justify-between items-baseline text-xs mb-1 gap-3">
        <span className="text-text-primary truncate">{label}</span>
        <span className="num-mono text-text-secondary whitespace-nowrap">
          {value}
          {of > 0 && <span className="text-text-muted"> · {pct}%</span>}
        </span>
      </div>
      <div className="h-1.5 bg-canvas rounded-full overflow-hidden">
        <div className="h-full bg-accent rounded-full" style={{ width: `${pct}%` }} />
      </div>
      <p className="text-[11px] text-text-muted mt-1">{hint}</p>
    </div>
  );
};

export const RecoveryFunnel: React.FC<{
  stats: RecoveryStats;
  title?: string;
  className?: string;
}> = ({ stats, title = 'Call-drop recovery', className }) => {
  const { t } = useI18n();
  const nothingYet = stats.immediateDrops === 0 && stats.emailsSent === 0;

  return (
    <div className={clsx('space-y-6', className)}>
      <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-6 gap-3">
        <Stat label={t('Immediate drops')} value={stats.immediateDrops} hint={t('hung up in seconds')} />
        <Stat label={t('Emails sent')} value={stats.emailsSent} />
        <Stat
          label={t('Reply rate')}
          value={stats.immediateDrops ? `${stats.replyRate}%` : '—'}
          hint={`${stats.replies} ${stats.replies === 1 ? 'reply' : 'replies'}`}
        />
        <Stat label={t('Callbacks')} value={stats.callbacksScheduled} tone="text-success" />
        <Stat
          label={t('Recovered')}
          value={stats.immediateDrops ? `${stats.recoveryRate}%` : '—'}
          hint={`${stats.recoveredLeads} ${stats.recoveredLeads === 1 ? 'lead' : 'leads'}`}
          tone="text-success"
        />
        <Stat
          label={t('Awaiting review')}
          value={stats.pendingApprovals}
          hint={stats.pendingApprovals > 0 ? t('drafts are held') : t('nothing held')}
          tone={stats.pendingApprovals > 0 ? 'text-warning' : undefined}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <h2 className="text-sm font-semibold mb-1">{title}</h2>
          <p className="text-[11px] text-text-muted mb-4">
            {t('Each stage as a share of the drops that started a sequence.')}
          </p>
          {nothingYet ? (
            <p className="text-sm text-text-muted">
              {t('No calls have been dropped in this period, so there is nothing to recover yet.')}
            </p>
          ) : (
            <div className="space-y-3.5">
              {STAGES.map((s) => (
                <Row
                  key={s.key}
                  label={t(s.label)}
                  hint={t(s.hint)}
                  value={stats[s.key] as number}
                  of={stats.immediateDrops}
                />
              ))}
            </div>
          )}
        </Card>

        <Card>
          <h2 className="text-sm font-semibold mb-1">{t('How sequences ended')}</h2>
          <p className="text-[11px] text-text-muted mb-4">
            {t('The outcomes that did not recover a lead, counted honestly.')}
          </p>
          <div className="grid grid-cols-2 gap-3">
            {ENDINGS.map((e) => (
              <Stat key={e.key} label={t(e.label)} value={stats[e.key] as number} tone={e.tone} />
            ))}
          </div>
          <div className="mt-4 pt-4 border-t border-border-hairline grid grid-cols-2 gap-3">
            <Stat
              label={t('Questions answered')}
              value={stats.questionsAnswered}
              hint={t('from your stored profile only')}
            />
            <Stat label={t('Held for approval')} value={stats.awaitingApproval} hint={t('sequences paused')} />
          </div>
        </Card>
      </div>
    </div>
  );
};
