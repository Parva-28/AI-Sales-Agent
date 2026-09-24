import React, { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { Download, ExternalLink, Flame, Mail, Phone, PhoneCall, Plus, Trash2, Upload, Users } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Modal } from '../../components/ui/Modal';
import { Input, Label, Select, Textarea } from '../../components/ui/Field';
import { EmptyState, ErrorBanner, InfoBanner, FitPill, PageHeader, Pagination, Spinner, StatusBadge } from '../../components/ui/Common';
import { SavedLeadSegments } from '../../components/shared/SavedLeadSegments';
import { EnrichmentPanel, queueMessage, type QueueResult } from '../../components/shared/EnrichmentPanel';
import { AddToCampaignModal } from '../../components/shared/AddToCampaignModal';
import { api, errorText } from '../../lib/api';
import type { Lead, Paginated } from '../../lib/types';
import { hostname, timeAgo } from '../../lib/format';
import { Badge } from '../../components/ui/Badge';
import { OPPORTUNITY_LABELS, usePersona } from '../../lib/persona';
import { useI18n } from '../../lib/i18n';

const STATUSES = ['new', 'reviewed', 'in_campaign', 'contacted', 'callback', 'interested', 'not_interested', 'handed_off', 'do_not_call'];
const PAGE_SIZE = 25;

const AddLeadModal: React.FC<{ open: boolean; onClose: () => void; onCreated: (l: Lead) => void }> = ({ open, onClose, onCreated }) => {
  const [form, setForm] = useState({ prospectName: '', companyName: '', phone: '', email: '', country: '', defaultCountryCode: '+91', requirementText: '' });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => setForm({ ...form, [k]: e.target.value });
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      onCreated(await api.post<Lead>('/leads', form));
      onClose();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  };
  return (
    <Modal isOpen={open} onClose={onClose} title="Add a lead" maxWidth="max-w-lg">
      <form onSubmit={submit} className="space-y-3">
        <ErrorBanner message={error} />
        <div className="grid sm:grid-cols-2 gap-3">
          <div>
            <Label>Name</Label>
            <Input value={form.prospectName} onChange={set('prospectName')} />
          </div>
          <div>
            <Label>Company</Label>
            <Input value={form.companyName} onChange={set('companyName')} />
          </div>
          <div>
            <Label hint="with country code, or set default">Phone</Label>
            <Input value={form.phone} onChange={set('phone')} placeholder="+91 98450 12345" />
          </div>
          <div>
            <Label>Default country code</Label>
            <Input value={form.defaultCountryCode} onChange={set('defaultCountryCode')} />
          </div>
          <div>
            <Label>Email</Label>
            <Input type="email" value={form.email} onChange={set('email')} />
          </div>
          <div>
            <Label>Country</Label>
            <Input value={form.country} onChange={set('country')} />
          </div>
        </div>
        <div>
          <Label hint="helps the AI agent">Their need</Label>
          <Textarea rows={2} value={form.requirementText} onChange={set('requirementText')} />
        </div>
        <div className="flex justify-end gap-2">
          <Button type="button" variant="ghost" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" isLoading={busy}>
            Add lead
          </Button>
        </div>
      </form>
    </Modal>
  );
};

export const LeadsPage: React.FC = () => {
  const { t } = useI18n();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const { individual, noun } = usePersona();
  const [data, setData] = useState<Paginated<Lead> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<string[]>([]);
  const [campaignOpen, setCampaignOpen] = useState(false);
  const [addOpen, setAddOpen] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [enriching, setEnriching] = useState(false);
  const [enrichmentRefresh, setEnrichmentRefresh] = useState(0);
  const [notice, setNotice] = useState('');

  const filters = {
    q: params.get('q') || '',
    status: params.get('status') || '',
    origin: params.get('origin') || '',
    source: params.get('source') || '',
    oppType: params.get('oppType') || '',
    minFit: Number(params.get('minFit') || 0),
    hot: params.get('hot') === '1',
    hasPhone: params.get('hasPhone') === '1',
    runId: params.get('runId') || '',
    location: params.get('location') || '',
    industry: params.get('industry') || '',
    withinDays: Number(params.get('withinDays') || 0),
    sort: params.get('sort') || 'fit',
    page: Number(params.get('page') || 1)
  };

  const [ask, setAsk] = useState('');
  const [asking, setAsking] = useState(false);
  const [askNote, setAskNote] = useState('');
  // Smart Search: a sentence in any language becomes the same filters the controls below
  // set, so the result is an ordinary filtered list that can be exported or saved.
  const smartSearch = async () => {
    if (!ask.trim()) return;
    setAsking(true);
    setError(null);
    try {
      const r = await api.post<{ filters: Record<string, string | number | boolean>; usedAI: boolean }>(
        '/leads/smart-search', { query: ask });
      const next = new URLSearchParams();
      Object.entries(r.filters).forEach(([k, v]) => {
        if (v !== '' && v !== false && v !== 0) next.set(k, v === true ? '1' : String(v));
      });
      setParams(next);
      setAskNote(r.usedAI ? '' : 'Searched for the words as typed — plain-language understanding needs an AI key on the server.');
    } catch (e) {
      setError(errorText(e));
    } finally {
      setAsking(false);
    }
  };

  const setFilter = (k: string, v: string | number | boolean) => {
    const next = new URLSearchParams(params);
    if (v === '' || v === 0 || v === false) next.delete(k);
    else next.set(k, v === true ? '1' : String(v));
    if (k !== 'page') next.delete('page');
    setParams(next);
  };

  const load = useCallback(() => {
    setError(null);
    api
      .get<Paginated<Lead>>('/leads', {
        q: filters.q, status: filters.status, origin: filters.origin, source: filters.source, oppType: filters.oppType, minFit: filters.minFit,
        hot: filters.hot, hasPhone: filters.hasPhone, runId: filters.runId, location: filters.location,
        // 0 means "any age"; the API accepts 1-365 or no value, and qs() does send zeros.
        industry: filters.industry, withinDays: filters.withinDays || undefined, sort: filters.sort, page: filters.page, pageSize: PAGE_SIZE
      })
      .then(setData)
      .catch((e) => setError(errorText(e)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params]);

  useEffect(() => {
    load();
    setSelected([]);
  }, [load]);

  const bulk = async (body: { status?: string; delete?: boolean }) => {
    if (body.delete && !confirm(`Delete ${selected.length} lead(s)? This cannot be undone.`)) return;
    try {
      await api.post('/leads/bulk', { ids: selected, ...body });
      load();
      setSelected([]);
    } catch (e) {
      setError(errorText(e));
    }
  };

  const exportFile = async (format: 'csv' | 'xlsx') => {
    setExporting(true);
    try {
      await api.download(`/leads/export.${format}`, { ...filters, withinDays: filters.withinDays || undefined, page: undefined }, `leads.${format}`);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setExporting(false);
    }
  };

  const enrich = async (leadIds?: string[]) => {
    setEnriching(true); setError(null);
    try {
      const savedFilters = Object.fromEntries(Object.entries(filters).filter(([key]) => key !== 'page'));
      const result = await api.post<QueueResult>('/enrichment', leadIds ? { leadIds } : { filters: savedFilters });
      setNotice(queueMessage(result)); setEnrichmentRefresh((value) => value + 1);
    } catch (e) { setError(errorText(e)); } finally { setEnriching(false); }
  };

  const items = data?.items || [];
  const allChecked = items.length > 0 && items.every((l) => selected.includes(l.id));

  return (
    <div className="space-y-6">
      <PageHeader
        title={t(individual ? 'nav.leads.individual' : 'page.leads.title')}
        subtitle={data ? `${data.total} ${noun(data.total)}${filters.runId ? ' from this discovery run' : ''}` : 'Loading…'}
        actions={
          <>
            <Button variant="outline" leftIcon={<Download className="w-4 h-4" />} isLoading={exporting} onClick={() => exportFile('csv')}>
              Export CSV
            </Button>
            <Button variant="outline" disabled={exporting} onClick={() => exportFile('xlsx')}>Export Excel</Button>
            <Link to="/leads/import">
              <Button variant="outline" leftIcon={<Upload className="w-4 h-4" />}>
                Import
              </Button>
            </Link>
            <Button leftIcon={<Plus className="w-4 h-4" />} onClick={() => setAddOpen(true)}>
              Add lead
            </Button>
          </>
        }
      />
      <ErrorBanner message={error} />
      {notice && <InfoBanner>{notice}</InfoBanner>}
      <SavedLeadSegments filters={filters} onApply={(saved) => {
        const next = new URLSearchParams();
        Object.entries(saved).forEach(([key, value]) => { if (value !== '' && value !== false && value !== 0) next.set(key, value === true ? '1' : String(value)); });
        setParams(next);
      }} />

      <Card padding="sm" className="space-y-2">
        <Label htmlFor="smart-search">Smart Search — ask in plain words, in English, हिन्दी or ગુજરાતી</Label>
        <div className="flex flex-col sm:flex-row gap-2">
          <Input
            id="smart-search"
            value={ask}
            onChange={(e) => setAsk(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && smartSearch()}
            placeholder="e.g. Gujarat companies needing SharePoint, posted this month, that I can call"
          />
          <Button isLoading={asking} disabled={!ask.trim()} onClick={smartSearch}>Search</Button>
        </div>
        {askNote && <p className="text-xs text-text-secondary">{askNote}</p>}
        {(filters.location || filters.industry || filters.withinDays > 0) && (
          <div className="flex flex-wrap gap-2 pt-1">
            {([
              ['location', filters.location && `Location: ${filters.location}`],
              ['industry', filters.industry && `Industry: ${filters.industry}`],
              ['withinDays', filters.withinDays > 0 && `Posted in the last ${filters.withinDays} days`]
            ] as [string, string | false][]).filter(([, label]) => label).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setFilter(key, '')}
                className="text-xs px-2.5 py-1 border border-border-hairline bg-accent-tint"
                aria-label={`Remove filter ${label}`}
              >
                {label} ×
              </button>
            ))}
          </div>
        )}
      </Card>

      <Card padding="sm" className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-8 gap-2 items-end">
        <div className="col-span-2">
          <Label>Search</Label>
          <Input key={filters.q} defaultValue={filters.q} placeholder="Name, company, requirement…" onKeyDown={(e) => e.key === 'Enter' && setFilter('q', (e.target as HTMLInputElement).value)} onBlur={(e) => e.target.value !== filters.q && setFilter('q', e.target.value)} />
        </div>
        <div>
          <Label>Status</Label>
          <Select value={filters.status} onChange={(e) => setFilter('status', e.target.value)}>
            <option value="">All</option>
            {STATUSES.map((s) => (
              <option key={s} value={s}>
                {s.replace(/_/g, ' ')}
              </option>
            ))}
          </Select>
        </div>
        <div>
          <Label>Origin</Label>
          <Select value={filters.origin} onChange={(e) => setFilter('origin', e.target.value)}>
            <option value="">All</option>
            <option value="discovered">Discovered</option>
            <option value="imported">Imported</option>
            <option value="manual">Manual</option>
          </Select>
        </div>
        <div>
          <Label>Source</Label>
          <Select value={filters.source} onChange={(e) => setFilter('source', e.target.value)}>
            <option value="">All</option>
            {data?.platforms?.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </Select>
        </div>
        <div>
          <Label>Type</Label>
          <Select value={filters.oppType} onChange={(e) => setFilter('oppType', e.target.value)}>
            <option value="">All</option>
            {Object.entries(OPPORTUNITY_LABELS).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </Select>
        </div>
        <div>
          <Label>Min fit</Label>
          <Select value={filters.minFit} onChange={(e) => setFilter('minFit', Number(e.target.value))}>
            {[0, 50, 60, 70, 80].map((v) => (
              <option key={v} value={v}>
                {v ? `≥ ${v}` : 'Any'}
              </option>
            ))}
          </Select>
        </div>
        <div className="flex flex-col gap-1.5 text-xs pb-1">
          <label className="flex items-center gap-1.5">
            <input type="checkbox" className="accent-accent" checked={filters.hot} onChange={(e) => setFilter('hot', e.target.checked)} /> Hot only
          </label>
          <label className="flex items-center gap-1.5">
            <input type="checkbox" className="accent-accent" checked={filters.hasPhone} onChange={(e) => setFilter('hasPhone', e.target.checked)} /> Has phone
          </label>
        </div>
      </Card>

      <div className="flex flex-wrap gap-2 items-center">
        <Button variant="outline" isLoading={enriching} disabled={!data?.total} onClick={() => enrich()}>Enrich filtered leads</Button>
        <span className="text-xs text-text-secondary">All matching leads, across every page. Only missing contacts are enriched.</span>
      </div>
      <EnrichmentPanel refreshKey={enrichmentRefresh} onUpdated={load} />

      {selected.length > 0 && (
        <div className="sticky top-16 z-20 flex flex-wrap items-center gap-2 p-3 bg-darknav text-white rounded-2xl shadow-elevated">
          <span className="text-sm font-semibold mr-2">{selected.length} selected</span>
          <Button size="sm" disabled={enriching} onClick={() => enrich(selected)}>Enrich selected</Button>
          <Button size="sm" leftIcon={<PhoneCall className="w-3.5 h-3.5" />} onClick={() => setCampaignOpen(true)}>
            Add to campaign
          </Button>
          <select
            className="text-xs bg-white/10 border border-white/20 rounded-lg px-2 py-1.5"
            value=""
            onChange={(e) => e.target.value && bulk({ status: e.target.value })}
            aria-label="Set status"
          >
            <option value="">Set status…</option>
            {STATUSES.map((s) => (
              <option key={s} value={s} className="text-ink">
                {s.replace(/_/g, ' ')}
              </option>
            ))}
          </select>
          <Button size="sm" variant="danger" leftIcon={<Trash2 className="w-3.5 h-3.5" />} onClick={() => bulk({ delete: true })}>
            Delete
          </Button>
          <button className="ml-auto text-xs text-surface-dim hover:text-white" onClick={() => setSelected([])}>
            Clear
          </button>
        </div>
      )}

      <Card padding="none">
        {!data ? (
          <div className="flex justify-center py-16">
            <Spinner />
          </div>
        ) : items.length === 0 ? (
          <EmptyState
            icon={<Users className="w-5 h-5" />}
            title="No leads match"
            description="Run a discovery, import your own list, or clear the filters."
            action={
              <div className="flex gap-2 justify-center">
                <Link to="/discover">
                  <Button>Discover leads</Button>
                </Link>
                <Link to="/leads/import">
                  <Button variant="outline">Import CSV / Excel</Button>
                </Link>
              </div>
            }
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm min-w-[860px]">
              <thead className="text-left text-xs text-text-muted border-b border-border-hairline">
                <tr>
                  <th className="pl-5 py-3 w-8">
                    <input type="checkbox" className="accent-accent" aria-label="Select all" checked={allChecked} onChange={(e) => setSelected(e.target.checked ? items.map((l) => l.id) : [])} />
                  </th>
                  <th className="px-3 py-3 font-medium cursor-pointer" onClick={() => setFilter('sort', 'fit')}>
                    Fit {filters.sort === 'fit' && '↓'}
                  </th>
                  <th className="px-3 py-3 font-medium">Prospect</th>
                  <th className="px-3 py-3 font-medium">Requirement & source</th>
                  <th className="px-3 py-3 font-medium">Contact</th>
                  <th className="px-3 py-3 font-medium">Status</th>
                  <th className="px-5 py-3 font-medium cursor-pointer" onClick={() => setFilter('sort', 'newest')}>
                    Found {filters.sort === 'newest' && '↓'}
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-hairline">
                {items.map((l) => (
                  <tr key={l.id} className="hover:bg-canvas cursor-pointer" onClick={() => navigate(`/leads/${l.id}`)}>
                    <td className="pl-5 py-3" onClick={(e) => e.stopPropagation()}>
                      <input
                        type="checkbox"
                        className="accent-accent"
                        aria-label="Select lead"
                        checked={selected.includes(l.id)}
                        onChange={(e) => setSelected(e.target.checked ? [...selected, l.id] : selected.filter((x) => x !== l.id))}
                      />
                    </td>
                    <td className="px-3 py-3">{l.origin === 'imported' ? <span className="text-xs text-text-muted">—</span> : <FitPill score={l.fit.total} />}</td>
                    <td className="px-3 py-3 max-w-[14rem]">
                      <div className="font-medium truncate flex items-center gap-1">
                        {l.isHot && <Flame className="w-3.5 h-3.5 text-danger shrink-0" />}
                        {l.prospectName || l.companyName || 'Unnamed requester'}
                      </div>
                      <div className="text-xs text-text-muted truncate">{[l.title, l.prospectName ? l.companyName : null, l.location].filter(Boolean).join(' · ')}</div>
                    </td>
                    <td className="px-3 py-3 max-w-[22rem]">
                      <div className="flex items-center gap-1.5 min-w-0">
                        {l.opportunityType && (
                          <Badge size="sm" variant={l.opportunityType === 'post' ? 'muted' : 'evidence'}>
                            {OPPORTUNITY_LABELS[l.opportunityType]}
                          </Badge>
                        )}
                        <span className="truncate">{l.requirementTitle || l.requirementText.slice(0, 80) || '—'}</span>
                      </div>
                      <div className="text-xs text-text-muted flex items-center gap-1.5">
                        <span className="truncate">{l.sourcePlatform}</span>
                        {l.sourceUrl && (
                          <a href={l.sourceUrl} target="_blank" rel="noreferrer" onClick={(e) => e.stopPropagation()} className="text-accent inline-flex items-center gap-0.5 hover:underline shrink-0">
                            {hostname(l.sourceUrl)} <ExternalLink className="w-3 h-3" />
                          </a>
                        )}
                      </div>
                    </td>
                    <td className="px-3 py-3 text-text-muted">
                      <span className="flex gap-2">
                        <Phone className={`w-4 h-4 ${l.phone ? 'text-success' : 'opacity-30'}`} aria-label={l.phone ? 'Has phone' : 'No phone'} />
                        <Mail className={`w-4 h-4 ${l.email ? 'text-success' : 'opacity-30'}`} aria-label={l.email ? 'Has email' : 'No email'} />
                      </span>
                    </td>
                    <td className="px-3 py-3">
                      <StatusBadge status={l.status} />
                    </td>
                    <td className="px-5 py-3 text-xs text-text-muted whitespace-nowrap">{timeAgo(l.createdAt)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {data && (
          <div className="px-5 py-3 border-t border-border-hairline">
            <Pagination page={filters.page} pageSize={PAGE_SIZE} total={data.total} onChange={(p) => setFilter('page', p)} />
          </div>
        )}
      </Card>

      <AddToCampaignModal open={campaignOpen} onClose={() => setCampaignOpen(false)} leadIds={selected} onDone={load} />
      <AddLeadModal open={addOpen} onClose={() => setAddOpen(false)} onCreated={(l) => navigate(`/leads/${l.id}`)} />
    </div>
  );
};
