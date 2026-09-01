import React, { useState } from 'react';
import { AlertTriangle, CheckCircle2 } from 'lucide-react';
import { Button } from '../ui/Button';

export interface DuplicateWarningBannerProps {
  originalLeadName: string;
  originalLeadId: string;
  onConfirmDistinct: () => void;
}

export const DuplicateWarningBanner: React.FC<DuplicateWarningBannerProps> = ({
  originalLeadName,
  originalLeadId,
  onConfirmDistinct
}) => {
  const [loading, setLoading] = useState(false);

  const handleConfirm = async () => {
    setLoading(true);
    await onConfirmDistinct();
    setLoading(false);
  };

  return (
    <div className="p-4 bg-warning-tint border border-warning/30 rounded-card flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-warning">
      <div className="flex items-start gap-3">
        <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5" />
        <div>
          <h4 className="text-xs font-semibold text-text-primary">
            Potential Duplicate Lead Detected
          </h4>
          <p className="text-xs text-text-secondary mt-0.5">
            This prospect matches an existing lead record: <span className="font-medium text-text-primary">{originalLeadName}</span> (<span className="num-mono">ID: {originalLeadId}</span>). Outreach actions are locked until explicit review.
          </p>
        </div>
      </div>

      <div className="flex items-center gap-2 shrink-0 w-full sm:w-auto">
        <Button
          variant="outline"
          size="sm"
          isLoading={loading}
          onClick={handleConfirm}
          className="w-full sm:w-auto text-xs bg-surface border-warning/40 text-text-primary hover:bg-warning-tint"
          leftIcon={<CheckCircle2 className="w-3.5 h-3.5 text-success" />}
        >
          Confirm as Distinct Lead
        </Button>
      </div>
    </div>
  );
};
