import React from 'react';
import { Card } from '../ui/Card';
import { Building, Mic, Activity, TrendingUp } from 'lucide-react';

export interface PlatformUsageSummaryProps {
  totalTenants: number;
  totalVoiceMinutes: number;
  totalApiCalls: number;
  mrrEstimate: string;
}

export const PlatformUsageSummary: React.FC<PlatformUsageSummaryProps> = ({
  totalTenants,
  totalVoiceMinutes,
  totalApiCalls,
  mrrEstimate
}) => {
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
      <Card padding="sm" className="space-y-1">
        <span className="text-[11px] font-medium text-text-secondary uppercase tracking-wider flex items-center gap-1.5">
          <Building className="w-3.5 h-3.5 text-brand" /> Total Tenants
        </span>
        <span className="num-mono text-2xl font-bold text-text-primary">{totalTenants}</span>
        <span className="text-[11px] text-text-muted block">Individual &amp; Business accounts</span>
      </Card>

      <Card padding="sm" className="space-y-1">
        <span className="text-[11px] font-medium text-text-secondary uppercase tracking-wider flex items-center gap-1.5">
          <Mic className="w-3.5 h-3.5 text-evidence" /> Voice Minutes / mo
        </span>
        <span className="num-mono text-2xl font-bold text-evidence">{totalVoiceMinutes.toLocaleString()}</span>
        <span className="text-[11px] text-text-muted block">Across all tenants</span>
      </Card>

      <Card padding="sm" className="space-y-1">
        <span className="text-[11px] font-medium text-text-secondary uppercase tracking-wider flex items-center gap-1.5">
          <Activity className="w-3.5 h-3.5 text-brand" /> API Calls / mo
        </span>
        <span className="num-mono text-2xl font-bold text-text-primary">{totalApiCalls.toLocaleString()}</span>
        <span className="text-[11px] text-text-muted block">Discovery, scoring &amp; recommendations</span>
      </Card>

      <Card padding="sm" className="space-y-1">
        <span className="text-[11px] font-medium text-text-secondary uppercase tracking-wider flex items-center gap-1.5">
          <TrendingUp className="w-3.5 h-3.5 text-success" /> Est. MRR
        </span>
        <span className="num-mono text-2xl font-bold text-success">{mrrEstimate}</span>
        <span className="text-[11px] text-text-muted block">Active &amp; trial tenants</span>
      </Card>
    </div>
  );
};
