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
  MapPin,
  FileSpreadsheet,
  LogOut,
  Building2
} from 'lucide-react';
import { APP_NAME, COMPANY_NAME } from '../../config/constants';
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
        'bg-[#0B0D13] border-r border-white/5 flex flex-col transition-all duration-200 z-30 shrink-0 select-none h-screen sticky top-0',
        collapsed ? 'w-[72px]' : 'w-[240px]'
      )}
    >
      {/* Brand Header */}
      <div className="h-16 px-4 flex items-center justify-between border-b border-white/5">
        {!collapsed ? (
          <div className="flex items-center gap-2.5 overflow-hidden">
            <div className="w-8 h-8 rounded-xl bg-brand flex items-center justify-center text-white font-bold text-sm shrink-0 shadow-md shadow-brand/30">
              AI
            </div>
            <div className="flex flex-col truncate">
              <span className="text-sm font-bold text-white tracking-tight truncate leading-tight">
                {APP_NAME}
              </span>
              <span className="text-[10px] text-slate-400 font-medium truncate">
                {COMPANY_NAME}
              </span>
            </div>
          </div>
        ) : (
          <div className="w-9 h-9 mx-auto rounded-xl bg-brand flex items-center justify-center text-white font-bold text-sm shrink-0 shadow-md shadow-brand/30">
            AI
          </div>
        )}

        <button
          onClick={() => setCollapsed(!collapsed)}
          className="w-6 h-6 rounded-full bg-white/10 hover:bg-white/20 text-slate-300 hover:text-white flex items-center justify-center transition-all focus-ring hidden sm:flex cursor-pointer"
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <ChevronRight className="w-3.5 h-3.5" /> : <ChevronLeft className="w-3.5 h-3.5" />}
        </button>
      </div>

      {/* Navigation List */}
      <nav className="flex-1 px-3 py-4 space-y-1.5 overflow-y-auto">
        {visibleNavItems.map((item) => {
          const Icon = item.icon;
          const isActive = location.pathname === item.path || (item.path !== '/' && location.pathname.startsWith(item.path));

          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                clsx(
                  'flex items-center gap-3 px-3.5 py-2.5 rounded-2xl text-xs font-semibold transition-all focus-ring group relative',
                  isActive
                    ? 'bg-white text-slate-900 shadow-md'
                    : 'text-slate-400 hover:text-white hover:bg-white/10'
                )
              }
              title={collapsed ? item.label : undefined}
            >
              <Icon
                className={clsx(
                  'w-4 h-4 shrink-0 transition-colors',
                  isActive ? 'text-slate-900' : 'text-slate-400 group-hover:text-white'
                )}
              />
              {!collapsed && (
                <div className="flex items-center justify-between w-full truncate">
                  <span className="truncate">{item.label}</span>
                  {item.badge && (
                    <span
                      className={clsx(
                        'text-[10px] px-2 py-0.5 rounded-full font-bold uppercase tracking-wider',
                        isActive ? 'bg-slate-100 text-slate-800' : 'bg-white/10 text-slate-300'
                      )}
                    >
                      {item.badge}
                    </span>
                  )}
                </div>
              )}
            </NavLink>
          );
        })}
      </nav>

      {/* Sidebar Footer */}
      <div className="p-3 border-t border-white/5 bg-black/20 space-y-3">
        {!collapsed && (
          <>
            {/* Upgrade / Quota Card matching screenshot */}
            <div className="p-3.5 bg-gradient-to-b from-white/10 to-white/5 border border-white/10 rounded-2xl space-y-2.5 text-center">
              <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-amber-400 to-amber-200 text-slate-950 flex items-center justify-center font-bold text-xs mx-auto shadow-md shadow-amber-500/20">
                ★
              </div>
              <div className="space-y-0.5">
                <span className="text-xs font-bold text-white block">Autonomous AI Engine</span>
                <span className="text-[11px] text-slate-400 block num-mono">142 / 500 Voice Mins</span>
              </div>
              <button
                onClick={handleResetDemo}
                className="w-full bg-white text-slate-900 hover:bg-slate-100 font-bold rounded-xl text-xs py-2 shadow-sm transition-all text-center block cursor-pointer"
              >
                Reset Demo State
              </button>
            </div>

            {/* User Profile */}
            {currentUser && (
              <div className="flex items-center justify-between px-1 pt-1">
                <div className="flex items-center gap-2.5 truncate">
                  <div className="w-8 h-8 rounded-full bg-brand text-white font-bold text-xs flex items-center justify-center shrink-0 ring-2 ring-white/10">
                    {getInitials(currentUser.name)}
                  </div>
                  <div className="flex flex-col truncate">
                    <span className="text-xs font-bold text-white truncate">{currentUser.name}</span>
                    <span className="text-[10px] text-slate-400 truncate">{ROLE_LABELS[currentUser.role]}</span>
                  </div>
                </div>
                <button
                  onClick={handleSignOut}
                  className="p-1.5 text-slate-400 hover:text-rose-400 hover:bg-white/10 rounded-xl transition-colors cursor-pointer"
                  title="Sign Out"
                >
                  <LogOut className="w-4 h-4" />
                </button>
              </div>
            )}
          </>
        )}

        {collapsed && (
          <div className="flex flex-col gap-2 items-center">
            <button
              onClick={handleResetDemo}
              className="w-8 h-8 rounded-xl bg-white/10 text-slate-300 hover:text-white hover:bg-white/20 transition-all flex items-center justify-center"
              title="Reset Demo Data"
            >
              <RotateCcw className="w-4 h-4" />
            </button>
            <button
              onClick={handleSignOut}
              className="w-8 h-8 rounded-xl bg-white/10 text-slate-300 hover:text-rose-400 hover:bg-white/20 transition-all flex items-center justify-center"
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
