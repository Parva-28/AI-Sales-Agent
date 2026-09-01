import React, { useEffect, useState } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { LeadTable } from '../components/leads/LeadTable';
import { LeadFilters } from '../components/leads/LeadFilters';
import { ScoreDrawer } from '../components/leads/ScoreDrawer';
import type { Lead } from '../types';
import { apiAdapter } from '../services/apiAdapter';
import { Button } from '../components/ui/Button';
import { Download, Sparkles } from 'lucide-react';

export const LeadsPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();

  const [leads, setLeads] = useState<Lead[]>([]);

  // Filters State
  const [search, setSearch] = useState(searchParams.get('search') || '');
  const [minScore, setMinScore] = useState(0);
  const [status, setStatus] = useState('all');
  const [source, setSource] = useState('all');

  const [selectedDrawerLead, setSelectedDrawerLead] = useState<Lead | null>(null);

  const fetchLeads = async () => {
    const data = await apiAdapter.getLeads({ search, minScore, status, source });
    setLeads(data);
  };

  useEffect(() => {
    fetchLeads();
  }, [search, minScore, status, source]);

  const handleResetFilters = () => {
    setSearch('');
    setMinScore(0);
    setStatus('all');
    setSource('all');
    setSearchParams({});
  };

  return (
    <div className="space-y-6">
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-base font-semibold text-text-primary tracking-tight">
            Discovered Opportunities ({leads.length} Records)
          </h2>
          <p className="text-xs text-text-secondary mt-0.5">
            Filter, review & inspect evidence-backed qualification scores
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            leftIcon={<Download className="w-3.5 h-3.5" />}
            onClick={() => navigate('/imports-exports')}
            className="text-xs"
          >
            Export / Import CSV
          </Button>
          <Button
            variant="brand"
            size="sm"
            leftIcon={<Sparkles className="w-3.5 h-3.5" />}
            onClick={() => navigate('/discover')}
            className="text-xs"
          >
            Run AI Discovery
          </Button>
        </div>
      </div>

      {/* Filter Controls */}
      <LeadFilters
        search={search}
        onSearchChange={setSearch}
        minScore={minScore}
        onMinScoreChange={setMinScore}
        status={status}
        onStatusChange={setStatus}
        source={source}
        onSourceChange={setSource}
        onReset={handleResetFilters}
      />

      {/* Leads Data Table */}
      <LeadTable
        leads={leads}
        onOpenDrawer={(lead) => setSelectedDrawerLead(lead)}
      />

      {/* Score Breakdown Drawer */}
      {selectedDrawerLead && (
        <ScoreDrawer
          isOpen={!!selectedDrawerLead}
          onClose={() => setSelectedDrawerLead(null)}
          lead={selectedDrawerLead}
          onStartCampaign={() => navigate(`/leads/${selectedDrawerLead.id}`)}
        />
      )}
    </div>
  );
};
