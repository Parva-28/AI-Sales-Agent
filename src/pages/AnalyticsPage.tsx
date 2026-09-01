import React from 'react';
import { Card } from '../components/ui/Card';
import { DemoBadge } from '../components/ui/DemoBadge';
import { FunnelChart } from '../components/analytics/FunnelChart';
import { ScoreDistribution } from '../components/analytics/ScoreDistribution';
import { SourcePerformance } from '../components/analytics/SourcePerformance';
import { Download } from 'lucide-react';
import { Button } from '../components/ui/Button';

export const AnalyticsPage: React.FC = () => {
  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border-b border-border-hairline pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-base font-semibold text-text-primary tracking-tight">
              Executive Analytics & Performance
            </h2>
            <DemoBadge label="Demo Data" tooltipText="Metrics are calculated strictly from seeded benchmark dataset." />
          </div>
          <p className="text-xs text-text-secondary mt-0.5">
            Opportunity conversion funnels, intent distributions & connector performance
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" leftIcon={<Download className="w-3.5 h-3.5" />} className="text-xs">
            Export Report (CSV)
          </Button>
        </div>
      </div>

      {/* Top Headline Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Card padding="sm" className="space-y-1">
          <span className="text-[11px] font-medium text-text-secondary uppercase tracking-wider block">
            Discovery Yield Rate
          </span>
          <span className="num-mono text-2xl font-bold text-text-primary">35%</span>
          <span className="text-[11px] text-evidence font-medium block">7 of 20 relevant</span>
        </Card>

        <Card padding="sm" className="space-y-1">
          <span className="text-[11px] font-medium text-text-secondary uppercase tracking-wider block">
            Avg Opportunity Fit
          </span>
          <span className="num-mono text-2xl font-bold text-evidence">68.4</span>
          <span className="text-[11px] text-text-muted block">17 benchmark leads</span>
        </Card>

        <Card padding="sm" className="space-y-1">
          <span className="text-[11px] font-medium text-text-secondary uppercase tracking-wider block">
            Voice Qualification Rate
          </span>
          <span className="num-mono text-2xl font-bold text-success">100%</span>
          <span className="text-[11px] text-success font-medium block">1 of 1 call qualified</span>
        </Card>

        <Card padding="sm" className="space-y-1">
          <span className="text-[11px] font-medium text-text-secondary uppercase tracking-wider block">
            Pipeline Opportunity
          </span>
          <span className="num-mono text-2xl font-bold text-brand">$140,000</span>
          <span className="text-[11px] text-text-muted block">SharePoint & M365</span>
        </Card>
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <FunnelChart />
        <ScoreDistribution />
      </div>

      {/* Source Performance */}
      <SourcePerformance />
    </div>
  );
};
