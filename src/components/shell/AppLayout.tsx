import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { clsx } from 'clsx';
import { AgentAvatar } from '../ui/AgentAvatar';
import {
  BarChart3, Bell, Briefcase, Building2, CalendarClock, ClipboardCheck, Compass, CreditCard, Flame, Headphones, HelpCircle,
  IdCard, LayoutDashboard, LogOut, MailCheck, Menu, MessagesSquare, PhoneCall, PhoneForwarded, PhoneOff, Plug, ScrollText,
  Search, Settings, ShieldCheck, UserSearch, Users, X
} from 'lucide-react';
import { useAuth } from '../../lib/auth';
import { usePersona } from '../../lib/persona';
import { hasTranslation, useI18n, UI_LANGUAGES, type UiLanguage } from '../../lib/i18n';
import { api, errorText } from '../../lib/api';
import type { AppNotification, Tenant } from '../../lib/types';
import { daysLeft, timeAgo } from '../../lib/format';
import { COMPANY_TOUR, INDIVIDUAL_TOUR, markTourSeen, tourSeen } from '../../lib/tour';
import { TourSpotlight, TourWelcome } from './GuidedTour';

type NavItem = { key: string; path: string; icon: React.ComponentType<{ className?: string }> };
type NavSection = { code: string; title: string; items: NavItem[] };

// Three interfaces, one terminal grammar: numbered modules down the rail.
const COMPANY_SECTIONS: NavSection[] = [
  {
    code: '01',
    title: 'DISCOVERY',
    items: [
      { key: 'nav.dashboard', path: '/dashboard', icon: LayoutDashboard },
      { key: 'nav.discover', path: '/discover', icon: Compass }
    ]
  },
  {
    code: '02',
    title: 'PIPELINE',
    items: [
      { key: 'nav.leads', path: '/leads', icon: Users },
      { key: 'nav.prospects', path: '/prospects', icon: Flame },
      { key: 'nav.campaigns', path: '/campaigns', icon: PhoneCall }
    ]
  },
  {
    code: '03',
    title: 'TALENT',
    items: [
      { key: 'nav.talent', path: '/talent', icon: UserSearch },
      { key: 'nav.matches', path: '/matches', icon: MessagesSquare },
      { key: 'nav.meetings', path: '/meetings', icon: CalendarClock }
    ]
  },
  {
    code: '04',
    title: 'VOICE ENGINE',
    items: [
      { key: 'nav.calls', path: '/calls', icon: PhoneForwarded },
      { key: 'nav.callOutcomes', path: '/call-outcomes', icon: ClipboardCheck },
      { key: 'nav.testCall', path: '/test-call', icon: Headphones },
      { key: 'nav.approvals', path: '/approvals', icon: MailCheck }
    ]
  },
  {
    code: '05',
    title: 'ANALYTICS',
    items: [
      { key: 'nav.analytics', path: '/analytics', icon: BarChart3 },
      { key: 'nav.integrations', path: '/settings?tab=integrations', icon: Plug }
    ]
  },
  {
    code: '06',
    title: 'ADMIN',
    items: [
      { key: 'nav.plans', path: '/plans', icon: CreditCard },
      { key: 'nav.settings', path: '/settings', icon: Settings }
    ]
  }
];

const INDIVIDUAL_SECTIONS: NavSection[] = [
  {
    code: '01',
    title: 'DISCOVERY',
    items: [
      { key: 'nav.dashboard', path: '/dashboard', icon: LayoutDashboard },
      { key: 'nav.discover', path: '/discover', icon: Compass }
    ]
  },
  {
    code: '02',
    title: 'PIPELINE',
    items: [
      { key: 'nav.leads', path: '/leads', icon: Briefcase },
      { key: 'nav.matches', path: '/matches', icon: Building2 },
      { key: 'nav.meetings', path: '/meetings', icon: CalendarClock }
    ]
  },
  {
    code: '03',
    title: 'VOICE ENGINE',
    items: [
      { key: 'nav.calls', path: '/calls', icon: PhoneForwarded },
      { key: 'nav.callOutcomes', path: '/call-outcomes', icon: ClipboardCheck },
      { key: 'nav.testCall', path: '/test-call', icon: Headphones }
    ]
  },
  {
    code: '04',
    title: 'PROFILE',
    items: [{ key: 'nav.myProfile', path: '/my-profile', icon: IdCard }]
  },
  {
    code: '05',
    title: 'ACCOUNT',
    items: [
      { key: 'nav.plans', path: '/plans', icon: CreditCard },
      { key: 'nav.settings', path: '/settings', icon: Settings }
    ]
  }
];

const ADMIN_SECTIONS: NavSection[] = [
  {
    code: '01',
    title: 'PLATFORM',
    items: [
      { key: 'nav.admin.overview', path: '/admin?tab=overview', icon: LayoutDashboard },
      { key: 'nav.admin.tenants', path: '/admin?tab=tenants', icon: Building2 },
      { key: 'nav.admin.approvals', path: '/admin?tab=approvals', icon: ShieldCheck },
      { key: 'nav.admin.fraud', path: '/admin?tab=fraud', icon: Flame },
      { key: 'nav.admin.audit', path: '/admin?tab=audit', icon: ScrollText }
    ]
  },
  {
    code: '02',
    title: 'WORKSPACE',
    items: [{ key: 'nav.dashboard', path: '/dashboard', icon: LayoutDashboard }]
  }
];

const SECTION_TITLES: { match: string; label: string }[] = [
  { match: '/dashboard', label: 'OVERVIEW' },
  { match: '/discover', label: 'LEAD_DISCOVERY' },
  { match: '/leads', label: 'LEAD_MGMT' },
  { match: '/talent', label: 'TALENT_SEARCH' },
  { match: '/matches', label: 'CONVERSATIONS' },
  { match: '/meetings', label: 'MEETINGS' },
  { match: '/campaigns', label: 'CAMPAIGNS' },
  { match: '/calls', label: 'VOICE_AGENTS' },
  { match: '/test-call', label: 'LIVE_CALL_DEMO' },
  { match: '/prospects', label: 'QUALIFICATION' },
  { match: '/analytics', label: 'ANALYTICS' },
  { match: '/my-profile', label: 'MY_PROFILE' },
  { match: '/settings', label: 'SETTINGS' },
  { match: '/plans', label: 'BILLING' },
  { match: '/admin', label: 'ADMIN_CONSOLE' }
];

const SysClock: React.FC = () => {
  const { t } = useI18n();
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(id);
  }, []);
  return (
    <span className="hidden md:inline-flex items-center gap-1.5 px-2.5 py-1.5 border border-ink bg-surface term-label text-text-secondary">
      {t('SYS.TIME')}
      <span className="num-mono text-text-primary">{now.toLocaleTimeString('en-GB')}</span>
    </span>
  );
};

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
        className="relative w-9 h-9 flex items-center justify-center border border-ink bg-surface hover:bg-surface-dim focus-ring"
        aria-label={`${t('nav.notifications')} (${t('{n} unread', { n: data.unread })})`}
      >
        <Bell className="w-4 h-4 text-text-secondary" />
        {data.unread > 0 && (
          <span className="absolute -top-1.5 -right-1.5 min-w-[18px] h-[18px] px-1 text-[10px] font-mono font-bold border border-ink bg-coral text-ink flex items-center justify-center">
            {data.unread > 9 ? '9+' : data.unread}
          </span>
        )}
      </button>
      {open && (
        <div className="absolute right-0 mt-2 w-[min(22rem,calc(100vw-2rem))] bg-surface border-[1.5px] border-ink shadow-elevated z-40">
          <div className="flex items-center justify-between px-4 py-2.5 border-b-[1.5px] border-ink bg-surface-dim">
            <span className="term-label">{t('nav.notifications')}</span>
            {data.unread > 0 && (
              <button className="term-label text-accent hover:underline" onClick={() => api.post('/notifications/read-all').then(load)}>
                {t('Mark all read')}
              </button>
            )}
          </div>
          <div className="max-h-96 overflow-y-auto divide-y divide-ink/15">
            {data.items.length === 0 && <p className="p-6 text-center text-sm text-text-muted">{t("You're all caught up.")}</p>}
            {data.items.map((n) => (
              <button
                key={n.id}
                onClick={() => openItem(n)}
                className={clsx('w-full text-left px-4 py-3 hover:bg-surface-dim', !n.read && 'bg-accent-tint')}
              >
                <div className="flex items-start justify-between gap-2">
                  <span className="text-sm font-semibold text-text-primary">{n.title}</span>
                  <span className="term-label text-text-muted whitespace-nowrap">{timeAgo(n.createdAt)}</span>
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

/**
 * "I'm taking live transfers" in one tap. When it is off, a caller who asks the AI
 * for a person is promised a call back instead of being put through.
 */
const TransferSwitch: React.FC = () => {
  const { user, tenant, setTenant } = useAuth();
  const { t } = useI18n();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  if (!tenant?.handoffConfigured || user?.role !== 'owner') return null;
  const on = !!tenant.handoffAvailable;
  const toggle = async () => {
    setBusy(true);
    setError(null);
    try {
      setTenant(await api.put<Tenant>('/workspace/handoff/availability', { available: !on }));
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };
  const Icon = on ? PhoneForwarded : PhoneOff;
  return (
    <button
      type="button"
      role="switch"
      aria-checked={on}
      disabled={busy}
      onClick={toggle}
      title={error || (on ? t('You are taking live transfers. Tap to stop.') : t('Live transfers are off. Tap to take them.'))}
      className={clsx(
        'flex items-center gap-1.5 h-9 px-2 border border-ink term-label focus-ring disabled:opacity-60',
        on ? 'bg-brand text-ink' : 'bg-surface text-text-secondary hover:bg-surface-dim',
        error && 'border-danger'
      )}
    >
      <Icon className="w-3.5 h-3.5" />
      <span className="hidden md:inline">{on ? t('Transfers on') : t('Transfers off')}</span>
    </button>
  );
};

export const AppLayout: React.FC<{ variant?: 'app' | 'admin' }> = ({ variant = 'app' }) => {
  const { user, tenant, validationStatus, logout } = useAuth();
  const { individual } = usePersona();
  const admin = variant === 'admin';
  const sections = admin ? ADMIN_SECTIONS : individual ? INDIVIDUAL_SECTIONS : COMPANY_SECTIONS;
  const { t, lang, setLang } = useI18n();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [query, setQuery] = useState('');
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  // The guided tour: offered once on a first visit, and replayable from the top bar.
  // The signed-in user is known before this layout first renders (RequireAuth waits).
  const tourAllowed = !admin && !!user && user.role !== 'platform_admin';
  const [tour, setTour] = useState<'off' | 'offer' | 'running'>(() =>
    tourAllowed && !tourSeen(user?.id) ? 'offer' : 'off'
  );
  const startTour = () => {
    // On a phone the menu lives in the drawer, so open it for the tour to light up.
    if (window.innerWidth < 1024) setMobileOpen(true);
    setTour('running');
  };
  const endTour = useCallback(
    (outcome: 'finished' | 'skipped' | 'declined') => {
      markTourSeen(user?.id, outcome);
      setTour('off');
      if (outcome !== 'declined' && window.innerWidth < 1024) setMobileOpen(false);
    },
    [user?.id]
  );
  const declineTour = useCallback(() => endTour('declined'), [endTour]);

  const label = (item: NavItem) =>
    t(individual && hasTranslation(`${item.key}.individual`) ? `${item.key}.individual` : item.key);

  const navLink = (item: NavItem) => {
    const Icon = item.icon;
    const [itemPath, itemQuery] = item.path.split('?');
    const itemTab = new URLSearchParams(itemQuery || '').get('tab');
    const currentTab = new URLSearchParams(location.search).get('tab');
    const onPath = location.pathname === itemPath || location.pathname.startsWith(`${itemPath}/`);
    const active = onPath && (!itemTab || itemTab === (currentTab || 'overview'));
    return (
      <NavLink
        key={item.path}
        to={item.path}
        data-tour={item.key}
        className={clsx(
          'flex items-center gap-2.5 px-2.5 py-2 text-[12px] border transition-colors',
          active
            ? 'bg-brand text-ink font-bold border-ink'
            : 'text-text-primary border-transparent hover:bg-ink/5 hover:text-ink hover:border-ink/20'
        )}
      >
        <Icon className="w-3.5 h-3.5 shrink-0" />
        <span className="truncate">{label(item)}</span>
      </NavLink>
    );
  };

  const trialDays = tenant?.plan === 'trial' ? daysLeft(tenant.trialEndsAt) : null;

  const sidebar = (
    <div className="flex flex-col h-full">
      <div className="px-3 py-2 border-b border-white/10 bg-ink flex items-center justify-between">
        <span className="term-label text-priority">{t('V2.4 · RT-VOICE')}</span>
        <span className="w-2 h-2 bg-priority" aria-hidden />
      </div>

      <Link to="/dashboard" className="px-4 py-3.5 border-b border-white/10 bg-ink focus-visible:outline-priority flex items-center gap-3">
        <AgentAvatar className="w-9 h-9" onDark />
        <span className="min-w-0">
          <span className="block font-display text-lg font-bold tracking-tight text-priority">
            {t('KHOJ.AI')} <span className="text-white script-indic">{t('खोज.AI')}</span>
          </span>
          <span className="block term-label text-surface-dim mt-1 leading-relaxed">
            {t(admin ? 'PLATFORM CONTROL // DEVELOPER' : individual ? 'WORK DISCOVERY // YOUR AGENT' : 'AUTONOMOUS WORK DISCOVERY & RECON')}
          </span>
        </span>
      </Link>

      <nav className="flex-1 overflow-y-auto px-2.5 py-3 space-y-4">
        {sections.map((section) => (
          <div key={section.code} className="space-y-1">
            <p className="term-label text-text-secondary px-2.5 pb-1">
              ▪ {section.code} // {t(section.title)}
            </p>
            {section.items.map(navLink)}
          </div>
        ))}
        {!admin && user?.role === 'platform_admin' && (
          <div className="space-y-1">
            <p className="term-label text-text-secondary px-2.5 pb-1">▪ 99 // {t('PLATFORM')}</p>
            {navLink({ key: 'nav.admin', path: '/admin', icon: ShieldCheck })}
          </div>
        )}
      </nav>

      {/* A platform admin has no workspace of their own, so a trial countdown and an
          Upgrade button here are meaningless — and read as a bug. */}
      <div className={clsx('m-2.5 border border-ink/20 bg-ink/5 p-3', admin && 'hidden')}>
        <p className="term-label text-success flex items-center gap-1.5">
          <span className="w-1.5 h-1.5 bg-brand" aria-hidden /> {t(trialDays !== null ? 'TRIAL ACTIVE' : 'WORKSPACE')}
        </p>
        <p className="text-[11px] text-text-secondary mt-1.5 leading-snug">
          {trialDays !== null ? (
            <>
              <strong className="num-mono text-ink">{trialDays}</strong> {t('common.trialLeft')}
            </>
          ) : (
            <span className="uppercase font-mono text-[10px] tracking-term text-ink">{t('{plan} plan', { plan: tenant?.plan ?? '' })}</span>
          )}
        </p>
        {trialDays !== null && (
          <Link
            to="/plans"
            className="mt-2.5 block text-center bg-priority text-ink border border-ink font-mono text-[10px] font-bold uppercase tracking-term py-1.5 press shadow-xs"
          >
            {t('common.upgrade')}
          </Link>
        )}
      </div>
    </div>
  );

  const section = t(SECTION_TITLES.find((s) => location.pathname.startsWith(s.match))?.label || 'TERMINAL');

  return (
    <div className="min-h-screen flex bg-canvas">
      <aside className="hidden lg:block w-60 shrink-0 bg-surface h-screen sticky top-0 border-r-[1.5px] border-ink">{sidebar}</aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div className="absolute inset-0 bg-ink/60" onClick={() => setMobileOpen(false)} />
          <aside className="absolute left-0 top-0 bottom-0 w-64 bg-surface border-r-[1.5px] border-ink flex flex-col">
            <button onClick={() => setMobileOpen(false)} className="absolute top-2.5 right-3 p-1.5 text-surface-dim focus-visible:outline-priority z-10" aria-label={t('Close menu')}>
              <X className="w-5 h-5" />
            </button>
            <div className="flex-1 min-h-0 overflow-y-auto">{sidebar}</div>
            <div
              className="flex shrink-0 border-t-[1.5px] border-ink bg-surface pb-[env(safe-area-inset-bottom)]"
              role="group"
              aria-label={t('Interface language')}
            >
              {UI_LANGUAGES.map((l) => (
                <button
                  key={l.code}
                  onClick={() => setLang(l.code)}
                  aria-pressed={lang === l.code}
                  className={clsx(
                    'flex-1 px-2 py-3 font-mono text-[10px] font-semibold uppercase tracking-term border-ink',
                    l.code !== UI_LANGUAGES[0].code && 'border-l',
                    lang === l.code ? 'bg-accent text-white' : 'bg-surface text-text-secondary'
                  )}
                >
                  {l.code}
                </button>
              ))}
            </div>
          </aside>
        </div>
      )}

      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-30 bg-surface border-b-[1.5px] border-ink px-3 sm:px-4 py-2 flex items-center gap-2 pt-[calc(0.5rem+env(safe-area-inset-top))]">
          <button onClick={() => setMobileOpen(true)} className="lg:hidden p-2 -ml-1 border border-ink" aria-label={t('Open menu')}>
            <Menu className="w-4 h-4" />
          </button>

          <span className="hidden sm:inline-flex items-center gap-2 term-label text-text-secondary">
            {t('KHOJ_OS')}
            <span className="px-2 py-1 border border-ink bg-surface-dim text-text-primary">{section}</span>
          </span>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (query.trim()) navigate(`/leads?q=${encodeURIComponent(query.trim())}`);
            }}
            className={clsx('relative flex-1 max-w-xs ml-auto sm:ml-4', admin && 'hidden')}
          >
            <Search className="w-3.5 h-3.5 text-text-muted absolute left-2.5 top-1/2 -translate-y-1/2" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={t('common.search')}
              className="w-full pl-8 pr-2 py-1.5 font-mono text-xs bg-surface border border-ink placeholder:text-text-muted focus:outline-none focus:shadow-xs"
            />
          </form>

          <div className="hidden lg:flex border border-ink" role="group" aria-label={t('Interface language')}>
            {UI_LANGUAGES.map((l) => (
              <button
                key={l.code}
                onClick={() => setLang(l.code as UiLanguage)}
                aria-pressed={lang === l.code}
                className={clsx(
                  'px-2 py-1.5 font-mono text-[10px] font-semibold uppercase tracking-term border-ink',
                  l.code !== UI_LANGUAGES[0].code && 'border-l',
                  lang === l.code ? 'bg-accent text-white' : 'bg-surface text-text-secondary hover:bg-surface-dim'
                )}
              >
                {l.code}
              </button>
            ))}
          </div>

          {!admin && <TransferSwitch />}
          <SysClock />
          {tourAllowed && (
            <button
              type="button"
              onClick={startTour}
              className="w-9 h-9 flex items-center justify-center border border-ink bg-surface hover:bg-surface-dim focus-ring"
              aria-label={t('Take the tour')}
              title={t('Take the tour')}
            >
              <HelpCircle className="w-4 h-4 text-text-secondary" />
            </button>
          )}
          <NotificationBell />

          <div className="flex items-center border border-ink bg-surface">
            <span className="w-8 h-8 flex items-center justify-center bg-accent text-white font-mono text-[10px] font-bold">
              {user?.name
                .split(' ')
                .map((p) => p[0])
                .join('')
                .slice(0, 2)
                .toUpperCase()}
            </span>
            <button
              onClick={logout}
              className="px-2 py-2 border-l border-ink term-label text-text-secondary hover:bg-surface-dim hover:text-ink flex items-center gap-1.5"
              title={t('common.signOut')}
            >
              <LogOut className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">{t('common.signOut')}</span>
            </button>
          </div>
        </header>

        {validationStatus === 'needs_review' && (
          <div className="bg-warning-tint text-ink text-xs sm:text-sm px-4 py-2 text-center border-b-[1.5px] border-ink">
            <Building2 className="w-3.5 h-3.5 inline mr-1.5 -mt-0.5" />
            {t('Your offering is being reviewed by our team. Lead discovery works now; AI calling unlocks after approval.')}
          </div>
        )}
        {validationStatus === 'rejected' && (
          <div className="bg-coral-tint text-ink text-xs sm:text-sm px-4 py-2 text-center border-b-[1.5px] border-ink">
            {t('Your offering was not approved for AI selling.')}{' '}
            <Link to="/settings?tab=business" className="underline font-semibold">
              {t('Review details')}
            </Link>
          </div>
        )}

        <main className="flex-1 w-full max-w-[1400px] mx-auto p-3 sm:p-5 space-y-5 pb-[calc(1.25rem+env(safe-area-inset-bottom))]">
          <Outlet />
        </main>
      </div>

      {tour === 'offer' && <TourWelcome onStart={startTour} onDecline={declineTour} />}
      {tour === 'running' && <TourSpotlight steps={individual ? INDIVIDUAL_TOUR : COMPANY_TOUR} onClose={endTour} />}
    </div>
  );
};
