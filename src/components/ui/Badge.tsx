import React from 'react';
import { clsx } from 'clsx';

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: 'brand' | 'accent' | 'evidence' | 'success' | 'warning' | 'danger' | 'muted' | 'outline';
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
  const baseStyle = 'inline-flex items-center font-semibold rounded-full shrink-0 transition-colors';

  const sizes = {
    sm: 'px-2 py-0.5 text-[10px] gap-1 leading-none',
    md: 'px-2.5 py-1 text-xs gap-1.5 leading-none'
  };

  const variants = {
    brand: 'bg-[#CEF500]/25 text-[#4E6300] border border-[#CEF500]/40 font-bold',
    accent: 'bg-accent-tint text-accent border border-purple-200/60 font-semibold',
    evidence: 'bg-evidence-tint text-[#0891B2] border border-cyan-200/60 font-semibold',
    success: 'bg-success-tint text-emerald-700 border border-emerald-200/60 font-semibold',
    warning: 'bg-warning-tint text-amber-700 border border-amber-200/60 font-semibold',
    danger: 'bg-coral-tint text-rose-700 border border-rose-200/60 font-semibold',
    muted: 'bg-slate-100 text-slate-700 border border-slate-200/60 font-medium',
    outline: 'bg-transparent text-slate-600 border border-border-hairline font-medium'
  };

  return (
    <span className={clsx(baseStyle, sizes[size], variants[variant], className)} {...props}>
      {icon && <span className="shrink-0">{icon}</span>}
      {children}
    </span>
  );
};
