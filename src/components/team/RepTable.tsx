import React from 'react';
import type { TeamMember } from '../../types';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import { Users, UserMinus, Crown } from 'lucide-react';

export interface RepRollupRow {
  repId: string;
  repName: string;
  leadsAssigned: number;
  callsCompleted: number;
  qualifiedRate: number;
}

export interface RepTableProps {
  members: TeamMember[];
  rollup: RepRollupRow[];
  onRemove: (id: string) => void;
}

export const RepTable: React.FC<RepTableProps> = ({ members, rollup, onRemove }) => {
  if (members.length === 0) {
    return (
      <div className="p-12 text-center bg-surface border border-border-hairline rounded-card space-y-3">
        <div className="w-12 h-12 rounded-full bg-canvas text-text-muted flex items-center justify-center mx-auto border border-border-hairline">
          <Users className="w-6 h-6" />
        </div>
        <h3 className="text-sm font-semibold text-text-primary">No reps on this team yet</h3>
        <p className="text-xs text-text-secondary max-w-sm mx-auto">
          Invite a sales rep to start assigning leads and campaigns.
        </p>
      </div>
    );
  }

  const rollupById = new Map(rollup.map((r) => [r.repId, r]));

  return (
    <div className="bg-surface border border-border-hairline rounded-card overflow-hidden shadow-none">
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs border-collapse">
          <thead>
            <tr className="bg-canvas border-b border-border-hairline text-text-secondary font-semibold uppercase tracking-wider text-[11px]">
              <th className="py-3 px-4">Rep</th>
              <th className="py-3 px-4">Status</th>
              <th className="py-3 px-4 text-right">Leads Assigned</th>
              <th className="py-3 px-4 text-right">Calls Completed</th>
              <th className="py-3 px-4 text-right">Qualified Rate</th>
              <th className="py-3 px-4 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border-hairline">
            {members.map((member) => {
              const stats = rollupById.get(member.id);
              return (
                <tr key={member.id} className="hover:bg-brand-tint/20 transition-colors">
                  <td className="py-3.5 px-4">
                    <div className="flex flex-col">
                      <span className="font-semibold text-text-primary text-xs flex items-center gap-1.5">
                        {member.name}
                        {member.role === 'manager' && <Crown className="w-3.5 h-3.5 text-warning" />}
                      </span>
                      <span className="text-text-secondary text-[11px]">{member.email}</span>
                    </div>
                  </td>
                  <td className="py-3.5 px-4">
                    <Badge variant={member.status === 'active' ? 'success' : 'warning'} size="sm">
                      {member.status === 'active' ? 'Active' : 'Invited'}
                    </Badge>
                  </td>
                  <td className="py-3.5 px-4 text-right num-mono font-semibold text-text-primary">
                    {stats?.leadsAssigned ?? 0}
                  </td>
                  <td className="py-3.5 px-4 text-right num-mono text-text-secondary">
                    {stats?.callsCompleted ?? 0}
                  </td>
                  <td className="py-3.5 px-4 text-right num-mono font-semibold text-evidence">
                    {stats?.callsCompleted ? `${stats.qualifiedRate}%` : '—'}
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => onRemove(member.id)}
                      leftIcon={<UserMinus className="w-3.5 h-3.5 text-text-muted" />}
                      className="text-xs text-text-secondary hover:text-danger"
                    >
                      Remove
                    </Button>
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
