import React from 'react';
import { ShieldAlert } from 'lucide-react';

export interface DemoBadgeProps {
  label?: string;
  tooltipText?: string;
}

export const DemoBadge: React.FC<DemoBadgeProps> = ({
  label = "Demo Data",
  tooltipText = "Synthetic benchmark record generated for Futurrizon hackathon demonstration. Not live platform data."
}) => {
  return (
    <span
      className="inline-flex items-center gap-1 px-2 py-0.5 text-[11px] font-medium text-text-secondary bg-canvas border border-border-hairline rounded-ctrl cursor-help select-none"
      title={tooltipText}
    >
      <ShieldAlert className="w-3 h-3 text-text-muted" />
      <span className="num-mono tracking-tight">{label}</span>
    </span>
  );
};
