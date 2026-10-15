import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { clsx } from 'clsx';
import { CheckCircle2, Copy, Sparkles, Trash2 } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Input, Label, Toggle } from '../components/ui/Field';
import { ErrorBanner, FullPageSpinner, InfoBanner, PageHeader, Tabs } from '../components/ui/Common';
import { ActiveSessions } from '../components/shared/ActiveSessions';
import { CrmConnections } from '../components/shared/CrmConnections';
import { DeliveryHistory } from '../components/shared/DeliveryHistory';
import { SchedulingSettings } from '../components/shared/SchedulingSettings';
import { ProfileEditor, toDraft, type ProfileDraft } from '../components/shared/ProfileEditor';
import { ValidationCard } from '../components/shared/ValidationCard';
import { LanguageSelect } from '../components/shared/LanguageSelect';
import { API_BASE_URL, api, errorText } from '../lib/api';
import { useAuth } from '../lib/auth';
import { usePersona } from '../lib/persona';
import type { BusinessProfile, HandoffHours, IntegrationStatus, TelephonyStatus, Tenant, User } from '../lib/types';
import { fmtDate } from '../lib/format';
import { useI18n } from '../lib/i18n';

const Saved: React.FC<{ show: boolean }> = ({ show }) => {
  const { t } = useI18n();
  return show ? (
    <span className="text-xs text-success inline-flex items-center gap-1">
      <CheckCircle2 className="w-3.5 h-3.5" /> {t('Saved')}
    </span>
  ) : null;
};

/** Puts a React node where `{name}` sits in a translated sentence, so markup never splits the sentence. */
function withNode(text: string, name: string, node: React.ReactNode): React.ReactNode {
  const [before, after = ''] = text.split(`{${name}}`);
  return (
    <>
      {before}
      {node}
      {after}
    </>
  );
}

const BusinessTab: React.FC = () => {
  const { individual } = usePersona();
  const { t } = useI18n();
  const { refresh } = useAuth();
  const [profile, setProfile] = useState<BusinessProfile | null>(null);
  const [draft, setDraft] = useState<ProfileDraft | null>(null);
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    api.get<BusinessProfile>('/business/profile').then((p) => {
      setProfile(p);
      setDraft(toDraft(p));
    }).catch((e) => setError(errorText(e)));
  }, []);
  if (!profile || !draft) return error ? <ErrorBanner message={error} /> : <FullPageSpinner />;
  const save = async () => {
    setBusy(true);
    setError(null);
    try {
      const updated = await api.put<BusinessProfile>('/business/profile', draft);
      setProfile(updated);
      // Editing what you sell re-runs the AI-selling check; the shell banner and calling lock follow it.
      if (updated.validationStatus !== profile.validationStatus) await refresh();
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="space-y-5">
      <ValidationCard profile={profile} onChange={setProfile} />
      <ErrorBanner message={error} />
      <div className="flex justify-end">
        <Link to="/onboarding">
          <Button variant="outline" leftIcon={<Sparkles className="w-4 h-4" />}>
            {t('Re-analyze website & documents')}
          </Button>
        </Link>
      </div>
      <ProfileEditor value={draft} onChange={setDraft} individual={individual} />
      <div className="flex justify-end items-center gap-3 sticky bottom-0 py-3 bg-canvas/95">
        <span className="text-xs text-ink mr-auto">{t('Changing what you sell re-checks it for AI calling.')}</span>
        <Saved show={saved} />
        <Button size="lg" isLoading={busy} onClick={save}>
          {t('Save profile')}
        </Button>
      </div>
    </div>
  );
};

const DEFAULT_HANDOFF_HOURS: HandoffHours = { start: '09:00', end: '18:00', timezone: 'Asia/Kolkata', weekdaysOnly: false };

const CallingTab: React.FC = () => {
  const { tenant, setTenant } = useAuth();
  const { t } = useI18n();
  const [status, setStatus] = useState<TelephonyStatus | null>(null);
  const [mode, setMode] = useState<'platform' | 'own'>('platform');
  const [creds, setCreds] = useState({ accountSid: '', authToken: '', fromNumber: '' });
  const [handoffNumber, setHandoffNumber] = useState('');
  const [handoffName, setHandoffName] = useState('');
  const [handoffAvailable, setHandoffAvailable] = useState(true);
  const [hoursOn, setHoursOn] = useState(false);
  const [hours, setHours] = useState<HandoffHours>(DEFAULT_HANDOFF_HOURS);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const load = () => api.get<TelephonyStatus>('/workspace/telephony').then((s) => {
    setStatus(s);
    setMode(s.mode);
    setHandoffNumber(s.handoffNumber || '');
    setHandoffName(s.handoff?.name || '');
    setHandoffAvailable(s.handoff?.available ?? true);
    setHoursOn(!!s.handoff?.hours);
    setHours(s.handoff?.hours || DEFAULT_HANDOFF_HOURS);
  });
  useEffect(() => {
    load().catch((e) => setError(errorText(e)));
  }, []);
  const save = async () => {
    setBusy(true);
    setError(null);
    try {
      const res = await api.put<Tenant & { telephony: TelephonyStatus }>('/workspace/telephony', {
        mode,
        handoffNumber,
        handoffName,
        handoffAvailable,
        ...(hoursOn ? { handoffHours: hours } : { handoffAnyTime: true }),
        ...(mode === 'own' ? creds : {})
      });
      setTenant(res);
      await load();
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };
  if (!status) return error ? <ErrorBanner message={error} /> : <FullPageSpinner />;
  const ownAllowed = tenant?.plan === 'growth' || tenant?.plan === 'enterprise';
  return (
    <div className="space-y-5 max-w-3xl">
      {status.ready ? (
        <InfoBanner tone="success" icon={<CheckCircle2 className="w-4 h-4" />}>
          {status.fromNumber
            ? t('Calling is ready — calls go out from {number}.', { number: status.fromNumber })
            : t('Calling is ready.')}
        </InfoBanner>
      ) : (
        <InfoBanner tone="warning">{status.reason}</InfoBanner>
      )}
      <ErrorBanner message={error} />
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {[
          { id: 'platform' as const, title: t('Built-in calling'), body: t("Use the platform's phone numbers. Minutes come from your plan.") },
          {
            id: 'own' as const,
            title: t('Bring your own Twilio'),
            body: ownAllowed ? t('Use your own Twilio account and numbers.') : t('Available on Growth and above.')
          }
        ].map((o) => (
          <button
            key={o.id}
            type="button"
            disabled={o.id === 'own' && !ownAllowed}
            onClick={() => setMode(o.id)}
            className={clsx('p-4 text-left rounded-2xl border-2 disabled:opacity-50', mode === o.id ? 'border-accent bg-accent-tint/40' : 'border-border-hairline bg-surface')}
          >
            <div className="text-sm font-semibold">{o.title}</div>
            <div className="text-xs text-text-secondary mt-1">{o.body}</div>
          </button>
        ))}
      </div>
      {mode === 'own' && (
        <Card className="space-y-3">
          <p className="text-xs text-text-secondary">{t('Credentials are verified with Twilio and stored encrypted. Tenant-owned numbers must belong to the account.')}</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <Label>{t('Account SID')}</Label>
              <Input value={creds.accountSid} onChange={(e) => setCreds({ ...creds, accountSid: e.target.value })} placeholder={t('AC…')} />
            </div>
            <div>
              <Label>{t('Auth token')}</Label>
              <Input type="password" value={creds.authToken} onChange={(e) => setCreds({ ...creds, authToken: e.target.value })} />
            </div>
            <div>
              <Label>{t('Twilio phone number')}</Label>
              <Input value={creds.fromNumber} onChange={(e) => setCreds({ ...creds, fromNumber: e.target.value })} placeholder="+1…" />
            </div>
          </div>
          {status.inboundWebhook && (
            <div className="text-xs text-text-secondary space-y-1">
              <p>{t('For inbound calls (prospects calling back), set these on your Twilio number:')}</p>
              {[['Voice webhook (POST)', status.inboundWebhook], ['Status callback (POST)', status.statusWebhook || '']].map(([label, url]) => (
                <div key={label} className="flex items-center gap-2">
                  <span className="w-40 shrink-0">{t(label)}</span>
                  <code className="flex-1 truncate bg-canvas px-2 py-1 rounded">{url}</code>
                  <button onClick={() => navigator.clipboard.writeText(url)} aria-label={t('Copy {label}', { label: t(label) })}>
                    <Copy className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </Card>
      )}
      <Card className="space-y-4">
        <h3 className="text-sm font-semibold">{t('Transfer to a person')}</h3>
        <p className="text-xs text-text-secondary">
          {t(
            'When a prospect asks to speak to someone, the AI puts the call through to this number while they are still on the line. Leave it empty and the agent says a colleague will call them back instead — it only offers a transfer when there is somewhere to transfer to.'
          )}
        </p>
        <p className="text-xs text-text-secondary">
          {t(
            'Your phone rings first and you hear who is waiting and why. Press 1 to take the call and the AI steps out. If you do not press 1, the AI comes back on the line and arranges a call back, so the caller is never dropped.'
          )}
        </p>
        {status.handoff?.number && (
          <InfoBanner tone={status.handoff.availableNow ? 'success' : 'warning'}>
            {status.handoff.availableNow
              ? t('Live transfers are on. A caller who asks for a person is put through to you now.')
              : status.handoff.reason === 'outside_hours'
                ? t('Outside your transfer hours. Callers who ask for a person are promised a call back.')
                : t('Live transfers are off. Callers who ask for a person are promised a call back.')}
          </InfoBanner>
        )}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <Label htmlFor="handoff" hint={t('optional')}>{t('Handoff number')}</Label>
            <Input id="handoff" value={handoffNumber} onChange={(e) => setHandoffNumber(e.target.value)} placeholder="+919876543210" />
          </div>
          <div>
            <Label htmlFor="handoff-name" hint={t('optional')}>{t('Who answers')}</Label>
            <Input id="handoff-name" value={handoffName} maxLength={80} onChange={(e) => setHandoffName(e.target.value)}
                   placeholder={t('e.g. Parva')} />
          </div>
        </div>
        <Toggle
          checked={handoffAvailable}
          onChange={setHandoffAvailable}
          label={t('I am taking live transfers')}
          description={t('Turn this off when you cannot pick up. You can also switch it when you place an AI call.')}
        />
        <Toggle
          checked={hoursOn}
          onChange={setHoursOn}
          label={t('Only during set hours')}
          description={t('Outside these hours the AI promises a call back instead of putting the caller through.')}
        />
        {hoursOn && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 items-end">
            <div>
              <Label htmlFor="handoff-start">{t('From')}</Label>
              <Input id="handoff-start" type="time" value={hours.start} onChange={(e) => setHours({ ...hours, start: e.target.value })} />
            </div>
            <div>
              <Label htmlFor="handoff-end">{t('Until')}</Label>
              <Input id="handoff-end" type="time" value={hours.end} onChange={(e) => setHours({ ...hours, end: e.target.value })} />
            </div>
            <div className="col-span-2">
              <Label htmlFor="handoff-tz">{t('Time zone')}</Label>
              <Input id="handoff-tz" value={hours.timezone} onChange={(e) => setHours({ ...hours, timezone: e.target.value })}
                     placeholder="Asia/Kolkata" />
            </div>
            <label className="col-span-2 sm:col-span-4 flex items-center gap-2 text-xs text-text-secondary">
              <input type="checkbox" className="accent-accent" checked={hours.weekdaysOnly}
                     onChange={(e) => setHours({ ...hours, weekdaysOnly: e.target.checked })} />
              {t('Weekdays only')}
            </label>
          </div>
        )}
      </Card>
      <div className="flex justify-end items-center gap-3">
        <Saved show={saved} />
        <Button isLoading={busy} onClick={save}>
          {t('Save calling settings')}
        </Button>
      </div>
      <SchedulingSettings />
    </div>
  );
};

const TeamTab: React.FC = () => {
  const { user } = useAuth();
  const { t } = useI18n();
  const [members, setMembers] = useState<User[]>([]);
  const [form, setForm] = useState({ name: '', email: '', password: '' });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const load = () => api.get<User[]>('/workspace/members').then(setMembers).catch((e) => setError(errorText(e)));
  useEffect(() => {
    load();
  }, []);
  const add = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.post('/workspace/members', form);
      setForm({ name: '', email: '', password: '' });
      load();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  };
  const isOwner = user?.role === 'owner' || user?.role === 'platform_admin';
  return (
    <div className="space-y-5 max-w-3xl">
      <ErrorBanner message={error} />
      <Card padding="none">
        <ul className="divide-y divide-border-hairline">
          {members.map((m) => (
            <li key={m.id} className="flex items-center justify-between px-5 py-3">
              <span>
                <span className="block text-sm font-medium">
                  {m.name} {!m.isActive && <span className="text-xs text-text-muted">{t('(removed)')}</span>}
                </span>
                <span className="block text-xs text-text-muted">
                  {m.email} · {t(m.role.replace(/_/g, ' '))} · {t('joined {date}', { date: fmtDate(m.createdAt) })}
                </span>
              </span>
              {isOwner && m.id !== user?.id && m.isActive && (
                <button className="p-1.5 text-text-muted hover:text-danger" aria-label={t('Remove {item}', { item: m.name })} onClick={() => api.del(`/workspace/members/${m.id}`).then(load)}>
                  <Trash2 className="w-4 h-4" />
                </button>
              )}
            </li>
          ))}
        </ul>
      </Card>
      {isOwner && (
        <Card>
          <form onSubmit={add} className="grid grid-cols-1 sm:grid-cols-4 gap-3 items-end">
            <div>
              <Label>{t('Name')}</Label>
              <Input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
            </div>
            <div>
              <Label>{t('Email')}</Label>
              <Input required type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            </div>
            <div>
              <Label>{t('Temporary password')}</Label>
              <Input required minLength={8} type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
            </div>
            <Button type="submit" isLoading={busy}>
              {t('Add member')}
            </Button>
          </form>
        </Card>
      )}
    </div>
  );
};

const DncTab: React.FC = () => {
  const { t } = useI18n();
  const [rows, setRows] = useState<{ id: string; phone: string; reason: string; createdAt: string }[]>([]);
  const [phone, setPhone] = useState('');
  const [error, setError] = useState<string | null>(null);
  const load = () => api.get<typeof rows>('/workspace/dnc').then(setRows).catch((e) => setError(errorText(e)));
  useEffect(() => {
    load();
  }, []);
  const add = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await api.post('/workspace/dnc', { phone });
      setPhone('');
      load();
    } catch (err) {
      setError(errorText(err));
    }
  };
  return (
    <div className="space-y-5 max-w-3xl">
      <p className="text-sm text-text-secondary">
        {t('Numbers here are never called. Prospects who ask the AI not to call again are added automatically.')}
      </p>
      <ErrorBanner message={error} />
      <form onSubmit={add} className="flex gap-2">
        <Input value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+91 98450 12345" />
        <Button type="submit">{t('Add number')}</Button>
      </form>
      <Card padding="none">
        {rows.length === 0 ? (
          <p className="p-6 text-center text-sm text-text-muted">{t('No numbers on the list.')}</p>
        ) : (
          <ul className="divide-y divide-border-hairline">
            {rows.map((r) => (
              <li key={r.id} className="flex items-center justify-between px-5 py-2.5 text-sm">
                <span>
                  <span className="num-mono">{r.phone}</span> <span className="text-xs text-text-muted">· {r.reason} · {fmtDate(r.createdAt)}</span>
                </span>
                <button className="p-1.5 text-text-muted hover:text-danger" aria-label={t('Remove')} onClick={() => api.del(`/workspace/dnc/${r.id}`).then(load)}>
                  <Trash2 className="w-4 h-4" />
                </button>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
};

const AccountTab: React.FC = () => {
  const { user, refresh } = useAuth();
  const { t } = useI18n();
  const [name, setName] = useState(user?.name || '');
  const [lang, setLang] = useState(user?.preferredLanguage || 'en');
  const [pw, setPw] = useState({ currentPassword: '', newPassword: '' });
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await api.patch('/workspace/me', { name, preferredLanguage: lang, ...(pw.newPassword ? pw : {}) });
      setPw({ currentPassword: '', newPassword: '' });
      await refresh();
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch (err) {
      setError(errorText(err));
    }
  };
  return (
    <div className="space-y-5">
    <Card className="max-w-xl">
      <form onSubmit={save} className="space-y-4">
        <ErrorBanner message={error} />
        <div>
          <Label>{t('Name')}</Label>
          <Input value={name} onChange={(e) => setName(e.target.value)} />
        </div>
        <div>
          <Label>{t('Email')}</Label>
          <Input value={user?.email || ''} disabled />
        </div>
        <div>
          <Label>{t('Preferred language')}</Label>
          <LanguageSelect value={lang} onChange={setLang} />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 border-t border-border-hairline">
          <div>
            <Label>{t('Current password')}</Label>
            <Input type="password" value={pw.currentPassword} onChange={(e) => setPw({ ...pw, currentPassword: e.target.value })} />
          </div>
          <div>
            <Label>{t('New password')}</Label>
            <Input type="password" minLength={8} value={pw.newPassword} onChange={(e) => setPw({ ...pw, newPassword: e.target.value })} />
          </div>
        </div>
        <div className="flex justify-end items-center gap-3">
          <Saved show={saved} />
          <Button type="submit">{t('common.save')}</Button>
        </div>
      </form>
    </Card>
    <ActiveSessions />
    <DeleteAccountCard />
    </div>
  );
};

const DeleteAccountCard: React.FC = () => {
  const { user, logout } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  if (user?.role === 'platform_admin') return null;
  const owner = user?.role === 'owner';

  const erase = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.del('/auth/me', { password, confirm });
      logout();
      navigate('/login', { replace: true });
    } catch (err) {
      setError(errorText(err));
      setBusy(false);
    }
  };

  return (
    <Card className="max-w-xl space-y-3 border-danger">
      <h3 className="text-sm font-semibold text-danger">{t('Delete account')}</h3>
      <p className="text-xs text-text-secondary">
        {owner
          ? t('Permanently deletes your login and everything in this workspace: your CV or business details, profile, leads, calls, matches and meetings. It cannot be undone.')
          : t('Permanently deletes your login. The workspace and its data stay with the owner.')}{' '}
        <Link to="/privacy" className="underline">{t('What we store')}</Link>
      </p>
      {!open ? (
        <Button variant="danger" size="sm" onClick={() => setOpen(true)}>
          <Trash2 className="w-4 h-4" /> {t('Delete my account')}
        </Button>
      ) : (
        <form onSubmit={erase} className="space-y-3">
          <ErrorBanner message={error} />
          <div>
            <Label htmlFor="del-pw">{t('Password')}</Label>
            <Input id="del-pw" type="password" required autoComplete="current-password" value={password}
              onChange={(e) => setPassword(e.target.value)} />
          </div>
          <div>
            <Label htmlFor="del-confirm">{t('Type {word} to confirm', { word: 'DELETE' })}</Label>
            <Input id="del-confirm" required value={confirm} onChange={(e) => setConfirm(e.target.value)} />
          </div>
          <div className="flex gap-2 justify-end">
            <Button type="button" variant="ghost" onClick={() => setOpen(false)}>{t('common.cancel')}</Button>
            <Button type="submit" variant="danger" isLoading={busy} disabled={confirm.trim().toUpperCase() !== 'DELETE' || !password}>
              {t('Delete permanently')}
            </Button>
          </div>
        </form>
      )}
    </Card>
  );
};

const IntegrationsTab: React.FC = () => {
  const { t } = useI18n();
  const [s, setS] = useState<IntegrationStatus | null>(null);
  const [url, setUrl] = useState('');
  const [reveal, setReveal] = useState<{ label: string; value: string } | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  useEffect(() => {
    api.get<IntegrationStatus>('/integrations').then((r) => {
      setS(r);
      setUrl(r.webhookUrl || '');
    }).catch((e) => setError(errorText(e)));
  }, []);

  const run = async (name: string, fn: () => Promise<void>) => {
    setBusy(name);
    setError(null);
    setMsg(null);
    try {
      await fn();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(null);
    }
  };

  if (!s) return error ? <ErrorBanner message={error} /> : <FullPageSpinner />;
  const base = API_BASE_URL;

  return (
    <div className="space-y-5 max-w-5xl">
      <ErrorBanner message={error} />
      {msg && <InfoBanner tone="success">{msg}</InfoBanner>}
      {reveal && (
        <InfoBanner tone="warning" action={<Button size="sm" variant="outline" onClick={() => navigator.clipboard.writeText(reveal.value)}>{t('Copy')}</Button>}>
          <strong>{reveal.label}</strong> — {t('shown only once:')} <code className="break-all">{reveal.value}</code>
        </InfoBanner>
      )}

      <CrmConnections status={s} onStatus={setS} run={run} busy={busy} onMessage={setMsg} />

      <Card className="space-y-3">
        <h3 className="text-sm font-semibold">{t('Outbound webhooks')}</h3>
        <p className="text-xs text-text-secondary">
          {withNode(
            t(
              'Signed JSON to any HTTPS endpoint you control — Zapier, Make, or your own service. We POST for: {events}. Verify {header} = HMAC-SHA256 of the raw body with your signing secret.',
              { events: s.events.join(', ') }
            ),
            'header',
            <code>{t('X-ASA-Signature')}</code>
          )}
        </p>
        <div className="flex gap-2">
          <Input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://hooks.zapier.com/…" />
          <Button isLoading={busy === 'wh'} onClick={() => run('wh', async () => {
            const r = await api.put<IntegrationStatus>('/integrations/webhook', { url: url || null });
            setS(r);
            if (r.secret) setReveal({ label: t('Webhook signing secret'), value: r.secret });
          })}>
            {t('common.save')}
          </Button>
          {s.webhookUrl && (
            <Button variant="outline" isLoading={busy === 'test'} onClick={() => run('test', async () => {
              const r = await api.post<{ delivered: boolean; detail: string }>('/integrations/webhook/test');
              if (r.delivered) setMsg(t('Test event delivered ({detail}).', { detail: r.detail }));
              else setError(t('Test delivery failed ({detail}).', { detail: r.detail }));
            })}>
              {t('Test')}
            </Button>
          )}
        </div>
      </Card>

      <DeliveryHistory />

      <Card className="space-y-3">
        <h3 className="text-sm font-semibold">{t('API access')}</h3>
        <p className="text-xs text-text-secondary">
          {t('Push leads from your CRM, website forms or Zapier, and pull interested prospects back.')}{' '}
          {s.apiKeyPrefix ? t('Current key: {prefix}…', { prefix: s.apiKeyPrefix }) : t('No key yet.')}
        </p>
        <Button variant="outline" isLoading={busy === 'key'} onClick={() => run('key', async () => {
          const r = await api.post<IntegrationStatus>('/integrations/api-key');
          setS(r);
          if (r.apiKey) setReveal({ label: t('API key'), value: r.apiKey });
        })}>
          {s.apiKeyPrefix ? t('Rotate API key') : t('Generate API key')}
        </Button>
        <pre className="text-[11px] bg-canvas p-3 rounded-xl overflow-x-auto">{`curl -X POST ${base}/public/leads \\
  -H "X-API-Key: <your key>" -H "Content-Type: application/json" \\
  -d '[{"name":"Asha Rao","company":"Rao Logistics","phone":"+919845012345","requirement":"SharePoint migration"}]'

curl "${base}/public/leads?status=interested" -H "X-API-Key: <your key>"`}</pre>
      </Card>
    </div>
  );
};

export const SettingsPage: React.FC = () => {
  const { individual } = usePersona();
  const { t } = useI18n();
  const [params, setParams] = useSearchParams();
  const tab = params.get('tab') || 'business';
  return (
    <div className="space-y-6">
      <PageHeader title={t('page.settings.title')} />
      <Tabs
        tabs={[
          { id: 'business', label: individual ? t('Profile') : t('Business profile') },
          { id: 'calling', label: t('Calling') },
          { id: 'integrations', label: t('CRM & integrations') },
          ...(individual ? [] : [{ id: 'team', label: t('Team') }]),
          { id: 'dnc', label: t('Do-Not-Call') },
          { id: 'account', label: t('Account') }
        ]}
        active={tab}
        onChange={(id) => setParams({ tab: id })}
      />
      {tab === 'business' && <BusinessTab />}
      {tab === 'calling' && <CallingTab />}
      {tab === 'integrations' && <IntegrationsTab />}
      {tab === 'team' && !individual && <TeamTab />}
      {tab === 'dnc' && <DncTab />}
      {tab === 'account' && <AccountTab />}
    </div>
  );
};
