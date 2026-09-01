import React from 'react';
import { ExternalLink, UserSearch, AlertCircle, MessageSquare } from 'lucide-react';
import { Button } from '../ui/Button';

export interface MissingContactFallbackProps {
  sourcePlatform: string;
  sourceUrl: string;
  onAddToQueue?: () => void;
}

export const MissingContactFallback: React.FC<MissingContactFallbackProps> = ({
  sourcePlatform,
  sourceUrl,
  onAddToQueue
}) => {
  return (
    <div className="p-4 bg-canvas border border-border-hairline rounded-card space-y-3">
      <div className="flex items-start gap-2.5">
        <AlertCircle className="w-4 h-4 text-warning shrink-0 mt-0.5" />
        <div>
          <h4 className="text-xs font-semibold text-text-primary">
            Direct Phone Number Unavailable
          </h4>
          <p className="text-xs text-text-secondary mt-0.5">
            Contact information depends on public availability. You can engage the decision-maker directly via the original requirement source platform.
          </p>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2 pt-1">
        <a
          href={sourceUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-surface text-brand border border-brand/20 rounded-ctrl hover:bg-brand-tint transition-colors focus-ring"
        >
          <MessageSquare className="w-3.5 h-3.5" />
          <span>Connect via {sourcePlatform}</span>
          <ExternalLink className="w-3 h-3 text-text-muted" />
        </a>

        {onAddToQueue && (
          <Button
            variant="outline"
            size="sm"
            onClick={onAddToQueue}
            leftIcon={<UserSearch className="w-3.5 h-3.5 text-text-secondary" />}
            className="text-xs"
          >
            Add to Manual Research Queue
          </Button>
        )}
      </div>
    </div>
  );
};
