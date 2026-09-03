import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Search, Bell, Compass, SlidersHorizontal } from 'lucide-react';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';
import { DemoBadge } from '../ui/DemoBadge';
import { ScenarioControllerModal } from './ScenarioControllerModal';
import { authAdapter } from '../../services/authAdapter';

const ROLE_BADGE_LABEL: Record<string, string> = {
  individual: 'Individual',
  business: 'Business',
  admin: 'Admin'
};

export const Header: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [searchQuery, setSearchQuery] = useState('');
  const [isScenarioModalOpen, setIsScenarioModalOpen] = useState(false);

  const getPageTitle = (pathname: string) => {
    if (pathname.startsWith('/dashboard')) return { title: 'Overview', desc: 'Workspace summary & priority opportunities' };
    if (pathname.startsWith('/discover')) return { title: 'Lead Discovery', desc: 'Scans compliant public sources & requirement feeds' };
    if (pathname.startsWith('/leads/')) return { title: 'Lead Profile & AI Evidence', desc: 'Deep enrichment & explainable opportunity fit breakdown' };
    if (pathname.startsWith('/leads')) return { title: 'Lead Intelligence Workspace', desc: 'Filter, review & shortlist discovered opportunities' };
    if (pathname.startsWith('/campaigns')) return { title: 'Voice Campaigns', desc: 'Configure consultative AI voice qualification flows' };
    if (pathname.startsWith('/calls/')) return { title: 'Call Outcome & Transcript', desc: 'Transcript, AI sentiment analysis & CRM payload' };
    if (pathname.startsWith('/analytics')) return { title: 'Analytics & Funnel Performance', desc: 'Conversion funnel & intent score distribution' };
    if (pathname.startsWith('/team')) return { title: 'Team & Org Management', desc: 'Rep roster, lead assignment & org-wide performance' };
    if (pathname.startsWith('/market-intelligence')) return { title: 'Market Intelligence', desc: 'Evidence-backed signals & technology stack detection' };
    if (pathname.startsWith('/integrations')) return { title: 'Integrations & CRM Sync', desc: 'Supported API connectors & webhook payload schema' };
    if (pathname.startsWith('/settings')) return { title: 'Settings', desc: 'Workspace configuration, language & AI parameters' };
    if (pathname.startsWith('/admin')) return { title: 'Platform Administration', desc: 'Tenant accounts, plan tiers, usage billing & audit log' };
    if (pathname.startsWith('/imports-exports')) return { title: 'Imports & Exports', desc: 'CSV file upload, column mapping & duplicate prevention' };
    if (pathname.startsWith('/roadmap')) return { title: 'Product Roadmap & Architecture', desc: 'Capabilities built now vs. enterprise expansion phase' };
    if (pathname.startsWith('/onboarding')) return { title: 'Workspace Onboarding', desc: 'Configure company profile, services & ICP parameters' };
    return { title: 'AI Sales Workspace', desc: 'Executive intelligence platform' };
  };

  const currentInfo = getPageTitle(location.pathname);
  const currentRole = authAdapter.getRole();

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      navigate(`/leads?search=${encodeURIComponent(searchQuery.trim())}`);
    }
  };

  return (
    <>
      <header className="h-16 bg-surface border-b border-border-hairline px-6 flex items-center justify-between sticky top-0 z-20">
        {/* Title & Page Context */}
        <div className="flex items-center gap-3">
          <div>
            <h1 className="text-base font-semibold text-text-primary tracking-tight leading-none">
              {currentInfo.title}
            </h1>
            <p className="text-xs text-text-secondary mt-0.5 hidden sm:block">
              {currentInfo.desc}
            </p>
          </div>
          <DemoBadge label="Hackathon Prototype" />
          {currentRole && (
            <Badge variant="outline" size="sm">
              {ROLE_BADGE_LABEL[currentRole]} View
            </Badge>
          )}
        </div>

        {/* Action Controls */}
        <div className="flex items-center gap-3">
          {/* Global Search */}
          <form onSubmit={handleSearchSubmit} className="relative hidden md:block">
            <Search className="w-3.5 h-3.5 text-text-muted absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              placeholder="Search leads, companies..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-8 pr-3 py-1.5 text-xs bg-canvas border border-border-hairline rounded-ctrl w-56 text-text-primary placeholder:text-text-muted focus-ring transition-all"
            />
          </form>

          {/* Scenario Switcher Trigger */}
          <Button
            variant="outline"
            size="sm"
            leftIcon={<SlidersHorizontal className="w-3.5 h-3.5 text-brand" />}
            onClick={() => setIsScenarioModalOpen(true)}
            title="Open Demo Scenario Controller"
            className="text-xs font-medium"
          >
            Demo Scenario
          </Button>

          {/* Run AI Discovery CTA */}
          <Button
            variant="brand"
            size="sm"
            leftIcon={<Compass className="w-3.5 h-3.5" />}
            onClick={() => navigate('/discover')}
            className="text-xs font-medium"
          >
            Run Discovery
          </Button>

          {/* Notification Bell */}
          <button
            className="relative p-2 text-text-secondary hover:text-text-primary hover:bg-canvas rounded-ctrl transition-colors focus-ring cursor-pointer"
            aria-label="Notifications"
          >
            <Bell className="w-4 h-4" />
            <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-evidence rounded-full ring-2 ring-surface" />
          </button>
        </div>
      </header>

      {/* Scenario Controller Modal */}
      <ScenarioControllerModal
        isOpen={isScenarioModalOpen}
        onClose={() => setIsScenarioModalOpen(false)}
      />
    </>
  );
};
