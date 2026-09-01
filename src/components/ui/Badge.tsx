import React from 'react';
import { clsx } from 'clsx';

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: 'brand' | 'evidence' | 'success' | 'warning' | 'danger' | 'muted' | 'outline';
  size?: 'sm' | 'md';
  icon?: React.ReactNode;
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = 'brand',
  size = 'md',
  icon,
  className,
  ...props
}) => {
  const baseStyle = 'inline-flex items-center font-medium rounded-ctrl shrink-0 transition-colors';

  const sizes = {
    sm: 'px-2 py-0.5 text-[11px] gap-1 leading-none',
    md: 'px-2.5 py-1 text-xs gap-1.5 leading-none'
  };

  const variants = {
    brand: 'bg-brand-tint text-brand border border-brand/20',
    evidence: 'bg-evidence-tint text-evidence border border-evidence/25 font-medium',
    success: 'bg-success-tint text-success border border-success/20',
    warning: 'bg-warning-tint text-warning border border-warning/25',
    danger: 'bg-danger-tint text-danger border border-danger/20',
    muted: 'bg-canvas text-text-secondary border border-border-hairline',
    outline: 'bg-transparent text-text-secondary border border-border-hairline'
  };

  return (
    <span className={clsx(baseStyle, sizes[size], variants[variant], className)} {...props}>
      {icon && <span className="shrink-0">{icon}</span>}
      {children}
    </span>
  );
};
