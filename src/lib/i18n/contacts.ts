import type { Translation } from '../i18n-text';

// Contact discovery: finding a lead's missing email/phone after it was generated.
// Tool and provider names (Website Contact Scraper, Hunter API, Tavily) stay as they are.
export const TEXT_CONTACTS: Record<string, Translation> = {
  'Contact Discovery': { hi: 'संपर्क खोज', gu: 'સંપર્ક શોધ', es: 'Búsqueda de contactos' },
  "Finds a missing email or phone on the company's own public website after the lead was generated. Only missing fields are filled; nothing is sent or dialled.": {
    hi: 'लीड बनने के बाद, कंपनी की अपनी सार्वजनिक वेबसाइट पर छूटा हुआ ईमेल या फ़ोन खोजता है। सिर्फ़ खाली फ़ील्ड भरे जाते हैं; कोई संदेश नहीं भेजा जाता और कोई कॉल नहीं किया जाता।',
    gu: 'લીડ બન્યા પછી, કંપનીની પોતાની જાહેર વેબસાઇટ પર ખૂટતો ઇમેઇલ અથવા ફોન શોધે છે. ફક્ત ખાલી ફીલ્ડ ભરાય છે; કોઈ સંદેશ મોકલાતો નથી અને કોઈ કૉલ થતો નથી.',
    es: 'Busca en la web pública de la propia empresa el correo o el teléfono que faltaba cuando se generó el lead. Solo se completan los campos vacíos; no se envía nada ni se llama a nadie.'
  },
  'Find missing contacts': { hi: 'छूटे संपर्क खोजें', gu: 'ખૂટતા સંપર્કો શોધો', es: 'Buscar contactos que faltan' },
  'Search again': { hi: 'फिर से खोजें', gu: 'ફરી શોધો', es: 'Buscar de nuevo' },
  'Searching…': { hi: 'खोज जारी…', gu: 'શોધ ચાલુ…', es: 'Buscando…' },
  'Original lead': { hi: 'मूल लीड', gu: 'મૂળ લીડ', es: 'Lead original' },
  'Email missing': { hi: 'ईमेल नहीं था', gu: 'ઇમેઇલ ન હતો', es: 'Faltaba el correo' },
  'Phone missing': { hi: 'फ़ोन नहीं था', gu: 'ફોન ન હતો', es: 'Faltaba el teléfono' },
  'Email came with the lead': { hi: 'ईमेल लीड के साथ आया', gu: 'ઇમેઇલ લીડ સાથે આવ્યો', es: 'El correo venía con el lead' },
  'Phone came with the lead': { hi: 'फ़ोन लीड के साथ आया', gu: 'ફોન લીડ સાથે આવ્યો', es: 'El teléfono venía con el lead' },
  email: { hi: 'ईमेल', gu: 'ઇમેઇલ', es: 'correo' },
  phone: { hi: 'फ़ोन', gu: 'ફોન', es: 'teléfono' },
  ' and ': { hi: ' और ', gu: ' અને ', es: ' y ' },
  'Contact enriched: {fields} discovered after lead generation.': {
    hi: 'संपर्क पूरा हुआ: लीड बनने के बाद {fields} खोजा गया।',
    gu: 'સંપર્ક પૂર્ણ થયો: લીડ બન્યા પછી {fields} શોધાયો.',
    es: 'Contacto completado: {fields} encontrado después de generar el lead.'
  },
  'Contact partially enriched: {found} found; {missing} still missing.': {
    hi: 'संपर्क आंशिक रूप से पूरा: {found} मिला; {missing} अब भी नहीं है।',
    gu: 'સંપર્ક આંશિક રીતે પૂર્ણ: {found} મળ્યો; {missing} હજી નથી.',
    es: 'Contacto completado en parte: {found} encontrado; todavía falta {missing}.'
  },
  "Hunter's free credits are used up for this month, so the email fallback did not run. Website scraping still ran.": {
    hi: 'इस महीने Hunter के मुफ़्त क्रेडिट ख़त्म हो गए, इसलिए ईमेल फ़ॉलबैक नहीं चला। वेबसाइट स्क्रैपिंग फिर भी चली।',
    gu: 'આ મહિને Hunter ની મફત ક્રેડિટ પૂરી થઈ ગઈ, તેથી ઇમેઇલ ફૉલબેક ચાલ્યો નહીં. વેબસાઇટ સ્ક્રેપિંગ તો પણ ચાલ્યું.',
    es: 'Los créditos gratuitos de Hunter de este mes se agotaron, así que no se usó como respaldo para el correo. El rastreo de la web sí se hizo.'
  },
  'Website read:': { hi: 'पढ़ी गई वेबसाइट:', gu: 'વાંચેલી વેબસાઇટ:', es: 'Web leída:' },
  'the website that came with this lead': { hi: 'इस लीड के साथ आई वेबसाइट', gu: 'આ લીડ સાથે આવેલી વેબસાઇટ', es: 'la web que venía con este lead' },
  'the website you supplied': { hi: 'आपकी दी हुई वेबसाइट', gu: 'તમે આપેલી વેબસાઇટ', es: 'la web que indicaste' },
  "the domain of this lead's company email address": {
    hi: 'इस लीड के कंपनी ईमेल पते का डोमेन', gu: 'આ લીડના કંપની ઇમેઇલ સરનામાનું ડોમેન',
    es: 'el dominio del correo de empresa de este lead'
  },
  'found by Tavily web search, then checked against the company name and location': {
    hi: 'Tavily वेब सर्च से मिली, फिर कंपनी के नाम और स्थान से जाँची गई',
    gu: 'Tavily વેબ સર્ચથી મળી, પછી કંપનીના નામ અને સ્થાન સાથે ચકાસાઈ',
    es: 'encontrada con la búsqueda web de Tavily y comprobada con el nombre y la ubicación de la empresa'
  },
  'found by Clearbit company autocomplete, then checked against the company name and location': {
    hi: 'Clearbit कंपनी ऑटोकम्प्लीट से मिली, फिर कंपनी के नाम और स्थान से जाँची गई',
    gu: 'Clearbit કંપની ઑટોકમ્પ્લીટથી મળી, પછી કંપનીના નામ અને સ્થાન સાથે ચકાસાઈ',
    es: 'encontrada con el autocompletado de empresas de Clearbit y comprobada con el nombre y la ubicación'
  },
  'Needs review — not written to the lead': { hi: 'समीक्षा ज़रूरी — लीड में नहीं लिखा गया', gu: 'સમીક્ષા જરૂરી — લીડમાં લખાયું નથી', es: 'Pendiente de revisión: no se guardó en el lead' },
  'Found via Hunter API': { hi: 'Hunter API से मिला', gu: 'Hunter API થી મળ્યું', es: 'Encontrado con Hunter API' },
  'Found by web scraping': { hi: 'वेब स्क्रैपिंग से मिला', gu: 'વેબ સ્ક્રેપિંગથી મળ્યું', es: 'Encontrado leyendo la web' },
  'This lead already has one. Clear it first.': { hi: 'इस लीड में पहले से एक है। पहले उसे हटाएँ।', gu: 'આ લીડમાં પહેલેથી એક છે. પહેલા તેને કાઢો.', es: 'Este lead ya tiene uno. Bórralo primero.' },
  'Use this email': { hi: 'यह ईमेल इस्तेमाल करें', gu: 'આ ઇમેઇલ વાપરો', es: 'Usar este correo' },
  'Use this phone': { hi: 'यह फ़ोन इस्तेमाल करें', gu: 'આ ફોન વાપરો', es: 'Usar este teléfono' },
  Dismiss: { hi: 'खारिज करें', gu: 'નકારો', es: 'Descartar' },
  'Which of these is the company’s website?': { hi: 'इनमें से कंपनी की वेबसाइट कौन-सी है?', gu: 'આમાંથી કંપનીની વેબસાઇટ કઈ છે?', es: '¿Cuál de estas es la web de la empresa?' },
  'Nothing on the homepage ties it to this company.': { hi: 'होमपेज पर कुछ भी इसे इस कंपनी से नहीं जोड़ता।', gu: 'હોમપેજ પર કંઈ પણ તેને આ કંપની સાથે જોડતું નથી.', es: 'Nada en la portada la vincula con esta empresa.' },
  'Use this website': { hi: 'यह वेबसाइट इस्तेमाल करें', gu: 'આ વેબસાઇટ વાપરો', es: 'Usar esta web' },
  'Automatic website search is not configured on this server (TAVILY_API_KEY), so only a free company directory is asked. You can supply the website yourself.': {
    hi: 'इस सर्वर पर स्वचालित वेबसाइट सर्च सेट नहीं है (TAVILY_API_KEY), इसलिए सिर्फ़ एक मुफ़्त कंपनी डायरेक्टरी से पूछा जाता है। आप वेबसाइट ख़ुद दे सकते हैं।',
    gu: 'આ સર્વર પર ઑટોમેટિક વેબસાઇટ સર્ચ સેટ નથી (TAVILY_API_KEY), તેથી ફક્ત એક મફત કંપની ડિરેક્ટરીને પૂછાય છે. તમે વેબસાઇટ જાતે આપી શકો છો.',
    es: 'La búsqueda automática de webs no está configurada en este servidor (TAVILY_API_KEY), así que solo se consulta un directorio gratuito de empresas. Puedes indicar la web tú mismo.'
  },
  'Company website, e.g. acme.co.in': { hi: 'कंपनी वेबसाइट, जैसे acme.co.in', gu: 'કંપની વેબસાઇટ, જેમ કે acme.co.in', es: 'Web de la empresa, p. ej. acme.co.in' },
  'Use website and search': { hi: 'वेबसाइट इस्तेमाल करके खोजें', gu: 'વેબસાઇટ વાપરીને શોધો', es: 'Usar la web y buscar' },
  '{n} dismissed contact(s) will not be suggested again.': { hi: '{n} खारिज संपर्क दोबारा सुझाए नहीं जाएँगे।', gu: '{n} નકારેલા સંપર્કો ફરી સૂચવાશે નહીં.', es: '{n} contacto(s) descartado(s) no se volverán a sugerir.' },
  'Discovery activity': { hi: 'खोज की गतिविधि', gu: 'શોધની પ્રવૃત્તિ', es: 'Actividad de búsqueda' },
  'not started': { hi: 'शुरू नहीं हुई', gu: 'શરૂ થઈ નથી', es: 'sin empezar' },
  'Attempts {n}/{max}.': { hi: 'प्रयास {n}/{max}।', gu: 'પ્રયાસ {n}/{max}.', es: 'Intentos {n}/{max}.' },
  'Hunter email fallback: configured.': { hi: 'Hunter ईमेल फ़ॉलबैक: सेट है।', gu: 'Hunter ઇમેઇલ ફૉલબેક: સેટ છે.', es: 'Respaldo de correo con Hunter: configurado.' },
  'Hunter email fallback: not configured (HUNTER_API_KEY).': { hi: 'Hunter ईमेल फ़ॉलबैक: सेट नहीं (HUNTER_API_KEY)।', gu: 'Hunter ઇમેઇલ ફૉલબેક: સેટ નથી (HUNTER_API_KEY).', es: 'Respaldo de correo con Hunter: no configurado (HUNTER_API_KEY).' },
  'Background processing is disabled on this server; queued searches wait until it is enabled.': {
    hi: 'इस सर्वर पर बैकग्राउंड प्रोसेसिंग बंद है; कतार में लगी खोजें चालू होने तक रुकी रहेंगी।',
    gu: 'આ સર્વર પર બેકગ્રાઉન્ડ પ્રોસેસિંગ બંધ છે; કતારમાંની શોધ ચાલુ થાય ત્યાં સુધી રાહ જોશે.',
    es: 'El procesamiento en segundo plano está desactivado en este servidor; las búsquedas en cola esperarán a que se active.'
  },
  'This lead came with both an email and a phone; nothing to discover.': {
    hi: 'यह लीड ईमेल और फ़ोन दोनों के साथ आई; खोजने को कुछ नहीं।', gu: 'આ લીડ ઇમેઇલ અને ફોન બંને સાથે આવી; શોધવા જેવું કંઈ નથી.',
    es: 'Este lead ya traía correo y teléfono; no hay nada que buscar.'
  },
  'Not enough identity to search': { hi: 'खोजने के लिए पहचान काफ़ी नहीं', gu: 'શોધવા માટે પૂરતી ઓળખ નથી', es: 'No hay datos suficientes para buscar' },
  'Not searched yet.': { hi: 'अभी खोजा नहीं गया।', gu: 'હજી શોધ્યું નથી.', es: 'Aún no se ha buscado.' },
  'Find missing contacts reads the company website for the missing {fields}.': {
    hi: '"छूटे संपर्क खोजें" छूटे हुए {fields} के लिए कंपनी वेबसाइट पढ़ता है।',
    gu: '"ખૂટતા સંપર્કો શોધો" ખૂટતા {fields} માટે કંપનીની વેબસાઇટ વાંચે છે.',
    es: '«Buscar contactos que faltan» lee la web de la empresa para encontrar {fields}.'
  },
  'Queued — waiting for the background worker.': { hi: 'कतार में — बैकग्राउंड वर्कर का इंतज़ार।', gu: 'કતારમાં — બેકગ્રાઉન્ડ વર્કરની રાહ.', es: 'En cola: esperando al proceso en segundo plano.' },
  'Searching for contacts…': { hi: 'संपर्क खोजे जा रहे हैं…', gu: 'સંપર્કો શોધાઈ રહ્યા છે…', es: 'Buscando contactos…' },
  'Website could not be reached; retrying automatically.': { hi: 'वेबसाइट तक नहीं पहुँच सके; अपने-आप फिर कोशिश होगी।', gu: 'વેબસાઇટ સુધી પહોંચી શકાયું નહીં; આપમેળે ફરી પ્રયાસ થશે.', es: 'No se pudo acceder a la web; se reintentará automáticamente.' },
  'Next attempt: {at}': { hi: 'अगला प्रयास: {at}', gu: 'આગળનો પ્રયાસ: {at}', es: 'Próximo intento: {at}' },
  'Possible contacts found — review them before use.': { hi: 'संभावित संपर्क मिले — इस्तेमाल से पहले समीक्षा करें।', gu: 'સંભવિત સંપર્કો મળ્યા — વાપરતા પહેલા સમીક્ષા કરો.', es: 'Se encontraron posibles contactos: revísalos antes de usarlos.' },
  'Several websites could be this company — choose one.': { hi: 'कई वेबसाइटें इस कंपनी की हो सकती हैं — एक चुनें।', gu: 'ઘણી વેબસાઇટ આ કંપનીની હોઈ શકે — એક પસંદ કરો.', es: 'Varias webs podrían ser de esta empresa: elige una.' },
  'A possible website was found but not confirmed — confirm it.': { hi: 'एक संभावित वेबसाइट मिली पर पुष्टि नहीं हुई — पुष्टि करें।', gu: 'એક સંભવિત વેબસાઇટ મળી પણ પુષ્ટિ થઈ નથી — પુષ્ટિ કરો.', es: 'Se encontró una posible web, sin confirmar: confírmala.' },
  'No public contact found on the company website.': { hi: 'कंपनी वेबसाइट पर कोई सार्वजनिक संपर्क नहीं मिला।', gu: 'કંપનીની વેબસાઇટ પર કોઈ જાહેર સંપર્ક મળ્યો નથી.', es: 'No hay ningún contacto público en la web de la empresa.' },
  'Website blocked automated reading — nothing was bypassed.': { hi: 'वेबसाइट ने स्वचालित पढ़ना रोका — कुछ भी बायपास नहीं किया गया।', gu: 'વેબસાઇટે ઑટોમેટિક વાંચન અટકાવ્યું — કંઈ પણ બાયપાસ કરાયું નથી.', es: 'La web bloquea la lectura automática: no se ha eludido nada.' },
  'The company website could not be read.': { hi: 'कंपनी वेबसाइट पढ़ी नहीं जा सकी।', gu: 'કંપનીની વેબસાઇટ વાંચી શકાઈ નથી.', es: 'No se pudo leer la web de la empresa.' },
  'No official website could be confirmed.': { hi: 'कोई आधिकारिक वेबसाइट पक्की नहीं हो सकी।', gu: 'કોઈ સત્તાવાર વેબસાઇટ પાકી થઈ શકી નથી.', es: 'No se pudo confirmar ninguna web oficial.' },
  'Automatic website discovery needs configuration.': { hi: 'स्वचालित वेबसाइट खोज के लिए सेटअप ज़रूरी है।', gu: 'ઑટોમેટિક વેબસાઇટ શોધ માટે સેટઅપ જરૂરી છે.', es: 'La búsqueda automática de la web necesita configuración.' },
  'Nothing missing any more.': { hi: 'अब कुछ भी छूटा नहीं है।', gu: 'હવે કંઈ ખૂટતું નથી.', es: 'Ya no falta nada.' },
  'Source: Hunter API (provider data, not read by our scraper).': {
    hi: 'स्रोत: Hunter API (प्रदाता का डेटा, हमारे स्क्रैपर ने नहीं पढ़ा)।', gu: 'સ્રોત: Hunter API (પ્રદાતાનો ડેટા, અમારા સ્ક્રેપરે વાંચ્યો નથી).',
    es: 'Fuente: Hunter API (datos del proveedor, no leídos por nuestro rastreador).'
  },
  'Hunter says it was seen on:': { hi: 'Hunter के अनुसार यह यहाँ दिखा:', gu: 'Hunter મુજબ તે અહીં દેખાયું:', es: 'Según Hunter, apareció en:' },
  'View evidence': { hi: 'प्रमाण देखें', gu: 'પુરાવો જુઓ', es: 'Ver evidencia' },
  'View evidence ({n})': { hi: 'प्रमाण देखें ({n})', gu: 'પુરાવો જુઓ ({n})', es: 'Ver evidencia ({n})' },
  'Company contact page': { hi: 'कंपनी का संपर्क पेज', gu: 'કંપનીનું સંપર્ક પેજ', es: 'Página de contacto de la empresa' },
  'Company homepage': { hi: 'कंपनी का होमपेज', gu: 'કંપનીનું હોમપેજ', es: 'Portada de la empresa' },
  'Company homepage footer': { hi: 'कंपनी होमपेज का फ़ुटर', gu: 'કંપની હોમપેજનું ફૂટર', es: 'Pie de la portada de la empresa' },
  'Company about page': { hi: 'कंपनी का परिचय पेज', gu: 'કંપનીનું પરિચય પેજ', es: 'Página «Sobre nosotros» de la empresa' },
  'Company team page': { hi: 'कंपनी का टीम पेज', gu: 'કંપનીનું ટીમ પેજ', es: 'Página del equipo de la empresa' },
  'Company website page': { hi: 'कंपनी वेबसाइट का पेज', gu: 'કંપની વેબસાઇટનું પેજ', es: 'Página de la web de la empresa' },
  'Direct email': { hi: 'सीधा ईमेल', gu: 'સીધો ઇમેઇલ', es: 'Correo directo' },
  'Direct phone': { hi: 'सीधा फ़ोन', gu: 'સીધો ફોન', es: 'Teléfono directo' },
  'Company email': { hi: 'कंपनी ईमेल', gu: 'કંપની ઇમેઇલ', es: 'Correo de la empresa' },
  'Company phone': { hi: 'कंपनी फ़ोन', gu: 'કંપની ફોન', es: 'Teléfono de la empresa' },
  'Missing in original lead': { hi: 'मूल लीड में नहीं था', gu: 'મૂળ લીડમાં ન હતું', es: 'Faltaba en el lead original' },
  'On lead': { hi: 'लीड पर', gu: 'લીડ પર', es: 'En el lead' },
  'Also found': { hi: 'यह भी मिला', gu: 'આ પણ મળ્યું', es: 'También encontrado' },
  'Found in multiple sources': { hi: 'कई स्रोतों में मिला', gu: 'ઘણા સ્રોતોમાં મળ્યું', es: 'Encontrado en varias fuentes' },
  'On Do-Not-Call list': { hi: 'डू-नॉट-कॉल सूची में', gu: 'ડૂ-નૉટ-કૉલ યાદીમાં', es: 'En la lista de no llamar' },
  'Email suppressed': { hi: 'ईमेल रोका गया', gu: 'ઇમેઇલ અટકાવાયો', es: 'Correo bloqueado' },
  '{kind} found via Hunter API.': { hi: '{kind} Hunter API से मिला।', gu: '{kind} Hunter API થી મળ્યો.', es: '{kind} encontrado con Hunter API.' },
  '{kind} discovered using Website Contact Scraper.': { hi: '{kind} Website Contact Scraper से खोजा गया।', gu: '{kind} Website Contact Scraper થી શોધાયો.', es: '{kind} descubierto con Website Contact Scraper.' },
  'Also found via {tools}.': { hi: '{tools} से भी मिला।', gu: '{tools} થી પણ મળ્યું.', es: 'También encontrado con {tools}.' },
  'Method:': { hi: 'तरीका:', gu: 'રીત:', es: 'Método:' },
  'Discovered:': { hi: 'खोजा गया:', gu: 'શોધાયું:', es: 'Descubierto:' },
  'Verification:': { hi: 'सत्यापन:', gu: 'ચકાસણી:', es: 'Verificación:' },
  'Website scraping': { hi: 'वेबसाइट स्क्रैपिंग', gu: 'વેબસાઇટ સ્ક્રેપિંગ', es: 'Lectura de la web' },
  'Provider API': { hi: 'प्रदाता API', gu: 'પ્રદાતા API', es: 'API de proveedor' },
  'Not verified': { hi: 'सत्यापित नहीं', gu: 'ચકાસાયેલું નથી', es: 'Sin verificar' },
  'Format checked only': { hi: 'सिर्फ़ फ़ॉर्मैट जाँचा गया', gu: 'ફક્ત ફૉર્મેટ ચકાસાયું', es: 'Solo formato comprobado' },
  'Hunter-reported: valid': { hi: 'Hunter के अनुसार: मान्य', gu: 'Hunter મુજબ: માન્ય', es: 'Según Hunter: válido' },
  'Hunter: accept-all domain': { hi: 'Hunter: सब स्वीकार करने वाला डोमेन', gu: 'Hunter: બધું સ્વીકારતું ડોમેન', es: 'Hunter: dominio que acepta todo' },
  'email link': { hi: 'ईमेल लिंक', gu: 'ઇમેઇલ લિંક', es: 'enlace de correo' },
  'phone link': { hi: 'फ़ोन लिंक', gu: 'ફોન લિંક', es: 'enlace de teléfono' },
  'page text': { hi: 'पेज का टेक्स्ट', gu: 'પેજનું લખાણ', es: 'texto de la página' },
  'structured data (schema.org)': { hi: 'स्ट्रक्चर्ड डेटा (schema.org)', gu: 'સ્ટ્રક્ચર્ડ ડેટા (schema.org)', es: 'datos estructurados (schema.org)' },
  'data embedded in the page': { hi: 'पेज में जुड़ा डेटा', gu: 'પેજમાં જોડાયેલો ડેટા', es: 'datos incrustados en la página' },
  found: { hi: 'मिला', gu: 'મળ્યું', es: 'encontrado' },
  blocked: { hi: 'रोका गया', gu: 'અટકાવાયું', es: 'bloqueado' },
  quota: { hi: 'कोटा', gu: 'ક્વોટા', es: 'cuota' },
  cached: { hi: 'कैश से', gu: 'કૅશમાંથી', es: 'en caché' },
  'Found after lead generation:': { hi: 'लीड बनने के बाद मिले:', gu: 'લીડ બન્યા પછી મળ્યા:', es: 'Encontrados después de generar los leads:' },
  '{e} email(s) and {p} phone(s) on {n} lead(s)': { hi: '{n} लीड पर {e} ईमेल और {p} फ़ोन', gu: '{n} લીડ પર {e} ઇમેઇલ અને {p} ફોન', es: '{e} correo(s) y {p} teléfono(s) en {n} lead(s)' },
  '{n} to review': { hi: '{n} समीक्षा बाकी', gu: '{n} સમીક્ષા બાકી', es: '{n} por revisar' },
  ' Contact Discovery below searches their company website, or reach them ': {
    hi: ' नीचे "संपर्क खोज" उनकी कंपनी वेबसाइट खोजता है, या उनसे संपर्क करें ',
    gu: ' નીચે "સંપર્ક શોધ" તેમની કંપનીની વેબસાઇટ શોધે છે, અથવા તેમનો સંપર્ક કરો ',
    es: ' La búsqueda de contactos de abajo revisa la web de su empresa, o contacta con ellos '
  },
  '{field} discovered after lead generation using {tool}': { hi: 'लीड बनने के बाद {tool} से {field} खोजा गया', gu: 'લીડ બન્યા પછી {tool} થી {field} શોધાયો', es: '{field} descubierto con {tool} después de generar el lead' },
  Hunter: { hi: 'Hunter', gu: 'Hunter', es: 'Hunter' },
  Scraped: { hi: 'स्क्रैप किया', gu: 'સ્ક્રેપ કર્યું', es: 'Leído de la web' },
  'Finding contacts…': { hi: 'संपर्क खोजे जा रहे हैं…', gu: 'સંપર્કો શોધાઈ રહ્યા છે…', es: 'Buscando contactos…' },
  'Contacts to review': { hi: 'समीक्षा के लिए संपर्क', gu: 'સમીક્ષા માટે સંપર્કો', es: 'Contactos por revisar' },
  imported: { hi: 'आयात किया', gu: 'આયાત કર્યું', es: 'importado' },
  edited: { hi: 'बदला गया', gu: 'બદલાયું', es: 'editado' },
  inferred: { hi: 'अनुमानित', gu: 'અનુમાનિત', es: 'deducido' },
  'directory lookup': { hi: 'डायरेक्टरी से', gu: 'ડિરેક્ટરીમાંથી', es: 'directorio' },
  'web search': { hi: 'वेब सर्च', gu: 'વેબ સર્ચ', es: 'búsqueda web' },
  'from email domain': { hi: 'ईमेल डोमेन से', gu: 'ઇમેઇલ ડોમેનથી', es: 'del dominio del correo' },
  'scraped from company site': { hi: 'कंपनी साइट से स्क्रैप', gu: 'કંપની સાઇટથી સ્ક્રેપ', es: 'leído de la web de la empresa' },
  'via Hunter API': { hi: 'Hunter API से', gu: 'Hunter API થી', es: 'con Hunter API' },
  'Other contacts found on the company website ({n})': { hi: 'कंपनी वेबसाइट पर मिले अन्य संपर्क ({n})', gu: 'કંપનીની વેબસાઇટ પર મળેલા અન્ય સંપર્કો ({n})', es: 'Otros contactos en la web de la empresa ({n})' },
  'Also published by the company. Not written to the lead, because only missing fields are filled.': {
    hi: 'ये भी कंपनी ने प्रकाशित किए हैं। लीड में नहीं लिखे गए, क्योंकि सिर्फ़ खाली फ़ील्ड भरे जाते हैं।',
    gu: 'આ પણ કંપનીએ પ્રકાશિત કર્યા છે. લીડમાં લખાયા નથી, કારણ કે ફક્ત ખાલી ફીલ્ડ ભરાય છે.',
    es: 'También los publica la empresa. No se guardan en el lead porque solo se completan los campos vacíos.'
  },
  'Seen on {n} pages': { hi: '{n} पेजों पर दिखा', gu: '{n} પેજ પર દેખાયું', es: 'Visto en {n} páginas' },
  'Could not inspect this JavaScript-rendered website': {
    hi: 'JavaScript से बनी इस वेबसाइट की जाँच नहीं हो सकी', gu: 'JavaScript થી બનેલી આ વેબસાઇટ તપાસી શકાઈ નથી',
    es: 'No se pudo inspeccionar esta web generada con JavaScript'
  },
  'Could not inspect this JavaScript-rendered website fully, so other contacts may exist that were not seen.': {
    hi: 'JavaScript से बनी इस वेबसाइट की पूरी जाँच नहीं हो सकी, इसलिए ऐसे और संपर्क हो सकते हैं जो दिखे नहीं।',
    gu: 'JavaScript થી બનેલી આ વેબસાઇટ પૂરી તપાસી શકાઈ નથી, તેથી એવા બીજા સંપર્કો હોઈ શકે જે દેખાયા નથી.',
    es: 'No se pudo inspeccionar del todo esta web generada con JavaScript, así que puede haber otros contactos que no se vieron.'
  },
  'Enter the correct company website to search it instead.': {
    hi: 'सही कंपनी वेबसाइट डालें, फिर उसी में खोजा जाएगा।', gu: 'સાચી કંપની વેબસાઇટ લખો, પછી તેમાં જ શોધાશે.',
    es: 'Escribe la web correcta de la empresa para buscar en ella.'
  },
  'This lead has no company website. Enter it to search it.': {
    hi: 'इस लीड में कंपनी वेबसाइट नहीं है। खोजने के लिए उसे डालें।', gu: 'આ લીડમાં કંપની વેબસાઇટ નથી. શોધવા માટે તે લખો.',
    es: 'Este lead no tiene web de empresa. Escríbela para buscar en ella.'
  },
  'Queued, but background processing is disabled on this server.': {
    hi: 'कतार में है, पर इस सर्वर पर बैकग्राउंड प्रोसेसिंग बंद है।', gu: 'કતારમાં છે, પણ આ સર્વર પર બેકગ્રાઉન્ડ પ્રોસેસિંગ બંધ છે.',
    es: 'En cola, pero el procesamiento en segundo plano está desactivado en este servidor.'
  },
  'Start the backend with RUN_SCHEDULER=true (or IN_PROCESS_WORK=true) so queued searches run.': {
    hi: 'बैकएंड को RUN_SCHEDULER=true (या IN_PROCESS_WORK=true) के साथ चलाएँ, ताकि कतार की खोजें चलें।',
    gu: 'બેકએન્ડને RUN_SCHEDULER=true (અથવા IN_PROCESS_WORK=true) સાથે ચલાવો, જેથી કતારની શોધ ચાલે.',
    es: 'Inicia el backend con RUN_SCHEDULER=true (o IN_PROCESS_WORK=true) para que se ejecuten las búsquedas en cola.'
  },
  'Contact type:': { hi: 'संपर्क का प्रकार:', gu: 'સંપર્કનો પ્રકાર:', es: 'Tipo de contacto:' },
  'Found by:': { hi: 'किसने खोजा:', gu: 'કોણે શોધ્યું:', es: 'Encontrado por:' },
  'Found by {tools}': { hi: '{tools} ने खोजा', gu: '{tools} એ શોધ્યું', es: 'Encontrado por {tools}' },
  'built in, no key needed': { hi: 'अंतर्निहित, कोई कुंजी नहीं चाहिए', gu: 'અંદર જ છે, કોઈ કી જોઈતી નથી', es: 'incluido, no necesita clave' },
  'configured (finds the website)': { hi: 'सेट है (वेबसाइट खोजता है)', gu: 'સેટ છે (વેબસાઇટ શોધે છે)', es: 'configurado (encuentra la web)' },
  'not configured (TAVILY_API_KEY)': { hi: 'सेट नहीं (TAVILY_API_KEY)', gu: 'સેટ નથી (TAVILY_API_KEY)', es: 'no configurado (TAVILY_API_KEY)' },
  'configured (email only)': { hi: 'सेट है (सिर्फ़ ईमेल)', gu: 'સેટ છે (ફક્ત ઇમેઇલ)', es: 'configurado (solo correo)' },
  'not configured (HUNTER_API_KEY)': { hi: 'सेट नहीं (HUNTER_API_KEY)', gu: 'સેટ નથી (HUNTER_API_KEY)', es: 'no configurado (HUNTER_API_KEY)' },
  unreadable: { hi: 'पढ़ा नहीं जा सका', gu: 'વાંચી શકાયું નહીં', es: 'ilegible' },
  'Provide a phone number or email, or a company name and website.': {
    hi: 'फ़ोन नंबर या ईमेल दें, या कंपनी का नाम और वेबसाइट दें।', gu: 'ફોન નંબર અથવા ઇમેઇલ આપો, અથવા કંપનીનું નામ અને વેબસાઇટ આપો.',
    es: 'Indica un teléfono o un correo, o el nombre y la web de la empresa.'
  },
  'lets Contact Discovery find a missing email or phone': {
    hi: 'इससे संपर्क खोज छूटा ईमेल या फ़ोन ढूँढ सकती है', gu: 'આનાથી સંપર્ક શોધ ખૂટતો ઇમેઇલ અથવા ફોન શોધી શકે છે',
    es: 'permite a la búsqueda de contactos encontrar el correo o teléfono que falte'
  },
  'Give a phone or email, or leave both empty and give the company name and website: Contact Discovery then looks for them on the company website.': {
    hi: 'फ़ोन या ईमेल दें, या दोनों खाली छोड़कर कंपनी का नाम और वेबसाइट दें: तब संपर्क खोज उन्हें कंपनी वेबसाइट पर ढूँढती है।',
    gu: 'ફોન અથવા ઇમેઇલ આપો, અથવા બંને ખાલી રાખીને કંપનીનું નામ અને વેબસાઇટ આપો: પછી સંપર્ક શોધ તેમને કંપનીની વેબસાઇટ પર શોધે છે.',
    es: 'Indica un teléfono o un correo, o déjalos vacíos e indica el nombre y la web de la empresa: la búsqueda de contactos los buscará en esa web.'
  },
  '{n} email(s)': { hi: '{n} ईमेल', gu: '{n} ઇમેઇલ', es: '{n} correo(s)' },
  '{n} phone(s)': { hi: '{n} फ़ोन', gu: '{n} ફોન', es: '{n} teléfono(s)' }
};
