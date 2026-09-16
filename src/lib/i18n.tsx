import React, { createContext, useContext, useState } from 'react';

export type UiLanguage = 'en' | 'hi' | 'es';

export const UI_LANGUAGES: { code: UiLanguage; label: string }[] = [
  { code: 'en', label: 'English' },
  { code: 'hi', label: 'हिन्दी' },
  { code: 'es', label: 'Español' }
];

const DICT: Record<string, Record<UiLanguage, string>> = {
  'nav.dashboard': { en: 'Overview', hi: 'अवलोकन', es: 'Resumen' },
  'nav.discover': { en: 'Lead Discovery', hi: 'लीड डिस्कवरी', es: 'Descubrir leads' },
  'nav.leads': { en: 'Lead Management', hi: 'लीड प्रबंधन', es: 'Gestión de leads' },
  'nav.campaigns': { en: 'Campaigns', hi: 'कैंपेन', es: 'Campañas' },
  'nav.calls': { en: 'Voice Agents', hi: 'वॉइस एजेंट', es: 'Agentes de voz' },
  'nav.testCall': { en: 'Live Call Demo', hi: 'लाइव कॉल डेमो', es: 'Demo de llamada' },
  'nav.integrations': { en: 'CRM & Integrations', hi: 'CRM और इंटीग्रेशन', es: 'CRM e integraciones' },
  'nav.prospects': { en: 'Qualification Review', hi: 'योग्यता समीक्षा', es: 'Revisión de calificación' },
  'nav.analytics': { en: 'Performance Analytics', hi: 'प्रदर्शन विश्लेषण', es: 'Analítica de rendimiento' },
  'nav.plans': { en: 'Workspace & Billing', hi: 'वर्कस्पेस और बिलिंग', es: 'Espacio y facturación' },
  'nav.settings': { en: 'Settings', hi: 'सेटिंग्स', es: 'Configuración' },
  'nav.admin': { en: 'Admin Console', hi: 'एडमिन कंसोल', es: 'Consola de admin' },
  'nav.notifications': { en: 'Notifications', hi: 'सूचनाएं', es: 'Notificaciones' },
  'nav.discover.individual': { en: 'Find Opportunities', hi: 'अवसर खोजें', es: 'Buscar oportunidades' },
  'nav.talent': { en: 'Find People', hi: 'लोग खोजें', es: 'Buscar personas' },
  'nav.matches': { en: 'Conversations', hi: 'बातचीत', es: 'Conversaciones' },
  'nav.matches.individual': { en: 'Companies', hi: 'कंपनियाँ', es: 'Empresas' },
  'nav.meetings': { en: 'Meetings', hi: 'मीटिंग', es: 'Reuniones' },
  'nav.myProfile': { en: 'My Profile', hi: 'मेरी प्रोफ़ाइल', es: 'Mi perfil' },
  'nav.admin.overview': { en: 'Overview', hi: 'अवलोकन', es: 'Resumen' },
  'nav.admin.tenants': { en: 'Workspaces', hi: 'वर्कस्पेस', es: 'Espacios' },
  'nav.admin.approvals': { en: 'Approvals', hi: 'अनुमोदन', es: 'Aprobaciones' },
  'nav.admin.fraud': { en: 'Fraud Flags', hi: 'फ्रॉड फ्लैग', es: 'Alertas de fraude' },
  'nav.admin.audit': { en: 'Audit Log', hi: 'ऑडिट लॉग', es: 'Registro' },
  'nav.leads.individual': { en: 'Opportunities', hi: 'अवसर', es: 'Oportunidades' },
  'nav.prospects.individual': { en: 'Interested Clients', hi: 'इच्छुक क्लाइंट', es: 'Clientes interesados' },
  'common.signOut': { en: 'Sign out', hi: 'साइन आउट', es: 'Cerrar sesión' },
  'common.search': { en: 'Search leads, companies…', hi: 'लीड, कंपनी खोजें…', es: 'Buscar leads, empresas…' },
  'common.save': { en: 'Save', hi: 'सहेजें', es: 'Guardar' },
  'common.cancel': { en: 'Cancel', hi: 'रद्द करें', es: 'Cancelar' },
  'common.trialLeft': { en: 'days left in your free trial', hi: 'दिन आपके फ्री ट्रायल में बाकी', es: 'días restantes de prueba' },
  'common.upgrade': { en: 'Upgrade', hi: 'अपग्रेड', es: 'Mejorar plan' },
  'auth.signIn': { en: 'Sign in', hi: 'साइन इन', es: 'Iniciar sesión' },
  'auth.register': { en: 'Start free trial', hi: 'फ्री ट्रायल शुरू करें', es: 'Comenzar prueba gratis' },
  'dash.title': { en: 'Welcome back', hi: 'वापसी पर स्वागत है', es: 'Bienvenido de nuevo' },
  'dash.subtitle': {
    en: 'Understand → Discover → Qualify → Call → Follow up',
    hi: 'समझें → खोजें → योग्य करें → कॉल करें → फॉलो-अप',
    es: 'Entender → Descubrir → Calificar → Llamar → Seguimiento'
  }
};

export const hasTranslation = (key: string) => key in DICT;

const STORAGE_KEY = 'asa_ui_lang';

interface I18nValue {
  lang: UiLanguage;
  setLang: (l: UiLanguage) => void;
  t: (key: string) => string;
}

const I18nContext = createContext<I18nValue | null>(null);

function initialLang(): UiLanguage {
  try {
    const saved = localStorage.getItem(STORAGE_KEY) as UiLanguage | null;
    if (saved && DICT['nav.dashboard'][saved]) return saved;
  } catch {
    /* ignore */
  }
  const nav = navigator.language?.slice(0, 2) as UiLanguage;
  return nav === 'hi' || nav === 'es' ? nav : 'en';
}

export const I18nProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [lang, setLangState] = useState<UiLanguage>(initialLang);
  const setLang = (l: UiLanguage) => {
    setLangState(l);
    document.documentElement.lang = l;
    try {
      localStorage.setItem(STORAGE_KEY, l);
    } catch {
      /* ignore */
    }
  };
  const t = (key: string) => DICT[key]?.[lang] ?? DICT[key]?.en ?? key;
  return <I18nContext.Provider value={{ lang, setLang, t }}>{children}</I18nContext.Provider>;
};

export function useI18n(): I18nValue {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error('useI18n must be used inside I18nProvider');
  return ctx;
}
