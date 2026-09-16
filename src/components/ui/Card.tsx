import React from 'react';
import { clsx } from 'clsx';

export interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  elevated?: boolean;
  padding?: 'none' | 'sm' | 'md' | 'lg';
}

/** A raw boxed compartment: solid black stroke, zero radius, no ambient blur. */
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
    md: 'p-4 sm:p-5',
    lg: 'p-5 sm:p-7'
  };

  return (
    <div
      className={clsx(
        'bg-surface border-[1.5px] border-ink transition-colors duration-100',
        elevated && 'shadow-elevated',
        paddings[padding],
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
};
