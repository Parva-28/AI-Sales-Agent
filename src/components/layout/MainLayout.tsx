import React, { useEffect, useState } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { Header } from './Header';
import { TopBanner } from './TopBanner';
import { WorkflowStrip } from './WorkflowStrip';

export const MainLayout: React.FC = () => {
  const location = useLocation();
  const [presentation, setPresentation] = useState(false);

  useEffect(() => {
    if (!presentation) return;
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setPresentation(false);
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [presentation]);

  const getModuleMeta = (path: string) => {
    if (path.startsWith('/market-intelligence')) return { type: 'preview' as const, name: 'Market Intelligence' };
    if (path.startsWith('/integrations')) return { type: 'roadmap' as const, name: 'CRM Integrations' };
    return null;
  };

  const bannerMeta = getModuleMeta(location.pathname);

  return (
    <div className={`min-h-screen bg-canvas flex flex-row font-sans text-text-primary antialiased ${presentation ? 'presentation-mode' : ''}`}>
      {/* Persistent Left Sidebar */}
      <div className={presentation ? 'hidden' : 'contents'}><Sidebar /></div>

      {/* Main Content Workspace */}
      <div className="flex-1 flex flex-col min-w-0 overflow-x-hidden">
        {/* Sticky Header */}
        <Header presentation={presentation} onTogglePresentation={() => setPresentation(value => !value)} />

        {/* Optional Preview / Roadmap Top Notification Banner */}
        {bannerMeta && <TopBanner type={bannerMeta.type} moduleName={bannerMeta.name} />}

        {/* Page Content Viewport */}
        <main className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto space-y-6">
          <WorkflowStrip />
          <Outlet />
        </main>
      </div>
    </div>
  );
};
