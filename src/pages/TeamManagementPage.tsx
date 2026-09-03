import React, { useEffect, useState, useCallback } from 'react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { DemoBadge } from '../components/ui/DemoBadge';
import { RepTable, type RepRollupRow } from '../components/team/RepTable';
import { InviteRepModal } from '../components/team/InviteRepModal';
import { OrgBillingCard } from '../components/team/OrgBillingCard';
import { apiAdapter } from '../services/apiAdapter';
import type { TeamMember, OrgBilling, Lead } from '../types';
import { UserPlus, Users, Target, PieChart } from 'lucide-react';

export const TeamManagementPage: React.FC = () => {
  const [members, setMembers] = useState<TeamMember[]>([]);
  const [billing, setBilling] = useState<OrgBilling | null>(null);
  const [rollup, setRollup] = useState<RepRollupRow[]>([]);
  const [unassignedLeads, setUnassignedLeads] = useState<Lead[]>([]);
  const [pendingAssignment, setPendingAssignment] = useState<Record<string, string>>({});
  const [isInviteOpen, setIsInviteOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(true);

  const loadData = useCallback(async () => {
    const [team, org, rollupResult, allLeads] = await Promise.all([
      apiAdapter.getTeamMembers(),
      apiAdapter.getOrgBilling(),
      apiAdapter.getOrgAnalyticsRollup(),
      apiAdapter.getLeads()
    ]);
    setMembers(team);
    setBilling(org);
    setRollup(rollupResult.perRep);
    setUnassignedLeads(allLeads.filter((l) => !l.assignedRepId));
    setIsLoading(false);
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleRemoveRep = async (id: string) => {
    if (!confirm('Remove this rep? Their assigned leads will become unassigned.')) return;
    await apiAdapter.removeTeamMember(id);
    loadData();
  };

  const handleAssign = async (leadId: string) => {
    const repId = pendingAssignment[leadId];
    if (!repId) return;
    await apiAdapter.assignLeadToRep(leadId, repId);
    loadData();
  };

  const totalLeadsAssigned = rollup.reduce((sum, r) => sum + r.leadsAssigned, 0);
  const activeReps = members.filter((m) => m.status === 'active').length;
  const repsWithCalls = rollup.filter((r) => r.callsCompleted > 0);
  const avgQualifiedRate = repsWithCalls.length
    ? Math.round(repsWithCalls.reduce((sum, r) => sum + r.qualifiedRate, 0) / repsWithCalls.length)
    : 0;

  if (isLoading) {
    return <div className="p-12 text-center text-xs text-text-muted">Loading team workspace…</div>;
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border-b border-border-hairline pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-base font-semibold text-text-primary tracking-tight">
              Team &amp; Org Management
            </h2>
            <DemoBadge label="Demo Data" tooltipText="Team roster and assignments are stored locally for this demo." />
          </div>
          <p className="text-xs text-text-secondary mt-0.5">
            Invite reps, assign leads, and track org-wide qualification performance
          </p>
        </div>

        <Button
          variant="brand"
          size="md"
          leftIcon={<UserPlus className="w-4 h-4" />}
          onClick={() => setIsInviteOpen(true)}
        >
          Invite Rep
        </Button>
      </div>

      {/* Stat Row + Billing */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <Card padding="sm" className="space-y-1">
          <span className="text-[11px] font-medium text-text-secondary uppercase tracking-wider flex items-center gap-1.5">
            <Users className="w-3.5 h-3.5 text-brand" /> Active Reps
          </span>
          <span className="num-mono text-2xl font-bold text-text-primary">{activeReps}</span>
          <span className="text-[11px] text-text-muted block">{members.length} total on roster</span>
        </Card>

        <Card padding="sm" className="space-y-1">
          <span className="text-[11px] font-medium text-text-secondary uppercase tracking-wider flex items-center gap-1.5">
            <Target className="w-3.5 h-3.5 text-evidence" /> Leads Assigned
          </span>
          <span className="num-mono text-2xl font-bold text-evidence">{totalLeadsAssigned}</span>
          <span className="text-[11px] text-text-muted block">{unassignedLeads.length} unassigned</span>
        </Card>

        <Card padding="sm" className="space-y-1">
          <span className="text-[11px] font-medium text-text-secondary uppercase tracking-wider flex items-center gap-1.5">
            <PieChart className="w-3.5 h-3.5 text-success" /> Avg Qualified Rate
          </span>
          <span className="num-mono text-2xl font-bold text-success">{avgQualifiedRate}%</span>
          <span className="text-[11px] text-text-muted block">across reps with completed calls</span>
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          {/* Rep Roster */}
          <div className="space-y-3">
            <h3 className="text-xs font-semibold text-text-primary uppercase tracking-wider">Rep Roster &amp; Performance</h3>
            <RepTable members={members} rollup={rollup} onRemove={handleRemoveRep} />
          </div>

          {/* Unassigned Leads */}
          <div className="space-y-3">
            <h3 className="text-xs font-semibold text-text-primary uppercase tracking-wider">Unassigned Leads</h3>
            {unassignedLeads.length === 0 ? (
              <div className="p-6 text-center bg-surface border border-border-hairline rounded-card text-xs text-text-secondary">
                All discovered leads are assigned to a rep.
              </div>
            ) : (
              <div className="bg-surface border border-border-hairline rounded-card divide-y divide-border-hairline">
                {unassignedLeads.map((lead) => (
                  <div key={lead.id} className="flex items-center justify-between gap-3 p-3.5 text-xs">
                    <div className="min-w-0">
                      <span className="font-semibold text-text-primary block truncate">{lead.name}</span>
                      <span className="text-text-secondary block truncate">{lead.company.name} · Fit {lead.opportunityFit.total}/100</span>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <select
                        value={pendingAssignment[lead.id] ?? ''}
                        onChange={(e) => setPendingAssignment((prev) => ({ ...prev, [lead.id]: e.target.value }))}
                        className="px-2.5 py-1.5 bg-canvas border border-border-hairline rounded-ctrl focus-ring text-xs"
                      >
                        <option value="">Assign to…</option>
                        {members.map((m) => (
                          <option key={m.id} value={m.id}>{m.name}</option>
                        ))}
                      </select>
                      <Button
                        variant="outline"
                        size="sm"
                        disabled={!pendingAssignment[lead.id]}
                        onClick={() => handleAssign(lead.id)}
                        className="text-xs"
                      >
                        Assign
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Billing */}
        <div className="space-y-6">
          {billing && <OrgBillingCard billing={billing} />}
        </div>
      </div>

      <InviteRepModal
        isOpen={isInviteOpen}
        onClose={() => setIsInviteOpen(false)}
        onInvited={() => loadData()}
      />
    </div>
  );
};
