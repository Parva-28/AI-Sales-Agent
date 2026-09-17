import React from 'react';
import { clsx } from 'clsx';
import { Loader2 } from 'lucide-react';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'brand' | 'secondary' | 'outline' | 'ghost' | 'danger' | 'evidence' | 'schedule' | 'upgrade';
  size?: 'sm' | 'md' | 'lg';
  isLoading?: boolean;
  leftIcon?: React.ReactNode;
  rightIcon?: React.ReactNode;
}

export const Button: React.FC<ButtonProps> = ({
  children,
  variant = 'brand',
  size = 'md',
  isLoading = false,
  leftIcon,
  rightIcon,
  className,
  disabled,
  ...props
}) => {
  // Tactile mechanics: a hard offset block that depresses into the surface on press.
  const baseStyle =
    'inline-flex items-center justify-center font-mono font-bold uppercase tracking-term border-[1.5px] border-ink ' +
    'transition-[transform,box-shadow,background-color] duration-100 focus-ring cursor-pointer press ' +
    'disabled:opacity-50 disabled:bg-surface-dim disabled:text-ink disabled:cursor-not-allowed disabled:pointer-events-none';

  const sizes = {
    sm: 'px-2.5 py-1.5 text-[10px] gap-1.5 h-8',
    md: 'px-4 py-2 text-[11px] gap-2 h-9.5',
    lg: 'px-5 py-2.5 text-xs gap-2.5 h-11'
  };

  const variants = {
    brand: 'bg-brand text-ink hover:bg-brand-hover shadow-xs',
    secondary: 'bg-accent text-white hover:bg-accent-hover shadow-xs',
    outline: 'bg-surface text-ink hover:bg-surface-dim shadow-xs',
    ghost: 'bg-transparent text-text-secondary border-transparent hover:bg-surface-dim hover:text-ink shadow-none',
    danger: 'bg-coral text-ink hover:bg-danger hover:text-white shadow-xs',
    evidence: 'bg-evidence text-white hover:bg-evidence-hover shadow-xs',
    schedule: 'bg-schedule text-ink hover:bg-schedule-hover shadow-xs',
    upgrade: 'bg-priority text-ink hover:bg-priority-hover shadow-xs'
  };

  return (
    <button
      className={clsx(baseStyle, sizes[size], variants[variant], className)}
      disabled={disabled || isLoading}
      {...props}
    >
      {isLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : leftIcon}
      {children}
      {rightIcon}
    </button>
  );
};
