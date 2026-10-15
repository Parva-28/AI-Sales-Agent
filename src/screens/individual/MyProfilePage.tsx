import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { clsx } from 'clsx';
import { CheckCircle2, Eye, EyeOff, Sparkles } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Badge } from '../../components/ui/Badge';
import { ChipsInput, Input, Label, Select, Textarea, Toggle } from '../../components/ui/Field';
import { ErrorBanner, FullPageSpinner, InfoBanner, PageHeader } from '../../components/ui/Common';
import { api, errorText } from '../../lib/api';
import { useAuth } from '../../lib/auth';
import { AVAILABILITY_LABELS, ENGAGEMENT_LABELS } from '../../lib/persona';
import type { Availability, Engagement, TalentProfile } from '../../lib/types';
import { useI18n } from '../../lib/i18n';

const SENIORITY = ['', 'junior', 'mid', 'senior', 'lead'];

export const MyProfilePage: React.FC = () => {
  const { t } = useI18n();
  const { user } = useAuth();
  const [profile, setProfile] = useState<TalentProfile | null>(null);
  const [draft, setDraft] = useState<TalentProfile | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api
      .get<TalentProfile>('/talent/me')
      .then((p) => {
        setProfile(p);
        setDraft(p);
      })
      .catch((e) => setError(errorText(e)));
  }, []);

  const set = <K extends keyof TalentProfile>(k: K, v: TalentProfile[K]) => setDraft((d) => (d ? { ...d, [k]: v } : d));

  const save = async (extra: Partial<TalentProfile> = {}) => {
    if (!draft) return;
    setBusy(true);
    setError(null);
    try {
      const body = { ...draft, ...extra };
      const next = await api.put<TalentProfile>('/talent/me', body);
      setProfile(next);
      setDraft(next);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  if (!draft || !profile) return error ? <ErrorBanner message={error} /> : <FullPageSpinner />;

  const toggleEngagement = (e: Engagement) =>
    set('engagement', draft.engagement.includes(e) ? draft.engagement.filter((x) => x !== e) : [...draft.engagement, e]);

  return (
    <div className="space-y-6">
      <PageHeader
        title={t('My profile')}
        subtitle={t('What companies see when they search, and the only facts your AI agent may state about you.')}
        actions={
          <>
            {saved && (
              <span className="text-xs text-success inline-flex items-center gap-1">
                <CheckCircle2 className="w-3.5 h-3.5" /> {t('Saved')}
              </span>
            )}
            <Button isLoading={busy} onClick={() => save()}>
              {t('Save profile')}
            </Button>
          </>
        }
      />
      <ErrorBanner message={error} />

      {!profile.hasResumeContext && (
        <InfoBanner
          icon={<Sparkles className="w-4 h-4" />}
          action={
            <Link to="/onboarding">
              <Button size="sm">{t('Add my CV')}</Button>
            </Link>
          }
        >
          {t('Add your CV or profile and the AI fills this in for you — and your agent can answer questions about your experience.')}
        </InfoBanner>
      )}

      <Card className={clsx('border-2', profile.published ? 'border-success bg-success-tint/30' : 'border-border-hairline')}>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-start gap-3 min-w-0">
            {profile.published ? <Eye className="w-5 h-5 text-success mt-0.5" /> : <EyeOff className="w-5 h-5 text-text-muted mt-0.5" />}
            <div>
              <p className="font-semibold">{profile.published ? t('Visible to companies') : t('Hidden from companies')}</p>
              <p className="text-sm text-text-secondary">
                {t('Your email and phone are never shown. Companies talk to your agent, and you decide whether to meet.')}
              </p>
            </div>
          </div>
          <Button variant={profile.published ? 'outline' : 'brand'} isLoading={busy} onClick={() => save({ published: !profile.published })}>
            {profile.published ? t('Go hidden') : t('Go visible')}
          </Button>
        </div>
      </Card>

      <Card className="space-y-4">
        <h2 className="text-sm font-semibold">{t('About you')}</h2>
        <div>
          <Label hint={t('one line companies see first')}>{t('Headline')}</Label>
          <Input
            value={draft.headline}
            placeholder={t('e.g. Freelance React & Node developer, 6 years')}
            onChange={(e) => set('headline', e.target.value)}
          />
        </div>
        <div>
          <Label hint={t('what you do, who you do it for')}>{t('Summary')}</Label>
          <Textarea rows={4} value={draft.summary} onChange={(e) => set('summary', e.target.value)} />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <Label>{t('Years of experience')}</Label>
            <Input type="number" min={0} max={70} value={draft.yearsExperience} onChange={(e) => set('yearsExperience', Number(e.target.value))} />
          </div>
          <div>
            <Label>{t('Seniority')}</Label>
            <Select value={draft.seniority} onChange={(e) => set('seniority', e.target.value)}>
              {SENIORITY.map((s) => (
                <option key={s} value={s}>
                  {s ? s[0].toUpperCase() + s.slice(1) : t('Not set')}
                </option>
              ))}
            </Select>
          </div>
          <div>
            <Label>{t('Portfolio or LinkedIn')}</Label>
            <Input value={draft.portfolioUrl} placeholder="https://" onChange={(e) => set('portfolioUrl', e.target.value)} />
          </div>
        </div>
        <div>
          <Label hint={t('the skills companies search for')}>{t('Skills')}</Label>
          <ChipsInput value={draft.skills} onChange={(v) => set('skills', v)} placeholder={t('e.g. React, Node.js, PostgreSQL')} />
        </div>
        <div>
          <Label hint={t('titles you would take')}>{t('Roles')}</Label>
          <ChipsInput value={draft.roleTitles} onChange={(v) => set('roleTitles', v)} placeholder={t('e.g. Frontend developer')} />
        </div>
      </Card>

      <Card className="space-y-4">
        <h2 className="text-sm font-semibold">{t('Availability')}</h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <Label>{t('Status')}</Label>
            <Select value={draft.availability} onChange={(e) => set('availability', e.target.value as Availability)}>
              {(Object.keys(AVAILABILITY_LABELS) as Availability[]).map((a) => (
                <option key={a} value={a}>
                  {t(AVAILABILITY_LABELS[a])}
                </option>
              ))}
            </Select>
          </div>
          <div>
            <Label hint={t('0 for full-time')}>{t('Hours per week')}</Label>
            <Input type="number" min={0} max={80} value={draft.hoursPerWeek} onChange={(e) => set('hoursPerWeek', Number(e.target.value))} />
          </div>
          <div>
            <Label>{t('Notice period')}</Label>
            <Input value={draft.noticePeriod} placeholder={t('e.g. 2 weeks')} onChange={(e) => set('noticePeriod', e.target.value)} />
          </div>
        </div>
        <div>
          <Label>{t('Open to')}</Label>
          <div className="flex flex-wrap gap-2">
            {(Object.keys(ENGAGEMENT_LABELS) as Engagement[]).map((e) => (
              <button
                key={e}
                type="button"
                aria-pressed={draft.engagement.includes(e)}
                onClick={() => toggleEngagement(e)}
                className={clsx(
                  'px-3 py-1.5 rounded-full border text-sm',
                  draft.engagement.includes(e) ? 'border-accent bg-accent-tint text-accent font-semibold' : 'border-border-hairline hover:bg-canvas'
                )}
              >
                {t(ENGAGEMENT_LABELS[e])}
              </button>
            ))}
          </div>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <Label hint={t('what you tell companies up front')}>{t('Rate or salary expectation')}</Label>
            <Input value={draft.rateExpectation} placeholder={t('e.g. $45/hour, or ₹18L per year')} onChange={(e) => set('rateExpectation', e.target.value)} />
          </div>
          <div>
            <Label>{t('Where you work')}</Label>
            <ChipsInput value={draft.locations} onChange={(v) => set('locations', v)} placeholder={t('e.g. Ahmedabad, India')} />
          </div>
        </div>
        <Toggle
          checked={draft.remoteOk}
          onChange={(v) => set('remoteOk', v)}
          label={t('Open to remote work')}
          description={t('Companies filter by this.')}
        />
        <div>
          <Label>{t('Languages you work in')}</Label>
          <ChipsInput value={draft.languages} onChange={(v) => set('languages', v)} placeholder={t('e.g. English, हिन्दी')} />
        </div>
      </Card>

      <Card className="space-y-4">
        <div>
          <h2 className="text-sm font-semibold">{t('Your AI agent')}</h2>
          <p className="text-xs text-text-secondary mt-0.5">
            {t('It speaks for you when a company wants to talk, using only the facts on this page and your CV. It never agrees to a rate or a start date — it books a meeting so you decide.')}
          </p>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <Label>{t('Agent name')}</Label>
            <Input value={draft.agentName} onChange={(e) => set('agentName', e.target.value)} />
          </div>
          <div>
            <Label hint={t('used for meeting times')}>{t('Time zone')}</Label>
            <Input value={draft.timezone} placeholder={t('Asia/Kolkata')} onChange={(e) => set('timezone', e.target.value)} />
          </div>
        </div>
        <div className="p-4 bg-canvas rounded-2xl border border-border-hairline text-sm">
          <p className="text-xs text-text-muted mb-1.5">{t('Your agent opens with something like:')}</p>
          <p className="italic">
            {t('“Hello, I\'m {agent}, {name}\'s AI agent.', { agent: draft.agentName || t('your agent'), name: user?.name.split(' ')[0] || '' })}{' '}
            {draft.headline ? `${draft.headline}.` : ''} {t('What does the role need?”')}
          </p>
        </div>
      </Card>

      <Card className="space-y-3">
        <h2 className="text-sm font-semibold">{t('How companies see you')}</h2>
        <div className="p-4 rounded-2xl border border-border-hairline">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="font-semibold">{user?.name}</p>
              <p className="text-sm text-text-secondary">{draft.headline || t('Add a headline')}</p>
            </div>
            <Badge variant={draft.availability === 'available' ? 'success' : draft.availability === 'open' ? 'accent' : 'muted'}>
              {t(AVAILABILITY_LABELS[draft.availability])}
            </Badge>
          </div>
          <p className="text-sm text-text-secondary mt-2 line-clamp-3">{draft.summary || t('Add a summary so companies understand what you do.')}</p>
          <div className="flex flex-wrap gap-1.5 mt-3">
            {draft.skills.slice(0, 10).map((s) => (
              <Badge key={s} size="sm" variant="outline">
                {s}
              </Badge>
            ))}
          </div>
          <p className="text-xs text-text-muted mt-3">
            {draft.yearsExperience ? t('{n} years', { n: draft.yearsExperience }) : t('Experience not set')}
            {draft.locations.length ? ` · ${draft.locations.join(', ')}` : ''}
            {draft.remoteOk ? t(' · Remote OK') : ''}
            {draft.rateExpectation ? ` · ${draft.rateExpectation}` : ''}
          </p>
        </div>
      </Card>

      <div className="flex justify-end sticky bottom-0 py-3 bg-canvas/95">
        <Button size="lg" isLoading={busy} onClick={() => save()}>
          {t('Save profile')}
        </Button>
      </div>
    </div>
  );
};
