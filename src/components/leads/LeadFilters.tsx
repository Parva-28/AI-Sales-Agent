import React from 'react';
import { Search, X } from 'lucide-react';
import { Button } from '../ui/Button';

export interface LeadFiltersProps {
  search: string;
  onSearchChange: (val: string) => void;
  minScore: number;
  onMinScoreChange: (val: number) => void;
  status: string;
  onStatusChange: (val: string) => void;
  source: string;
  onSourceChange: (val: string) => void;
  onReset: () => void;
}

export const LeadFilters: React.FC<LeadFiltersProps> = ({
  search,
  onSearchChange,
  minScore,
  onMinScoreChange,
  status,
  onStatusChange,
  source,
  onSourceChange,
  onReset
}) => {
  const isFiltered = search || minScore > 0 || status !== 'all' || source !== 'all';

  return (
    <div className="p-4 bg-surface border border-border-hairline rounded-card space-y-3">
      <div className="flex flex-col md:flex-row items-stretch md:items-center justify-between gap-3">
        {/* Search */}
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-text-muted absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Filter by lead name, company, or requirement keywords..."
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
            className="w-full pl-9 pr-3 py-2 text-xs bg-canvas border border-border-hairline rounded-ctrl text-text-primary placeholder:text-text-muted focus-ring"
          />
        </div>

        {/* Dropdowns & Score Slider */}
        <div className="flex flex-wrap items-center gap-3">
          {/* Status Dropdown */}
          <div className="flex items-center gap-1.5 text-xs">
            <span className="text-text-secondary font-medium">Status:</span>
            <select
              value={status}
              onChange={(e) => onStatusChange(e.target.value)}
              className="px-2.5 py-1.5 text-xs bg-canvas border border-border-hairline rounded-ctrl text-text-primary focus-ring cursor-pointer"
            >
              <option value="all">All Statuses</option>
              <option value="contact_ready">Contact Ready</option>
              <option value="new">New Lead</option>
              <option value="reviewed">Reviewed</option>
              <option value="in_campaign">In Campaign</option>
              <option value="qualified">Qualified</option>
              <option value="follow_up_required">Follow-up Required</option>
              <option value="duplicate_review">Duplicate Review</option>
              <option value="not_qualified">Not Qualified</option>
            </select>
          </div>

          {/* Source Dropdown */}
          <div className="flex items-center gap-1.5 text-xs">
            <span className="text-text-secondary font-medium">Source:</span>
            <select
              value={source}
              onChange={(e) => onSourceChange(e.target.value)}
              className="px-2.5 py-1.5 text-xs bg-canvas border border-border-hairline rounded-ctrl text-text-primary focus-ring cursor-pointer"
            >
              <option value="all">All Sources</option>
              <option value="Public Tech Forum / Requirement Board">Tech Forum</option>
              <option value="Public Tender Directory">Tender Directory</option>
              <option value="Company Career & RFP Portal">Career Portal</option>
              <option value="Public Discussion Group">Discussion Group</option>
            </select>
          </div>

          {/* Min Score Slider */}
          <div className="flex items-center gap-2 px-3 py-1 bg-canvas border border-border-hairline rounded-ctrl text-xs">
            <span className="text-text-secondary font-medium">Min Fit:</span>
            <input
              type="range"
              min="0"
              max="90"
              step="10"
              value={minScore}
              onChange={(e) => onMinScoreChange(Number(e.target.value))}
              className="w-20 accent-brand cursor-pointer"
            />
            <span className="num-mono font-bold text-evidence w-7 text-right">
              {minScore}+
            </span>
          </div>

          {/* Reset Filters */}
          {isFiltered && (
            <Button
              variant="ghost"
              size="sm"
              onClick={onReset}
              leftIcon={<X className="w-3.5 h-3.5" />}
              className="text-xs text-text-muted hover:text-text-primary"
            >
              Clear
            </Button>
          )}
        </div>
      </div>
    </div>
  );
};
