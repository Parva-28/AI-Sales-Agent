import React from 'react';
import { Info } from 'lucide-react';
import { Badge } from '../ui/Badge';

export interface TopBannerProps {
  type: 'preview' | 'roadmap';
  moduleName: string;
}

export const TopBanner: React.FC<TopBannerProps> = ({ type, moduleName }) => {
  const isPreview = type === 'preview';

  return (
    <div className="bg-brand-tint/60 border-b border-brand/15 px-6 py-2 flex items-center justify-between text-xs text-text-primary">
      <div className="flex items-center gap-2.5">
        <Badge variant={isPreview ? 'evidence' : 'muted'} size="sm">
          {isPreview ? 'Preview Module' : 'Roadmap Module'}
        </Badge>
        <span className="font-medium text-text-secondary">
          {isPreview
            ? `${moduleName} is visually complete for demonstration. Real-time write actions connect after shortlisting.`
            : `${moduleName} represents planned production enterprise capabilities. See the Roadmap tab for timelines.`}
        </span>
      </div>
      <div className="flex items-center gap-1.5 text-text-muted text-[11px]">
        <Info className="w-3.5 h-3.5" />
        <span>Honest Hackathon Coverage</span>
      </div>
    </div>
  );
};
