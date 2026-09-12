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
  Building2,
  CreditCard
} from 'lucide-react';
import { APP_NAME } from '../../config/constants';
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
    { label: 'Pricing & Plans', path: '/pricing', icon: CreditCard, full: true, badge: 'New' },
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
        'bg-[#11161F] border-r border-[#1E2430] flex flex-col transition-all duration-200 z-30 shrink-0 select-none h-screen sticky top-0',
        collapsed ? 'w-[72px]' : 'w-[240px]'
      )}
    >
      {/* Brand Header with OnPoint CRM Style Geometric Icon */}
      <div className="h-16 px-4 flex items-center justify-between border-b border-[#1E2430]">
        {!collapsed ? (
          <div className="flex items-center gap-2.5 overflow-hidden">
            <div className="w-8 h-8 rounded-xl bg-brand flex items-center justify-center text-slate-950 font-black text-sm shrink-0 shadow-md shadow-brand/20">
              <span className="tracking-tighter">▲</span>
            </div>
            <div className="flex flex-col truncate">
              <span className="text-sm font-black text-white tracking-tight truncate leading-tight flex items-center gap-1.5">
                ONPOINT <span className="text-[10px] font-bold text-brand bg-brand/15 px-1.5 py-0.2 rounded">CRM</span>
              </span>
              <span className="text-[10px] text-slate-400 font-medium truncate">
                {APP_NAME}
              </span>
            </div>
          </div>
        ) : (
          <div className="w-9 h-9 mx-auto rounded-xl bg-brand flex items-center justify-center text-slate-950 font-black text-sm shrink-0 shadow-md shadow-brand/20">
            ▲
          </div>
        )}

        <button
          onClick={() => setCollapsed(!collapsed)}
          className="w-6 h-6 rounded-full bg-white/5 hover:bg-white/10 text-slate-400 hover:text-white flex items-center justify-center transition-all focus-ring hidden sm:flex cursor-pointer border border-white/5"
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <ChevronRight className="w-3.5 h-3.5" /> : <ChevronLeft className="w-3.5 h-3.5" />}
        </button>
      </div>

      {/* Navigation List with OnPoint Neon Lime Active Pill */}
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
                  'flex items-center gap-3 px-3.5 py-2.5 rounded-2xl text-xs font-semibold transition-all duration-150 focus-ring group relative',
                  isActive
                    ? 'bg-brand text-slate-950 font-bold shadow-sm shadow-brand/20'
                    : 'text-[#8E95A5] hover:text-white hover:bg-white/5'
                )
              }
              title={collapsed ? item.label : undefined}
            >
              <Icon
                className={clsx(
                  'w-4 h-4 shrink-0 transition-colors',
                  isActive ? 'text-slate-950' : 'text-[#8E95A5] group-hover:text-white'
                )}
              />
              {!collapsed && (
                <div className="flex items-center justify-between w-full truncate">
                  <span className="truncate">{item.label}</span>
                  {item.badge && (
                    <span
                      className={clsx(
                        'text-[10px] px-2 py-0.5 rounded-full font-bold uppercase tracking-wider',
                        isActive ? 'bg-slate-950/15 text-slate-950' : 'bg-white/10 text-slate-300'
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
      <div className="p-3 border-t border-[#1E2430] bg-black/20 space-y-3">
        {!collapsed && (
          <>
            {/* Upgrade / Quota Card */}
            <div className="p-3.5 bg-gradient-to-b from-white/[0.07] to-white/[0.02] border border-[#1E2430] rounded-2xl space-y-2.5 text-center">
              <div className="w-8 h-8 rounded-full bg-brand text-slate-950 flex items-center justify-center font-bold text-xs mx-auto shadow-md shadow-brand/20">
                ★
              </div>
              <div className="space-y-0.5">
                <span className="text-xs font-bold text-white block">Autonomous AI Engine</span>
                <span className="text-[11px] text-slate-400 block num-mono">142 / 500 Voice Mins</span>
              </div>
              <div className="flex items-center gap-2 pt-1">
                <NavLink
                  to="/pricing"
                  className="flex-1 bg-accent hover:bg-accent-hover text-white font-bold rounded-xl text-[11px] py-2 shadow-sm transition-all text-center block"
                >
                  Upgrade Plan
                </NavLink>
                <button
                  onClick={handleResetDemo}
                  className="bg-white/5 hover:bg-white/10 text-slate-300 hover:text-white rounded-xl text-[11px] font-semibold py-2 px-2.5 transition-all cursor-pointer border border-white/5"
                  title="Reset Demo State"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            {/* User Profile */}
            {currentUser && (
              <div className="flex items-center justify-between px-1 pt-1">
                <div className="flex items-center gap-2.5 truncate">
                  <div className="w-8 h-8 rounded-full bg-brand text-slate-950 font-black text-xs flex items-center justify-center shrink-0 ring-2 ring-brand/30">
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
