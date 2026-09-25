import React, { useState } from 'react';
import { AlertTriangle, CheckCircle2, Copy, ExternalLink } from 'lucide-react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';
import { Input, Label, Select } from '../ui/Field';
import { api } from '../../lib/api';
import { useI18n } from '../../lib/i18n';
import type { CrmCard, CrmProvider, IntegrationStatus } from '../../lib/types';
import { timeAgo } from '../../lib/format';

const BRAND: Record<CrmProvider, { color: string; mark: string }> = {
  hubspot: { color: '#FF7A59', mark: 'H' },
  zoho: { color: '#E42527', mark: 'Z' },
  pipedrive: { color: '#017737', mark: 'P' }
};

interface Props {
  status: IntegrationStatus;
  onStatus: (s: IntegrationStatus) => void;
  /** Runs an action with the tab's shared busy/error/message handling. */
  run: (name: string, fn: () => Promise<void>) => Promise<void>;
  busy: string | null;
  onMessage: (msg: string) => void;
}

/**
 * Settings → CRM & integrations: one card per CRM. Every card offers the same
 * actions (connect, import contacts, disconnect), and every connected CRM receives
 * interested prospects automatically with the AI call summary as a note.
 */
export const CrmConnections: React.FC<Props> = ({ status, onStatus, run, busy, onMessage }) => {
  const { t } = useI18n();
  return (
    <div className="space-y-3">
      <div>
        <h3 className="text-sm font-semibold">{t('CRM integrations')}</h3>
        <p className="text-xs text-text-secondary mt-1">
          {t(
            'Import contacts as leads, and every prospect who turns interested is sent to each connected CRM automatically, with the AI call summary as a note. Any other CRM can use the signed webhook below.'
          )}
        </p>
      </div>
      <div className="grid gap-3 lg:grid-cols-3">
        {status.crms.map((card) => (
          <CrmCardView key={card.id} card={card} status={status} onStatus={onStatus} run={run} busy={busy} onMessage={onMessage} />
        ))}
      </div>
    </div>
  );
};

const CrmCardView: React.FC<Props & { card: CrmCard }> = ({ card, status, onStatus, run, busy, onMessage }) => {
  const { t } = useI18n();
  const brand = BRAND[card.id];
  return (
    <Card className="space-y-3 flex flex-col">
      <div className="flex items-center gap-2">
        <span
          aria-hidden
          className="w-8 h-8 rounded-md flex items-center justify-center text-white text-sm font-bold shrink-0"
          style={{ background: brand.color }}
        >
          {brand.mark}
        </span>
        <div className="min-w-0 flex-1">
          <div className="text-sm font-semibold">{card.name}</div>
          {card.connected && card.account && <div className="text-[11px] text-text-muted truncate">{card.account}</div>}
        </div>
        {card.connected ? (
          <Badge variant="success">
            <CheckCircle2 className="w-3 h-3 mr-1 inline" />
            {t('Connected')}
          </Badge>
        ) : (
          <Badge variant="muted">{t('Not connected')}</Badge>
        )}
      </div>

      {card.connected ? (
        <>
          <p className="text-[11px] text-text-muted">
            {card.id === 'hubspot'
              ? t('Contacts and notes sync through your private-app token.')
              : card.lastSyncAt
                ? t('Last sync {when}', { when: timeAgo(card.lastSyncAt) })
                : t('Connected {when}. Nothing synced yet.', { when: timeAgo(card.connectedAt) })}
          </p>
          {card.lastError && (
            <p className="text-[11px] text-danger flex gap-1">
              <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-px" />
              {card.lastError}
            </p>
          )}
          <div className="flex flex-wrap gap-2 mt-auto">
            <Button
              size="sm"
              isLoading={busy === `import-${card.id}`}
              onClick={() =>
                run(`import-${card.id}`, async () => {
                  const r = await api.post<{ fetched: number; created: number; duplicates: number }>(
                    `/integrations/crm/${card.id}/import`
                  );
                  onMessage(
                    t('Imported {created} of {fetched} {crm} contacts ({duplicates} already here).', {
                      created: r.created,
                      fetched: r.fetched,
                      duplicates: r.duplicates,
                      crm: card.name
                    })
                  );
                  onStatus(await api.get<IntegrationStatus>('/integrations'));
                })
              }
            >
              {t('Import contacts')}
            </Button>
            <Button
              size="sm"
              variant="ghost"
              isLoading={busy === `disc-${card.id}`}
              onClick={() => run(`disc-${card.id}`, async () => onStatus(await api.del<IntegrationStatus>(`/integrations/crm/${card.id}`)))}
            >
              {t('Disconnect')}
            </Button>
          </div>
        </>
      ) : card.id === 'hubspot' ? (
        <HubSpotForm onStatus={onStatus} run={run} busy={busy} onMessage={onMessage} />
      ) : card.id === 'zoho' ? (
        <ZohoForm status={status} onStatus={onStatus} run={run} busy={busy} onMessage={onMessage} />
      ) : (
        <PipedriveForm onStatus={onStatus} run={run} busy={busy} onMessage={onMessage} />
      )}
    </Card>
  );
};

type FormProps = Omit<Props, 'status'>;

const HubSpotForm: React.FC<FormProps> = ({ onStatus, run, busy, onMessage }) => {
  const { t } = useI18n();
  const [token, setToken] = useState('');
  return (
    <form
      className="space-y-2 mt-auto"
      onSubmit={(e) => {
        e.preventDefault();
        run('connect-hubspot', async () => {
          onStatus(await api.put<IntegrationStatus>('/integrations/hubspot', { token: token.trim() }));
          setToken('');
          onMessage(t('HubSpot connected.'));
        });
      }}
    >
      <p className="text-[11px] text-text-muted">{t('A private-app token with CRM contacts read/write scopes.')}</p>
      <Input type="password" value={token} onChange={(e) => setToken(e.target.value)} placeholder={t('pat-…')} autoComplete="off" />
      <Button type="submit" size="sm" disabled={!token.trim()} isLoading={busy === 'connect-hubspot'}>
        {t('Connect')}
      </Button>
    </form>
  );
};

const ZohoForm: React.FC<Props> = ({ status, onStatus, run, busy, onMessage }) => {
  const { t } = useI18n();
  const [form, setForm] = useState({ region: 'in', clientId: '', clientSecret: '', code: '' });
  const [copied, setCopied] = useState(false);
  const consoleUrl = form.region === 'ca' ? 'https://api-console.zohocloud.ca' : `https://api-console.zoho.${form.region}`;
  const ready = form.clientId.trim() && form.clientSecret.trim() && form.code.trim();
  return (
    <form
      className="space-y-2"
      onSubmit={(e) => {
        e.preventDefault();
        run('connect-zoho', async () => {
          onStatus(await api.put<IntegrationStatus>('/integrations/crm/zoho', form));
          setForm({ ...form, clientSecret: '', code: '' });
          onMessage(t('Zoho CRM connected.'));
        });
      }}
    >
      <ol className="text-[11px] text-text-secondary list-decimal pl-4 space-y-1">
        <li>
          {t('Open the Zoho API console and add a Self Client.')}{' '}
          <a href={consoleUrl} target="_blank" rel="noreferrer" className="underline inline-flex items-center gap-0.5">
            {consoleUrl.replace('https://', '')}
            <ExternalLink className="w-3 h-3" />
          </a>
        </li>
        <li>{t('Copy its Client ID and Client Secret into the fields below.')}</li>
        <li>
          {t('Under Generate Code, paste this scope, pick 10 minutes, and paste the code here straight away:')}
          <span className="flex items-center gap-1 mt-1">
            <code className="text-[10px] break-all bg-surface-dim px-1 py-0.5 rounded">{status.zoho.scopes}</code>
            <button
              type="button"
              aria-label={t('Copy')}
              className="text-text-muted hover:text-text-primary"
              onClick={() => {
                navigator.clipboard.writeText(status.zoho.scopes);
                setCopied(true);
                setTimeout(() => setCopied(false), 1500);
              }}
            >
              {copied ? <CheckCircle2 className="w-3.5 h-3.5 text-success" /> : <Copy className="w-3.5 h-3.5" />}
            </button>
          </span>
        </li>
      </ol>
      <div>
        <Label htmlFor="zoho-region">{t('Data centre')}</Label>
        <Select id="zoho-region" value={form.region} onChange={(e) => setForm({ ...form, region: e.target.value })}>
          {status.zoho.regions.map((r) => (
            <option key={r.id} value={r.id}>
              {r.label}
            </option>
          ))}
        </Select>
      </div>
      <div>
        <Label htmlFor="zoho-client-id">{t('Client ID')}</Label>
        <Input id="zoho-client-id" value={form.clientId} onChange={(e) => setForm({ ...form, clientId: e.target.value })} placeholder={t('1000.XXXXXXXX')} autoComplete="off" />
      </div>
      <div>
        <Label htmlFor="zoho-client-secret">{t('Client Secret')}</Label>
        <Input id="zoho-client-secret" type="password" value={form.clientSecret} onChange={(e) => setForm({ ...form, clientSecret: e.target.value })} autoComplete="off" />
      </div>
      <div>
        <Label htmlFor="zoho-code">{t('Generated code')}</Label>
        <Input id="zoho-code" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="1000.xxxx.xxxx" autoComplete="off" />
      </div>
      <Button type="submit" size="sm" disabled={!ready} isLoading={busy === 'connect-zoho'}>
        {t('Connect')}
      </Button>
    </form>
  );
};

const PipedriveForm: React.FC<FormProps> = ({ onStatus, run, busy, onMessage }) => {
  const { t } = useI18n();
  const [form, setForm] = useState({ companyDomain: '', apiToken: '' });
  const sub = form.companyDomain.trim().replace(/^https?:\/\//, '').replace(/\.pipedrive\.com.*$/, '');
  return (
    <form
      className="space-y-2 mt-auto"
      onSubmit={(e) => {
        e.preventDefault();
        run('connect-pipedrive', async () => {
          onStatus(await api.put<IntegrationStatus>('/integrations/crm/pipedrive', form));
          setForm({ ...form, apiToken: '' });
          onMessage(t('Pipedrive connected.'));
        });
      }}
    >
      <p className="text-[11px] text-text-secondary">
        {t('Your API token is under Settings → Personal preferences → API in Pipedrive.')}{' '}
        {sub && (
          <a href={`https://${sub}.pipedrive.com/settings/api`} target="_blank" rel="noreferrer" className="underline inline-flex items-center gap-0.5">
            {t('Open it')}
            <ExternalLink className="w-3 h-3" />
          </a>
        )}
      </p>
      <div>
        <Label htmlFor="pd-domain">{t('Company domain')}</Label>
        <div className="flex items-center gap-1">
          <Input id="pd-domain" value={form.companyDomain} onChange={(e) => setForm({ ...form, companyDomain: e.target.value })} placeholder="yourcompany" autoComplete="off" />
          <span className="text-xs text-text-muted shrink-0">.pipedrive.com</span>
        </div>
      </div>
      <div>
        <Label htmlFor="pd-token">{t('API token')}</Label>
        <Input id="pd-token" type="password" value={form.apiToken} onChange={(e) => setForm({ ...form, apiToken: e.target.value })} autoComplete="off" />
      </div>
      <Button type="submit" size="sm" disabled={!sub || !form.apiToken.trim()} isLoading={busy === 'connect-pipedrive'}>
        {t('Connect')}
      </Button>
    </form>
  );
};
