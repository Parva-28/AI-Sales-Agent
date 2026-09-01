import React from 'react';
import { clsx } from 'clsx';

export interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  elevated?: boolean;
  padding?: 'none' | 'sm' | 'md' | 'lg';
}

export const Card: React.FC<CardProps> = ({
  children,
  elevated = false,
  padding = 'md',
  className,
  ...props
}) => {
  const paddings = {
    none: 'p-0',
    sm: 'p-3 sm:p-4',
    md: 'p-5 sm:p-6',
    lg: 'p-6 sm:p-8'
  };

  return (
    <div
      className={clsx(
        'bg-surface border border-border-hairline rounded-card transition-all duration-150',
        elevated ? 'shadow-elevated border-border-hairline/80' : 'shadow-none',
        paddings[padding],
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
};
