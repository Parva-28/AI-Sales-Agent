import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Search, Bell, Compass, SlidersHorizontal, Presentation, Minimize2 } from 'lucide-react';
import { Button } from '../ui/Button';
import { ScenarioControllerModal } from './ScenarioControllerModal';
import { authAdapter } from '../../services/authAdapter';

const ROLE_BADGE_LABEL: Record<string, string> = {
  individual: 'Individual',
  business: 'Business',
  admin: 'Admin'
};

export const Header: React.FC<{ presentation: boolean; onTogglePresentation: () => void }> = ({ presentation, onTogglePresentation }) => {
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
    if (pathname.startsWith('/pricing')) return { title: 'Proposed Commercial Model', desc: 'Illustrative pricing tiers, usage add-ons & subscription upgrades' };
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
      <header className="min-h-16 py-3 bg-surface/95 backdrop-blur-md border-b border-border-hairline px-4 sm:px-6 flex flex-wrap gap-3 items-center justify-between sticky top-0 z-20 shadow-xs">
        {/* Title & Page Context */}
        <div className="flex items-center gap-3">
          <div>
            <h1 className="text-base font-bold text-slate-900 tracking-tight leading-none">
              {currentInfo.title}
            </h1>
            <p className="text-xs text-slate-500 mt-0.5 hidden sm:block">
              {currentInfo.desc}
            </p>
          </div>
          <span className="hidden lg:inline-flex items-center text-[11px] font-semibold bg-slate-100 text-slate-700 rounded-full px-2.5 py-0.5">
            Hackathon Prototype
          </span>
          {currentRole && (
            <span className="hidden sm:inline-flex items-center text-[11px] font-semibold bg-blue-50 text-blue-700 rounded-full px-2.5 py-0.5">
              {ROLE_BADGE_LABEL[currentRole]}
            </span>
          )}
        </div>

        {/* Action Controls */}
        <div className="flex items-center gap-3">
          {/* Global Search Pill matching screenshot */}
          <Button variant={presentation ? 'brand' : 'outline'} size="sm" onClick={onTogglePresentation}
            aria-pressed={presentation} title={presentation ? 'Exit presentation mode (Esc)' : 'Hide navigation and enlarge content for recording'}
            leftIcon={presentation ? <Minimize2 className="w-4 h-4" /> : <Presentation className="w-4 h-4" />}>
            {presentation ? 'Exit presentation' : 'Present'}
          </Button>
          <form onSubmit={handleSearchSubmit} className={`relative ${presentation ? 'hidden' : 'hidden 2xl:block'}`}>
            <input
              type="text"
              placeholder="Search leads, signals, companies..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-4 pr-9 py-2 text-xs bg-slate-100/70 hover:bg-slate-100 focus:bg-white border border-border-hairline rounded-full w-64 text-slate-800 placeholder:text-slate-400 focus:border-accent focus:ring-2 focus:ring-accent/15 transition-all shadow-xs"
            />
            <Search className="w-3.5 h-3.5 text-slate-400 absolute right-3.5 top-1/2 -translate-y-1/2" />
          </form>

          {/* Scenario Switcher Trigger */}
          <Button
            variant="outline"
            size="sm"
            leftIcon={<SlidersHorizontal className="w-3.5 h-3.5 text-accent" />}
            onClick={() => setIsScenarioModalOpen(true)}
            title="Open Demo Scenario Controller"
            className={`${presentation ? 'hidden' : ''} text-xs font-semibold rounded-xl bg-white border-border-hairline text-slate-700 hover:bg-slate-50 shadow-xs`}
          >
            Demo Scenario
          </Button>

          {/* Run AI Discovery CTA - styled as OnPoint purple action button */}
          <Button
            variant="secondary"
            size="sm"
            leftIcon={<Compass className="w-3.5 h-3.5" />}
            onClick={() => navigate('/discover')}
            className="text-xs font-semibold rounded-xl shadow-xs"
          >
            Run Discovery
          </Button>

          {/* Notification Bell */}
          <button
            className={`${presentation ? 'hidden' : 'hidden xl:flex'} relative w-9 h-9 items-center justify-center text-text-secondary hover:text-text-primary bg-surface hover:bg-canvas border border-border-hairline rounded-xl transition-all shadow-xs cursor-pointer`}
            aria-label="Notifications"
          >
            <Bell className="w-4 h-4" />
            <span className="absolute top-2 right-2 w-2 h-2 bg-brand rounded-full ring-2 ring-white shadow-xs" />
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
