import React, { createContext, useContext, useState } from 'react';

export type UiLanguage = 'en' | 'hi' | 'es';

export const UI_LANGUAGES: { code: UiLanguage; label: string }[] = [
  { code: 'en', label: 'English' },
  { code: 'hi', label: 'हिन्दी' },
  { code: 'es', label: 'Español' }
];

const DICT: Record<string, Record<UiLanguage, string>> = {
  'nav.dashboard': { en: 'Dashboard', hi: 'डैशबोर्ड', es: 'Panel' },
  'nav.discover': { en: 'Discover Leads', hi: 'लीड खोजें', es: 'Descubrir leads' },
  'nav.leads': { en: 'Leads', hi: 'लीड्स', es: 'Leads' },
  'nav.campaigns': { en: 'Campaigns', hi: 'कैंपेन', es: 'Campañas' },
  'nav.calls': { en: 'Calls', hi: 'कॉल्स', es: 'Llamadas' },
  'nav.prospects': { en: 'Interested Prospects', hi: 'इच्छुक ग्राहक', es: 'Prospectos interesados' },
  'nav.analytics': { en: 'Analytics', hi: 'विश्लेषण', es: 'Analítica' },
  'nav.plans': { en: 'Plans & Billing', hi: 'प्लान और बिलिंग', es: 'Planes y facturación' },
  'nav.settings': { en: 'Settings', hi: 'सेटिंग्स', es: 'Configuración' },
  'nav.admin': { en: 'Platform Admin', hi: 'प्लेटफ़ॉर्म एडमिन', es: 'Administración' },
  'nav.notifications': { en: 'Notifications', hi: 'सूचनाएं', es: 'Notificaciones' },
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
