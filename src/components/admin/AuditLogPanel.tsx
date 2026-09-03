import React from 'react';
import type { AuditLogEntry } from '../../types';
import { Card } from '../ui/Card';
import { ScrollText, Bot, User } from 'lucide-react';

export interface AuditLogPanelProps {
  entries: AuditLogEntry[];
}

const formatTimestamp = (iso: string) => {
  const d = new Date(iso);
  return d.toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
};

export const AuditLogPanel: React.FC<AuditLogPanelProps> = ({ entries }) => {
  return (
    <Card padding="md" className="space-y-4">
      <div className="flex items-center justify-between border-b border-border-hairline pb-2.5">
        <h3 className="text-xs font-semibold text-text-primary uppercase tracking-wider flex items-center gap-1.5">
          <ScrollText className="w-3.5 h-3.5 text-brand" />
          Audit Log
        </h3>
        <span className="text-[11px] text-text-muted num-mono">{entries.length} events</span>
      </div>

      <div className="space-y-3 max-h-[420px] overflow-y-auto pr-1">
        {entries.map((entry) => (
          <div key={entry.id} className="flex items-start gap-2.5 text-xs">
            <span className="w-6 h-6 rounded-full bg-canvas border border-border-hairline flex items-center justify-center shrink-0 mt-0.5">
              {entry.actor === 'System' ? (
                <Bot className="w-3 h-3 text-text-muted" />
              ) : (
                <User className="w-3 h-3 text-brand" />
              )}
            </span>
            <div className="min-w-0 flex-1">
              <p className="text-text-primary leading-snug">
                <strong className="font-semibold">{entry.actor}</strong> {entry.action.toLowerCase()}
                {' '}<span className="text-text-secondary">— {entry.target}</span>
              </p>
              <span className="text-[10px] text-text-muted num-mono">{formatTimestamp(entry.timestamp)}</span>
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
};
