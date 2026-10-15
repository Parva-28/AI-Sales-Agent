import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { clsx } from 'clsx';
import { Compass, Plus, Rocket, Save, Trash2, Upload } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Input, Label, Select, Textarea, Toggle } from '../../components/ui/Field';
import { ErrorBanner, FitPill, PageHeader, Spinner } from '../../components/ui/Common';
import { LanguageSelect, SwitchingNote } from '../../components/shared/LanguageSelect';
import { api, errorText } from '../../lib/api';
import { useAuth } from '../../lib/auth';
import type { Campaign, Lead, Paginated } from '../../lib/types';
import { fromLocalInput } from '../../lib/format';
import { useI18n } from '../../lib/i18n';

const DEFAULT_QUESTIONS = [
  'What is driving this requirement right now?',
  'What timeline are you working towards?',
  'Is there a budget set aside, and who else is involved in the decision?'
];

function timezones(): string[] {
  try {
    return Intl.supportedValuesOf('timeZone');
  } catch {
    return ['UTC', 'Asia/Kolkata', 'Europe/London', 'America/New_York', 'Asia/Singapore', 'Asia/Dubai', 'Australia/Sydney'];
  }
}

export const NewCampaignPage: React.FC = () => {
  const { t } = useI18n();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const { tenant } = useAuth();
  const preselected = useMemo(() => (params.get('leadIds') || '').split(',').filter(Boolean), [params]);
  const [form, setForm] = useState({
    name: '',
    mode: 'calling_only' as 'calling_only' | 'leads_and_calling',
    agentName: 'Rizzon',
    language: 'en',
    objective: '',
    qualifyingQuestions: DEFAULT_QUESTIONS,
    scheduleType: 'now' as 'now' | 'later',
    startAt: '',
    windowStart: '09:00',
    windowEnd: '18:00',
    respectLeadTimezone: true,
    defaultTimezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC',
    maxAttempts: 3,
    retryIntervalMinutes: 120,
    voicemailEnabled: true,
    voicemailMessage: '',
    recurrence: 'none' as Campaign['recurrence'],
    autoEnrollMinFit: 75,
    recoveryEnabled: true,
    recoveryDisconnectSeconds: 12,
    recoveryInitialDelayMinutes: 2,
    recoveryFollowupHours: 24,
    recoveryMaxFollowups: 3,
    recoveryAutoReply: true,
    recoveryAutoCallback: true,
    recoveryBusinessHoursOnly: true,
    recoveryRequireApproval: false,
    recoveryMentionSource: true,
    regionsText: ''
  });
  const [leads, setLeads] = useState<Lead[] | null>(null);
  const [selected, setSelected] = useState<string[]>(preselected);
  const [leadQuery, setLeadQuery] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const set = <K extends keyof typeof form>(k: K, v: (typeof form)[K]) => setForm((f) => ({ ...f, [k]: v }));

  useEffect(() => {
    api
      .get<Paginated<Lead>>('/leads', { hasPhone: true, pageSize: 200, sort: 'fit', origin: params.get('origin') || '' })
      .then((res) => {
        setLeads(res.items);
        if (params.get('origin') && !preselected.length) setSelected(res.items.filter((l) => !['do_not_call', 'not_interested', 'interested', 'handed_off', 'contacted', 'callback'].includes(l.status)).map((l) => l.id));
      })
      .catch((e) => setError(errorText(e)));
  }, [params, preselected.length]);

  const visibleLeads = (leads || []).filter((l) =>
    !leadQuery ? true : `${l.prospectName} ${l.companyName} ${l.requirementTitle}`.toLowerCase().includes(leadQuery.toLowerCase())
  );

  const submit = async (launch: boolean) => {
    setError(null);
    if (!form.name.trim()) return setError(t('Give the campaign a name.'));
    if (form.mode === 'calling_only' && selected.length === 0) return setError(t('Select at least one lead to call.'));
    setBusy(true);
    try {
      const campaign = await api.post<Campaign & { enrollment: { added: number; skipped: { reason: string }[] } }>('/campaigns', {
        ...form,
        targetRegions: form.regionsText.split(',').map((r) => r.trim()).filter(Boolean),
        leadIds: selected,
        startAt: form.scheduleType === 'later' ? fromLocalInput(form.startAt) : null,
        launch: false
      });
      let launchError: string | null = null;
      if (launch) {
        try {
          await api.post(`/campaigns/${campaign.id}/launch`);
        } catch (e) {
          launchError = errorText(e);
        }
      }
      const skipped = campaign.enrollment.skipped;
      const enrollmentNotice = skipped.length
        ? `${skipped.length} lead(s) skipped: ${[...new Set(skipped.map((item) => item.reason))].join('; ')}.`
        : null;
      navigate(`/campaigns/${campaign.id}`, { state: { launchError, enrollmentNotice } });
    } catch (e) {
      setError(errorText(e));
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6 max-w-5xl">
      <PageHeader title={t('New AI calling campaign')} subtitle={t('The AI agent uses your business profile and FAQs, plus the questions you set here.')} />
      <ErrorBanner message={error} />

      <Card className="space-y-4">
        <h2 className="text-sm font-semibold">{t('1 · Campaign')}</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <Label>{t('Name')}</Label>
            <Input value={form.name} onChange={(e) => set('name', e.target.value)} placeholder={t('e.g. SharePoint migration — India Q4')} />
          </div>
          <div>
            <Label>{t('Type')}</Label>
            <div className="grid grid-cols-2 gap-2">
              {[
                { id: 'calling_only', label: 'Calling only', icon: Upload, hint: 'Call leads you choose' },
                { id: 'leads_and_calling', label: 'Leads + Calling', icon: Compass, hint: 'Auto-call new discovered leads' }
              ].map((m) => (
                <button
                  key={m.id}
                  type="button"
                  disabled={m.id === 'leads_and_calling' && !tenant?.leadGenEnabled}
                  onClick={() => set('mode', m.id as typeof form.mode)}
                  className={clsx(
                    'p-2.5 rounded-xl border text-left text-xs disabled:opacity-50',
                    form.mode === m.id ? 'border-accent bg-accent-tint/50' : 'border-border-hairline hover:bg-canvas'
                  )}
                >
                  <m.icon className="w-3.5 h-3.5 text-accent" />
                  <span className="block font-semibold mt-1">{t(m.label)}</span>
                  <span className="text-text-muted">{t(m.hint)}</span>
                </button>
              ))}
            </div>
          </div>
          <div>
            <Label>{t('Agent name')}</Label>
            <Input value={form.agentName} onChange={(e) => set('agentName', e.target.value)} />
          </div>
          <div>
            <Label hint={t('leads with their own language override this')}>{t('Starting language')}</Label>
            <LanguageSelect value={form.language} onChange={(v) => set('language', v)} />
            <SwitchingNote code={form.language} />
          </div>
          <div className="sm:col-span-2">
            <Label hint={t('optional · leave empty to call anywhere')}>{t('Target regions')}</Label>
            <Input
              value={form.regionsText}
              onChange={(e) => set('regionsText', e.target.value)}
              placeholder={t('e.g. Gujarat, Maharashtra, United Kingdom')}
            />
            <p className="text-xs text-text-secondary mt-1">
              {t('Leads known to be elsewhere are not enrolled. A city counts toward its state — Surat is in Gujarat. Leads with no location are kept, since nothing shows they are outside.')}
            </p>
          </div>
        </div>
        <div>
          <Label hint={t('what a successful call achieves')}>{t('Objective')}</Label>
          <Textarea rows={2} value={form.objective} onChange={(e) => set('objective', e.target.value)} placeholder={t('Qualify need, timeline and budget, and book a 30-minute call with our solutions architect.')} />
        </div>
        <div>
          <Label>{t('Qualifying questions')}</Label>
          <div className="space-y-2">
            {form.qualifyingQuestions.map((q, i) => (
              <div key={i} className="flex gap-2">
                <Input value={q} onChange={(e) => set('qualifyingQuestions', form.qualifyingQuestions.map((x, idx) => (idx === i ? e.target.value : x)))} />
                <button type="button" aria-label={t('Remove question')} className="p-2 text-text-muted hover:text-danger" onClick={() => set('qualifyingQuestions', form.qualifyingQuestions.filter((_, idx) => idx !== i))}>
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
            <Button size="sm" variant="ghost" leftIcon={<Plus className="w-3.5 h-3.5" />} onClick={() => set('qualifyingQuestions', [...form.qualifyingQuestions, ''])}>
              {t('Add question')}
            </Button>
          </div>
        </div>
      </Card>

      <Card className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold">{t('2 · Who to call')}</h2>
          <span className="text-xs text-text-muted">{selected.length} selected</span>
        </div>
        {form.mode === 'leads_and_calling' && (
          <div className="p-3 bg-accent-tint/40 rounded-2xl">
            <Label>{t('Auto-enroll discovered leads with fit ≥ {fit} (and a phone number)', { fit: form.autoEnrollMinFit })}</Label>
            <input type="range" min={50} max={95} step={5} value={form.autoEnrollMinFit} onChange={(e) => set('autoEnrollMinFit', Number(e.target.value))} className="w-full accent-accent" />
          </div>
        )}
        <div className="flex gap-2">
          <Input placeholder={t('Filter leads…')} value={leadQuery} onChange={(e) => setLeadQuery(e.target.value)} />
          <Button variant="outline" size="md" onClick={() => setSelected(Array.from(new Set([...selected, ...visibleLeads.map((l) => l.id)])))}>
            {t('Select all')}
          </Button>
          <Button variant="ghost" size="md" onClick={() => setSelected([])}>
            {t('Clear')}
          </Button>
        </div>
        {leads === null ? (
          <div className="flex justify-center py-6">
            <Spinner />
          </div>
        ) : leads.length === 0 ? (
          <p className="text-sm text-text-muted">{t('No leads with phone numbers yet. Import a list or enrich discovered leads first.')}</p>
        ) : (
          <div className="max-h-80 overflow-y-auto border border-border-hairline rounded-2xl divide-y divide-border-hairline">
            {visibleLeads.map((l) => (
              <label key={l.id} className="flex items-center gap-3 px-3 py-2.5 hover:bg-canvas cursor-pointer text-sm">
                <input
                  type="checkbox"
                  className="accent-accent"
                  checked={selected.includes(l.id)}
                  onChange={(e) => setSelected(e.target.checked ? [...selected, l.id] : selected.filter((x) => x !== l.id))}
                />
                {l.origin !== 'imported' && <FitPill score={l.fit.total} />}
                <span className="flex-1 min-w-0">
                  <span className="block truncate font-medium">{l.prospectName || l.companyName || t('Unnamed')}</span>
                  <span className="block truncate text-xs text-text-muted">
                    {l.phone} · {l.timezone || t('time zone unknown')} · {l.status.replace(/_/g, ' ')}
                  </span>
                </span>
              </label>
            ))}
          </div>
        )}
      </Card>

      <Card className="space-y-4">
        <h2 className="text-sm font-semibold">{t('3 · When to call')}</h2>
        <div className="flex gap-2">
          {(['now', 'later'] as const).map((s) => (
            <button key={s} type="button" onClick={() => set('scheduleType', s)} className={clsx('px-3 py-1.5 rounded-xl text-sm border', form.scheduleType === s ? (s === 'later' ? 'border-warning bg-schedule/50 text-ink font-semibold' : 'border-success bg-brand/50 text-ink font-semibold') : 'border-border-hairline')}>
              {s === 'now' ? t('Start immediately') : t('Schedule start')}
            </button>
          ))}
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {form.scheduleType === 'later' && (
            <div>
              <Label>{t('Start at')}</Label>
              <Input type="datetime-local" value={form.startAt} onChange={(e) => set('startAt', e.target.value)} />
            </div>
          )}
          <div>
            <Label>{t('Call window from')}</Label>
            <Input type="time" value={form.windowStart} onChange={(e) => set('windowStart', e.target.value)} />
          </div>
          <div>
            <Label>to</Label>
            <Input type="time" value={form.windowEnd} onChange={(e) => set('windowEnd', e.target.value)} />
          </div>
          <div>
            <Label hint={t('when a lead\'s zone is unknown')}>{t('Default time zone')}</Label>
            <Select value={form.defaultTimezone} onChange={(e) => set('defaultTimezone', e.target.value)}>
              {timezones().map((tz) => (
                <option key={tz} value={tz}>
                  {tz}
                </option>
              ))}
            </Select>
          </div>
        </div>
        <Toggle
          checked={form.respectLeadTimezone}
          onChange={(v) => set('respectLeadTimezone', v)}
          label={t('Call within each prospect\'s local business hours')}
          description={t('Uses the lead\'s time zone (from location or phone number). Weekends are skipped. Callbacks the prospect asks for are honoured at the agreed time.')}
        />
      </Card>

      <Card className="space-y-4">
        <h2 className="text-sm font-semibold">{t('4 · Retries, voicemail & repeat')}</h2>
        <p className="text-sm text-text-secondary">{t('Routine retries stop after a prospect responds. Your team handles follow-up; only an explicit callback requested by the prospect can run automatically.')}</p>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <Label hint={t('including the first call')}>{t('Max attempts per lead')}</Label>
            <Select value={form.maxAttempts} onChange={(e) => set('maxAttempts', Number(e.target.value))}>
              {[1, 2, 3, 4, 5, 6, 8, 10].map((n) => (
                <option key={n} value={n}>
                  {n}
                </option>
              ))}
            </Select>
          </div>
          <div>
            <Label hint={t('when nobody answers')}>{t('Retry after')}</Label>
            <Select value={form.retryIntervalMinutes} onChange={(e) => set('retryIntervalMinutes', Number(e.target.value))}>
              {[
                [30, '30 minutes'],
                [60, '1 hour'],
                [120, '2 hours'],
                [240, '4 hours'],
                [1440, '1 day']
              ].map(([v, l]) => (
                <option key={v} value={v}>
                  {l}
                </option>
              ))}
            </Select>
          </div>
          <div>
            <Label>{t('Repeat campaign')}</Label>
            <Select value={form.recurrence} onChange={(e) => set('recurrence', e.target.value as Campaign['recurrence'])}>
              <option value="none">{t('Don\'t repeat')}</option>
              <option value="daily">{t('Daily')}</option>
              <option value="weekly">{t('Weekly')}</option>
              <option value="monthly">{t('Monthly (calendar month)')}</option>
            </Select>
            {form.recurrence === 'monthly' && <p className="text-xs text-text-secondary mt-2">{t('After each run finishes, repeat next calendar month on the original start day and time in {zone}. Short months use their last day.', { zone: form.defaultTimezone })}</p>}
          </div>
        </div>
        <Toggle checked={form.voicemailEnabled} onChange={(v) => set('voicemailEnabled', v)} label={t('Leave a voicemail when a machine answers')} />
        {form.voicemailEnabled && (
          <div>
            <Label hint={t('leave empty and the AI writes one per prospect')}>{t('Voicemail message')}</Label>
            <Textarea rows={2} value={form.voicemailMessage} onChange={(e) => set('voicemailMessage', e.target.value)} />
            <p className="text-xs text-text-secondary mt-2">
              {t('Left empty, the AI writes the message for each prospect: who is calling, why — summarised from their own posted requirement — and the time of the next automatic attempt. It says it is an AI, speaks the campaign\'s language, and may only use facts from your profile and FAQs.')}
            </p>
          </div>
        )}
      </Card>

      <Card className="space-y-4">
        <div>
          <h2 className="text-sm font-semibold">{t('5 · When someone hangs up')}</h2>
          <p className="text-xs text-text-secondary mt-1">
            {t('A prospect who answers and rings off in a few seconds usually did not trust an unexpected automated call. Rather than redial, the platform emails them the context the call never got to, reads their reply, and books a time if they ask for one.')}
          </p>
        </div>
        <Toggle
          checked={form.recoveryEnabled}
          onChange={(v) => set('recoveryEnabled', v)}
          label={t('Email prospects who hang up on the AI call')}
        />
        {form.recoveryEnabled && (
          <>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <Label hint={t('answered, then gone without speaking')}>{t('Treat a hangup within')}</Label>
                <div className="flex items-center gap-2">
                  <Input
                    type="number"
                    min={1}
                    max={120}
                    value={form.recoveryDisconnectSeconds}
                    onChange={(e) => set('recoveryDisconnectSeconds', Number(e.target.value))}
                  />
                  <span className="text-sm text-text-secondary shrink-0">seconds</span>
                </div>
              </div>
              <div>
                <Label hint={t('gives the call time to settle')}>{t('Send the first email after')}</Label>
                <div className="flex items-center gap-2">
                  <Input
                    type="number"
                    min={0}
                    max={1440}
                    value={form.recoveryInitialDelayMinutes}
                    onChange={(e) => set('recoveryInitialDelayMinutes', Number(e.target.value))}
                  />
                  <span className="text-sm text-text-secondary shrink-0">minutes</span>
                </div>
              </div>
              <div>
                <Label>{t('Wait between follow-ups')}</Label>
                <div className="flex items-center gap-2">
                  <Input
                    type="number"
                    min={1}
                    max={336}
                    value={form.recoveryFollowupHours}
                    onChange={(e) => set('recoveryFollowupHours', Number(e.target.value))}
                  />
                  <span className="text-sm text-text-secondary shrink-0">hours</span>
                </div>
              </div>
              <div>
                <Label hint={t('after the first email; then it stops')}>{t('Maximum follow-ups')}</Label>
                <Input
                  type="number"
                  min={0}
                  max={10}
                  value={form.recoveryMaxFollowups}
                  onChange={(e) => set('recoveryMaxFollowups', Number(e.target.value))}
                />
              </div>
            </div>
            <Toggle
              checked={form.recoveryAutoCallback}
              onChange={(v) => set('recoveryAutoCallback', v)}
              label={t('Book the callback automatically when a prospect names a time')}
            />
            <Toggle
              checked={form.recoveryAutoReply}
              onChange={(v) => set('recoveryAutoReply', v)}
              label={t('Reply asking for a time when a prospect is interested but does not give one')}
            />
            <Toggle
              checked={form.recoveryBusinessHoursOnly}
              onChange={(v) => set('recoveryBusinessHoursOnly', v)}
              label={t('Keep callbacks inside the calling window above')}
            />
            <Toggle
              checked={form.recoveryMentionSource}
              onChange={(v) => set('recoveryMentionSource', v)}
              label={t('Say the requirement was publicly posted')}
            />
            <Toggle
              checked={form.recoveryRequireApproval}
              onChange={(v) => set('recoveryRequireApproval', v)}
              label={t('Hold AI replies for my approval before they send')}
            />
            <p className="text-xs text-text-secondary">
              {t('A prospect who declines, asks to be removed, or whose address bounces is never emailed again, and the lead comes back to you with the reason.')}
            </p>
          </>
        )}
      </Card>

      <div className="flex flex-wrap justify-end gap-2 pb-6">
        <Button variant="outline" size="lg" isLoading={busy} onClick={() => submit(false)} leftIcon={<Save className="w-4 h-4" />}>
          {t('Save as draft')}
        </Button>
        <Button variant={form.scheduleType === 'later' ? 'schedule' : 'brand'} size="lg" isLoading={busy} onClick={() => submit(true)} leftIcon={<Rocket className="w-4 h-4" />}>
          {form.scheduleType === 'later' ? t('Schedule campaign') : t('Launch campaign')}
        </Button>
      </div>
    </div>
  );
};
