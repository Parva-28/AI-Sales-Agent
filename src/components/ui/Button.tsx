import React from 'react';
import { clsx } from 'clsx';
import { Loader2 } from 'lucide-react';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'brand' | 'secondary' | 'outline' | 'ghost' | 'danger' | 'evidence';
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
  const baseStyle =
    'inline-flex items-center justify-center font-semibold rounded-xl transition-all duration-150 focus-ring cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed disabled:pointer-events-none active:scale-[0.99]';

  const sizes = {
    sm: 'px-3 py-1.5 text-xs gap-1.5 h-8',
    md: 'px-4 py-2 text-sm gap-2 h-9.5',
    lg: 'px-5 py-2.5 text-base gap-2.5 h-11'
  };

  const variants = {
    brand: 'bg-brand text-slate-950 hover:bg-brand-hover active:bg-brand-hover font-bold shadow-xs',
    secondary: 'bg-accent text-white hover:bg-accent-hover active:bg-accent-hover font-semibold shadow-xs',
    outline: 'bg-surface text-slate-800 border border-border-hairline hover:bg-slate-50/80 hover:border-slate-300/80 shadow-xs',
    ghost: 'bg-transparent text-text-secondary hover:bg-slate-100 hover:text-text-primary',
    danger: 'bg-coral text-white hover:bg-coral-hover font-semibold shadow-xs',
    evidence: 'bg-evidence text-white hover:bg-evidence-hover font-semibold shadow-xs'
  };

  return (
    <button
      className={clsx(baseStyle, sizes[size], variants[variant], className)}
      disabled={disabled || isLoading}
      {...props}
    >
      {isLoading ? (
        <Loader2 className="w-4 h-4 animate-spin shrink-0" />
      ) : leftIcon ? (
        <span className="shrink-0">{leftIcon}</span>
      ) : null}
      <span>{children}</span>
      {!isLoading && rightIcon ? <span className="shrink-0">{rightIcon}</span> : null}
    </button>
  );
};
