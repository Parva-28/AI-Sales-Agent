import React from 'react';
import { ShieldAlert } from 'lucide-react';
import { Badge } from './Badge';

export interface DemoBadgeProps {
  label?: string;
  tooltipText?: string;
}

export const DemoBadge: React.FC<DemoBadgeProps> = ({
  label = "Demo Data",
  tooltipText = "Synthetic benchmark record generated for Futurrizon hackathon demonstration. Not live platform data."
}) => {
  return (
    <Badge variant="muted" size="sm"
      icon={<ShieldAlert className="w-3 h-3" />}
      className="cursor-help select-none"
      title={tooltipText}
    >
      <span className="num-mono tracking-tight">{label}</span>
    </Badge>
  );
};
