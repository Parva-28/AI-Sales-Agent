import React, { useEffect, useState } from 'react';
import { CheckCircle2, MessageSquareText, Smartphone } from 'lucide-react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { ErrorBanner, InfoBanner } from '../ui/Common';
import { Input, Label, Select } from '../ui/Field';
import { api, errorText } from '../../lib/api';
import { useI18n } from '../../lib/i18n';
import type { BookingSettings, SmsRecord } from '../../lib/types';
import { fmtDateTime, timeAgo } from '../../lib/format';

interface GatewayDevice {
  id: string;
  name: string | null;
  lastSeen: string | null;
}

/**
 * Settings → Calling: the booking link texted to a prospect who asks for a
 * person. Keys (SMSGate, Calendly token) live on the server; this sets which
 * Calendly event is offered and when the AI follows up.
 */
export const SchedulingSettings: React.FC = () => {
  const { t } = useI18n();
  const [s, setS] = useState<BookingSettings | null>(null);
  const [form, setForm] = useState({ eventUrl: '', followupMinutes: '', maxFollowupCalls: '' });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [testPhone, setTestPhone] = useState('');
  const [testResult, setTestResult] = useState<SmsRecord | null>(null);
  const [devices, setDevices] = useState<GatewayDevice[] | null>(null);

  const apply = (r: BookingSettings) => {
    setS(r);
    setForm({ eventUrl: r.eventUrl, followupMinutes: String(r.followupMinutes), maxFollowupCalls: String(r.maxFollowupCalls) });
  };

  useEffect(() => {
    api.get<BookingSettings>('/bookings/settings').then(apply).catch((e) => setError(errorText(e)));
  }, []);

  const run = async (label: string, work: () => Promise<void>) => {
    setBusy(label);
    setError(null);
    try {
      await work();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(null);
    }
  };

  // A test message usually needs a few seconds to be sent by the phone.
  useEffect(() => {
    if (!testResult || ['sent', 'delivered', 'failed'].includes(testResult.status)) return;
    const id = window.setInterval(() => {
      api.get<SmsRecord>(`/bookings/sms/${testResult.id}`).then(setTestResult).catch(() => undefined);
    }, 3000);
    return () => window.clearInterval(id);
  }, [testResult]);

  if (!s) return error ? <ErrorBanner message={error} /> : null;

  const minutes = Number(form.followupMinutes);
  return (
    <Card className="space-y-4">
      <div>
        <h3 className="text-sm font-semibold flex items-center gap-1.5">
          <MessageSquareText className="w-4 h-4 text-accent" /> {t('Booking link by text')}
        </h3>
        <p className="text-xs text-text-secondary mt-1">
          {t(
            'When a prospect asks for a person on a phone call, the AI asks whether it may text them a link to choose a time with your team. Only after a yes is the text sent. If they have not booked by the follow-up time, the AI calls once more — never if they booked or opted out.'
          )}
        </p>
        <p className="text-xs text-text-secondary mt-1">
          {t('While this is ready, the text is offered before any transfer. A prospect who says no is still put through to your handoff number above, if you set one.')}
        </p>
      </div>

      {s.ready ? (
        <InfoBanner tone="success" icon={<CheckCircle2 className="w-4 h-4" />}>
          {t('Ready: text messages and Calendly are connected.')}
        </InfoBanner>
      ) : (
        <InfoBanner tone="warning">{s.reason}</InfoBanner>
      )}
      <div className="text-xs text-text-secondary space-y-1">
        <p>
          <strong>{t('Automatic follow-up calls')}:</strong>{' '}
          {s.followupsOff ? `${t('off')} — ${s.followupsOff}` : t('on')}
        </p>
        <p>
          <strong>{t('STOP replies')}:</strong>{' '}
          {s.repliesConfigured
            ? s.lastReplyAt
              ? t('receiving — last reply {time}', { time: fmtDateTime(s.lastReplyAt) })
              : t('webhook key set; no reply received yet')
            : t('not set up (SMSGATE_WEBHOOK_SIGNING_KEY)')}
        </p>
      </div>
      <ErrorBanner message={error} />

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <div className="sm:col-span-2">
          <Label htmlFor="calendly-url" hint={s.defaultEventUrl ? t('empty uses {url}', { url: s.defaultEventUrl }) : undefined}>
            {t('Calendly event URL')}
          </Label>
          <Input
            id="calendly-url"
            value={form.eventUrl}
            onChange={(e) => setForm({ ...form, eventUrl: e.target.value })}
            placeholder={s.defaultEventUrl || 'https://calendly.com/your-name/30min'}
          />
        </div>
        <div>
          <Label htmlFor="followup-minutes" hint={t('minutes after the text')}>{t('Follow-up call after')}</Label>
          <Input
            id="followup-minutes"
            type="number"
            min={5}
            max={10080}
            value={form.followupMinutes}
            onChange={(e) => setForm({ ...form, followupMinutes: e.target.value })}
          />
          <p className="text-[11px] text-text-muted mt-1">
            {minutes >= 60 ? t('= {h} h {m} min', { h: Math.floor(minutes / 60), m: minutes % 60 }) : t('5 for a demo, 1440 = one day')}
          </p>
        </div>
        <div>
          <Label htmlFor="followup-max">{t('Maximum follow-up calls')}</Label>
          <Select
            id="followup-max"
            value={form.maxFollowupCalls}
            onChange={(e) => setForm({ ...form, maxFollowupCalls: e.target.value })}
          >
            {[0, 1, 2, 3].map((n) => (
              <option key={n} value={n}>
                {n === 0 ? t('None') : n}
              </option>
            ))}
          </Select>
        </div>
      </div>
      <p className="text-[11px] text-text-muted">
        {t('Follow-up calls respect the prospect’s calling hours, the Do-Not-Call list and your concurrency limits, and pause if Calendly cannot be checked.')}
      </p>
      <div className="flex justify-end items-center gap-3">
        {saved && <span className="text-xs text-success font-semibold">{t('Saved')}</span>}
        <Button
          isLoading={busy === 'save'}
          onClick={() =>
            run('save', async () => {
              apply(
                await api.put<BookingSettings>('/bookings/settings', {
                  eventUrl: form.eventUrl.trim() || null,
                  followupMinutes: Number(form.followupMinutes),
                  maxFollowupCalls: Number(form.maxFollowupCalls)
                })
              );
              setSaved(true);
              setTimeout(() => setSaved(false), 2000);
            })
          }
        >
          {t('Save booking settings')}
        </Button>
      </div>

      <div className="border-t border-border-hairline pt-4 space-y-3">
        <h4 className="text-xs font-semibold uppercase tracking-wider text-text-muted">{t('Test the SMS gateway')}</h4>
        <div className="flex flex-col sm:flex-row gap-2 sm:items-end">
          <div className="flex-1">
            <Label htmlFor="test-sms">{t('Your mobile number')}</Label>
            <Input id="test-sms" value={testPhone} onChange={(e) => setTestPhone(e.target.value)} placeholder="+919876543210" />
          </div>
          <Button
            variant="outline"
            disabled={!s.smsConfigured || !testPhone.trim()}
            isLoading={busy === 'test'}
            onClick={() =>
              run('test', async () => {
                setTestResult(await api.post<SmsRecord>('/bookings/settings/test-sms', { phone: testPhone.trim() }));
              })
            }
          >
            {t('Send test SMS')}
          </Button>
          <Button
            variant="ghost"
            leftIcon={<Smartphone className="w-4 h-4" />}
            disabled={!s.smsConfigured}
            isLoading={busy === 'gateway'}
            onClick={() =>
              run('gateway', async () => {
                setDevices((await api.get<{ devices: GatewayDevice[] }>('/bookings/gateway')).devices);
              })
            }
          >
            {t('Check gateway phone')}
          </Button>
        </div>
        {testResult && (
          <p className={`text-xs ${testResult.status === 'failed' ? 'text-danger' : 'text-text-secondary'}`}>
            {t('Test SMS')}: <strong>{testResult.status}</strong>
            {testResult.sentAt ? ` · ${fmtDateTime(testResult.sentAt)}` : ''}
            {testResult.lastError ? ` — ${testResult.lastError}` : ''}
          </p>
        )}
        {devices && (
          <ul className="text-xs text-text-secondary space-y-1">
            {devices.length === 0 && <li>{t('No Android gateway phone is registered with SMSGate.')}</li>}
            {devices.map((d) => (
              <li key={d.id}>
                <strong>{d.name || d.id}</strong> · <code>{d.id}</code> · {t('last seen')}{' '}
                {d.lastSeen ? timeAgo(d.lastSeen) : t('never')}
              </li>
            ))}
          </ul>
        )}
      </div>
    </Card>
  );
};
