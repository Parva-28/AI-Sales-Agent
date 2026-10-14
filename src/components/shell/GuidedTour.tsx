/**
 * A guided tour for someone opening the app for the first time.
 *
 * On a first visit a small dialog asks whether they would like a tour. If they do,
 * the whole screen dims and only one menu item stays lit, at its normal brightness,
 * with a card beside it saying in plain words what that page is for. Four steps,
 * each with Skip, Back and Next. The tour only explains: clicks on the dimmed page
 * are held back, so nothing changes while it runs. It can be replayed any time from
 * the help button in the top bar.
 *
 * A step points at an element by its `data-tour` attribute (AppLayout puts one on
 * every menu item), so the tour follows the menu wherever it is drawn: the sidebar
 * on a desktop, the slide-out drawer on a phone.
 */
import React, { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { clsx } from 'clsx';
import { Compass, X } from 'lucide-react';
import { Button } from '../ui/Button';
import { useI18n } from '../../lib/i18n';
import type { TourStep } from '../../lib/tour';

// ── The first-visit question ──

export const TourWelcome: React.FC<{ onStart: () => void; onDecline: () => void }> = ({ onStart, onDecline }) => {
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
      <div className="absolute inset-0 bg-ink/60" aria-hidden />
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="tour-welcome-title"
        className="relative w-full max-w-md bg-surface border-[1.5px] border-ink shadow-elevated"
      >
        <div className="flex items-center gap-2 px-5 py-2.5 border-b-[1.5px] border-ink bg-priority">
          <Compass className="w-4 h-4 text-ink" aria-hidden />
          <span className="term-label text-ink">{t('Guided tour')}</span>
        </div>
        <div className="p-5 space-y-3">
          <h2 id="tour-welcome-title" className="font-display text-xl font-bold text-text-primary">
            {t('New here? Take a quick tour')}
          </h2>
          <p className="text-sm text-text-secondary leading-relaxed">
            {t('In four short steps we show you where to find buyers, how to check them, and how your AI agent talks to them. It takes about a minute.')}
          </p>
          <p className="text-xs text-text-muted">{t('You can replay it any time from the Website walkthrough button at the top.')}</p>
        </div>
        <div className="flex flex-col-reverse sm:flex-row sm:justify-end gap-2 px-5 py-3 border-t-[1.5px] border-ink bg-surface-dim">
          <Button variant="ghost" onClick={onDecline}>
            {t('No thanks')}
          </Button>
          <Button autoFocus onClick={onStart}>
            {t('Show me around')}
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
const CARD_WIDTH = 340;
const PHONE = 640; // below this the card sits along the bottom of the screen

/** The element a step points at, ignoring copies that are not on screen (the desktop sidebar on a phone). */
function visibleTarget(name: string): HTMLElement | null {
  const all = Array.from(document.querySelectorAll<HTMLElement>(`[data-tour="${name}"]`));
  return all.find((el) => el.getClientRects().length > 0) ?? null;
}

export const TourSpotlight: React.FC<{ steps: TourStep[]; onClose: (outcome: 'finished' | 'skipped') => void }> = ({
  steps,
  onClose
}) => {
  const { t } = useI18n();
  const [index, setIndex] = useState(0);
  const [rect, setRect] = useState<DOMRect | null>(null);
  const [cardStyle, setCardStyle] = useState<React.CSSProperties>({ visibility: 'hidden' });
  const cardRef = useRef<HTMLDivElement>(null);
  const step = steps[index];
  const last = index === steps.length - 1;

  const next = useCallback(() => (last ? onClose('finished') : setIndex((i) => i + 1)), [last, onClose]);
  const back = useCallback(() => setIndex((i) => Math.max(0, i - 1)), []);

  // Bring the item into view and measure it, then again whenever the page moves under it.
  useEffect(() => {
    visibleTarget(step.target)?.scrollIntoView({ block: 'nearest' });
    const measure = () => setRect(visibleTarget(step.target)?.getBoundingClientRect() ?? null);
    let frame = requestAnimationFrame(measure);
    const onMove = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(measure);
    };
    window.addEventListener('resize', onMove);
    window.addEventListener('scroll', onMove, true);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener('resize', onMove);
      window.removeEventListener('scroll', onMove, true);
    };
  }, [step.target]);

  // Place the card beside the lit item, or along the bottom of a phone screen.
  useLayoutEffect(() => {
    const card = cardRef.current;
    if (!card) return;
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const height = card.offsetHeight;
    const width = Math.min(CARD_WIDTH, vw - EDGE * 2);
    if (vw < PHONE) {
      // Under the lit item would cover it when it sits low on the screen, so go on top then.
      const low = !!rect && rect.bottom + PAD > vh - height - EDGE * 2;
      setCardStyle(low ? { left: EDGE, right: EDGE, top: EDGE } : { left: EDGE, right: EDGE, bottom: EDGE });
    } else if (!rect) {
      setCardStyle({ left: (vw - width) / 2, top: Math.max(EDGE, (vh - height) / 2), width });
    } else {
      const top = Math.min(Math.max(rect.top - PAD, EDGE), vh - height - EDGE);
      const besideFits = rect.right + PAD + GAP + width + EDGE <= vw;
      setCardStyle(
        besideFits
          ? { left: rect.right + PAD + GAP, top, width }
          : {
              left: Math.max(EDGE, Math.min(rect.left, vw - width - EDGE)),
              top: Math.min(rect.bottom + PAD + GAP, vh - height - EDGE),
              width
            }
      );
    }
  }, [rect, index]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose('skipped');
      else if (e.key === 'ArrowRight') next();
      else if (e.key === 'ArrowLeft') back();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [next, back, onClose]);

  return (
    <div className="fixed inset-0 z-[70]">
      {/* Holds back clicks on the dimmed page: the tour explains, it does not navigate. */}
      <div className="absolute inset-0" onClick={(e) => e.stopPropagation()} aria-hidden />
      {rect ? (
        <div
          aria-hidden
          className="fixed border-2 border-priority pointer-events-none transition-all duration-200 ease-out"
          style={{
            left: rect.left - PAD,
            top: rect.top - PAD,
            width: rect.width + PAD * 2,
            height: rect.height + PAD * 2,
            // Everything outside the frame is dimmed; the item inside keeps its own colours.
            boxShadow: '0 0 0 9999px rgba(23, 23, 23, 0.72)'
          }}
        />
      ) : (
        <div aria-hidden className="absolute inset-0 bg-ink/70" />
      )}
      <div
        ref={cardRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="tour-step-title"
        aria-describedby="tour-step-body"
        className="fixed bg-surface border-[1.5px] border-ink shadow-elevated"
        style={cardStyle}
      >
        <div className="flex items-center justify-between gap-2 pl-4 pr-2 py-1.5 border-b-[1.5px] border-ink bg-priority">
          <span className="term-label text-ink">{t('Step {n} of {total}', { n: index + 1, total: steps.length })}</span>
          <button
            type="button"
            onClick={() => onClose('skipped')}
            className="p-1.5 text-ink hover:bg-priority-hover focus-ring"
            aria-label={t('Skip tour')}
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="p-4 space-y-2">
          <h2 id="tour-step-title" className="font-display text-lg font-bold leading-tight text-text-primary">
            {t(step.title)}
          </h2>
          <p id="tour-step-body" className="text-sm text-text-secondary leading-relaxed">
            {t(step.body)}
          </p>
          <div className="flex gap-1.5 pt-1" aria-hidden>
            {steps.map((s, i) => (
              <span key={s.target} className={clsx('h-1.5 flex-1 border border-ink', i <= index ? 'bg-brand' : 'bg-surface')} />
            ))}
          </div>
        </div>
        <div className="flex items-center justify-between gap-2 px-4 py-3 border-t-[1.5px] border-ink bg-surface-dim">
          <Button variant="ghost" size="sm" onClick={() => onClose('skipped')}>
            {t('Skip')}
          </Button>
          <div className="flex gap-2">
            {index > 0 && (
              <Button variant="outline" size="sm" onClick={back}>
                {t('Back')}
              </Button>
            )}
            {/* Keyed by step so focus moves to it each time, for keyboard and screen reader users. */}
            <Button key={index} size="sm" autoFocus onClick={next}>
              {last ? t('Finish') : t('Next')}
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
};
