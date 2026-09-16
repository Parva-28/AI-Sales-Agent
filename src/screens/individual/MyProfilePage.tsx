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

const SENIORITY = ['', 'junior', 'mid', 'senior', 'lead'];

export const MyProfilePage: React.FC = () => {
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
        title="My profile"
        subtitle="What companies see when they search, and the only facts your AI agent may state about you."
        actions={
          <>
            {saved && (
              <span className="text-xs text-emerald-600 inline-flex items-center gap-1">
                <CheckCircle2 className="w-3.5 h-3.5" /> Saved
              </span>
            )}
            <Button isLoading={busy} onClick={() => save()}>
              Save profile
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
              <Button size="sm">Add my CV</Button>
            </Link>
          }
        >
          Add your CV or profile and the AI fills this in for you — and your agent can answer questions about your experience.
        </InfoBanner>
      )}

      <Card className={clsx('border-2', profile.published ? 'border-emerald-200 bg-success-tint/30' : 'border-border-hairline')}>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-start gap-3 min-w-0">
            {profile.published ? <Eye className="w-5 h-5 text-emerald-600 mt-0.5" /> : <EyeOff className="w-5 h-5 text-text-muted mt-0.5" />}
            <div>
              <p className="font-semibold">{profile.published ? 'Visible to companies' : 'Hidden from companies'}</p>
              <p className="text-sm text-text-secondary">
                Your email and phone are never shown. Companies talk to your agent, and you decide whether to meet.
              </p>
            </div>
          </div>
          <Button variant={profile.published ? 'outline' : 'brand'} isLoading={busy} onClick={() => save({ published: !profile.published })}>
            {profile.published ? 'Go hidden' : 'Go visible'}
          </Button>
        </div>
      </Card>

      <Card className="space-y-4">
        <h2 className="text-sm font-semibold">About you</h2>
        <div>
          <Label hint="one line companies see first">Headline</Label>
          <Input
            value={draft.headline}
            placeholder="e.g. Freelance React & Node developer, 6 years"
            onChange={(e) => set('headline', e.target.value)}
          />
        </div>
        <div>
          <Label hint="what you do, who you do it for">Summary</Label>
          <Textarea rows={4} value={draft.summary} onChange={(e) => set('summary', e.target.value)} />
        </div>
        <div className="grid sm:grid-cols-3 gap-4">
          <div>
            <Label>Years of experience</Label>
            <Input type="number" min={0} max={70} value={draft.yearsExperience} onChange={(e) => set('yearsExperience', Number(e.target.value))} />
          </div>
          <div>
            <Label>Seniority</Label>
            <Select value={draft.seniority} onChange={(e) => set('seniority', e.target.value)}>
              {SENIORITY.map((s) => (
                <option key={s} value={s}>
                  {s ? s[0].toUpperCase() + s.slice(1) : 'Not set'}
                </option>
              ))}
            </Select>
          </div>
          <div>
            <Label>Portfolio or LinkedIn</Label>
            <Input value={draft.portfolioUrl} placeholder="https://" onChange={(e) => set('portfolioUrl', e.target.value)} />
          </div>
        </div>
        <div>
          <Label hint="the skills companies search for">Skills</Label>
          <ChipsInput value={draft.skills} onChange={(v) => set('skills', v)} placeholder="e.g. React, Node.js, PostgreSQL" />
        </div>
        <div>
          <Label hint="titles you would take">Roles</Label>
          <ChipsInput value={draft.roleTitles} onChange={(v) => set('roleTitles', v)} placeholder="e.g. Frontend developer" />
        </div>
      </Card>

      <Card className="space-y-4">
        <h2 className="text-sm font-semibold">Availability</h2>
        <div className="grid sm:grid-cols-3 gap-4">
          <div>
            <Label>Status</Label>
            <Select value={draft.availability} onChange={(e) => set('availability', e.target.value as Availability)}>
              {(Object.keys(AVAILABILITY_LABELS) as Availability[]).map((a) => (
                <option key={a} value={a}>
                  {AVAILABILITY_LABELS[a]}
                </option>
              ))}
            </Select>
          </div>
          <div>
            <Label hint="0 for full-time">Hours per week</Label>
            <Input type="number" min={0} max={80} value={draft.hoursPerWeek} onChange={(e) => set('hoursPerWeek', Number(e.target.value))} />
          </div>
          <div>
            <Label>Notice period</Label>
            <Input value={draft.noticePeriod} placeholder="e.g. 2 weeks" onChange={(e) => set('noticePeriod', e.target.value)} />
          </div>
        </div>
        <div>
          <Label>Open to</Label>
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
                {ENGAGEMENT_LABELS[e]}
              </button>
            ))}
          </div>
        </div>
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <Label hint="what you tell companies up front">Rate or salary expectation</Label>
            <Input value={draft.rateExpectation} placeholder="e.g. $45/hour, or ₹18L per year" onChange={(e) => set('rateExpectation', e.target.value)} />
          </div>
          <div>
            <Label>Where you work</Label>
            <ChipsInput value={draft.locations} onChange={(v) => set('locations', v)} placeholder="e.g. Ahmedabad, India" />
          </div>
        </div>
        <Toggle
          checked={draft.remoteOk}
          onChange={(v) => set('remoteOk', v)}
          label="Open to remote work"
          description="Companies filter by this."
        />
        <div>
          <Label>Languages you work in</Label>
          <ChipsInput value={draft.languages} onChange={(v) => set('languages', v)} placeholder="e.g. English, हिन्दी" />
        </div>
      </Card>

      <Card className="space-y-4">
        <div>
          <h2 className="text-sm font-semibold">Your AI agent</h2>
          <p className="text-xs text-text-secondary mt-0.5">
            It speaks for you when a company wants to talk, using only the facts on this page and your CV. It never agrees to a rate or a start
            date — it books a meeting so you decide.
          </p>
        </div>
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <Label>Agent name</Label>
            <Input value={draft.agentName} onChange={(e) => set('agentName', e.target.value)} />
          </div>
          <div>
            <Label hint="used for meeting times">Time zone</Label>
            <Input value={draft.timezone} placeholder="Asia/Kolkata" onChange={(e) => set('timezone', e.target.value)} />
          </div>
        </div>
        <div className="p-4 bg-canvas rounded-2xl border border-border-hairline text-sm">
          <p className="text-xs text-text-muted mb-1.5">Your agent opens with something like:</p>
          <p className="italic">
            “Hello, I'm {draft.agentName || 'your agent'}, {user?.name.split(' ')[0]}'s AI agent.{' '}
            {draft.headline ? `${draft.headline}.` : ''} What does the role need?”
          </p>
        </div>
      </Card>

      <Card className="space-y-3">
        <h2 className="text-sm font-semibold">How companies see you</h2>
        <div className="p-4 rounded-2xl border border-border-hairline">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="font-semibold">{user?.name}</p>
              <p className="text-sm text-text-secondary">{draft.headline || 'Add a headline'}</p>
            </div>
            <Badge variant={draft.availability === 'available' ? 'success' : draft.availability === 'open' ? 'accent' : 'muted'}>
              {AVAILABILITY_LABELS[draft.availability]}
            </Badge>
          </div>
          <p className="text-sm text-text-secondary mt-2 line-clamp-3">{draft.summary || 'Add a summary so companies understand what you do.'}</p>
          <div className="flex flex-wrap gap-1.5 mt-3">
            {draft.skills.slice(0, 10).map((s) => (
              <Badge key={s} size="sm" variant="outline">
                {s}
              </Badge>
            ))}
          </div>
          <p className="text-xs text-text-muted mt-3">
            {draft.yearsExperience ? `${draft.yearsExperience} years` : 'Experience not set'}
            {draft.locations.length ? ` · ${draft.locations.join(', ')}` : ''}
            {draft.remoteOk ? ' · Remote OK' : ''}
            {draft.rateExpectation ? ` · ${draft.rateExpectation}` : ''}
          </p>
        </div>
      </Card>

      <div className="flex justify-end sticky bottom-0 py-3 bg-canvas/95">
        <Button size="lg" isLoading={busy} onClick={() => save()}>
          Save profile
        </Button>
      </div>
    </div>
  );
};
