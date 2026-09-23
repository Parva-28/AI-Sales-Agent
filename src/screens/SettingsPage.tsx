import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { clsx } from 'clsx';
import { CheckCircle2, Copy, Sparkles, Trash2 } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Input, Label } from '../components/ui/Field';
import { ErrorBanner, FullPageSpinner, InfoBanner, PageHeader, Tabs } from '../components/ui/Common';
import { ActiveSessions } from '../components/shared/ActiveSessions';
import { DeliveryHistory } from '../components/shared/DeliveryHistory';
import { ProfileEditor, toDraft, type ProfileDraft } from '../components/shared/ProfileEditor';
import { ValidationCard } from '../components/shared/ValidationCard';
import { LanguageSelect } from '../components/shared/LanguageSelect';
import { API_BASE_URL, api, errorText } from '../lib/api';
import { useAuth } from '../lib/auth';
import { usePersona } from '../lib/persona';
import type { BusinessProfile, TelephonyStatus, Tenant, User } from '../lib/types';
import { fmtDate } from '../lib/format';

const Saved: React.FC<{ show: boolean }> = ({ show }) =>
  show ? (
    <span className="text-xs text-success inline-flex items-center gap-1">
      <CheckCircle2 className="w-3.5 h-3.5" /> Saved
    </span>
  ) : null;

const BusinessTab: React.FC = () => {
  const { individual } = usePersona();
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
      setProfile(await api.put<BusinessProfile>('/business/profile', draft));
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
            Re-analyze website & documents
          </Button>
        </Link>
      </div>
      <ProfileEditor value={draft} onChange={setDraft} individual={individual} />
      <div className="flex justify-end items-center gap-3 sticky bottom-0 py-3 bg-canvas/95">
        <Saved show={saved} />
        <Button size="lg" isLoading={busy} onClick={save}>
          Save profile
        </Button>
      </div>
    </div>
  );
};

const CallingTab: React.FC = () => {
  const { tenant, setTenant } = useAuth();
  const [status, setStatus] = useState<TelephonyStatus | null>(null);
  const [mode, setMode] = useState<'platform' | 'own'>('platform');
  const [creds, setCreds] = useState({ accountSid: '', authToken: '', fromNumber: '' });
  const [handoffNumber, setHandoffNumber] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const load = () => api.get<TelephonyStatus>('/workspace/telephony').then((s) => {
    setStatus(s);
    setMode(s.mode);
    setHandoffNumber(s.handoffNumber || '');
  });
  useEffect(() => {
    load().catch((e) => setError(errorText(e)));
  }, []);
  const save = async () => {
    setBusy(true);
    setError(null);
    try {
      const res = await api.put<Tenant & { telephony: TelephonyStatus }>('/workspace/telephony', { mode, handoffNumber, ...(mode === 'own' ? creds : {}) });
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
          Calling is ready{status.fromNumber ? ` — calls go out from ${status.fromNumber}` : ''}.
        </InfoBanner>
      ) : (
        <InfoBanner tone="warning">{status.reason}</InfoBanner>
      )}
      <ErrorBanner message={error} />
      <div className="grid sm:grid-cols-2 gap-3">
        {[
          { id: 'platform' as const, title: 'Built-in calling', body: 'Use the platform\'s phone numbers. Minutes come from your plan.' },
          { id: 'own' as const, title: 'Bring your own Twilio', body: ownAllowed ? 'Use your own Twilio account and numbers.' : 'Available on Growth and above.' }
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
          <p className="text-xs text-text-secondary">Credentials are verified with Twilio and stored encrypted. Tenant-owned numbers must belong to the account.</p>
          <div className="grid sm:grid-cols-2 gap-3">
            <div>
              <Label>Account SID</Label>
              <Input value={creds.accountSid} onChange={(e) => setCreds({ ...creds, accountSid: e.target.value })} placeholder="AC…" />
            </div>
            <div>
              <Label>Auth token</Label>
              <Input type="password" value={creds.authToken} onChange={(e) => setCreds({ ...creds, authToken: e.target.value })} />
            </div>
            <div>
              <Label>Twilio phone number</Label>
              <Input value={creds.fromNumber} onChange={(e) => setCreds({ ...creds, fromNumber: e.target.value })} placeholder="+1…" />
            </div>
          </div>
          {status.inboundWebhook && (
            <div className="text-xs text-text-secondary space-y-1">
              <p>For inbound calls (prospects calling back), set these on your Twilio number:</p>
              {[['Voice webhook (POST)', status.inboundWebhook], ['Status callback (POST)', status.statusWebhook || '']].map(([label, url]) => (
                <div key={label} className="flex items-center gap-2">
                  <span className="w-40 shrink-0">{label}</span>
                  <code className="flex-1 truncate bg-canvas px-2 py-1 rounded">{url}</code>
                  <button onClick={() => navigator.clipboard.writeText(url)} aria-label={`Copy ${label}`}>
                    <Copy className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </Card>
      )}
      <Card className="space-y-3">
        <h3 className="text-sm font-semibold">Transfer to a person</h3>
        <p className="text-xs text-text-secondary">
          When a prospect asks to speak to someone, the AI puts the call through to this number while they are
          still on the line. Leave it empty and the agent says a colleague will call them back instead — it only
          offers a transfer when there is somewhere to transfer to.
        </p>
        <div className="sm:w-64">
          <Label htmlFor="handoff" hint="optional">Handoff number</Label>
          <Input id="handoff" value={handoffNumber} onChange={(e) => setHandoffNumber(e.target.value)} placeholder="+919876543210" />
        </div>
      </Card>
      <div className="flex justify-end items-center gap-3">
        <Saved show={saved} />
        <Button isLoading={busy} onClick={save}>
          Save calling settings
        </Button>
      </div>
    </div>
  );
};

const TeamTab: React.FC = () => {
  const { user } = useAuth();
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
                  {m.name} {!m.isActive && <span className="text-xs text-text-muted">(removed)</span>}
                </span>
                <span className="block text-xs text-text-muted">
                  {m.email} · {m.role} · joined {fmtDate(m.createdAt)}
                </span>
              </span>
              {isOwner && m.id !== user?.id && m.isActive && (
                <button className="p-1.5 text-text-muted hover:text-danger" aria-label={`Remove ${m.name}`} onClick={() => api.del(`/workspace/members/${m.id}`).then(load)}>
                  <Trash2 className="w-4 h-4" />
                </button>
              )}
            </li>
          ))}
        </ul>
      </Card>
      {isOwner && (
        <Card>
          <form onSubmit={add} className="grid sm:grid-cols-4 gap-3 items-end">
            <div>
              <Label>Name</Label>
              <Input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
            </div>
            <div>
              <Label>Email</Label>
              <Input required type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            </div>
            <div>
              <Label>Temporary password</Label>
              <Input required minLength={8} type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
            </div>
            <Button type="submit" isLoading={busy}>
              Add member
            </Button>
          </form>
        </Card>
      )}
    </div>
  );
};

const DncTab: React.FC = () => {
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
        Numbers here are never called. Prospects who ask the AI not to call again are added automatically.
      </p>
      <ErrorBanner message={error} />
      <form onSubmit={add} className="flex gap-2">
        <Input value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+91 98450 12345" />
        <Button type="submit">Add number</Button>
      </form>
      <Card padding="none">
        {rows.length === 0 ? (
          <p className="p-6 text-center text-sm text-text-muted">No numbers on the list.</p>
        ) : (
          <ul className="divide-y divide-border-hairline">
            {rows.map((r) => (
              <li key={r.id} className="flex items-center justify-between px-5 py-2.5 text-sm">
                <span>
                  <span className="num-mono">{r.phone}</span> <span className="text-xs text-text-muted">· {r.reason} · {fmtDate(r.createdAt)}</span>
                </span>
                <button className="p-1.5 text-text-muted hover:text-danger" aria-label="Remove" onClick={() => api.del(`/workspace/dnc/${r.id}`).then(load)}>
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
          <Label>Name</Label>
          <Input value={name} onChange={(e) => setName(e.target.value)} />
        </div>
        <div>
          <Label>Email</Label>
          <Input value={user?.email || ''} disabled />
        </div>
        <div>
          <Label>Preferred language</Label>
          <LanguageSelect value={lang} onChange={setLang} />
        </div>
        <div className="grid sm:grid-cols-2 gap-3 pt-2 border-t border-border-hairline">
          <div>
            <Label>Current password</Label>
            <Input type="password" value={pw.currentPassword} onChange={(e) => setPw({ ...pw, currentPassword: e.target.value })} />
          </div>
          <div>
            <Label>New password</Label>
            <Input type="password" minLength={8} value={pw.newPassword} onChange={(e) => setPw({ ...pw, newPassword: e.target.value })} />
          </div>
        </div>
        <div className="flex justify-end items-center gap-3">
          <Saved show={saved} />
          <Button type="submit">Save</Button>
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
      <h3 className="text-sm font-semibold text-danger">Delete account</h3>
      <p className="text-xs text-text-secondary">
        {owner
          ? 'Permanently deletes your login and everything in this workspace: your CV or business details, profile, leads, calls, matches and meetings. It cannot be undone.'
          : 'Permanently deletes your login. The workspace and its data stay with the owner.'}{' '}
        <Link to="/privacy" className="underline">What we store</Link>
      </p>
      {!open ? (
        <Button variant="danger" size="sm" onClick={() => setOpen(true)}>
          <Trash2 className="w-4 h-4" /> Delete my account
        </Button>
      ) : (
        <form onSubmit={erase} className="space-y-3">
          <ErrorBanner message={error} />
          <div>
            <Label htmlFor="del-pw">Password</Label>
            <Input id="del-pw" type="password" required autoComplete="current-password" value={password}
              onChange={(e) => setPassword(e.target.value)} />
          </div>
          <div>
            <Label htmlFor="del-confirm">Type DELETE to confirm</Label>
            <Input id="del-confirm" required value={confirm} onChange={(e) => setConfirm(e.target.value)} />
          </div>
          <div className="flex gap-2 justify-end">
            <Button type="button" variant="ghost" onClick={() => setOpen(false)}>Cancel</Button>
            <Button type="submit" variant="danger" isLoading={busy} disabled={confirm.trim().toUpperCase() !== 'DELETE' || !password}>
              Delete permanently
            </Button>
          </div>
        </form>
      )}
    </Card>
  );
};

interface IntegrationStatus {
  webhookUrl: string | null;
  hubspotConnected: boolean;
  apiKeyPrefix: string | null;
  events: string[];
  secret?: string | null;
  apiKey?: string;
}

const IntegrationsTab: React.FC = () => {
  const [s, setS] = useState<IntegrationStatus | null>(null);
  const [url, setUrl] = useState('');
  const [token, setToken] = useState('');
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
    <div className="space-y-5 max-w-3xl">
      <ErrorBanner message={error} />
      {msg && <InfoBanner tone="success">{msg}</InfoBanner>}
      {reveal && (
        <InfoBanner tone="warning" action={<Button size="sm" variant="outline" onClick={() => navigator.clipboard.writeText(reveal.value)}>Copy</Button>}>
          <strong>{reveal.label}</strong> — shown only once: <code className="break-all">{reveal.value}</code>
        </InfoBanner>
      )}

      <Card className="space-y-3">
        <h3 className="text-sm font-semibold">HubSpot CRM</h3>
        <p className="text-xs text-text-secondary">
          Import your HubSpot contacts as leads, and interested prospects are pushed back automatically with the AI call summary as a note.
          Use a private-app token with CRM contacts read/write scopes.
        </p>
        {s.hubspotConnected ? (
          <div className="flex flex-wrap gap-2">
            <Button isLoading={busy === 'import'} onClick={() => run('import', async () => {
              const r = await api.post<{ fetched: number; created: number; duplicates: number }>('/integrations/hubspot/import');
              setMsg(`Imported ${r.created} of ${r.fetched} HubSpot contacts (${r.duplicates} already here).`);
            })}>
              Import contacts
            </Button>
            <Button variant="ghost" onClick={() => run('disc', async () => setS(await api.del<IntegrationStatus>('/integrations/hubspot')))}>
              Disconnect
            </Button>
          </div>
        ) : (
          <div className="flex gap-2">
            <Input type="password" value={token} onChange={(e) => setToken(e.target.value)} placeholder="pat-…" />
            <Button isLoading={busy === 'hs'} disabled={!token} onClick={() => run('hs', async () => {
              setS(await api.put<IntegrationStatus>('/integrations/hubspot', { token }));
              setToken('');
              setMsg('HubSpot connected.');
            })}>
              Connect
            </Button>
          </div>
        )}
      </Card>

      <Card className="space-y-3">
        <h3 className="text-sm font-semibold">Webhooks (Zapier, Salesforce, any CRM)</h3>
        <p className="text-xs text-text-secondary">
          We POST signed JSON for: {s.events.join(', ')}. Verify <code>X-ASA-Signature</code> = HMAC-SHA256 of the raw body with your signing secret.
        </p>
        <div className="flex gap-2">
          <Input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://hooks.zapier.com/…" />
          <Button isLoading={busy === 'wh'} onClick={() => run('wh', async () => {
            const r = await api.put<IntegrationStatus>('/integrations/webhook', { url: url || null });
            setS(r);
            if (r.secret) setReveal({ label: 'Webhook signing secret', value: r.secret });
          })}>
            Save
          </Button>
          {s.webhookUrl && (
            <Button variant="outline" isLoading={busy === 'test'} onClick={() => run('test', async () => {
              const r = await api.post<{ delivered: boolean; detail: string }>('/integrations/webhook/test');
              if (r.delivered) setMsg(`Test event delivered (${r.detail}).`);
              else setError(`Test delivery failed (${r.detail}).`);
            })}>
              Test
            </Button>
          )}
        </div>
      </Card>

      <DeliveryHistory />

      <Card className="space-y-3">
        <h3 className="text-sm font-semibold">API access</h3>
        <p className="text-xs text-text-secondary">
          Push leads from your CRM, website forms or Zapier, and pull interested prospects back. {s.apiKeyPrefix ? `Current key: ${s.apiKeyPrefix}…` : 'No key yet.'}
        </p>
        <Button variant="outline" isLoading={busy === 'key'} onClick={() => run('key', async () => {
          const r = await api.post<IntegrationStatus>('/integrations/api-key');
          setS(r);
          if (r.apiKey) setReveal({ label: 'API key', value: r.apiKey });
        })}>
          {s.apiKeyPrefix ? 'Rotate API key' : 'Generate API key'}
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
  const [params, setParams] = useSearchParams();
  const tab = params.get('tab') || 'business';
  return (
    <div className="space-y-6">
      <PageHeader title="Settings" />
      <Tabs
        tabs={[
          { id: 'business', label: individual ? 'Profile' : 'Business profile' },
          { id: 'calling', label: 'Calling' },
          { id: 'integrations', label: 'CRM & integrations' },
          ...(individual ? [] : [{ id: 'team', label: 'Team' }]),
          { id: 'dnc', label: 'Do-Not-Call' },
          { id: 'account', label: 'Account' }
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
