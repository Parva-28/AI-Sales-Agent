import React from 'react';
import { Card } from '../ui/Card';
import { Badge } from '../ui/Badge';
import type { OrgBilling } from '../../types';
import { CreditCard } from 'lucide-react';

export interface OrgBillingCardProps {
  billing: OrgBilling;
}

export const OrgBillingCard: React.FC<OrgBillingCardProps> = ({ billing }) => {
  const seatsPct = Math.round((billing.seatsUsed / billing.seatsTotal) * 100);
  const minutesPct = Math.round((billing.voiceMinutesUsed / billing.voiceMinutesPool) * 100);

  return (
    <Card padding="md" className="space-y-4">
      <div className="flex items-center justify-between border-b border-border-hairline pb-2.5">
        <h3 className="text-xs font-semibold text-text-primary uppercase tracking-wider flex items-center gap-1.5">
          <CreditCard className="w-3.5 h-3.5 text-brand" />
          Org Subscription
        </h3>
        <Badge variant="brand" size="sm">{billing.planTier}</Badge>
      </div>

      <div className="space-y-3 text-xs">
        <div className="space-y-1">
          <div className="flex items-center justify-between">
            <span className="text-text-secondary">Seats Used</span>
            <span className="num-mono font-semibold text-text-primary">{billing.seatsUsed} / {billing.seatsTotal}</span>
          </div>
          <div className="w-full bg-canvas h-1.5 rounded-full overflow-hidden">
            <div className="bg-brand h-full rounded-full" style={{ width: `${seatsPct}%` }} />
          </div>
        </div>

        <div className="space-y-1">
          <div className="flex items-center justify-between">
            <span className="text-text-secondary">Voice Minutes Pool</span>
            <span className="num-mono font-semibold text-text-primary">{billing.voiceMinutesUsed} / {billing.voiceMinutesPool}</span>
          </div>
          <div className="w-full bg-canvas h-1.5 rounded-full overflow-hidden">
            <div className="bg-evidence h-full rounded-full" style={{ width: `${minutesPct}%` }} />
          </div>
        </div>

        <div className="flex items-center justify-between pt-1">
          <span className="text-text-secondary">Renews</span>
          <span className="num-mono text-text-primary font-medium">{billing.renewalDate}</span>
        </div>
      </div>
    </Card>
  );
};
