import React from 'react';
import { Badge } from './Badge';
import type { LeadStatus } from '../../types';
import { Sparkles, CheckCircle2, AlertTriangle, Clock, PhoneCall, XCircle } from 'lucide-react';

export interface StatusPillProps {
  status: LeadStatus;
}

export const StatusPill: React.FC<StatusPillProps> = ({ status }) => {
  switch (status) {
    case 'contact_ready':
      return (
        <Badge variant="evidence" icon={<CheckCircle2 className="w-3 h-3 text-cyan-600" />}>
          Contact Ready
        </Badge>
      );
    case 'qualified':
      return (
        <Badge variant="success" icon={<CheckCircle2 className="w-3 h-3 text-emerald-600" />}>
          Qualified
        </Badge>
      );
    case 'new':
      return (
        <Badge variant="brand" icon={<Sparkles className="w-3 h-3 text-lime-700" />}>
          New Lead
        </Badge>
      );
    case 'in_campaign':
      return (
        <Badge variant="accent" icon={<PhoneCall className="w-3 h-3 text-purple-600" />}>
          In Campaign
        </Badge>
      );
    case 'follow_up_required':
      return (
        <Badge variant="warning" icon={<Clock className="w-3 h-3" />}>
          Follow-up Required
        </Badge>
      );
    case 'duplicate_review':
      return (
        <Badge variant="warning" icon={<AlertTriangle className="w-3 h-3" />}>
          Duplicate Flagged
        </Badge>
      );
    case 'reviewed':
      return <Badge variant="muted">Reviewed</Badge>;
    case 'not_qualified':
      return (
        <Badge variant="danger" icon={<XCircle className="w-3 h-3" />}>
          Not Qualified
        </Badge>
      );
    default:
      return <Badge variant="muted">{status}</Badge>;
  }
};
