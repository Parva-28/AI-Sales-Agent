/**
 * Interface text keyed by its English wording: t('Export CSV'). The English is the key,
 * so a string with no entry here still renders — in English — instead of disappearing.
 * `{name}` placeholders are filled by t(key, { name }).
 */
import { TEXT_ADMIN } from './i18n/admin';
import { TEXT_CALLING } from './i18n/calling';
import { TEXT_INTEGRATIONS } from './i18n/integrations';
import { TEXT_CAMPAIGNS } from './i18n/campaigns';
import { TEXT_SETUP } from './i18n/setup';
import { TEXT_DISCOVER } from './i18n/discover';
import { TEXT_LEADWORK } from './i18n/leadwork';
import { TEXT_TALENT } from './i18n/talent';
import { TEXT_CALLFLOW } from './i18n/callflow';
import { TEXT_WORKSPACE } from './i18n/workspace';
import { TEXT_CONTACTS } from './i18n/contacts';
import { TEXT_LEADS } from './i18n/leads';
import { TEXT_ONBOARDING } from './i18n/onboarding';
import { TEXT_GUIDE } from './i18n/guide';
import { TEXT_ASSIST } from './i18n/assist';

export type Translation = { hi: string; gu: string; es: string };

// Shell and sign-in text lives here; each area of the app keeps its own file in ./i18n.
const CORE: Record<string, Translation> = {
  // ── App shell ──
  '{n} unread': { hi: '{n} अपठित', gu: '{n} વાંચ્યા વગરના', es: '{n} sin leer' },
  'Mark all read': { hi: 'सभी को पढ़ा हुआ करें', gu: 'બધું વાંચેલું કરો', es: 'Marcar todo como leído' },
  "You're all caught up.": { hi: 'कोई नई सूचना नहीं है।', gu: 'કોઈ નવી સૂચના નથી.', es: 'Estás al día.' },
  'PLATFORM CONTROL // DEVELOPER': { hi: 'प्लेटफ़ॉर्म नियंत्रण // डेवलपर', gu: 'પ્લેટફોર્મ નિયંત્રણ // ડેવલપર', es: 'CONTROL DE PLATAFORMA // DESARROLLADOR' },
  'WORK DISCOVERY // YOUR AGENT': { hi: 'काम की खोज // आपका एजेंट', gu: 'કામની શોધ // તમારો એજન્ટ', es: 'BÚSQUEDA DE TRABAJO // TU AGENTE' },
  'AUTONOMOUS WORK DISCOVERY & RECON': { hi: 'स्वचालित अवसर खोज और विश्लेषण', gu: 'સ્વયંસંચાલિત તક શોધ અને વિશ્લેષણ', es: 'DESCUBRIMIENTO AUTÓNOMO DE OPORTUNIDADES' },
  DISCOVERY: { hi: 'खोज', gu: 'શોધ', es: 'DESCUBRIMIENTO' },
  PIPELINE: { hi: 'पाइपलाइन', gu: 'પાઇપલાઇન', es: 'EMBUDO' },
  TALENT: { hi: 'प्रतिभा', gu: 'પ્રતિભા', es: 'TALENTO' },
  'VOICE ENGINE': { hi: 'वॉइस इंजन', gu: 'વોઇસ એન્જિન', es: 'MOTOR DE VOZ' },
  ANALYTICS: { hi: 'विश्लेषण', gu: 'વિશ્લેષણ', es: 'ANALÍTICA' },
  ADMIN: { hi: 'एडमिन', gu: 'એડમિન', es: 'ADMINISTRACIÓN' },
  PROFILE: { hi: 'प्रोफ़ाइल', gu: 'પ્રોફાઇલ', es: 'PERFIL' },
  ACCOUNT: { hi: 'खाता', gu: 'ખાતું', es: 'CUENTA' },
  PLATFORM: { hi: 'प्लेटफ़ॉर्म', gu: 'પ્લેટફોર્મ', es: 'PLATAFORMA' },
  WORKSPACE: { hi: 'वर्कस्पेस', gu: 'વર્કસ્પેસ', es: 'ESPACIO DE TRABAJO' },
  'TRIAL ACTIVE': { hi: 'ट्रायल चालू', gu: 'ટ્રાયલ ચાલુ', es: 'PRUEBA ACTIVA' },
  '{plan} plan': { hi: '{plan} प्लान', gu: '{plan} પ્લાન', es: 'plan {plan}' },
  OVERVIEW: { hi: 'अवलोकन', gu: 'ઝાંખી', es: 'RESUMEN' },
  LEAD_DISCOVERY: { hi: 'लीड खोज', gu: 'લીડ શોધ', es: 'DESCUBRIR LEADS' },
  LEAD_MGMT: { hi: 'लीड प्रबंधन', gu: 'લીડ વ્યવસ્થાપન', es: 'GESTIÓN DE LEADS' },
  TALENT_SEARCH: { hi: 'प्रतिभा खोज', gu: 'પ્રતિભા શોધ', es: 'BUSCAR TALENTO' },
  CONVERSATIONS: { hi: 'बातचीत', gu: 'વાતચીત', es: 'CONVERSACIONES' },
  MEETINGS: { hi: 'मीटिंग', gu: 'મીટિંગ', es: 'REUNIONES' },
  CAMPAIGNS: { hi: 'कैंपेन', gu: 'ઝુંબેશ', es: 'CAMPAÑAS' },
  VOICE_AGENTS: { hi: 'वॉइस एजेंट', gu: 'વોઇસ એજન્ટ', es: 'AGENTES DE VOZ' },
  LIVE_CALL_DEMO: { hi: 'लाइव कॉल डेमो', gu: 'લાઇવ કૉલ ડેમો', es: 'DEMO DE LLAMADA' },
  QUALIFICATION: { hi: 'योग्यता समीक्षा', gu: 'લાયકાત સમીક્ષા', es: 'CALIFICACIÓN' },
  MY_PROFILE: { hi: 'मेरी प्रोफ़ाइल', gu: 'મારી પ્રોફાઇલ', es: 'MI PERFIL' },
  SETTINGS: { hi: 'सेटिंग्स', gu: 'સેટિંગ્સ', es: 'CONFIGURACIÓN' },
  BILLING: { hi: 'बिलिंग', gu: 'બિલિંગ', es: 'FACTURACIÓN' },
  ADMIN_CONSOLE: { hi: 'एडमिन कंसोल', gu: 'એડમિન કન્સોલ', es: 'CONSOLA DE ADMIN' },
  TERMINAL: { hi: 'टर्मिनल', gu: 'ટર્મિનલ', es: 'TERMINAL' },
  'Close menu': { hi: 'मेनू बंद करें', gu: 'મેનૂ બંધ કરો', es: 'Cerrar menú' },
  'Open menu': { hi: 'मेनू खोलें', gu: 'મેનૂ ખોલો', es: 'Abrir menú' },
  'Interface language': { hi: 'इंटरफ़ेस की भाषा', gu: 'ઇન્ટરફેસની ભાષા', es: 'Idioma de la interfaz' },
  'Your offering is being reviewed by our team. Lead discovery works now; AI calling unlocks after approval.': {
    hi: 'हमारी टीम आपकी पेशकश की समीक्षा कर रही है। लीड खोज अभी चालू है; मंज़ूरी के बाद AI कॉलिंग शुरू होगी।',
    gu: 'અમારી ટીમ તમારી ઓફરિંગની સમીક્ષા કરી રહી છે. લીડ શોધ હમણાં ચાલુ છે; મંજૂરી પછી AI કૉલિંગ શરૂ થશે.',
    es: 'Nuestro equipo está revisando tu oferta. El descubrimiento de leads ya funciona; las llamadas con IA se activan tras la aprobación.'
  },
  'Your offering was not approved for AI selling.': {
    hi: 'आपकी पेशकश AI बिक्री के लिए मंज़ूर नहीं हुई।',
    gu: 'તમારી ઓફરિંગ AI વેચાણ માટે મંજૂર થઈ નથી.',
    es: 'Tu oferta no fue aprobada para la venta con IA.'
  },
  'Review details': { hi: 'विवरण देखें', gu: 'વિગતો જુઓ', es: 'Ver detalles' },

  // ── Sign in and registration ──
  'AI that finds real work for companies and people, calls to qualify it, and books the meeting.': {
    hi: 'AI जो कंपनियों और लोगों के लिए असली काम ढूँढता है, उसे जाँचने के लिए कॉल करता है, और मीटिंग तय करता है।',
    gu: 'AI જે કંપનીઓ અને લોકો માટે સાચું કામ શોધે છે, તેની ચકાસણી માટે કૉલ કરે છે, અને મીટિંગ નક્કી કરે છે.',
    es: 'IA que encuentra trabajo real para empresas y personas, llama para calificarlo y agenda la reunión.'
  },
  'Reads your website or CV, then finds matching tenders, projects and jobs from public sources, each with its original link.': {
    hi: 'आपकी वेबसाइट या CV पढ़कर सार्वजनिक स्रोतों से मेल खाते टेंडर, प्रोजेक्ट और नौकरियाँ ढूँढता है — हर एक के मूल लिंक के साथ।',
    gu: 'તમારી વેબસાઇટ અથવા CV વાંચીને જાહેર સ્રોતોમાંથી મેળ ખાતા ટેન્ડર, પ્રોજેક્ટ અને નોકરીઓ શોધે છે — દરેકની મૂળ લિંક સાથે.',
    es: 'Lee tu sitio web o CV y encuentra licitaciones, proyectos y empleos en fuentes públicas, cada uno con su enlace original.'
  },
  'An AI voice agent calls in English or Indian languages, asks about need, budget and timeline, and writes the follow-up.': {
    hi: 'AI वॉइस एजेंट अंग्रेज़ी या भारतीय भाषाओं में कॉल करता है, ज़रूरत, बजट और समय-सीमा पूछता है, और फ़ॉलो-अप लिखता है।',
    gu: 'AI વોઇસ એજન્ટ અંગ્રેજી અથવા ભારતીય ભાષાઓમાં કૉલ કરે છે, જરૂરિયાત, બજેટ અને સમયમર્યાદા પૂછે છે, અને ફોલો-અપ લખે છે.',
    es: 'Un agente de voz con IA llama en inglés o en idiomas indios, pregunta por necesidad, presupuesto y plazos, y redacta el seguimiento.'
  },
  "Companies search people who are open to work and talk to each person's AI agent before booking a real meeting.": {
    hi: 'कंपनियाँ काम के लिए उपलब्ध लोगों को खोजती हैं और असली मीटिंग से पहले हर व्यक्ति के AI एजेंट से बात करती हैं।',
    gu: 'કંપનીઓ કામ માટે ઉપલબ્ધ લોકોને શોધે છે અને સાચી મીટિંગ પહેલાં દરેક વ્યક્તિના AI એજન્ટ સાથે વાત કરે છે.',
    es: 'Las empresas buscan personas disponibles y hablan con el agente de IA de cada una antes de agendar una reunión real.'
  },
  'Only public sources and data you provide. Contact details are never shown to other users.': {
    hi: 'केवल सार्वजनिक स्रोत और आपके दिए गए डेटा। संपर्क विवरण कभी दूसरे उपयोगकर्ताओं को नहीं दिखाए जाते।',
    gu: 'ફક્ત જાહેર સ્રોતો અને તમે આપેલો ડેટા. સંપર્ક વિગતો ક્યારેય બીજા વપરાશકર્તાઓને બતાવાતી નથી.',
    es: 'Solo fuentes públicas y datos que tú aportas. Los datos de contacto nunca se muestran a otros usuarios.'
  },
  Privacy: { hi: 'गोपनीयता', gu: 'ગોપનીયતા', es: 'Privacidad' },
  'Privacy & data': { hi: 'गोपनीयता और डेटा', gu: 'ગોપનીયતા અને ડેટા', es: 'Privacidad y datos' },
  'Welcome back to KHOJ.AI.': { hi: 'KHOJ.AI पर फिर से स्वागत है।', gu: 'KHOJ.AI પર ફરી સ્વાગત છે.', es: 'Bienvenido de nuevo a KHOJ.AI.' },
  Email: { hi: 'ईमेल', gu: 'ઇમેઇલ', es: 'Correo electrónico' },
  Password: { hi: 'पासवर्ड', gu: 'પાસવર્ડ', es: 'Contraseña' },
  'New here?': { hi: 'पहली बार आए हैं?', gu: 'પહેલી વાર આવ્યા છો?', es: '¿Eres nuevo?' },
  '14 days free. No credit card required.': {
    hi: '14 दिन मुफ़्त। क्रेडिट कार्ड की ज़रूरत नहीं।',
    gu: '14 દિવસ મફત. ક્રેડિટ કાર્ડની જરૂર નથી.',
    es: '14 días gratis. Sin tarjeta de crédito.'
  },
  Company: { hi: 'कंपनी', gu: 'કંપની', es: 'Empresa' },
  Individual: { hi: 'व्यक्ति', gu: 'વ્યક્તિ', es: 'Particular' },
  'Find leads and hire people': { hi: 'लीड खोजें और लोगों को नियुक्त करें', gu: 'લીડ શોધો અને લોકોને નોકરીએ રાખો', es: 'Encuentra leads y contrata personas' },
  'Find work with your CV': { hi: 'अपने CV से काम खोजें', gu: 'તમારા CV થી કામ શોધો', es: 'Encuentra trabajo con tu CV' },
  'Your name': { hi: 'आपका नाम', gu: 'તમારું નામ', es: 'Tu nombre' },
  'optional — defaults to your name': { hi: 'वैकल्पिक — न भरें तो आपका नाम', gu: 'વૈકલ્પિક — ન ભરો તો તમારું નામ', es: 'opcional — por defecto, tu nombre' },
  'Company name': { hi: 'कंपनी का नाम', gu: 'કંપનીનું નામ', es: 'Nombre de la empresa' },
  'Brand name': { hi: 'ब्रांड का नाम', gu: 'બ્રાન્ડનું નામ', es: 'Nombre de la marca' },
  'at least 8 characters': { hi: 'कम से कम 8 अक्षर', gu: 'ઓછામાં ઓછા 8 અક્ષર', es: 'al menos 8 caracteres' },
  'By continuing you agree to contact people lawfully and honour do-not-call requests, and to how we handle your data in the': {
    hi: 'आगे बढ़कर आप लोगों से क़ानूनी तरीके से संपर्क करने, कॉल न करने के अनुरोधों का सम्मान करने, और हमारे डेटा व्यवहार से सहमत होते हैं, जैसा बताया गया है',
    gu: 'આગળ વધીને તમે લોકોનો કાયદેસર રીતે સંપર્ક કરવા, કૉલ ન કરવાની વિનંતીઓનું સન્માન કરવા, અને અમે તમારો ડેટા કેવી રીતે સંભાળીએ છીએ તેની સાથે સહમત થાઓ છો, જે અહીં છે',
    es: 'Al continuar aceptas contactar a las personas de forma legal y respetar las solicitudes de no llamar, y cómo tratamos tus datos según el'
  },
  'privacy notice': { hi: 'गोपनीयता सूचना', gu: 'ગોપનીયતા સૂચના', es: 'aviso de privacidad' },
  'Already have an account?': { hi: 'पहले से खाता है?', gu: 'પહેલેથી ખાતું છે?', es: '¿Ya tienes una cuenta?' },
};

export const TEXT: Record<string, Translation> = { ...CORE, ...TEXT_ONBOARDING, ...TEXT_LEADS, ...TEXT_CALLING, ...TEXT_ADMIN, ...TEXT_INTEGRATIONS,
  ...TEXT_CAMPAIGNS, ...TEXT_SETUP, ...TEXT_DISCOVER, ...TEXT_LEADWORK, ...TEXT_TALENT, ...TEXT_CALLFLOW, ...TEXT_WORKSPACE,
  ...TEXT_CONTACTS, ...TEXT_GUIDE, ...TEXT_ASSIST };
