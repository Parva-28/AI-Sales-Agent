import React, { useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { clsx } from 'clsx';
import {
  LayoutDashboard,
  Compass,
  Users,
  PhoneCall,
  BarChart3,
  Globe2,
  Boxes,
  ShieldCheck,
  Settings,
  RotateCcw,
  ChevronLeft,
  ChevronRight,
  Mic,
  MapPin,
  FileSpreadsheet,
  LogOut,
  Building2
} from 'lucide-react';
import { APP_NAME, COMPANY_NAME } from '../../config/constants';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import { apiAdapter } from '../../services/apiAdapter';
import { authAdapter } from '../../services/authAdapter';
import type { UserRole } from '../../types';

const ROLE_LABELS: Record<UserRole, string> = {
  individual: 'Individual Workspace',
  business: 'Business Workspace',
  admin: 'Platform Admin'
};

const getInitials = (name: string) =>
  name
    .split(' ')
    .map((part) => part[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

export const Sidebar: React.FC = () => {
  const [collapsed, setCollapsed] = useState(false);
  const location = useLocation();
  const currentUser = authAdapter.getCurrentUser();
  const role = currentUser?.role ?? null;

  const handleResetDemo = () => {
    if (confirm("Reset demo data back to initial seeded state?")) {
      apiAdapter.resetDemo();
      window.location.href = "/dashboard";
    }
  };

  const handleSignOut = () => {
    authAdapter.signOut();
    window.location.href = "/signin";
  };

  const navItems: { label: string; path: string; icon: typeof LayoutDashboard; full?: boolean; badge?: string; roles?: UserRole[] }[] = [
    { label: 'Overview', path: '/dashboard', icon: LayoutDashboard, full: true },
    { label: 'Lead Discovery', path: '/discover', icon: Compass, full: true },
    { label: 'Leads', path: '/leads', icon: Users, full: true },
    { label: 'Voice Campaigns', path: '/campaigns', icon: PhoneCall, full: true },
    { label: 'Analytics', path: '/analytics', icon: BarChart3, full: true },
    { label: 'Team & Org', path: '/team', icon: Building2, roles: ['business', 'admin'] },
    { label: 'Market Intelligence', path: '/market-intelligence', icon: Globe2, badge: 'Preview' },
    { label: 'Imports & Exports', path: '/imports-exports', icon: FileSpreadsheet, full: true },
    { label: 'Integrations (CRM)', path: '/integrations', icon: Boxes, badge: 'Roadmap' },
    { label: 'Admin', path: '/admin', icon: ShieldCheck, roles: ['admin'] },
    { label: 'Roadmap', path: '/roadmap', icon: MapPin, full: true },
    { label: 'Settings', path: '/settings', icon: Settings, full: true }
  ];

  const visibleNavItems = navItems.filter((item) => !item.roles || (role && item.roles.includes(role)));

  return (
    <aside
      className={clsx(
        'bg-surface border-r border-border-hairline flex flex-col transition-all duration-200 z-30 shrink-0 select-none h-screen sticky top-0',
        collapsed ? 'w-[72px]' : 'w-[240px]'
      )}
    >
      {/* Brand Header */}
      <div className="h-16 px-4 flex items-center justify-between border-b border-border-hairline">
        {!collapsed ? (
          <div className="flex items-center gap-2.5 overflow-hidden">
            <div className="w-8 h-8 rounded-ctrl bg-brand flex items-center justify-center text-white font-bold text-sm shrink-0">
              AI
            </div>
            <div className="flex flex-col truncate">
              <span className="text-sm font-semibold text-text-primary tracking-tight truncate leading-tight">
                {APP_NAME}
              </span>
              <span className="text-[10px] text-text-muted font-medium truncate">
                {COMPANY_NAME}
              </span>
            </div>
          </div>
        ) : (
          <div className="w-9 h-9 mx-auto rounded-ctrl bg-brand flex items-center justify-center text-white font-bold text-sm shrink-0">
            AI
          </div>
        )}

        <button
          onClick={() => setCollapsed(!collapsed)}
          className="p-1 text-text-muted hover:text-text-primary hover:bg-canvas rounded-ctrl transition-colors focus-ring hidden sm:block"
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
      </div>

      {/* Navigation List */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {visibleNavItems.map((item) => {
          const Icon = item.icon;
          const isActive = location.pathname === item.path || (item.path !== '/' && location.pathname.startsWith(item.path));

          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                clsx(
                  'flex items-center gap-3 px-3 py-2 rounded-ctrl text-xs font-medium transition-colors focus-ring group relative',
                  isActive
                    ? 'bg-brand-tint text-brand font-semibold'
                    : 'text-text-secondary hover:bg-canvas hover:text-text-primary'
                )
              }
              title={collapsed ? item.label : undefined}
            >
              <Icon
                className={clsx(
                  'w-4 h-4 shrink-0 transition-colors',
                  isActive ? 'text-brand' : 'text-text-muted group-hover:text-text-secondary'
                )}
              />
              {!collapsed && (
                <div className="flex items-center justify-between w-full truncate">
                  <span className="truncate">{item.label}</span>
                  {item.badge && (
                    <Badge variant={item.badge === 'Preview' ? 'evidence' : 'muted'} size="sm">
                      {item.badge}
                    </Badge>
                  )}
                </div>
              )}
            </NavLink>
          );
        })}
      </nav>

      {/* Sidebar Footer */}
      <div className="p-3 border-t border-border-hairline bg-canvas/60 space-y-3">
        {!collapsed && (
          <>
            {/* Voice Quota Card */}
            <div className="p-2.5 bg-surface border border-border-hairline rounded-ctrl space-y-1.5">
              <div className="flex items-center justify-between text-[11px]">
                <span className="font-medium text-text-secondary flex items-center gap-1">
                  <Mic className="w-3 h-3 text-brand" /> Voice Minutes
                </span>
                <span className="num-mono text-text-primary font-semibold">142 / 500</span>
              </div>
              <div className="w-full bg-canvas h-1.5 rounded-full overflow-hidden">
                <div className="bg-brand h-full rounded-full" style={{ width: '28%' }} />
              </div>
            </div>

            {/* User Profile */}
            {currentUser && (
              <div className="flex items-center gap-2.5 px-1 py-0.5">
                <div className="w-7 h-7 rounded-full bg-brand-tint text-brand font-semibold text-xs flex items-center justify-center shrink-0 border border-brand/20">
                  {getInitials(currentUser.name)}
                </div>
                <div className="flex flex-col truncate">
                  <span className="text-xs font-semibold text-text-primary truncate">{currentUser.name}</span>
                  <span className="text-[10px] text-text-muted truncate">{ROLE_LABELS[currentUser.role]} · {currentUser.orgName}</span>
                </div>
              </div>
            )}

            {/* Reset Demo / Sign Out */}
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                className="flex-1 text-xs text-text-secondary hover:text-danger hover:border-danger/30"
                leftIcon={<RotateCcw className="w-3.5 h-3.5" />}
                onClick={handleResetDemo}
              >
                Reset Demo
              </Button>
              <button
                onClick={handleSignOut}
                className="p-2 text-text-muted hover:text-danger hover:bg-surface border border-border-hairline rounded-ctrl transition-colors focus-ring shrink-0"
                title="Sign Out"
                aria-label="Sign Out"
              >
                <LogOut className="w-3.5 h-3.5" />
              </button>
            </div>
          </>
        )}

        {collapsed && (
          <div className="flex flex-col gap-1.5 items-center">
            <button
              onClick={handleResetDemo}
              className="w-full p-2 text-text-muted hover:text-danger hover:bg-surface rounded-ctrl transition-colors flex justify-center"
              title="Reset Demo Data"
            >
              <RotateCcw className="w-4 h-4" />
            </button>
            <button
              onClick={handleSignOut}
              className="w-full p-2 text-text-muted hover:text-danger hover:bg-surface rounded-ctrl transition-colors flex justify-center"
              title="Sign Out"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        )}
      </div>
    </aside>
  );
};
