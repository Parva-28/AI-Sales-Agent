import type { Translation } from '../i18n-text';

// Dashboard and lead discovery (screens/DashboardPage.tsx, screens/DiscoverPage.tsx).
export const TEXT_DISCOVER: Record<string, Translation> = {
  // ── Dashboard ──
  'Business profile analyzed': { hi: 'बिज़नेस प्रोफ़ाइल का विश्लेषण हुआ', gu: 'બિઝનેસ પ્રોફાઇલનું વિશ્લેષણ થયું', es: 'Perfil de empresa analizado' },
  'Offering approved for AI selling': { hi: 'ऑफ़रिंग AI बिक्री के लिए मंज़ूर', gu: 'ઓફરિંગ AI વેચાણ માટે મંજૂર', es: 'Oferta aprobada para venta con IA' },
  'Discover your first leads': { hi: 'अपनी पहली लीड खोजें', gu: 'તમારી પહેલી લીડ શોધો', es: 'Descubre tus primeros leads' },
  'Import your lead list': { hi: 'अपनी लीड सूची आयात करें', gu: 'તમારી લીડ યાદી આયાત કરો', es: 'Importa tu lista de leads' },
  'Calling infrastructure ready': { hi: 'कॉलिंग व्यवस्था तैयार', gu: 'કૉલિંગ વ્યવસ્થા તૈયાર', es: 'Infraestructura de llamadas lista' },
  'Launch your first AI calling campaign': { hi: 'अपना पहला AI कॉलिंग कैंपेन शुरू करें', gu: 'તમારી પહેલી AI કૉલિંગ ઝુંબેશ શરૂ કરો', es: 'Lanza tu primera campaña de llamadas con IA' },
  'Discover leads': { hi: 'लीड खोजें', gu: 'લીડ શોધો', es: 'Descubrir leads' },
  'Import leads': { hi: 'लीड आयात करें', gu: 'લીડ આયાત કરો', es: 'Importar leads' },
  'Get set up': { hi: 'सेटअप पूरा करें', gu: 'સેટઅપ પૂરું કરો', es: 'Configuración inicial' },
  '{done}/{total} done': { hi: '{done}/{total} पूरे', gu: '{done}/{total} પૂર્ણ', es: '{done}/{total} hecho' },
  'Leads (30d)': { hi: 'लीड (30 दिन)', gu: 'લીડ (30 દિવસ)', es: 'Leads (30 d)' },
  '{n} high-intent': { hi: '{n} उच्च-रुचि', gu: '{n} ઊંચા રસવાળી', es: '{n} de alta intención' },
  'AI calls': { hi: 'AI कॉल', gu: 'AI કૉલ', es: 'Llamadas de IA' },
  '{n}% connect rate': { hi: '{n}% कनेक्ट दर', gu: '{n}% કનેક્ટ દર', es: '{n}% de conexión' },
  'browser tests only': { hi: 'सिर्फ़ ब्राउज़र टेस्ट', gu: 'માત્ર બ્રાઉઝર ટેસ્ટ', es: 'solo pruebas en el navegador' },
  'avg {n}s': { hi: 'औसत {n} सेकंड', gu: 'સરેરાશ {n} સેકન્ડ', es: 'media {n} s' },
  'handed to your team': { hi: 'आपकी टीम को सौंपे गए', gu: 'તમારી ટીમને સોંપાયા', es: 'pasados a tu equipo' },
  'scheduled by the AI': { hi: 'AI ने शेड्यूल किए', gu: 'AI એ શેડ્યૂલ કર્યા', es: 'programados por la IA' },
  'Voice minutes': { hi: 'वॉइस मिनट', gu: 'વોઇસ મિનિટ', es: 'Minutos de voz' },
  '{used}/{total} leads used': { hi: '{used}/{total} लीड इस्तेमाल हुईं', gu: '{used}/{total} લીડ વપરાઈ', es: '{used}/{total} leads usados' },
  'Activity — last 30 days': { hi: 'गतिविधि — पिछले 30 दिन', gu: 'પ્રવૃત્તિ — છેલ્લા 30 દિવસ', es: 'Actividad: últimos 30 días' },
  'Interested prospects': { hi: 'रुचि रखने वाले प्रॉस्पेक्ट', gu: 'રસ ધરાવતા પ્રોસ્પેક્ટ', es: 'Prospectos interesados' },
  'View all': { hi: 'सभी देखें', gu: 'બધું જુઓ', es: 'Ver todo' },
  'Interested prospects from AI calls appear here for follow-up.': {
    hi: 'AI कॉल से रुचि दिखाने वाले प्रॉस्पेक्ट फ़ॉलो-अप के लिए यहाँ दिखते हैं।',
    gu: 'AI કૉલમાંથી રસ બતાવનારા પ્રોસ્પેક્ટ ફોલો-અપ માટે અહીં દેખાય છે.',
    es: 'Los prospectos interesados de las llamadas de IA aparecen aquí para el seguimiento.'
  },
  'Recent discovery runs': { hi: 'हाल की खोज', gu: 'તાજેતરની શોધ', es: 'Búsquedas recientes' },
  Discover: { hi: 'खोजें', gu: 'શોધો', es: 'Descubrir' },
  'No discovery runs yet.': { hi: 'अभी कोई खोज नहीं हुई।', gu: 'હજી કોઈ શોધ થઈ નથી.', es: 'Aún no hay búsquedas.' },
  'Running…': { hi: 'चल रहा है…', gu: 'ચાલુ છે…', es: 'En curso…' },
  '{leads} new leads from {posts} posts': { hi: '{posts} पोस्ट से {leads} नई लीड', gu: '{posts} પોસ્ટમાંથી {leads} નવી લીડ', es: '{leads} leads nuevos de {posts} publicaciones' },
  auto: { hi: 'स्वचालित', gu: 'સ્વચાલિત', es: 'automática' },
  manual: { hi: 'मैन्युअल', gu: 'મેન્યુઅલ', es: 'manual' },
  'Top sources': { hi: 'मुख्य स्रोत', gu: 'મુખ્ય સ્રોતો', es: 'Fuentes principales' },
  'Sources appear once you have leads.': { hi: 'लीड मिलने पर स्रोत दिखेंगे।', gu: 'લીડ મળે પછી સ્રોતો દેખાશે.', es: 'Las fuentes aparecen cuando tengas leads.' },
  '{n} leads': { hi: '{n} लीड', gu: '{n} લીડ', es: '{n} leads' },

  // ── Discovery ──
  Running: { hi: 'चल रहा है', gu: 'ચાલુ છે', es: 'En curso' },
  Manual: { hi: 'मैन्युअल', gu: 'મેન્યુઅલ', es: 'Manual' },
  Scheduled: { hi: 'शेड्यूल', gu: 'શેડ્યૂલ', es: 'Programada' },
  Onboarding: { hi: 'ऑनबोर्डिंग', gu: 'ઓનબોર્ડિંગ', es: 'Alta inicial' },
  'Enable Lead Generation': { hi: 'लीड जनरेशन चालू करें', gu: 'લીડ જનરેશન ચાલુ કરો', es: 'Activar generación de leads' },
  "Lead Generation isn't part of your subscription. You can still {link} for AI calling.": {
    hi: 'लीड जनरेशन आपकी सदस्यता में नहीं है। AI कॉलिंग के लिए आप फिर भी {link}।',
    gu: 'લીડ જનરેશન તમારા સબ્સ્ક્રિપ્શનમાં નથી. AI કૉલિંગ માટે તમે છતાં {link}.',
    es: 'La generación de leads no forma parte de tu suscripción. Aun así puedes {link} para las llamadas de IA.'
  },
  'import your own leads': { hi: 'अपनी लीड आयात कर सकते हैं', gu: 'તમારી પોતાની લીડ આયાત કરી શકો છો', es: 'importar tus propios leads' },
  'Re-scans automatically with your last search criteria.': { hi: 'आपके पिछले खोज मानदंडों से अपने-आप फिर खोजता है।', gu: 'તમારા છેલ્લા શોધ માપદંડોથી આપમેળે ફરી શોધે છે.', es: 'Vuelve a buscar automáticamente con tus últimos criterios.' },
  'Off. Turn on to re-scan every {hours} hours with your last search criteria.': {
    hi: 'बंद। अपने पिछले खोज मानदंडों से हर {hours} घंटे में फिर खोजने के लिए चालू करें।',
    gu: 'બંધ. તમારા છેલ્લા શોધ માપદંડોથી દર {hours} કલાકે ફરી શોધવા ચાલુ કરો.',
    es: 'Desactivado. Actívalo para volver a buscar cada {hours} horas con tus últimos criterios.'
  },
  'Paused: {reason}': { hi: 'रुका हुआ: {reason}', gu: 'અટકાવેલું: {reason}', es: 'En pausa: {reason}' },
  'Re-scans every {hours} hours with your last search criteria. Next scan around {time}.': {
    hi: 'आपके पिछले खोज मानदंडों से हर {hours} घंटे में फिर खोजता है। अगली खोज लगभग {time} पर।',
    gu: 'તમારા છેલ્લા શોધ માપદંડોથી દર {hours} કલાકે ફરી શોધે છે. આગલી શોધ આશરે {time} એ.',
    es: 'Vuelve a buscar cada {hours} horas con tus últimos criterios. Próxima búsqueda hacia las {time}.'
  },
  'The AI searches public sources for freelance projects, contract and remote roles, tenders and requests that match your skills.': {
    hi: 'AI सार्वजनिक स्रोतों में आपके कौशल से मेल खाते फ़्रीलांस प्रोजेक्ट, अनुबंध और रिमोट भूमिकाएँ, टेंडर और अनुरोध खोजता है।',
    gu: 'AI જાહેર સ્રોતોમાં તમારા કૌશલ્ય સાથે મેળ ખાતા ફ્રીલાન્સ પ્રોજેક્ટ, કરાર અને રિમોટ ભૂમિકાઓ, ટેન્ડર અને વિનંતીઓ શોધે છે.',
    es: 'La IA busca en fuentes públicas proyectos freelance, puestos por contrato y en remoto, licitaciones y solicitudes que encajen con tus habilidades.'
  },
  'The AI searches public sources for organisations posting requirements that match what you sell.': {
    hi: 'AI सार्वजनिक स्रोतों में ऐसे संगठन खोजता है जिनकी पोस्ट की गई ज़रूरतें आपके उत्पाद से मेल खाती हैं।',
    gu: 'AI જાહેર સ્રોતોમાં એવી સંસ્થાઓ શોધે છે જેમની પોસ્ટ કરેલી જરૂરિયાતો તમે વેચો છો તેની સાથે મેળ ખાય છે.',
    es: 'La IA busca en fuentes públicas organizaciones que publican necesidades que encajan con lo que vendes.'
  },
  "Only publicly available posts and official APIs are used. Every lead links to its original post, and contact details are kept only when they appear in the post or on the company's public website.": {
    hi: 'सिर्फ़ सार्वजनिक पोस्ट और आधिकारिक API का उपयोग होता है। हर लीड अपनी मूल पोस्ट से जुड़ी होती है, और संपर्क विवरण तभी रखे जाते हैं जब वे पोस्ट में या कंपनी की सार्वजनिक वेबसाइट पर हों।',
    gu: 'માત્ર જાહેર પોસ્ટ અને સત્તાવાર API નો ઉપયોગ થાય છે. દરેક લીડ તેની મૂળ પોસ્ટ સાથે જોડાયેલી હોય છે, અને સંપર્ક વિગતો ત્યારે જ રખાય છે જ્યારે તે પોસ્ટમાં અથવા કંપનીની જાહેર વેબસાઇટ પર હોય.',
    es: 'Solo se usan publicaciones públicas y APIs oficiales. Cada lead enlaza a su publicación original, y los datos de contacto solo se guardan cuando aparecen en la publicación o en la web pública de la empresa.'
  },
  "leave empty to use your profile's search phrases": { hi: 'अपनी प्रोफ़ाइल के खोज वाक्यांश के लिए खाली छोड़ें', gu: 'તમારી પ્રોફાઇલના શોધ વાક્યો માટે ખાલી રાખો', es: 'déjalo vacío para usar las frases de búsqueda de tu perfil' },
  Keywords: { hi: 'कीवर्ड', gu: 'કીવર્ડ', es: 'Palabras clave' },
  'e.g. SharePoint migration, Power Automate': { hi: 'जैसे SharePoint माइग्रेशन, Power Automate', gu: 'દા.ત. SharePoint માઇગ્રેશન, Power Automate', es: 'p. ej. migración a SharePoint, Power Automate' },
  'Any industry': { hi: 'कोई भी उद्योग', gu: 'કોઈ પણ ઉદ્યોગ', es: 'Cualquier sector' },
  Locations: { hi: 'स्थान', gu: 'સ્થાનો', es: 'Ubicaciones' },
  'Any location': { hi: 'कोई भी स्थान', gu: 'કોઈ પણ સ્થાન', es: 'Cualquier ubicación' },
  'Global search (ignore locations)': { hi: 'वैश्विक खोज (स्थान अनदेखा करें)', gu: 'વૈશ્વિક શોધ (સ્થાન અવગણો)', es: 'Búsqueda global (ignorar ubicaciones)' },
  'Minimum opportunity fit: {n}': { hi: 'न्यूनतम अवसर फ़िट: {n}', gu: 'ન્યૂનતમ તક ફિટ: {n}', es: 'Encaje mínimo de la oportunidad: {n}' },
  'Discovery running…': { hi: 'खोज चल रही है…', gu: 'શોધ ચાલુ છે…', es: 'Descubrimiento en curso…' },
  'Run discovery': { hi: 'खोज चलाएँ', gu: 'શોધ ચલાવો', es: 'Ejecutar descubrimiento' },
  Sources: { hi: 'स्रोत', gu: 'સ્રોતો', es: 'Fuentes' },
  "Use the AI's choice": { hi: 'AI की पसंद इस्तेमाल करें', gu: 'AI ની પસંદગી વાપરો', es: 'Usar la elección de la IA' },
  'AI pick': { hi: 'AI की पसंद', gu: 'AI ની પસંદગી', es: 'Elegida por la IA' },
  'Needs {key} on the server': { hi: 'सर्वर पर {key} चाहिए', gu: 'સર્વર પર {key} જોઈએ', es: 'Requiere {key} en el servidor' },
  'Continuous discovery': { hi: 'निरंतर खोज', gu: 'સતત શોધ', es: 'Descubrimiento continuo' },
  'Ask the AI again': { hi: 'AI से फिर पूछें', gu: 'AI ને ફરી પૂછો', es: 'Preguntar de nuevo a la IA' },
  'Work it out': { hi: 'पता लगाएँ', gu: 'શોધી કાઢો', es: 'Averiguarlo' },
  'Chosen by the AI from your business profile. The ticked sources and these sites are searched on every run and every automatic re-scan.': {
    hi: 'AI ने आपकी बिज़नेस प्रोफ़ाइल से चुना। टिक किए स्रोत और ये साइटें हर रन और हर स्वचालित खोज में खोजी जाती हैं।',
    gu: 'AI એ તમારી બિઝનેસ પ્રોફાઇલ પરથી પસંદ કર્યું. ટિક કરેલા સ્રોતો અને આ સાઇટ દરેક રન અને દરેક સ્વચાલિત શોધમાં શોધાય છે.',
    es: 'Elegido por la IA a partir de tu perfil de empresa. Las fuentes marcadas y estos sitios se revisan en cada ejecución y en cada búsqueda automática.'
  },
  'No extra sites beyond the sources on the right.': { hi: 'दाईं ओर के स्रोतों के अलावा कोई और साइट नहीं।', gu: 'જમણી બાજુના સ્રોતો સિવાય કોઈ વધારાની સાઇટ નથી.', es: 'No hay sitios adicionales aparte de las fuentes de la derecha.' },
  'The AI has not planned this yet. It does so on your next run, or now if you ask.': {
    hi: 'AI ने अभी यह तय नहीं किया है। यह आपके अगले रन पर करेगा, या आप कहें तो अभी।',
    gu: 'AI એ હજી આ નક્કી કર્યું નથી. તે તમારા આગલા રન પર કરશે, અથવા તમે કહો તો હમણાં.',
    es: 'La IA aún no lo ha planificado. Lo hará en tu próxima ejecución, o ahora si se lo pides.'
  },
  '{n} new opportunities found': { hi: '{n} नए अवसर मिले', gu: '{n} નવી તકો મળી', es: '{n} oportunidades nuevas encontradas' },
  '{scanned} posts scanned · {relevant} relevant · {known} already known': {
    hi: '{scanned} पोस्ट जाँची · {relevant} प्रासंगिक · {known} पहले से ज्ञात',
    gu: '{scanned} પોસ્ટ તપાસી · {relevant} સંબંધિત · {known} પહેલેથી જાણીતી',
    es: '{scanned} publicaciones revisadas · {relevant} relevantes · {known} ya conocidas'
  },
  '{n} too old or undated': { hi: '{n} बहुत पुरानी या बिना तारीख', gu: '{n} બહુ જૂની અથવા તારીખ વગરની', es: '{n} demasiado antiguas o sin fecha' },
  '{n} outside your target industries or locations': { hi: '{n} आपके लक्षित उद्योगों या स्थानों से बाहर', gu: '{n} તમારા લક્ષ્ય ઉદ્યોગો અથવા સ્થાનોની બહાર', es: '{n} fuera de tus sectores o ubicaciones objetivo' },
  'queries: {list}': { hi: 'क्वेरी: {list}', gu: 'ક્વેરી: {list}', es: 'consultas: {list}' },
  'View new leads': { hi: 'नई लीड देखें', gu: 'નવી લીડ જુઓ', es: 'Ver leads nuevos' },
  error: { hi: 'त्रुटि', gu: 'ભૂલ', es: 'error' },
  'Discovery history': { hi: 'खोज का इतिहास', gu: 'શોધનો ઇતિહાસ', es: 'Historial de búsquedas' },
  'Your discovery runs will appear here.': { hi: 'आपकी खोजें यहाँ दिखेंगी।', gu: 'તમારી શોધ અહીં દેખાશે.', es: 'Tus búsquedas aparecerán aquí.' },
  Started: { hi: 'शुरू हुआ', gu: 'શરૂ થયું', es: 'Inicio' },
  Trigger: { hi: 'कैसे शुरू हुआ', gu: 'કેવી રીતે શરૂ થયું', es: 'Origen' },
  Scanned: { hi: 'जाँची गई', gu: 'તપાસેલી', es: 'Revisadas' },
  'New leads': { hi: 'नई लीड', gu: 'નવી લીડ', es: 'Leads nuevos' }
};
