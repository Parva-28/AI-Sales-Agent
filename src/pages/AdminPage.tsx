import React from 'react';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';

export const AdminPage: React.FC = () => {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between border-b border-border-hairline pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-base font-semibold text-text-primary tracking-tight">
              Admin & Enterprise Governance Demonstration
            </h2>
            <Badge variant="muted" size="sm">Roadmap Module</Badge>
          </div>
          <p className="text-xs text-text-secondary mt-0.5">
            Voice quota allocation, RBAC roles, and compliance audit logging
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
        <Card padding="md" className="space-y-2">
          <span className="text-text-muted uppercase tracking-wider text-[11px] block">Voice Minutes Consumed</span>
          <span className="num-mono text-2xl font-bold text-text-primary">142 / 500</span>
          <span className="text-text-secondary block">Enterprise Tier Quota</span>
        </Card>

        <Card padding="md" className="space-y-2">
          <span className="text-text-muted uppercase tracking-wider text-[11px] block">Active Operators</span>
          <span className="num-mono text-2xl font-bold text-brand">3 Seats</span>
          <span className="text-text-secondary block">Futurrizon IT Sales Team</span>
        </Card>

        <Card padding="md" className="space-y-2">
          <span className="text-text-muted uppercase tracking-wider text-[11px] block">Compliance Audit Status</span>
          <span className="num-mono text-2xl font-bold text-success">Clean</span>
          <span className="text-text-secondary block">Compliant Sourcing Enabled</span>
        </Card>
      </div>
    </div>
  );
};
