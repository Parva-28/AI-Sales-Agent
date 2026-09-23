import React from 'react';
import { clsx } from 'clsx';

const LOOP = '/agent/khoj-agent.webp';
const STILL = '/agent/khoj-agent-still.png';

/**
 * Rizzon, the agent mark, as a looping sprite.
 *
 * The sprite is opaque and cropped so the disc fills its box exactly; the round
 * edge comes from `rounded-full` here, which stays crisp at any size. Half the
 * disc is ink, so pass `onDark` on ink surfaces to keep that half readable.
 */
export const AgentAvatar: React.FC<{
  /** Box size. Always square — pass a matching w-/h- pair. */
  className?: string;
  /** Hairline ring so the ink half reads against an ink background. */
  onDark?: boolean;
  /** Hold the first frame. Use where motion would imply activity that isn't happening. */
  still?: boolean;
  /** Accessible name. Omitted, the mark is decorative and hidden from screen readers. */
  label?: string;
}> = ({ className, onDark, still, label }) => {
  const shared = clsx(
    'block w-full h-full rounded-full object-cover select-none',
    !still && 'khoj-agent'
  );
  return (
    <span
      className={clsx(
        'relative inline-block shrink-0 rounded-full',
        onDark && 'ring-[1.5px] ring-surface-dim',
        className
      )}
      role={label ? 'img' : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
    >
      {still ? (
        <img src={STILL} alt="" className={shared} draggable={false} />
      ) : (
        <picture>
          {/* Readers who ask for less motion get the frozen frame, not a paused loop. */}
          <source media="(prefers-reduced-motion: reduce)" srcSet={STILL} />
          <img src={LOOP} alt="" className={shared} draggable={false} />
        </picture>
      )}
    </span>
  );
};
