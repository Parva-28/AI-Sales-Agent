import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { clsx } from 'clsx';
import { MessagesSquare, Radar, ShieldCheck, Sparkles } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Badge } from '../../components/ui/Badge';
import { ChipsInput, Input, Label, Select, Textarea, Toggle } from '../../components/ui/Field';
import { EmptyState, ErrorBanner, InfoBanner, Meter, PageHeader, Spinner } from '../../components/ui/Common';
import { api, errorText } from '../../lib/api';
import { AVAILABILITY_LABELS, ENGAGEMENT_LABELS } from '../../lib/persona';
import type { Availability, Engagement, Match, TalentCard } from '../../lib/types';

/** The weights the ranking model applies — shown so a recruiter can read a score honestly. */
const MODEL = [
  { code: '01', label: 'SKILLS MATCH', weight: '50%', body: 'How far the listed skills and roles cover what your role needs. A missing core skill caps the score below 40.' },
  { code: '02', label: 'EXPERIENCE', weight: '30%', body: 'Seniority and years against what the role asks for — judged only on what the person published.' },
  { code: '03', label: 'AVAILABILITY', weight: '20%', body: 'Available now beats open to offers, and an exact engagement match (contract vs full-time) counts.' }
];

export const TalentSearchPage: React.FC = () => {
  const navigate = useNavigate();
  const [roleTitle, setRoleTitle] = useState('');
  const [roleDescription, setRoleDescription] = useState('');
  const [skills, setSkills] = useState<string[]>([]);
  const [availability, setAvailability] = useState<'' | Availability>('');
  const [engagement, setEngagement] = useState<'' | Engagement>('');
  const [remoteOnly, setRemoteOnly] = useState(false);
  const [minYears, setMinYears] = useState(0);
  const [results, setResults] = useState<{ items: TalentCard[]; ranked: boolean; poolSize?: number } | null>(null);
  const [searching, setSearching] = useState(false);
  const [contacting, setContacting] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const search = async () => {
    setSearching(true);
    setError(null);
    try {
      setResults(
        await api.post<{ items: TalentCard[]; ranked: boolean; poolSize?: number }>('/talent/search', {
          roleTitle,
          roleDescription,
          skills,
          availability: availability || null,
          engagement: engagement || null,
          remoteOnly,
          minYears,
          rank: true
        })
      );
    } catch (e) {
      setError(errorText(e));
    } finally {
      setSearching(false);
    }
  };

  const talkToAgent = async (card: TalentCard) => {
    if (!roleTitle.trim()) {
      setError('Give the role a title first — the agent needs to know what you are hiring for.');
      return;
    }
    setContacting(card.talentTenantId);
    setError(null);
    try {
      const match = await api.post<Match>('/matches', {
        talentTenantId: card.talentTenantId,
        roleTitle: roleTitle.trim(),
        roleDescription
      });
      navigate(`/matches/${match.id}`);
    } catch (e) {
      setError(errorText(e));
      setContacting(null);
    }
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Talent radar"
        subtitle="People who published themselves as open to work, ranked against your role by skills, experience and availability."
      />
      <InfoBanner icon={<ShieldCheck className="w-4 h-4" />}>
        Everyone here chose to be visible. Contact details stay private — you talk to the person's AI agent first, then book a meeting if it fits.
      </InfoBanner>
      <ErrorBanner message={error} />

      {/* ── scan command bar ── */}
      <Card padding="none">
        <div className="px-4 py-2.5 border-b-[1.5px] border-ink bg-surface-dim term-label">▪ SCAN PARAMETERS // ROLE SPEC</div>
        <div className="p-4 space-y-4">
          <div className="grid lg:grid-cols-2 gap-4">
            <div>
              <Label hint="what you are hiring for">Role title</Label>
              <Input value={roleTitle} placeholder="e.g. Senior React developer (contract)" onChange={(e) => setRoleTitle(e.target.value)} />
            </div>
            <div>
              <Label hint="optional — sharpens the ranking">Must-have skills</Label>
              <ChipsInput value={skills} onChange={setSkills} placeholder="e.g. React, TypeScript" />
            </div>
          </div>
          <div>
            <Label hint="the AI scores every candidate against this">What the role needs</Label>
            <Textarea
              rows={3}
              value={roleDescription}
              placeholder="e.g. Rebuild our customer portal in React and Node over 3 months, 20 hours a week, remote, start in October."
              onChange={(e) => setRoleDescription(e.target.value)}
            />
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4 items-end">
            <div>
              <Label>Availability</Label>
              <Select value={availability} onChange={(e) => setAvailability(e.target.value as Availability | '')}>
                <option value="">Available or open</option>
                {(Object.keys(AVAILABILITY_LABELS) as Availability[])
                  .filter((a) => a !== 'unavailable')
                  .map((a) => (
                    <option key={a} value={a}>
                      {AVAILABILITY_LABELS[a]}
                    </option>
                  ))}
              </Select>
            </div>
            <div>
              <Label>Engagement</Label>
              <Select value={engagement} onChange={(e) => setEngagement(e.target.value as Engagement | '')}>
                <option value="">Any</option>
                {(Object.keys(ENGAGEMENT_LABELS) as Engagement[]).map((e) => (
                  <option key={e} value={e}>
                    {ENGAGEMENT_LABELS[e]}
                  </option>
                ))}
              </Select>
            </div>
            <div>
              <Label>Minimum experience</Label>
              <Select value={minYears} onChange={(e) => setMinYears(Number(e.target.value))}>
                {[0, 2, 3, 5, 8].map((y) => (
                  <option key={y} value={y}>
                    {y ? `${y}+ years` : 'Any'}
                  </option>
                ))}
              </Select>
            </div>
            <Toggle checked={remoteOnly} onChange={setRemoteOnly} label="Remote only" />
          </div>
          <div className="flex justify-end">
            <Button size="lg" isLoading={searching} onClick={search} leftIcon={<Radar className="w-4 h-4" />}>
              Scan talent pool
            </Button>
          </div>
        </div>
      </Card>

      {searching && (
        <div className="flex items-center justify-center gap-2 py-10 term-label text-text-secondary">
          <Spinner className="w-4 h-4" /> RANKING CANDIDATES AGAINST ROLE SPEC…
        </div>
      )}

      {results && !searching && (
        <Card padding="none">
          <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 border-b-[1.5px] border-ink">
            <h2 className="font-display text-base font-bold uppercase">
              ▪ Candidate telemetry // {results.items.length} {results.items.length === 1 ? 'person' : 'people'}
            </h2>
            {results.ranked && (
              <span className="term-label text-text-muted inline-flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5 text-accent" /> RANKED AGAINST YOUR ROLE
              </span>
            )}
          </div>

          {results.items.length === 0 ? (
            <EmptyState
              title={results.poolSize ? 'NO MATCH FOR THESE FILTERS' : 'NOBODY IS OPEN TO WORK YET'}
              description={
                results.poolSize
                  ? `${results.poolSize} ${results.poolSize === 1 ? 'person is' : 'people are'} open to work right now, but none match these filters. Widen the experience, engagement or availability filters.`
                  : 'Nobody has published an open-to-work profile yet. People appear here the moment they do.'
              }
            />
          ) : (
            <ul className="divide-y divide-ink/15">
              {results.items.map((c, i) => (
                <li key={c.talentTenantId} className="p-4 grid lg:grid-cols-[1fr_15rem_11rem] gap-4">
                  <div className="min-w-0 space-y-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="term-label text-text-muted">TL-{String(i + 1).padStart(3, '0')}</span>
                      <h3 className="font-display text-base font-bold">{c.name}</h3>
                      <Badge size="sm" variant={c.availability === 'available' ? 'success' : 'accent'}>
                        {AVAILABILITY_LABELS[c.availability]}
                      </Badge>
                      {c.engagement.map((e) => (
                        <Badge key={e} size="sm" variant="outline">
                          {ENGAGEMENT_LABELS[e]}
                        </Badge>
                      ))}
                    </div>
                    <p className="text-sm font-semibold text-text-secondary">{c.headline}</p>
                    <p className="text-sm text-text-secondary line-clamp-2">{c.summary}</p>
                    <div className="flex flex-wrap gap-1.5">
                      {c.skills.slice(0, 12).map((s) => (
                        <Badge key={s} size="sm" variant="muted">
                          {s}
                        </Badge>
                      ))}
                    </div>
                    {c.fit?.reasoning && <p className="text-[13px] text-text-secondary italic">{c.fit.reasoning}</p>}
                    {c.fit?.evidence?.length ? (
                      <ul className="space-y-1">
                        {c.fit.evidence.map((e, idx) => (
                          <li key={idx} className="text-xs text-text-muted pl-2.5 border-l-2 border-accent">
                            “{e}”
                          </li>
                        ))}
                      </ul>
                    ) : null}
                    {c.fit?.gaps?.length ? <p className="term-label text-warning">GAPS: {c.fit.gaps.join(' · ')}</p> : null}
                    <p className="term-label text-text-muted">
                      {c.yearsExperience ? `${c.yearsExperience}Y EXP` : 'EXP N/A'}
                      {c.seniority ? ` // ${c.seniority.toUpperCase()}` : ''}
                      {c.locations.length ? ` // ${c.locations.join(', ')}` : ''}
                      {c.remoteOk ? ' // REMOTE OK' : ''}
                      {c.hoursPerWeek ? ` // ${c.hoursPerWeek}H PER WEEK` : ''}
                      {c.noticePeriod ? ` // NOTICE ${c.noticePeriod}` : ''}
                      {c.rateExpectation ? ` // ${c.rateExpectation}` : ''}
                    </p>
                  </div>

                  {c.fit ? (
                    <div className="space-y-2.5">
                      <div className="flex items-center justify-between term-label text-text-muted">
                        <span>FIT METER</span>
                        <span className="num-mono text-text-primary text-sm font-bold">{c.fit.total} / 100</span>
                      </div>
                      <Meter value={c.fit.total} />
                      {[
                        ['SKILLS', c.fit.skills],
                        ['EXPERIENCE', c.fit.experience],
                        ['AVAILABILITY', c.fit.availability]
                      ].map(([label, value]) => (
                        <div key={label as string}>
                          <div className="flex items-center justify-between term-label text-text-muted">
                            <span>{label}</span>
                            <span className="num-mono text-text-primary">{value}</span>
                          </div>
                          <Meter value={value as number} tone="accent" className="mt-1" />
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="term-label text-text-muted self-start">NOT RANKED // ADD A ROLE TITLE</p>
                  )}

                  <div className="flex lg:flex-col gap-2">
                    <Button
                      className="w-full"
                      isLoading={contacting === c.talentTenantId}
                      leftIcon={<MessagesSquare className="w-4 h-4" />}
                      onClick={() => talkToAgent(c)}
                    >
                      Talk to {c.agentName}
                    </Button>
                    {c.portfolioUrl && (
                      <a href={c.portfolioUrl} target="_blank" rel="noreferrer" className={clsx('w-full')}>
                        <Button variant="outline" className="w-full">
                          Portfolio
                        </Button>
                      </a>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>
      )}

      {/* ── scoring model ── */}
      <Card padding="none">
        <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 border-b-[1.5px] border-ink">
          <h2 className="font-display text-base font-bold uppercase">▪ Match scoring model // how a fit is calculated</h2>
          <span className="term-label text-text-muted">WEIGHTED · EXPLAINABLE</span>
        </div>
        <div className="grid sm:grid-cols-3 divide-y sm:divide-y-0 sm:divide-x divide-ink/15">
          {MODEL.map((m) => (
            <div key={m.code} className="p-4 space-y-2">
              <div className="flex items-center justify-between">
                <span className="term-label text-accent">{m.label}</span>
                <span className="num-mono text-sm font-bold">{m.weight}</span>
              </div>
              <Meter value={parseInt(m.weight, 10)} tone="accent" />
              <p className="text-[13px] text-text-secondary leading-snug">{m.body}</p>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
};
