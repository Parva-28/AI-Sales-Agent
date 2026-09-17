import React, { useEffect, useState } from 'react';
import { clsx } from 'clsx';

export interface ScoreRingProps {
  score: number; // 0-100
  label?: string;
  size?: 'sm' | 'md' | 'lg' | 'hero';
  animate?: boolean;
  color?: string;
  subtitle?: string;
}

export const ScoreRing: React.FC<ScoreRingProps> = ({
  score,
  label,
  size = 'md',
  animate = true,
  color,
  subtitle
}) => {
  // Keep the score thresholds; use readable strokes from the shared palette.
  const defaultRingColor = score >= 80 ? 'var(--color-success)' : score >= 60 ? 'var(--color-accent)' : score >= 40 ? 'var(--color-ink)' : 'var(--color-danger)';
  const effectiveColor = color || defaultRingColor;
  const [currentScore, setCurrentScore] = useState(animate ? 0 : score);

  useEffect(() => {
    if (!animate) {
      setCurrentScore(score);
      return;
    }

    const duration = 750; // ms
    const steps = 30;
    const stepTime = duration / steps;
    let step = 0;

    const timer = setInterval(() => {
      step++;
      const progress = step / steps;
      const eased = 1 - (1 - progress) * (1 - progress);
      setCurrentScore(Math.round(eased * score));

      if (step >= steps) {
        clearInterval(timer);
        setCurrentScore(score);
      }
    }, stepTime);

    return () => clearInterval(timer);
  }, [score, animate]);

  const config = {
    sm: { radius: 20, stroke: 5, svgSize: 48, fontSize: 'text-xs', labelSize: 'text-[10px]' },
    md: { radius: 32, stroke: 7, svgSize: 76, fontSize: 'text-lg', labelSize: 'text-xs' },
    lg: { radius: 46, stroke: 9, svgSize: 104, fontSize: 'text-2xl', labelSize: 'text-xs' },
    hero: { radius: 60, stroke: 11, svgSize: 136, fontSize: 'text-3xl', labelSize: 'text-sm' }
  }[size];

  const circumference = 2 * Math.PI * config.radius;
  const offset = circumference - (currentScore / 100) * circumference;

  return (
    <div className="inline-flex flex-col items-center justify-center text-center">
      <div className="relative inline-flex items-center justify-center">
        <svg width={config.svgSize} height={config.svgSize} className="transform -rotate-90">
          <circle
            cx={config.svgSize / 2}
            cy={config.svgSize / 2}
            r={config.radius}
            stroke="var(--color-surface-dim)"
            strokeWidth={config.stroke}
            fill="transparent"
          />
          <circle
            cx={config.svgSize / 2}
            cy={config.svgSize / 2}
            r={config.radius}
            stroke={effectiveColor}
            strokeWidth={config.stroke}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            strokeLinecap="butt"
            fill="transparent"
            className="transition-all duration-300 ease-out"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className={clsx('num-mono font-bold tracking-tight text-text-primary', config.fontSize)}>{currentScore}</span>
          <span className="term-label text-text-muted -mt-0.5">/100</span>
        </div>
      </div>
      {label && <span className={clsx('term-label text-text-primary mt-1.5', config.labelSize)}>{label}</span>}
      {subtitle && <span className="text-[11px] text-text-secondary mt-0.5">{subtitle}</span>}
    </div>
  );
};
