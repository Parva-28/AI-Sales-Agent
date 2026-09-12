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
        'bg-surface border border-border-hairline rounded-3xl transition-all duration-150',
        elevated ? 'shadow-elevated' : 'shadow-card',
        paddings[padding],
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
};
