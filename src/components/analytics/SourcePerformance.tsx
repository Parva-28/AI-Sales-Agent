import React from 'react';
import { Card } from '../ui/Card';

export const SourcePerformance: React.FC = () => {
  const sources = [
    { name: 'Public Tech Forum / Requirement Board', leads: 4, highFit: 3, avgScore: 89 },
    { name: 'Public Tender Directory', leads: 5, highFit: 3, avgScore: 82 },
    { name: 'Company Career & RFP Portals', leads: 3, highFit: 2, avgScore: 78 },
    { name: 'Public Discussion Groups', leads: 5, highFit: 0, avgScore: 38 }
  ];

  return (
    <Card padding="md" className="space-y-4">
      <div>
        <h3 className="text-sm font-semibold text-text-primary">Source Platform Yield & Quality</h3>
        <p className="text-xs text-text-secondary">Comparing opportunity quality across ingested compliant connectors</p>
      </div>

      <div className="space-y-3">
        {sources.map((src, i) => (
          <div
            key={i}
            className="p-3 bg-canvas border border-border-hairline rounded-card flex flex-col sm:flex-row items-start sm:items-center justify-between gap-2 text-xs"
          >
            <div>
              <span className="font-semibold text-text-primary">{src.name}</span>
              <div className="flex items-center gap-2 mt-0.5 text-text-muted text-[11px]">
                <span>{src.leads} total leads ingested</span>
                <span>•</span>
                <span className="text-success font-medium">{src.highFit} high-fit leads</span>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <div className="text-right">
                <span className="text-[10px] text-text-muted uppercase block">Avg Fit Score</span>
                <span className="num-mono font-bold text-evidence text-sm">{src.avgScore}/100</span>
              </div>
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
};
