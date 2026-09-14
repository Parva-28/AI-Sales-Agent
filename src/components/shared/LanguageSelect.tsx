import React, { useEffect, useState } from 'react';
import { api } from '../../lib/api';
import type { Language } from '../../lib/types';
import { Select } from '../ui/Field';

let cache: Language[] | null = null;

export function useLanguages(): Language[] {
  const [langs, setLangs] = useState<Language[]>(cache || []);
  useEffect(() => {
    if (cache) return;
    api
      .get<Language[]>('/calls/languages')
      .then((l) => {
        cache = l;
        setLangs(l);
      })
      .catch(() => undefined);
  }, []);
  return langs;
}

export const LanguageSelect: React.FC<{ value: string; onChange: (v: string) => void; id?: string }> = ({ value, onChange, id }) => {
  const langs = useLanguages();
  return (
    <Select id={id} value={value} onChange={(e) => onChange(e.target.value)}>
      {langs.length === 0 && <option value={value}>{value}</option>}
      {langs.map((l) => (
        <option key={l.code} value={l.code}>
          {l.name}
          {l.naturalVoice ? ' · natural voice' : ''}
        </option>
      ))}
    </Select>
  );
};
