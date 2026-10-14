/**
 * A finished call's key moments: a timeline of the call with a marker at each one,
 * and a list underneath. Choosing a moment jumps the transcript to it and says why
 * the AI did what it did there. The moments come from lib/moments.ts.
 */
import React from 'react';
import { clsx } from 'clsx';
import {
  Ban, CalendarCheck, CalendarClock, Flame, Languages, MessageSquareWarning, PhoneForwarded, ShieldCheck, ThumbsDown,
  UserRound, Voicemail
} from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import { Card } from '../ui/Card';
import { useI18n } from '../../lib/i18n';
import type { Moment, MomentKind } from '../../lib/moments';
import type { TranscriptLine } from '../../lib/types';

const LOOK: Record<MomentKind, { icon: LucideIcon; tone: string }> = {
  objection: { icon: MessageSquareWarning, tone: 'bg-warning-tint text-ink' },
  interested: { icon: Flame, tone: 'bg-brand text-ink' },
  callback: { icon: CalendarClock, tone: 'bg-priority text-ink' },
  person: { icon: UserRound, tone: 'bg-accent text-white' },
  not_interested: { icon: ThumbsDown, tone: 'bg-surface-dim text-ink' },
  do_not_call: { icon: Ban, tone: 'bg-coral-tint text-ink' },
  transfer: { icon: PhoneForwarded, tone: 'bg-accent-tint text-ink' },
  booking: { icon: CalendarCheck, tone: 'bg-brand-tint text-ink' },
  language: { icon: Languages, tone: 'bg-accent-tint text-ink' },
  blocked: { icon: ShieldCheck, tone: 'bg-ink text-white' },
  voicemail: { icon: Voicemail, tone: 'bg-surface-dim text-ink' }
};

const snippet = (text: string) => (text.length > 110 ? `${text.slice(0, 107).trimEnd()}…` : text);

export const CallMoments: React.FC<{
  moments: Moment[];
  lines: TranscriptLine[];
  active: number | null;
  onPick: (index: number) => void;
}> = ({ moments, lines, active, onPick }) => {
  const { t } = useI18n();
  const span = Math.max(1, lines.length - 1);

  return (
    <Card>
      <div className="flex items-baseline justify-between gap-3 mb-1">
        <h2 className="text-sm font-semibold">{t('Key moments')}</h2>
        <span className="text-xs text-text-muted">{t('{n} moments', { n: moments.length })}</span>
      </div>
      <p className="text-xs text-text-secondary mb-4">{t('Choose a moment to jump to it in the transcript and see why the AI did what it did.')}</p>

      {/* The call from start to end, with a marker where each moment happened. */}
      <div className="relative h-9 mx-3 mb-4" aria-hidden>
        <span className="absolute left-0 right-0 top-1/2 h-0.5 -translate-y-1/2 bg-ink/15" />
        <span className="absolute -left-1 top-1/2 -translate-y-1/2 w-2 h-2 bg-ink/40" />
        <span className="absolute -right-1 top-1/2 -translate-y-1/2 w-2 h-2 bg-ink/40" />
        {moments.map((m, i) => {
          const Icon = LOOK[m.kind].icon;
          return (
            <button
              key={i}
              type="button"
              tabIndex={-1}
              onClick={() => onPick(i)}
              title={t(m.label)}
              className={clsx(
                'tour-stage absolute top-1/2 -translate-x-1/2 -translate-y-1/2 flex items-center justify-center border-[1.5px] border-ink transition-transform',
                LOOK[m.kind].tone,
                active === i ? 'w-8 h-8 scale-110 z-10 shadow-elevated' : 'w-6 h-6 hover:scale-110'
              )}
              style={{ left: `${(m.line / span) * 100}%`, animationDelay: `${i * 70}ms` }}
            >
              <Icon className={active === i ? 'w-4 h-4' : 'w-3 h-3'} />
            </button>
          );
        })}
      </div>

      <ol className="space-y-1.5">
        {moments.map((m, i) => {
          const Icon = LOOK[m.kind].icon;
          const line = lines[m.line];
          const open = active === i;
          return (
            <li key={i}>
              <button
                type="button"
                onClick={() => onPick(i)}
                aria-expanded={open}
                className={clsx(
                  'w-full text-left flex items-start gap-2.5 p-2.5 border transition-colors focus-ring',
                  open ? 'border-ink bg-priority/15' : 'border-border-hairline hover:bg-surface-dim'
                )}
              >
                <span className={clsx('w-7 h-7 shrink-0 flex items-center justify-center border border-ink', LOOK[m.kind].tone)}>
                  <Icon className="w-3.5 h-3.5" />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block text-sm font-semibold text-text-primary">{t(m.label)}</span>
                  {line && line.speaker !== 'system' && (
                    <span className="block text-xs text-text-secondary italic mt-0.5">“{snippet(line.text)}”</span>
                  )}
                  {open && (
                    <span className="tour-text-next block mt-2 text-xs text-text-primary leading-relaxed border-l-2 border-priority pl-2">
                      <span className="font-semibold">{t('Why the AI did this')}: </span>
                      {t(m.note, m.vars)}
                    </span>
                  )}
                </span>
              </button>
            </li>
          );
        })}
      </ol>
    </Card>
  );
};
