import React, { useEffect, useState, useCallback } from 'react';
import { DemoBadge } from '../components/ui/DemoBadge';
import { PlatformUsageSummary } from '../components/admin/PlatformUsageSummary';
import { TenantTable } from '../components/admin/TenantTable';
import { AuditLogPanel } from '../components/admin/AuditLogPanel';
import { apiAdapter } from '../services/apiAdapter';
import type { TenantAccount, AuditLogEntry, TenantPlan } from '../types';
import { ShieldCheck } from 'lucide-react';

export const AdminPage: React.FC = () => {
  const [tenants, setTenants] = useState<TenantAccount[]>([]);
  const [auditLog, setAuditLog] = useState<AuditLogEntry[]>([]);
  const [usage, setUsage] = useState<{ totalTenants: number; totalVoiceMinutes: number; totalApiCalls: number; mrrEstimate: string } | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const loadData = useCallback(async () => {
    const [tenantList, log, summary] = await Promise.all([
      apiAdapter.getTenants(),
      apiAdapter.getAuditLog(),
      apiAdapter.getPlatformUsageSummary()
    ]);
    setTenants(tenantList);
    setAuditLog(log);
    setUsage(summary);
    setIsLoading(false);
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleChangePlan = async (tenantId: string, plan: TenantPlan) => {
    await apiAdapter.updateTenantPlan(tenantId, plan);
    loadData();
  };

  const handleToggleStatus = async (tenant: TenantAccount) => {
    if (tenant.status === 'suspended') {
      await apiAdapter.reactivateTenant(tenant.id);
    } else {
      if (!confirm(`Suspend ${tenant.orgName}? They will lose access until reactivated.`)) return;
      await apiAdapter.suspendTenant(tenant.id);
    }
    loadData();
  };

  if (isLoading || !usage) {
    return <div className="p-12 text-center text-xs text-text-muted">Loading platform oversight…</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between border-b border-border-hairline pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-base font-semibold text-text-primary tracking-tight flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-brand" />
              Platform Administration
            </h2>
            <DemoBadge label="Demo Data" tooltipText="Tenant accounts and usage figures are seeded for this demo." />
          </div>
          <p className="text-xs text-text-secondary mt-0.5">
            Every Individual and Business tenant running on Futurrizon Technologies' platform
          </p>
        </div>
      </div>

      <PlatformUsageSummary {...usage} />

      <div className="space-y-3">
        <h3 className="text-xs font-semibold text-text-primary uppercase tracking-wider">Tenant Accounts</h3>
        <TenantTable tenants={tenants} onChangePlan={handleChangePlan} onToggleStatus={handleToggleStatus} />
      </div>

      <AuditLogPanel entries={auditLog} />
    </div>
  );
};
