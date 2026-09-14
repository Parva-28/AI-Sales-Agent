import React, { useEffect, useRef, useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { clsx } from 'clsx';
import {
  BarChart3, Bell, Building2, Compass, CreditCard, Flame, LayoutDashboard, LogOut, Menu, PhoneCall,
  PhoneForwarded, Search, Settings, ShieldCheck, Users, X
} from 'lucide-react';
import { useAuth } from '../../lib/auth';
import { useI18n, UI_LANGUAGES, type UiLanguage } from '../../lib/i18n';
import { api } from '../../lib/api';
import type { AppNotification } from '../../lib/types';
import { daysLeft, timeAgo } from '../../lib/format';

const NAV = [
  { key: 'nav.dashboard', path: '/dashboard', icon: LayoutDashboard },
  { key: 'nav.discover', path: '/discover', icon: Compass },
  { key: 'nav.leads', path: '/leads', icon: Users },
  { key: 'nav.campaigns', path: '/campaigns', icon: PhoneCall },
  { key: 'nav.calls', path: '/calls', icon: PhoneForwarded },
  { key: 'nav.prospects', path: '/prospects', icon: Flame },
  { key: 'nav.analytics', path: '/analytics', icon: BarChart3 }
];
const SECONDARY = [
  { key: 'nav.plans', path: '/plans', icon: CreditCard },
  { key: 'nav.settings', path: '/settings', icon: Settings }
];

const NotificationBell: React.FC = () => {
  const [open, setOpen] = useState(false);
  const [data, setData] = useState<{ items: AppNotification[]; unread: number }>({ items: [], unread: 0 });
  const navigate = useNavigate();
  const ref = useRef<HTMLDivElement>(null);
  const { t } = useI18n();

  const load = () => api.get<{ items: AppNotification[]; unread: number }>('/notifications').then(setData).catch(() => undefined);

  useEffect(() => {
    load();
    const id = setInterval(load, 30000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    const close = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener('mousedown', close);
    return () => document.removeEventListener('mousedown', close);
  }, []);

  const openItem = async (n: AppNotification) => {
    setOpen(false);
    if (!n.read) await api.post(`/notifications/${n.id}/read`).catch(() => undefined);
    load();
    if (n.link) navigate(n.link);
  };

  return (
    <div className="relative" ref={ref}>
      <button
        onClick={() => setOpen((o) => !o)}
        className="relative w-9 h-9 flex items-center justify-center rounded-xl border border-border-hairline bg-surface hover:bg-canvas"
        aria-label={`${t('nav.notifications')} (${data.unread} unread)`}
      >
        <Bell className="w-4 h-4 text-text-secondary" />
        {data.unread > 0 && (
          <span className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 text-[10px] font-bold rounded-full bg-coral text-white flex items-center justify-center">
            {data.unread > 9 ? '9+' : data.unread}
          </span>
        )}
      </button>
      {open && (
        <div className="absolute right-0 mt-2 w-[min(22rem,calc(100vw-2rem))] bg-surface border border-border-hairline rounded-2xl shadow-elevated z-40 overflow-hidden">
          <div className="flex items-center justify-between px-4 py-3 border-b border-border-hairline">
            <span className="text-sm font-semibold">{t('nav.notifications')}</span>
            {data.unread > 0 && (
              <button className="text-xs text-accent hover:underline" onClick={() => api.post('/notifications/read-all').then(load)}>
                Mark all read
              </button>
            )}
          </div>
          <div className="max-h-96 overflow-y-auto divide-y divide-border-hairline">
            {data.items.length === 0 && <p className="p-6 text-center text-sm text-text-muted">You're all caught up.</p>}
            {data.items.map((n) => (
              <button
                key={n.id}
                onClick={() => openItem(n)}
                className={clsx('w-full text-left px-4 py-3 hover:bg-canvas', !n.read && 'bg-accent-tint/30')}
              >
                <div className="flex items-start justify-between gap-2">
                  <span className="text-sm font-medium text-text-primary">{n.title}</span>
                  <span className="text-[11px] text-text-muted whitespace-nowrap">{timeAgo(n.createdAt)}</span>
                </div>
                {n.body && <p className="text-xs text-text-secondary mt-0.5 line-clamp-2">{n.body}</p>}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export const AppLayout: React.FC = () => {
  const { user, tenant, validationStatus, logout } = useAuth();
  const { t, lang, setLang } = useI18n();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [query, setQuery] = useState('');
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => setMobileOpen(false), [location.pathname]);

  const navLink = (item: { key: string; path: string; icon: React.ComponentType<{ className?: string }> }) => {
    const Icon = item.icon;
    return (
      <NavLink
        key={item.path}
        to={item.path}
        className={({ isActive }) =>
          clsx(
            'flex items-center gap-3 px-3 py-2 rounded-xl text-sm transition-colors',
            isActive ? 'bg-brand text-slate-950 font-bold' : 'text-slate-300 hover:bg-white/5 hover:text-white'
          )
        }
      >
        <Icon className="w-4 h-4 shrink-0" />
        <span className="truncate">{t(item.key)}</span>
      </NavLink>
    );
  };

  const sidebar = (
    <div className="flex flex-col h-full">
      <Link to="/dashboard" className="h-16 px-5 flex items-center gap-2.5 border-b border-white/5">
        <span className="w-8 h-8 rounded-xl bg-brand text-slate-950 font-black flex items-center justify-center">▲</span>
        <span className="flex flex-col leading-tight">
          <span className="text-sm font-black text-white tracking-tight">AI Sales Agent</span>
          <span className="text-[10px] text-slate-400 truncate max-w-[10rem]">{tenant?.name}</span>
        </span>
      </Link>
      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {NAV.map(navLink)}
        <div className="pt-4 mt-4 border-t border-white/5 space-y-1">
          {SECONDARY.map(navLink)}
          {user?.role === 'platform_admin' && navLink({ key: 'nav.admin', path: '/admin', icon: ShieldCheck })}
        </div>
      </nav>
      <div className="p-3 border-t border-white/5">
        <div className="flex items-center gap-2.5 px-2 py-2">
          <span className="w-8 h-8 rounded-full bg-white/10 text-white text-xs font-bold flex items-center justify-center">
            {user?.name
              .split(' ')
              .map((p) => p[0])
              .join('')
              .slice(0, 2)
              .toUpperCase()}
          </span>
          <span className="flex-1 min-w-0">
            <span className="block text-xs font-semibold text-white truncate">{user?.name}</span>
            <span className="block text-[10px] text-slate-400 truncate">{user?.email}</span>
          </span>
          <button onClick={logout} className="p-1.5 text-slate-400 hover:text-white rounded-lg" aria-label={t('common.signOut')} title={t('common.signOut')}>
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );

  const trialDays = tenant?.plan === 'trial' ? daysLeft(tenant.trialEndsAt) : null;

  return (
    <div className="min-h-screen flex bg-canvas">
      <aside className="hidden lg:block w-60 shrink-0 bg-darknav h-screen sticky top-0">{sidebar}</aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div className="absolute inset-0 bg-slate-900/50" onClick={() => setMobileOpen(false)} />
          <aside className="absolute left-0 top-0 bottom-0 w-64 bg-darknav">
            <button onClick={() => setMobileOpen(false)} className="absolute top-4 right-3 p-1.5 text-slate-300" aria-label="Close menu">
              <X className="w-5 h-5" />
            </button>
            {sidebar}
          </aside>
        </div>
      )}

      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-30 h-16 bg-surface/95 backdrop-blur border-b border-border-hairline px-4 sm:px-6 flex items-center gap-3 pt-[env(safe-area-inset-top)]">
          <button onClick={() => setMobileOpen(true)} className="lg:hidden p-2 -ml-2 rounded-lg hover:bg-canvas" aria-label="Open menu">
            <Menu className="w-5 h-5" />
          </button>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (query.trim()) navigate(`/leads?q=${encodeURIComponent(query.trim())}`);
            }}
            className="relative flex-1 max-w-md"
          >
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={t('common.search')}
              className="w-full pl-9 pr-3 py-2 text-sm bg-canvas border border-border-hairline rounded-xl focus:outline-none focus:border-accent focus:bg-white"
            />
          </form>
          <div className="flex-1 hidden sm:block" />
          <select
            value={lang}
            onChange={(e) => setLang(e.target.value as UiLanguage)}
            className="text-xs bg-surface border border-border-hairline rounded-xl px-2 py-2 cursor-pointer"
            aria-label="Interface language"
          >
            {UI_LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>
                {l.label}
              </option>
            ))}
          </select>
          <NotificationBell />
        </header>

        {trialDays !== null && (
          <div className="bg-accent text-white text-xs sm:text-sm px-4 py-2 flex items-center justify-center gap-3">
            <span>
              <strong>{trialDays}</strong> {t('common.trialLeft')}
            </span>
            <Link to="/plans" className="underline font-semibold">
              {t('common.upgrade')}
            </Link>
          </div>
        )}
        {validationStatus === 'needs_review' && (
          <div className="bg-warning-tint text-amber-900 text-xs sm:text-sm px-4 py-2 text-center border-b border-amber-200">
            <Building2 className="w-3.5 h-3.5 inline mr-1.5 -mt-0.5" />
            Your offering is being reviewed by our team. Lead discovery works now; AI calling unlocks after approval.
          </div>
        )}
        {validationStatus === 'rejected' && (
          <div className="bg-coral-tint text-rose-900 text-xs sm:text-sm px-4 py-2 text-center border-b border-rose-200">
            Your offering was not approved for AI selling.{' '}
            <Link to="/settings?tab=business" className="underline font-semibold">
              Review details
            </Link>
          </div>
        )}

        <main className="flex-1 w-full max-w-[1400px] mx-auto p-4 sm:p-6 space-y-6 pb-[calc(1.5rem+env(safe-area-inset-bottom))]">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
