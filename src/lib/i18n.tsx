import React, { createContext, useContext, useEffect, useState } from 'react';
import type { Translation } from './i18n-text';

// The full translation table (all three languages, about 100 kB compressed) is
// fetched only when a language other than English is in use, so an English visit
// never downloads it. A saved non-English choice starts the download at once,
// alongside the sign-in check, so it is normally there before the first screen.
let TEXT: Record<string, Translation> | null = null;
let loading: Promise<void> | null = null;

function loadText(): Promise<void> {
  loading ??= import('./i18n-text').then((m) => {
    TEXT = m.TEXT;
  });
  return loading;
}

export type UiLanguage = 'en' | 'hi' | 'gu' | 'es';

export const UI_LANGUAGES: { code: UiLanguage; label: string }[] = [
  { code: 'en', label: 'English' },
  { code: 'hi', label: 'हिन्दी' },
  { code: 'gu', label: 'ગુજરાતી' },
  { code: 'es', label: 'Español' }
];

/**
 * A string in English, plus whichever translations exist.
 *
 * English is required and every other language is optional, so a new language
 * can ship the navigation on its first day and grow into the rest instead of
 * blocking on a full pass over every key. A missing key falls back to English.
 */
type Entry = { en: string } & Partial<Record<UiLanguage, string>>;

const DICT: Record<string, Entry> = {
  'nav.dashboard': { en: 'Overview', hi: 'अवलोकन', gu: 'ઝાંખી', es: 'Resumen' },
  'nav.discover': { en: 'Lead Discovery', hi: 'लीड डिस्कवरी', gu: 'લીડ શોધ', es: 'Descubrir leads' },
  'nav.leads': { en: 'Lead Management', hi: 'लीड प्रबंधन', gu: 'લીડ વ્યવસ્થાપન', es: 'Gestión de leads' },
  'nav.campaigns': { en: 'Campaigns', hi: 'कैंपेन', gu: 'ઝુંબેશ', es: 'Campañas' },
  'nav.calls': { en: 'Voice Agents', hi: 'वॉइस एजेंट', gu: 'વોઇસ એજન્ટ', es: 'Agentes de voz' },
  'nav.callOutcomes': { en: 'Call Outcomes', hi: 'कॉल परिणाम', gu: 'કૉલ પરિણામ', es: 'Resultados de llamadas' },
  'nav.testCall': { en: 'Live Call Demo', hi: 'लाइव कॉल डेमो', gu: 'લાઇવ કૉલ ડેમો', es: 'Demo de llamada' },
  'nav.integrations': { en: 'CRM & Integrations', hi: 'CRM और इंटीग्रेशन', gu: 'CRM અને ઇન્ટિગ્રેશન', es: 'CRM e integraciones' },
  'nav.prospects': { en: 'Qualification Review', hi: 'योग्यता समीक्षा', gu: 'લાયકાત સમીક્ષા', es: 'Revisión de calificación' },
  'nav.analytics': { en: 'Performance Analytics', hi: 'प्रदर्शन विश्लेषण', gu: 'પ્રદર્શન વિશ્લેષણ', es: 'Analítica de rendimiento' },
  'nav.approvals': { en: 'Email Approvals', hi: 'ईमेल अनुमोदन', gu: 'ઇમેઇલ મંજૂરી', es: 'Aprobación de correos' },
  'nav.plans': { en: 'Workspace & Billing', hi: 'वर्कस्पेस और बिलिंग', gu: 'વર્કસ્પેસ અને બિલિંગ', es: 'Espacio y facturación' },
  'nav.settings': { en: 'Settings', hi: 'सेटिंग्स', gu: 'સેટિંગ્સ', es: 'Configuración' },
  'nav.admin': { en: 'Admin Console', hi: 'एडमिन कंसोल', gu: 'એડમિન કન્સોલ', es: 'Consola de admin' },
  'nav.notifications': { en: 'Notifications', hi: 'सूचनाएं', gu: 'સૂચનાઓ', es: 'Notificaciones' },
  'nav.discover.individual': { en: 'Find Opportunities', hi: 'अवसर खोजें', gu: 'તકો શોધો', es: 'Buscar oportunidades' },
  'nav.talent': { en: 'Find People', hi: 'लोग खोजें', gu: 'લોકો શોધો', es: 'Buscar personas' },
  'nav.matches': { en: 'Conversations', hi: 'बातचीत', gu: 'વાતચીત', es: 'Conversaciones' },
  'nav.matches.individual': { en: 'Companies', hi: 'कंपनियाँ', gu: 'કંપનીઓ', es: 'Empresas' },
  'nav.meetings': { en: 'Meetings', hi: 'मीटिंग', gu: 'મીટિંગ', es: 'Reuniones' },
  'nav.myProfile': { en: 'My Profile', hi: 'मेरी प्रोफ़ाइल', gu: 'મારી પ્રોફાઇલ', es: 'Mi perfil' },
  'nav.admin.overview': { en: 'Overview', hi: 'अवलोकन', gu: 'ઝાંખી', es: 'Resumen' },
  'nav.admin.tenants': { en: 'Workspaces', hi: 'वर्कस्पेस', gu: 'વર્કસ્પેસ', es: 'Espacios' },
  'nav.admin.approvals': { en: 'Approvals', hi: 'अनुमोदन', gu: 'મંજૂરીઓ', es: 'Aprobaciones' },
  'nav.admin.fraud': { en: 'Fraud Flags', hi: 'फ्रॉड फ्लैग', gu: 'ફ્રોડ ફ્લેગ', es: 'Alertas de fraude' },
  'nav.admin.audit': { en: 'Audit Log', hi: 'ऑडिट लॉग', gu: 'ઓડિટ લોગ', es: 'Registro' },
  'nav.leads.individual': { en: 'Opportunities', hi: 'अवसर', gu: 'તકો', es: 'Oportunidades' },
  'nav.prospects.individual': { en: 'Interested Clients', hi: 'इच्छुक क्लाइंट', gu: 'રસ ધરાવતા ક્લાયન્ટ', es: 'Clientes interesados' },

  'common.signOut': { en: 'Sign out', hi: 'साइन आउट', gu: 'સાઇન આઉટ', es: 'Cerrar sesión' },
  'common.search': { en: 'Search leads, companies…', hi: 'लीड, कंपनी खोजें…', gu: 'લીડ, કંપની શોધો…', es: 'Buscar leads, empresas…' },
  'common.save': { en: 'Save', hi: 'सहेजें', gu: 'સાચવો', es: 'Guardar' },
  'common.cancel': { en: 'Cancel', hi: 'रद्द करें', gu: 'રદ કરો', es: 'Cancelar' },
  'common.trialLeft': { en: 'days left in your free trial', hi: 'दिन आपके फ्री ट्रायल में बाकी', gu: 'દિવસ તમારા ફ્રી ટ્રાયલમાં બાકી', es: 'días restantes de prueba' },
  'common.upgrade': { en: 'Upgrade', hi: 'अपग्रेड', gu: 'અપગ્રેડ', es: 'Mejorar plan' },
  'auth.signIn': { en: 'Sign in', hi: 'साइन इन', gu: 'સાઇન ઇન', es: 'Iniciar sesión' },
  'auth.register': { en: 'Start free trial', hi: 'फ्री ट्रायल शुरू करें', gu: 'ફ્રી ટ્રાયલ શરૂ કરો', es: 'Comenzar prueba gratis' },
  'dash.title': { en: 'Welcome back', hi: 'वापसी पर स्वागत है', gu: 'પાછા આવવા બદલ સ્વાગત છે', es: 'Bienvenido de nuevo' },
  'dash.subtitle': {
    en: 'Understand → Discover → Qualify → Call → Follow up',
    hi: 'समझें → खोजें → योग्य करें → कॉल करें → फॉलो-अप',
    gu: 'સમજો → શોધો → લાયક ઠરાવો → કૉલ કરો → ફોલો-અપ',
    es: 'Entender → Descubrir → Calificar → Llamar → Seguimiento'
  },

  // Page headings. Every console screen has one, so switching language changes
  // the whole app's chrome rather than only the sidebar.
  'page.discover.title': { en: 'Lead discovery', hi: 'लीड डिस्कवरी', gu: 'લીડ શોધ', es: 'Descubrir leads' },
  'page.discover.subtitle': {
    en: 'Search public sources for people describing a need you can meet.',
    hi: 'सार्वजनिक स्रोतों में उन लोगों को खोजें जो आपकी सेवा से जुड़ी ज़रूरत बता रहे हैं।',
    gu: 'જાહેર સ્રોતોમાં એવા લોકોને શોધો જે તમે પૂરી કરી શકો તેવી જરૂરિયાત જણાવે છે.',
    es: 'Busca en fuentes públicas a quienes describen una necesidad que puedes cubrir.'
  },
  'page.leads.title': { en: 'Lead management', hi: 'लीड प्रबंधन', gu: 'લીડ વ્યવસ્થાપન', es: 'Gestión de leads' },
  'page.leads.subtitle': {
    en: 'Filter, segment, enrich and export every lead, with its original source.',
    hi: 'हर लीड को फ़िल्टर, सेगमेंट, एनरिच और एक्सपोर्ट करें — मूल स्रोत के साथ।',
    gu: 'દરેક લીડને ફિલ્ટર, સેગમેન્ટ, એનરિચ અને એક્સપોર્ટ કરો — મૂળ સ્રોત સાથે.',
    es: 'Filtra, segmenta, enriquece y exporta cada lead, con su fuente original.'
  },
  'page.calls.title': { en: 'Calls', hi: 'कॉल', gu: 'કૉલ્સ', es: 'Llamadas' },
  'page.calls.subtitle': {
    en: 'Every AI conversation with its transcript, summary and next-best action.',
    hi: 'हर AI बातचीत — ट्रांसक्रिप्ट, सारांश और अगला सर्वोत्तम कदम सहित।',
    gu: 'દરેક AI વાતચીત — ટ્રાન્સક્રિપ્ટ, સારાંશ અને આગળનું શ્રેષ્ઠ પગલું સાથે.',
    es: 'Cada conversación de IA con su transcripción, resumen y siguiente acción.'
  },
  'page.campaigns.title': { en: 'Campaigns', hi: 'कैंपेन', gu: 'ઝુંબેશ', es: 'Campañas' },
  'page.plans.title': { en: 'Plans & billing', hi: 'प्लान और बिलिंग', gu: 'પ્લાન અને બિલિંગ', es: 'Planes y facturación' },
  'page.plans.subtitle': {
    en: 'Subscribe to Lead Generation, AI Calling, or both.',
    hi: 'लीड जनरेशन, AI कॉलिंग, या दोनों की सदस्यता लें।',
    gu: 'લીડ જનરેશન, AI કૉલિંગ, અથવા બંનેનું સબ્સ્ક્રિપ્શન લો.',
    es: 'Suscríbete a Generación de leads, Llamadas con IA, o ambos.'
  },
  'page.settings.title': { en: 'Settings', hi: 'सेटिंग्स', gu: 'સેટિંગ્સ', es: 'Configuración' },
  'page.meetings.title': { en: 'Meetings', hi: 'मीटिंग', gu: 'મીટિંગ', es: 'Reuniones' },
  'page.talent.title': { en: 'Find people', hi: 'लोग खोजें', gu: 'લોકો શોધો', es: 'Buscar personas' },
  'page.analytics.title': { en: 'Performance analytics', hi: 'प्रदर्शन विश्लेषण', gu: 'પ્રદર્શન વિશ્લેષણ', es: 'Analítica de rendimiento' }
};

export const hasTranslation = (key: string) => key in DICT;

const STORAGE_KEY = 'asa_ui_lang';

type Vars = Record<string, string | number>;

interface I18nValue {
  lang: UiLanguage;
  setLang: (l: UiLanguage) => void;
  /** A named key ('nav.leads') or the English text itself ('Export CSV'). Text with no
   *  translation yet comes back as the English, so nothing on screen is ever blank. */
  t: (key: string, vars?: Vars) => string;
}

const fill = (text: string, vars?: Vars) =>
  vars ? text.replace(/\{(\w+)\}/g, (whole, name) => (name in vars ? String(vars[name]) : whole)) : text;

const I18nContext = createContext<I18nValue | null>(null);

const isSupported = (code: string | null | undefined): code is UiLanguage =>
  !!code && UI_LANGUAGES.some((l) => l.code === code);

function initialLang(): UiLanguage {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (isSupported(saved)) return saved;
  } catch {
    /* ignore */
  }
  const nav = navigator.language?.slice(0, 2);
  return isSupported(nav) ? nav : 'en';
}

export const I18nProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [lang, setLangState] = useState<UiLanguage>(() => {
    const initial = initialLang();
    document.documentElement.lang = initial;
    if (initial !== 'en') void loadText();
    return initial;
  });
  // Re-render once the table arrives, so text shown in English meanwhile switches over.
  const [, setLoaded] = useState(TEXT !== null);
  useEffect(() => {
    if (lang !== 'en' && TEXT === null) void loadText().then(() => setLoaded(true));
  }, [lang]);
  // A saved language is restored into state on load, but the document keeps the `lang`
  // index.html declared, so the per-script line height never applied after a refresh.
  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);
  const setLang = (l: UiLanguage) => {
    // Set before the re-render, not after it: dates read <html lang> while rendering
    // (lib/format.ts), so the first render in the new language must already see it.
    document.documentElement.lang = l;
    setLangState(l);
    try {
      localStorage.setItem(STORAGE_KEY, l);
    } catch {
      /* ignore */
    }
  };
  const t = (key: string, vars?: Vars) =>
    fill(DICT[key]?.[lang] ?? DICT[key]?.en ?? (lang === 'en' ? key : TEXT?.[key]?.[lang] ?? key), vars);
  return <I18nContext.Provider value={{ lang, setLang, t }}>{children}</I18nContext.Provider>;
};

export function useI18n(): I18nValue {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error('useI18n must be used inside I18nProvider');
  return ctx;
}
