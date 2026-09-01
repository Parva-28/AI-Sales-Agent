import React from 'react';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Cpu, TrendingUp } from 'lucide-react';

export const MarketIntelligencePage: React.FC = () => {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between border-b border-border-hairline pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-base font-semibold text-text-primary tracking-tight">
              Evidence-Backed Market Intelligence
            </h2>
            <Badge variant="evidence" size="sm">Preview Module</Badge>
          </div>
          <p className="text-xs text-text-secondary mt-0.5">
            Technology stack detection, hiring signals & enterprise pain point analysis
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Card padding="md" className="space-y-3">
          <div className="flex items-center justify-between border-b border-border-hairline pb-2">
            <h3 className="text-sm font-semibold text-text-primary flex items-center gap-2">
              <Cpu className="w-4 h-4 text-evidence" />
              Detected Technology Stacks
            </h3>
            <Badge variant="evidence" size="sm">High Confidence</Badge>
          </div>
          <p className="text-xs text-text-secondary">
            Verified tech stack signatures for top shortlisted leads (Microsoft 365, SharePoint Server 2013/2016, Azure AD, Power Platform).
          </p>
        </Card>

        <Card padding="md" className="space-y-3">
          <div className="flex items-center justify-between border-b border-border-hairline pb-2">
            <h3 className="text-sm font-semibold text-text-primary flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-brand" />
              Hiring & Growth Signals
            </h3>
            <Badge variant="brand" size="sm">Verified</Badge>
          </div>
          <p className="text-xs text-text-secondary">
            Active job posting indicators for Workplace Experience Specialists and IT System Analysts.
          </p>
        </Card>
      </div>
    </div>
  );
};
