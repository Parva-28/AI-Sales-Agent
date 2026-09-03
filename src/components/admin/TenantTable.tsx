import React from 'react';
import type { TenantAccount, TenantPlan } from '../../types';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import { Ban, RotateCw } from 'lucide-react';

const PLAN_OPTIONS: TenantPlan[] = ['Individual Free', 'Individual Pro', 'Business Growth', 'Business Enterprise'];

export interface TenantTableProps {
  tenants: TenantAccount[];
  onChangePlan: (tenantId: string, plan: TenantPlan) => void;
  onToggleStatus: (tenant: TenantAccount) => void;
}

export const TenantTable: React.FC<TenantTableProps> = ({ tenants, onChangePlan, onToggleStatus }) => {
  return (
    <div className="bg-surface border border-border-hairline rounded-card overflow-hidden shadow-none">
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs border-collapse">
          <thead>
            <tr className="bg-canvas border-b border-border-hairline text-text-secondary font-semibold uppercase tracking-wider text-[11px]">
              <th className="py-3 px-4">Tenant</th>
              <th className="py-3 px-4">Type</th>
              <th className="py-3 px-4">Plan</th>
              <th className="py-3 px-4 text-right">Voice Minutes</th>
              <th className="py-3 px-4 text-right">API Calls / mo</th>
              <th className="py-3 px-4 text-center">Status</th>
              <th className="py-3 px-4 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border-hairline">
            {tenants.map((tenant) => {
              const minutesPct = Math.min(100, Math.round((tenant.voiceMinutesUsed / tenant.voiceMinutesQuota) * 100));
              return (
                <tr key={tenant.id} className="hover:bg-brand-tint/20 transition-colors">
                  <td className="py-3.5 px-4">
                    <div className="flex flex-col">
                      <span className="font-semibold text-text-primary text-xs">{tenant.orgName}</span>
                      <span className="text-text-secondary text-[11px]">{tenant.ownerEmail}</span>
                    </div>
                  </td>
                  <td className="py-3.5 px-4">
                    <Badge variant="muted" size="sm">
                      {tenant.accountType === 'business' ? 'Business' : 'Individual'}
                    </Badge>
                  </td>
                  <td className="py-3.5 px-4">
                    <select
                      value={tenant.plan}
                      onChange={(e) => onChangePlan(tenant.id, e.target.value as TenantPlan)}
                      className="px-2 py-1.5 bg-canvas border border-border-hairline rounded-ctrl focus-ring text-[11px] font-medium"
                    >
                      {PLAN_OPTIONS.map((plan) => (
                        <option key={plan} value={plan}>{plan}</option>
                      ))}
                    </select>
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    <div className="inline-flex flex-col items-end gap-1 w-24">
                      <span className="num-mono text-text-secondary">{tenant.voiceMinutesUsed} / {tenant.voiceMinutesQuota}</span>
                      <div className="w-full bg-canvas h-1 rounded-full overflow-hidden">
                        <div
                          className={`h-full rounded-full ${minutesPct >= 90 ? 'bg-danger' : 'bg-brand'}`}
                          style={{ width: `${minutesPct}%` }}
                        />
                      </div>
                    </div>
                  </td>
                  <td className="py-3.5 px-4 text-right num-mono text-text-secondary">
                    {tenant.apiCallsThisMonth.toLocaleString()}
                  </td>
                  <td className="py-3.5 px-4 text-center">
                    <Badge
                      variant={tenant.status === 'active' ? 'success' : tenant.status === 'trial' ? 'brand' : 'danger'}
                      size="sm"
                    >
                      {tenant.status}
                    </Badge>
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    {tenant.status === 'suspended' ? (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => onToggleStatus(tenant)}
                        leftIcon={<RotateCw className="w-3.5 h-3.5 text-success" />}
                        className="text-xs"
                      >
                        Reactivate
                      </Button>
                    ) : (
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => onToggleStatus(tenant)}
                        leftIcon={<Ban className="w-3.5 h-3.5 text-text-muted" />}
                        className="text-xs text-text-secondary hover:text-danger"
                      >
                        Suspend
                      </Button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};
