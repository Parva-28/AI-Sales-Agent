import React, { useEffect, useRef, useState } from 'react';
import { clsx } from 'clsx';

const CLIP = '/agent/call-waveform.mp4';
const STILL = '/agent/call-waveform-still.png';

// The meter's axis sits at 48% of the clip's height, not dead centre, so the
// waves have to swell from there or the whole thing drifts as it scales.
const AXIS = '48%';
// Resting flat, full amplitude at peak: scaling down from 1 means loud audio
// never overflows the box, so nothing has to be clipped.
const MIN_SCALE = 0.42;
const MIN_RATE = 0.6;
const MAX_RATE = 1.55;

const useReducedMotion = () => {
  const [reduced, setReduced] = useState(
    () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches
  );
  useEffect(() => {
    if (typeof matchMedia !== 'function') return;
    const q = matchMedia('(prefers-reduced-motion: reduce)');
    const on = () => setReduced(q.matches);
    q.addEventListener('change', on);
    return () => q.removeEventListener('change', on);
  }, []);
  return reduced;
};

/**
 * Live-call waveform.
 *
 * The clip is flattened onto `bg-surface`, so it sits flush inside a Card and
 * nowhere else — not on canvas, not on ink. Render it only while a call is
 * genuinely connected: it depicts audio moving, and nothing else in the UI
 * should imply a conversation that isn't happening.
 *
 * With `getLevel` the waves track real audio — they flatten in silence and
 * swell and quicken as someone speaks. Without it the clip just loops.
 */
export const CallWaveform: React.FC<{
  className?: string;
  label?: string;
  /** Live signal level 0..1, polled once per frame; null when nothing is measurable. */
  getLevel?: () => number | null;
}> = ({ className, label = 'Call in progress', getLevel }) => {
  const reduced = useReducedMotion();
  const video = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    if (!getLevel || reduced) return;
    let raf = 0;
    let scale = MIN_SCALE;
    let rate = MIN_RATE;
    const tick = () => {
      const level = getLevel();
      // No measurable signal (the browser speech fallbacks expose none), so play
      // the loop as authored instead of inventing amplitude for it.
      const toScale = level === null ? 1 : MIN_SCALE + (1 - MIN_SCALE) * Math.min(1, Math.max(0, level));
      const toRate = level === null ? 1 : MIN_RATE + (MAX_RATE - MIN_RATE) * Math.min(1, Math.max(0, level));
      // Fast attack, slow release: the waves jump on a syllable and settle gently.
      scale += (toScale - scale) * (toScale > scale ? 0.4 : 0.08);
      rate += (toRate - rate) * 0.15;
      const el = video.current;
      if (el) {
        el.style.transform = `scaleY(${scale.toFixed(3)})`;
        // playbackRate is comparatively expensive, so only nudge it when it matters.
        if (Math.abs(el.playbackRate - rate) > 0.03) el.playbackRate = rate;
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [getLevel, reduced]);

  return (
    <div className={clsx('w-full max-w-[440px] mx-auto', className)} role="img" aria-label={label}>
      {reduced ? (
        <img src={STILL} alt="" className="block w-full" draggable={false} />
      ) : (
        <video
          ref={video}
          src={CLIP}
          poster={STILL}
          autoPlay
          loop
          muted
          playsInline
          disablePictureInPicture
          className="block w-full"
          style={getLevel ? { transformOrigin: `center ${AXIS}`, transform: `scaleY(${MIN_SCALE})` } : undefined}
        />
      )}
    </div>
  );
};
