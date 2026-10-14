/**
 * The guided tour's journey (find → check → practise → call → review → follow up),
 * kept on the dashboard and lit from the workspace's own data: a stage is done once
 * there is something real behind it. "Do this next" points at the first stage still
 * to do — or, when calling is what's missing, at what unlocks it — and "Show me"
 * lights the button for it, the way the tour does.
 */
import React, { useEffect, useState } from 'react';
import { clsx } from 'clsx';
import { ArrowRight, Check, Lock, PartyPopper } from 'lucide-react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { AgentAvatar } from '../ui/AgentAvatar';
import { api } from '../../lib/api';
import { useI18n } from '../../lib/i18n';
import { useShowMe } from '../../lib/guide';
import { COMPANY_TOUR } from '../../lib/tour';
import type { Journey, JourneyStageKey } from '../../lib/types';

interface Next {
  title: string;
  body: string;
  target: string;
  path?: string;
}

// What each stage's count means, under its name on the strip.
const COUNT_LABEL: Record<JourneyStageKey, string> = {
  find: '{n} leads',
  check: '{n} checked',
  practise: '{n} practice calls',
  call: '{n} calls',
  review: '{n} conversations',
  follow_up: '{n} said yes'
};

function nextStep(stage: JourneyStageKey, journey: Journey): Next {
  switch (stage) {
    case 'find':
      return journey.leadGenEnabled
        ? {
            title: 'Find your first buyers',
            body: 'Search public posts for people asking for what you sell. It takes about a minute, and nobody is contacted.',
            target: 'dash.discover',
            path: '/dashboard'
          }
        : {
            title: 'Bring in your first buyers',
            body: 'Import a spreadsheet of buyers you already know. Each row needs a phone number or an email.',
            target: 'dash.import',
            path: '/dashboard'
          };
    case 'check':
      return {
        title: 'Check your leads',
        body: 'Open a lead, read the post it came from, and mark the good ones reviewed.',
        target: 'nav.leads'
      };
    case 'practise':
      return {
        title: 'Hear your AI agent',
        body: 'Have a free practice call in the browser, exactly as a buyer would hear it. Nobody real is called.',
        target: 'nav.testCall'
      };
    case 'call':
      if (journey.callBlocker === 'plan')
        return { title: 'Add AI calling to your plan', body: 'AI calling is not part of your current plan.', target: 'nav.plans' };
      if (journey.callBlocker === 'review')
        return {
          title: 'Waiting for approval',
          body: 'Our team is checking your business details. AI calling unlocks once they are approved. You can check what you sent here.',
          target: 'tab.business',
          path: '/settings?tab=business'
        };
      if (journey.callBlocker === 'rejected')
        return {
          title: 'Your business details need changes',
          body: 'They were not approved for AI selling. Review them to unlock calling.',
          target: 'tab.business',
          path: '/settings?tab=business'
        };
      if (journey.callBlocker === 'telephony')
        return {
          title: 'Set up calling',
          body: 'Connect a phone line so your AI agent can make real calls.',
          target: 'tab.calling',
          path: '/settings?tab=calling'
        };
      return {
        title: 'Start your first campaign',
        body: 'Pick the buyers and the calling hours. Your AI agent calls them for you and skips Do-Not-Call numbers.',
        target: 'dash.campaign',
        path: '/dashboard'
      };
    case 'review':
      return {
        title: 'Wait for your first conversation',
        body: 'No buyer has talked to your AI agent yet. Call Outcomes shows every call, answered or missed.',
        target: 'nav.callOutcomes'
      };
    case 'follow_up':
      return {
        title: 'Get your first yes',
        body: 'When a buyer asks for a meeting, a price or a proposal on a call, they appear in Qualification Review for you to follow up.',
        target: 'nav.prospects'
      };
  }
}

export const JourneyTracker: React.FC = () => {
  const { t } = useI18n();
  const showMe = useShowMe();
  const [journey, setJourney] = useState<Journey | null>(null);

  useEffect(() => {
    api.get<Journey>('/analytics/journey').then(setJourney).catch(() => undefined);
  }, []);

  if (!journey) return null;
  const { stages } = journey;
  const done = stages.filter((s) => s.done).length;
  const current = stages.findIndex((s) => !s.done);
  const locked = (key: JourneyStageKey) => key === 'call' && !!journey.callBlocker;
  const next = current >= 0 ? nextStep(stages[current].key, journey) : null;
  // The line between the stages fills up to the one to do next.
  const reach = current < 0 ? 1 : current / (stages.length - 1);

  return (
    <Card>
      <div className="flex items-center justify-between gap-3 mb-4">
        <div className="flex items-center gap-2.5">
          <AgentAvatar className="w-8 h-8" />
          <h2 className="text-sm font-semibold">{t('Your journey')}</h2>
        </div>
        <span className="text-xs text-text-muted">{t('{done} of {total} done', { done, total: stages.length })}</span>
      </div>

      <ol className="relative grid gap-1" style={{ gridTemplateColumns: `repeat(${stages.length}, minmax(0, 1fr))` }}>
        <span aria-hidden className="absolute left-[8.33%] right-[8.33%] top-[15px] h-0.5 bg-ink/15">
          <span className="block h-full bg-brand transition-[width] duration-700 ease-out" style={{ width: `${reach * 100}%` }} />
        </span>
        {stages.map((s, i) => {
          const isNext = i === current;
          const isLocked = !s.done && locked(s.key);
          return (
            <li
              key={s.key}
              className="tour-stage relative flex flex-col items-center gap-1 text-center"
              style={{ animationDelay: `${i * 90}ms` }}
              aria-current={isNext ? 'step' : undefined}
            >
              <span
                className={clsx(
                  'relative w-8 h-8 flex items-center justify-center border-[1.5px] border-ink font-mono text-[11px] font-bold',
                  s.done ? 'bg-brand text-ink' : isNext ? 'bg-priority text-ink journey-next' : 'bg-surface text-text-muted'
                )}
              >
                {s.done ? <Check className="w-4 h-4" /> : isLocked ? <Lock className="w-3.5 h-3.5" /> : i + 1}
              </span>
              <span className="text-[10px] sm:text-xs font-semibold leading-tight text-text-primary break-words">
                {t(COMPANY_TOUR.stages[i])}
              </span>
              <span className="text-[10px] text-text-muted leading-tight">
                <span className="hidden sm:inline">{t(COUNT_LABEL[s.key], { n: s.count })}</span>
                <span className="sm:hidden num-mono">{s.count}</span>
              </span>
            </li>
          );
        })}
      </ol>

      {next ? (
        <div className="mt-4 flex flex-col sm:flex-row sm:items-center gap-3 border-[1.5px] border-ink bg-priority/15 p-3">
          <div className="flex-1 min-w-0">
            <p className="term-label text-text-muted">{t('Do this next')}</p>
            <p className="text-sm font-semibold text-text-primary mt-0.5">{t(next.title)}</p>
            <p className="text-xs text-text-secondary mt-0.5 leading-relaxed">{t(next.body)}</p>
          </div>
          <Button
            size="sm"
            className="shrink-0"
            rightIcon={<ArrowRight className="w-3.5 h-3.5" />}
            onClick={() =>
              showMe({ target: next.target, path: next.path, title: t(next.title), body: t(next.body), label: t('Do this next') })
            }
          >
            {t('Show me')}
          </Button>
        </div>
      ) : (
        <div className="mt-4 flex items-center gap-3 border-[1.5px] border-ink bg-brand-tint p-3">
          <PartyPopper className="w-5 h-5 shrink-0" aria-hidden />
          <p className="text-sm text-text-primary">
            {t('You have done the whole journey. Keep it going: every new search can find more buyers.')}
          </p>
        </div>
      )}
    </Card>
  );
};
