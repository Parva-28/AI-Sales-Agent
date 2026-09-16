import React from 'react';
import { clsx } from 'clsx';

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: 'brand' | 'accent' | 'evidence' | 'success' | 'warning' | 'danger' | 'muted' | 'outline';
  size?: 'sm' | 'md';
  icon?: React.ReactNode;
}

/**
 * Pill chips are the one deliberate counter-rhythm to the sharp containers:
 * fully capped, monospaced, uppercase, always fenced by a black stroke.
 */
export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = 'brand',
  size = 'md',
  icon,
  className,
  ...props
}) => {
  const baseStyle =
    'inline-flex items-center font-mono font-semibold uppercase tracking-term rounded-full shrink-0 border border-ink';

  const sizes = {
    sm: 'px-2 py-0.5 text-[9px] gap-1 leading-none',
    md: 'px-2.5 py-1 text-[10px] gap-1.5 leading-none'
  };

  const variants = {
    brand: 'bg-brand text-ink',
    accent: 'bg-accent text-white',
    evidence: 'bg-evidence-tint text-ink',
    success: 'bg-brand-tint text-success',
    warning: 'bg-warning-tint text-warning',
    danger: 'bg-coral text-white',
    muted: 'bg-surface-dim text-ink',
    outline: 'bg-transparent text-text-secondary'
  };

  return (
    <span className={clsx(baseStyle, sizes[size], variants[variant], className)} {...props}>
      {icon && <span className="shrink-0">{icon}</span>}
      {children}
    </span>
  );
};
