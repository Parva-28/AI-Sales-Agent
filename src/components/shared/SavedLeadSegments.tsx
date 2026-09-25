import React, { useEffect, useState } from 'react';
import { api, errorText } from '../../lib/api';
import { Button } from '../ui/Button';
import { Card } from '../ui/Card';
import { Input, Select } from '../ui/Field';
import { ErrorBanner } from '../ui/Common';
import { useI18n } from '../../lib/i18n';

type Filters = Record<string, string | number | boolean>;
interface Segment { id: string; name: string; filters: Filters }

export const SavedLeadSegments: React.FC<{ filters: Filters; onApply: (filters: Filters) => void }> = ({ filters, onApply }) => {
  const { t } = useI18n();
  const [segments, setSegments] = useState<Segment[]>([]);
  const [selected, setSelected] = useState('');
  const [name, setName] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState('');
  useEffect(() => { api.get<Segment[]>('/lead-segments').then(setSegments).catch((e) => setError(errorText(e))); }, []);

  const save = async (update: boolean) => {
    if (!name.trim()) { setError(t('Give the segment a name.')); return; }
    setBusy(true); setError(null); setNotice('');
    const body = { name: name.trim(), filters: Object.fromEntries(Object.entries(filters).filter(([key]) => key !== 'page')) };
    try {
      const row = update ? await api.put<Segment>(`/lead-segments/${selected}`, body) : await api.post<Segment>('/lead-segments', body);
      setSegments(await api.get<Segment[]>('/lead-segments'));
      setSelected(row.id); setName(row.name); setNotice(t('Segment saved for this workspace.'));
    } catch (e) { setError(errorText(e)); } finally { setBusy(false); }
  };
  const remove = async () => {
    if (!selected || !confirm(t('Delete this saved segment? Its leads will be kept.'))) return;
    setBusy(true); setError(null);
    try {
      await api.del(`/lead-segments/${selected}`);
      setSegments((rows) => rows.filter((row) => row.id !== selected));
      setSelected(''); setName(''); setNotice(t('Segment deleted. Leads and current filters are unchanged.'));
    } catch (e) { setError(errorText(e)); } finally { setBusy(false); }
  };
  return <Card padding="sm" className="space-y-3">
    <div><h2 className="text-sm font-semibold">{t('Saved segments')}</h2><p className="text-xs text-text-secondary">{t('Save your current filters and reuse them for exports, enrichment or selecting campaign leads. Matches update as your leads change.')}</p></div>
    <ErrorBanner message={error} />
    <div className="flex flex-wrap gap-2">
      <Select className="w-full sm:w-56" aria-label={t('Saved segment')} value={selected} disabled={busy} onChange={(e) => {
        const id = e.target.value; setSelected(id); setNotice('');
        const row = segments.find((item) => item.id === id);
        setName(row?.name || ''); if (row) onApply(row.filters);
      }}><option value="">{t('Choose a segment')}</option>{segments.map((row) => <option key={row.id} value={row.id}>{row.name}</option>)}</Select>
      <Input className="w-full sm:w-56" aria-label={t('Segment name')} placeholder={t('Segment name')} maxLength={100} value={name} onChange={(e) => setName(e.target.value)} />
      <Button size="sm" variant="outline" disabled={busy} onClick={() => save(false)}>{t('Save as new')}</Button>
      {selected && <><Button size="sm" disabled={busy} onClick={() => save(true)}>{t('Update segment')}</Button><Button size="sm" variant="ghost" disabled={busy} onClick={remove}>{t('Delete segment')}</Button></>}
    </div>
    {notice && <p className="text-xs text-success" role="status">{notice}</p>}
  </Card>;
};
