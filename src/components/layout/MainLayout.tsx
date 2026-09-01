import React from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { Header } from './Header';
import { TopBanner } from './TopBanner';

export const MainLayout: React.FC = () => {
  const location = useLocation();

  const getModuleMeta = (path: string) => {
    if (path.startsWith('/market-intelligence')) return { type: 'preview' as const, name: 'Market Intelligence' };
    if (path.startsWith('/integrations')) return { type: 'roadmap' as const, name: 'CRM Integrations' };
    if (path.startsWith('/admin')) return { type: 'roadmap' as const, name: 'Admin & RBAC' };
    return null;
  };

  const bannerMeta = getModuleMeta(location.pathname);

  return (
    <div className="min-h-screen bg-canvas flex flex-row font-sans text-text-primary antialiased">
      {/* Persistent Left Sidebar */}
      <Sidebar />

      {/* Main Content Workspace */}
      <div className="flex-1 flex flex-col min-w-0 overflow-x-hidden">
        {/* Sticky Header */}
        <Header />

        {/* Optional Preview / Roadmap Top Notification Banner */}
        {bannerMeta && <TopBanner type={bannerMeta.type} moduleName={bannerMeta.name} />}

        {/* Page Content Viewport */}
        <main className="flex-1 p-6 max-w-[1440px] w-full mx-auto space-y-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
