/**
 * A guided tour for someone opening the app for the first time.
 *
 * On a first visit a welcome screen says in one sentence what the app is for and
 * draws the whole journey as a strip of stages, lighting up one after another. If
 * they want the tour, the screen dims and one menu item at a time stays lit, with a
 * card beside it saying in plain words what that stage is for, what you do there and
 * what it earns you. The frame and the card glide from item to item and the words
 * fade across. The last screen ends on an action rather than "Finish". Skip is on
 * every step. The tour only explains: clicks on the dimmed page are held back, so
 * nothing changes while it runs. It can be replayed from "Website walkthrough".
 *
 * A step points at an element by its `data-tour` attribute (AppLayout puts one on
 * every menu item), so the tour follows the menu wherever it is drawn: the sidebar
 * on a desktop, the slide-out drawer on a phone. A step whose item is not in this
 * menu, or that has none, shows its card in the middle of the screen.
 */
import React, { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { clsx } from 'clsx';
import { ArrowRight, Check, Compass, ShieldCheck, TrendingUp, X } from 'lucide-react';
import { Button } from '../ui/Button';
import { useI18n } from '../../lib/i18n';
import type { Tour, TourStep } from '../../lib/tour';

export type TourOutcome = 'finished' | 'skipped';

// ── The journey, drawn as a strip of stages ──

const JourneyStrip: React.FC<{ stages: string[] }> = ({ stages }) => {
  const { t } = useI18n();
  return (
    <ol className="relative grid gap-1" style={{ gridTemplateColumns: `repeat(${stages.length}, minmax(0, 1fr))` }}>
      {/* The line the stages sit on, and a dot that travels it once. */}
      <span aria-hidden className="absolute left-[8%] right-[8%] top-[13px] h-0.5 bg-ink/20">
        <span className="tour-dot absolute -top-[3px] w-2 h-2 -ml-1 bg-priority border border-ink" />
      </span>
      {stages.map((stage, i) => (
        <li
          key={stage}
          className="tour-stage relative flex flex-col items-center gap-1.5 text-center"
          style={{ animationDelay: `${250 + i * 150}ms` }}
        >
          <span className="w-7 h-7 flex items-center justify-center border-[1.5px] border-ink bg-brand font-mono text-[11px] font-bold text-ink">
            {i + 1}
          </span>
          <span className="text-[10px] sm:text-[11px] font-semibold leading-tight text-text-primary break-words">{t(stage)}</span>
        </li>
      ))}
    </ol>
  );
};

/** The same journey in small, with the stage this step explains marked. */
const MiniStrip: React.FC<{ stages: string[]; current: number }> = ({ stages, current }) => {
  const { t } = useI18n();
  const done = current >= stages.length;
  return (
    <div className="space-y-1">
      <div className="flex gap-1" aria-hidden>
        {stages.map((stage, i) => (
          <span
            key={stage}
            className={clsx(
              'tour-fill h-1.5 flex-1 border border-ink',
              i < current || done ? 'bg-brand' : i === current ? 'bg-priority' : 'bg-surface'
            )}
          />
        ))}
      </div>
      <p className="term-label text-text-muted">
        {done
          ? t('Journey complete')
          : t('You are here: {stage} ({n} of {total})', { stage: t(stages[current]), n: current + 1, total: stages.length })}
      </p>
    </div>
  );
};

/** An outline of a lead card with its parts labelled. No names or numbers, real or made up. */
const LeadSketch: React.FC = () => {
  const { t } = useI18n();
  const label = 'term-label text-ink bg-priority border border-ink px-1 py-px whitespace-nowrap';
  return (
    <div aria-hidden className="border border-dashed border-ink/40 bg-surface-dim p-2.5 space-y-2">
      <div className="flex items-center gap-2.5">
        <span className="w-9 h-9 shrink-0 rounded-full border-[3px] border-ink/25" />
        <div className="flex-1 space-y-1.5 min-w-0">
          <span className="block h-2 w-3/4 bg-ink/20" />
          <span className="block h-2 w-1/2 bg-ink/10" />
        </div>
      </div>
      <div className="flex flex-wrap gap-1.5">
        <span className={label}>{t('Match score')}</span>
        <span className={label}>{t('Their post')}</span>
        <span className={label}>{t('Contact details')}</span>
      </div>
    </div>
  );
};

// ── The first-visit question ──

export const TourWelcome: React.FC<{ tour: Tour; onStart: () => void; onDecline: () => void }> = ({
  tour,
  onStart,
  onDecline
}) => {
  const { t } = useI18n();
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onDecline();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onDecline]);

  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center p-4">
      <div className="tour-fade-in absolute inset-0 bg-ink/60" aria-hidden />
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="tour-welcome-title"
        aria-describedby="tour-welcome-summary"
        className="tour-pop-in relative w-full max-w-lg max-h-[calc(100vh-2rem)] overflow-y-auto bg-surface border-[1.5px] border-ink shadow-elevated"
      >
        <div className="flex items-center gap-2 px-5 py-2.5 border-b-[1.5px] border-ink bg-priority">
          <Compass className="w-4 h-4 text-ink" aria-hidden />
          <span className="term-label text-ink">{t('Website walkthrough')}</span>
        </div>
        <div className="p-5 space-y-4">
          <div className="space-y-1.5">
            <h2 id="tour-welcome-title" className="font-display text-xl font-bold text-text-primary">
              {t(tour.headline)}
            </h2>
            <p id="tour-welcome-summary" className="text-[15px] text-text-primary leading-relaxed">
              {t(tour.summary)}
            </p>
          </div>
          <div className="space-y-2">
            <p className="term-label text-text-muted">{t('How it works')}</p>
            <JourneyStrip stages={tour.stages} />
          </div>
          <p className="flex items-start gap-2 text-sm text-text-primary bg-accent-tint border border-ink/20 px-3 py-2">
            <ShieldCheck className="w-4 h-4 mt-0.5 shrink-0 text-success" aria-hidden />
            {t('Nothing is sent and nobody is called until you press the button.')}
          </p>
          <p className="text-xs text-text-muted">
            {t('The walkthrough takes about 2 minutes. You can skip it at any step, and replay it from the top bar.')}
          </p>
        </div>
        <div className="flex flex-col-reverse sm:flex-row sm:justify-end gap-2 px-5 py-3 border-t-[1.5px] border-ink bg-surface-dim">
          <Button variant="ghost" onClick={onDecline}>
            {t('Later')}
          </Button>
          <Button autoFocus onClick={onStart} rightIcon={<ArrowRight className="w-4 h-4" />}>
            {t('Show me (2 min)')}
          </Button>
        </div>
      </div>
    </div>
  );
};

// ── The steps ──

const PAD = 6; // space between the lit item and its frame
const GAP = 14; // space between the frame and the card
const EDGE = 16; // closest the card comes to the edge of the screen
const CARD_WIDTH = 380;
const PHONE = 640; // below this the card sits along the bottom (or top) of the screen

/** The element a step points at, ignoring copies that are not on screen (the desktop sidebar on a phone). */
function visibleTarget(name: string | undefined): HTMLElement | null {
  if (!name) return null;
  const all = Array.from(document.querySelectorAll<HTMLElement>(`[data-tour="${name}"]`));
  return all.find((el) => el.getClientRects().length > 0) ?? null;
}

interface Placement {
  frame: { x: number; y: number; w: number; h: number; lit: boolean };
  card: { x: number; y: number; w: number };
}

/**
 * Where the frame around `target` and the card beside it go. Both are measured
 * together, so they glide to their new places in the same frame; moving them by
 * transform keeps the motion off the layout path. Re-measured when the page moves
 * under them, when the card's words change its height, and — while the target is
 * not on the page yet, as just after opening a page — whenever the page changes.
 */
function useSpotlight(target: string | undefined, cardRef: React.RefObject<HTMLDivElement | null>, stepKey: unknown) {
  const [place, setPlace] = useState<Placement | null>(null);

  const measure = useCallback(() => {
    const card = cardRef.current;
    if (!card) return;
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const r = visibleTarget(target)?.getBoundingClientRect() ?? null;
    const frame = r
      ? { x: r.left - PAD, y: r.top - PAD, w: r.width + PAD * 2, h: r.height + PAD * 2, lit: true }
      : // Nothing to light: shrink the frame to the middle, so the whole screen stays dim.
        { x: vw / 2, y: vh / 2, w: 0, h: 0, lit: false };
    const height = card.offsetHeight;
    let spot: Placement['card'];
    if (vw < PHONE) {
      const w = vw - EDGE * 2;
      // Docked along the bottom, unless that would cover the lit item; then along the top.
      const low = !!r && r.bottom + PAD > vh - height - EDGE * 2;
      spot = { x: EDGE, y: !r ? Math.max(EDGE, (vh - height) / 2) : low ? EDGE : vh - height - EDGE, w };
    } else {
      const w = Math.min(CARD_WIDTH, vw - EDGE * 2);
      if (!r) spot = { x: (vw - w) / 2, y: Math.max(EDGE, (vh - height) / 2), w };
      else if (r.right + PAD + GAP + w + EDGE <= vw)
        spot = { x: r.right + PAD + GAP, y: Math.min(Math.max(r.top - PAD - 40, EDGE), vh - height - EDGE), w };
      else
        spot = {
          x: Math.max(EDGE, Math.min(r.left, vw - w - EDGE)),
          y: Math.max(EDGE, Math.min(r.bottom + PAD + GAP, vh - height - EDGE)),
          w
        };
    }
    setPlace({ frame, card: spot });
  }, [target, cardRef]);

  // A new step: bring its item into view, then place everything before the screen paints.
  useLayoutEffect(() => {
    visibleTarget(target)?.scrollIntoView({ block: 'nearest' });
    measure();
  }, [target, stepKey, measure]);

  useEffect(() => {
    let frame = 0;
    const later = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(measure);
    };
    window.addEventListener('resize', later);
    window.addEventListener('scroll', later, true);
    const resize = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(later) : null;
    if (cardRef.current) resize?.observe(cardRef.current);
    // A page that is still loading draws its buttons later: watch for the target to appear.
    let found = !target || !!visibleTarget(target);
    const appear = found
      ? null
      : new MutationObserver(() => {
          if (found || !visibleTarget(target)) return;
          found = true;
          visibleTarget(target)?.scrollIntoView({ block: 'nearest' });
          later();
          appear?.disconnect();
        });
    appear?.observe(document.body, { childList: true, subtree: true });
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener('resize', later);
      window.removeEventListener('scroll', later, true);
      resize?.disconnect();
      appear?.disconnect();
    };
  }, [target, measure, cardRef]);

  return place;
}

/** The dimmed page with a glowing frame cut out around the lit item. */
const SpotFrame: React.FC<{ place: Placement | null }> = ({ place }) => {
  const f = place?.frame;
  return (
    <>
      {/* Holds back clicks on the dimmed page: the spotlight explains, it does not navigate. */}
      <div className="absolute inset-0" onClick={(e) => e.stopPropagation()} aria-hidden />
      <div
        aria-hidden
        className={clsx('tour-glide fixed left-0 top-0 border-2 pointer-events-none', f?.lit ? 'border-priority' : 'border-transparent')}
        style={{
          transform: `translate(${f?.x ?? 0}px, ${f?.y ?? 0}px)`,
          width: f?.w ?? 0,
          height: f?.h ?? 0,
          // Everything outside the frame is dimmed; the item inside keeps its own colours.
          boxShadow: '0 0 0 9999px rgba(23, 23, 23, 0.72)'
        }}
      />
    </>
  );
};

/** A shortcut step is shown only when its button is on the page (calling may be off, say). */
const shown = (step: TourStep) => !step.shortcut || !!visibleTarget(step.target);

export const TourSpotlight: React.FC<{
  tour: Tour;
  onClose: (outcome: TourOutcome, goTo?: string) => void;
  /** Told which step is next before it shows, so a phone can open or close its menu drawer. */
  onStep?: (step: TourStep) => void;
}> = ({ tour, onClose, onStep }) => {
  const { t } = useI18n();
  const { steps } = tour;
  const [index, setIndex] = useState(0);
  const [direction, setDirection] = useState<'next' | 'back'>('next');
  const [skipped, setSkipped] = useState<number[]>([]);
  const cardRef = useRef<HTMLDivElement>(null);
  const step = steps[index];
  const last = index === steps.length - 1;

  const go = useCallback(
    (by: 1 | -1) => {
      let to = index + by;
      while (to > 0 && to < steps.length - 1 && !shown(steps[to])) to += by;
      if (to < 0 || to >= steps.length) return;
      if (!shown(steps[to])) return;
      setSkipped(steps.flatMap((s, i) => (shown(s) ? [] : [i])));
      setDirection(by > 0 ? 'next' : 'back');
      onStep?.(steps[to]);
      setIndex(to);
    },
    [index, steps, onStep]
  );
  const next = useCallback(() => go(1), [go]);
  const back = useCallback(() => go(-1), [go]);
  // Count only the steps this person is actually shown.
  const total = steps.length - skipped.length;
  const position = index + 1 - skipped.filter((i) => i < index).length;
  const place = useSpotlight(step.target, cardRef, index);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose('skipped');
      else if (e.key === 'ArrowRight') next();
      else if (e.key === 'ArrowLeft') back();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [next, back, onClose]);

  const c = place?.card;

  return (
    <div className="tour-fade-in fixed inset-0 z-[70]">
      <SpotFrame place={place} />
      <div
        ref={cardRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="tour-step-title"
        aria-describedby="tour-step-body"
        className="tour-glide fixed left-0 top-0 flex flex-col max-h-[60vh] sm:max-h-[calc(100vh-2rem)] bg-surface border-[1.5px] border-ink shadow-elevated"
        style={{
          transform: `translate(${c?.x ?? 0}px, ${c?.y ?? 0}px)`,
          width: c?.w ?? CARD_WIDTH,
          visibility: place ? 'visible' : 'hidden'
        }}
      >
        <div className="flex items-center justify-between gap-2 pl-4 pr-2 py-1.5 border-b-[1.5px] border-ink bg-priority">
          <span className="term-label text-ink">{t('Step {n} of {total}', { n: position, total })}</span>
          <button
            type="button"
            onClick={() => onClose('skipped')}
            className="p-1.5 text-ink hover:bg-priority-hover focus-ring"
            aria-label={t('Skip tour')}
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Keyed by step, so the words fade in from the side the tour is moving towards. */}
        <div
          key={index}
          aria-live="polite"
          className={clsx('flex-1 min-h-0 overflow-y-auto p-4 space-y-3', direction === 'next' ? 'tour-text-next' : 'tour-text-back')}
        >
          <div className="space-y-1">
            <h2 id="tour-step-title" className="font-display text-lg font-bold leading-tight text-text-primary">
              {t(step.title)}
            </h2>
            {step.menu && (
              <p className="term-label text-text-muted">
                {t(step.shortcut ? 'Button on your Overview page' : 'In the menu')}: <span className="text-text-primary">{t(step.menu)}</span>
              </p>
            )}
          </div>
          <p id="tour-step-body" className="text-sm text-text-primary leading-relaxed">
            {t(step.body)}
          </p>
          {step.sketch && <LeadSketch />}
          {step.points.length > 0 && (
            <ul className="space-y-1.5">
              {step.points.map((point) => (
                <li key={point} className="flex items-start gap-2 text-sm text-text-secondary leading-snug">
                  <Check className="w-3.5 h-3.5 mt-0.5 shrink-0 text-success" aria-hidden />
                  {t(point)}
                </li>
              ))}
            </ul>
          )}
          {step.why && (
            <p className="flex items-start gap-2 text-sm font-semibold text-text-primary bg-brand-tint border border-ink/20 px-2.5 py-1.5">
              <TrendingUp className="w-4 h-4 mt-0.5 shrink-0" aria-hidden />
              {t(step.why)}
            </p>
          )}
          {last && (
            <div className="flex flex-col gap-2 pt-1">
              <Button autoFocus onClick={() => onClose('finished', tour.primary.path)} rightIcon={<ArrowRight className="w-4 h-4" />}>
                {t(tour.primary.label)}
              </Button>
              <Button variant="outline" onClick={() => onClose('finished', tour.secondary.path)}>
                {t(tour.secondary.label)}
              </Button>
            </div>
          )}
        </div>

        <div className="px-4 pb-3">
          <MiniStrip stages={tour.stages} current={step.stage} />
        </div>

        <div className="flex items-center justify-between gap-2 px-4 py-3 border-t-[1.5px] border-ink bg-surface-dim">
          <Button variant="ghost" size="sm" onClick={() => onClose(last ? 'finished' : 'skipped')}>
            {last ? t('Close') : t('Skip')}
          </Button>
          <div className="flex gap-2">
            {index > 0 && (
              <Button variant="outline" size="sm" onClick={back}>
                {t('Back')}
              </Button>
            )}
            {/* Keyed by step so focus moves to it each time, for keyboard and screen reader users. */}
            {!last && (
              <Button key={index} size="sm" autoFocus onClick={next} rightIcon={<ArrowRight className="w-3.5 h-3.5" />}>
                {t('Next')}
              </Button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

// ── Pointing at one thing ──

/** One thing to light up, with what to say about it. The words arrive already in the person's language. */
export interface Pointer {
  target: string;
  title: string;
  body?: string;
  /** What asked for it, shown on the card's top bar: "Ask KHOJ", "Do this next". */
  label: string;
}

/**
 * Lights up a single button or menu item, like one step of the tour, with "Open it"
 * to press it for them. Used by Ask KHOJ's "Show me" and the dashboard's "Do this
 * next". If the page has not drawn the item yet, the card waits in the middle and
 * glides over once it appears.
 */
export const PointerSpotlight: React.FC<{ pointer: Pointer; onClose: () => void }> = ({ pointer, onClose }) => {
  const { t } = useI18n();
  const cardRef = useRef<HTMLDivElement>(null);
  const place = useSpotlight(pointer.target, cardRef, pointer);
  const lit = !!place?.frame.lit;

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  const open = () => {
    // Found before closing: closing may take the phone's menu drawer, and the item, away.
    const el = visibleTarget(pointer.target);
    onClose();
    el?.click();
  };
  const c = place?.card;

  return (
    <div className="tour-fade-in fixed inset-0 z-[70]">
      <SpotFrame place={place} />
      <div
        ref={cardRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="pointer-title"
        className="tour-glide fixed left-0 top-0 flex flex-col max-h-[60vh] sm:max-h-[calc(100vh-2rem)] bg-surface border-[1.5px] border-ink shadow-elevated"
        style={{
          transform: `translate(${c?.x ?? 0}px, ${c?.y ?? 0}px)`,
          width: c?.w ?? CARD_WIDTH,
          visibility: place ? 'visible' : 'hidden'
        }}
      >
        <div className="flex items-center justify-between gap-2 pl-4 pr-2 py-1.5 border-b-[1.5px] border-ink bg-priority">
          <span className="term-label text-ink">{pointer.label}</span>
          <button type="button" onClick={onClose} className="p-1.5 text-ink hover:bg-priority-hover focus-ring" aria-label={t('Close')}>
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="tour-text-next flex-1 min-h-0 overflow-y-auto p-4 space-y-2" aria-live="polite">
          <h2 id="pointer-title" className="font-display text-lg font-bold leading-tight text-text-primary">
            {pointer.title}
          </h2>
          {pointer.body && <p className="text-sm text-text-primary leading-relaxed">{pointer.body}</p>}
          {!lit && <p className="text-xs text-text-muted">{t('Opening the page…')}</p>}
        </div>
        <div className="flex items-center justify-between gap-2 px-4 py-3 border-t-[1.5px] border-ink bg-surface-dim">
          <Button variant="ghost" size="sm" onClick={onClose}>
            {t('Got it')}
          </Button>
          {lit && (
            <Button size="sm" autoFocus onClick={open} rightIcon={<ArrowRight className="w-3.5 h-3.5" />}>
              {t('Open it')}
            </Button>
          )}
        </div>
      </div>
    </div>
  );
};
