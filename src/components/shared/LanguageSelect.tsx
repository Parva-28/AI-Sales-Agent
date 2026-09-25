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

/** A language's display name from the server's list (its code until the list loads). */
export function useLanguageName(): (code: string | null | undefined) => string {
  const langs = useLanguages();
  return (code) => (code ? langs.find((l) => l.code === code)?.name || code : '');
}

/** What happens on a phone call started in `code` if the prospect changes language. */
export const SwitchingNote: React.FC<{ code: string }> = ({ code }) => {
  const langs = useLanguages();
  const lang = langs.find((l) => l.code === code);
  if (!lang) return null;
  const automatic = langs.filter((l) => l.phoneSwitching === 'automatic' && !l.code.includes('-')).map((l) => l.name);
  return (
    <p className="text-xs text-text-muted mt-1.5">
      {lang.phoneSwitching === 'automatic'
        ? `On phone calls the agent follows the prospect between ${automatic.join(', ')} — when asked, or when it hears them switch. Other languages only when asked.`
        : `On phone calls speech is recognised in ${lang.name} only: the prospect can ask for another language, but the agent will not hear a switch on its own and may misunderstand a request made in another language.`}
    </p>
  );
};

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
