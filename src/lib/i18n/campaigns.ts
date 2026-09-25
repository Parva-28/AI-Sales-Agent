import type { Translation } from '../i18n-text';

// Campaign list, detail and the new-campaign form (screens/campaigns/*).
export const TEXT_CAMPAIGNS: Record<string, Translation> = {
  'Delete this campaign? Call history is kept.': { hi: 'यह कैंपेन हटाएँ? कॉल का इतिहास बना रहेगा।', gu: 'આ ઝુંબેશ કાઢી નાખવી? કૉલનો ઇતિહાસ રહેશે.', es: '¿Eliminar esta campaña? El historial de llamadas se conserva.' },
  'Leads + Calling (auto-enrol fit ≥ {fit})': { hi: 'लीड + कॉलिंग (फ़िट ≥ {fit} पर अपने-आप जुड़ें)', gu: 'લીડ + કૉલિંગ (ફિટ ≥ {fit} પર આપમેળે ઉમેરાય)', es: 'Leads + llamadas (alta automática con encaje ≥ {fit})' },
  'Calling only': { hi: 'सिर्फ़ कॉलिंग', gu: 'માત્ર કૉલિંગ', es: 'Solo llamadas' },
  'agent {name}': { hi: 'एजेंट {name}', gu: 'એજન્ટ {name}', es: 'agente {name}' },
  'run #{n}': { hi: 'रन #{n}', gu: 'રન #{n}', es: 'ejecución #{n}' },
  Launch: { hi: 'शुरू करें', gu: 'શરૂ કરો', es: 'Lanzar' },
  'Run again': { hi: 'फिर से चलाएँ', gu: 'ફરી ચલાવો', es: 'Ejecutar de nuevo' },
  Delete: { hi: 'हटाएँ', gu: 'કાઢી નાખો', es: 'Eliminar' },
  'Calling settings': { hi: 'कॉलिंग सेटिंग्स', gu: 'કૉલિંગ સેટિંગ્સ', es: 'Configuración de llamadas' },
  "Phone calls can't be placed yet:": { hi: 'अभी फ़ोन कॉल नहीं हो सकती:', gu: 'હજી ફોન કૉલ થઈ શકતા નથી:', es: 'Todavía no se pueden hacer llamadas:' },
  'Repeat runs retry only prospects who have not responded. Your team handles conversations after a response, except for an explicit callback requested by the prospect.': {
    hi: 'दोहराए गए रन सिर्फ़ उन्हीं प्रॉस्पेक्ट को फिर आज़माते हैं जिन्होंने जवाब नहीं दिया। जवाब के बाद बातचीत आपकी टीम संभालती है, सिवाय उस कॉलबैक के जो प्रॉस्पेक्ट ने खुद माँगा हो।',
    gu: 'ફરી ચાલતા રન માત્ર જવાબ ન આપનારા પ્રોસ્પેક્ટને જ ફરી અજમાવે છે. જવાબ પછીની વાતચીત તમારી ટીમ સંભાળે છે, સિવાય કે પ્રોસ્પેક્ટે પોતે કૉલબેક માંગ્યો હોય.',
    es: 'Las repeticiones solo vuelven a intentar con quienes no han respondido. Tu equipo lleva la conversación tras una respuesta, salvo una devolución de llamada pedida expresamente por el prospecto.'
  },
  Waiting: { hi: 'प्रतीक्षा में', gu: 'રાહ જોઈ રહ્યા', es: 'En espera' },
  'On a call': { hi: 'कॉल पर', gu: 'કૉલ પર', es: 'En llamada' },
  Completed: { hi: 'पूर्ण', gu: 'પૂર્ણ', es: 'Completadas' },
  Unreachable: { hi: 'संपर्क नहीं हुआ', gu: 'સંપર્ક ન થયો', es: 'Inalcanzables' },
  'Talk time': { hi: 'बातचीत का समय', gu: 'વાતચીતનો સમય', es: 'Tiempo de conversación' },
  '{n} calls': { hi: '{n} कॉल', gu: '{n} કૉલ', es: '{n} llamadas' },
  'Window:': { hi: 'समय:', gu: 'સમય:', es: 'Horario:' },
  "in each prospect's time zone": { hi: 'हर प्रॉस्पेक्ट के समय क्षेत्र में', gu: 'દરેક પ્રોસ્પેક્ટના સમય ઝોનમાં', es: 'en la zona horaria de cada prospecto' },
  '(weekdays)': { hi: '(कार्यदिवस)', gu: '(કામકાજના દિવસો)', es: '(días laborables)' },
  'Unanswered: retry every': { hi: 'जवाब न मिले तो: दोबारा हर', gu: 'જવાબ ન મળે તો: ફરી દર', es: 'Sin respuesta: reintentar cada' },
  ', up to': { hi: ', अधिकतम', gu: ', વધુમાં વધુ', es: ', hasta' },
  'Voicemail:': { hi: 'वॉइसमेल:', gu: 'વોઇસમેઇલ:', es: 'Buzón de voz:' },
  'your own message': { hi: 'आपका अपना संदेश', gu: 'તમારો પોતાનો સંદેશ', es: 'tu propio mensaje' },
  'AI-written message': { hi: 'AI द्वारा लिखा संदेश', gu: 'AI એ લખેલો સંદેશ', es: 'mensaje escrito por la IA' },
  'Repeat:': { hi: 'दोहराएँ:', gu: 'પુનરાવર્તન:', es: 'Repetir:' },
  'Monthly (calendar month, {zone})': { hi: 'मासिक (कैलेंडर महीना, {zone})', gu: 'માસિક (કેલેન્ડર મહિનો, {zone})', es: 'Mensual (mes natural, {zone})' },
  'Start:': { hi: 'शुरुआत:', gu: 'શરૂઆત:', es: 'Inicio:' },
  'Next run:': { hi: 'अगला रन:', gu: 'આગલો રન:', es: 'Próxima ejecución:' },
  'Prospects in this campaign': { hi: 'इस कैंपेन के प्रॉस्पेक्ट', gu: 'આ ઝુંબેશના પ્રોસ્પેક્ટ', es: 'Prospectos de esta campaña' },
  'Add more from Leads': { hi: 'लीड से और जोड़ें', gu: 'લીડમાંથી વધુ ઉમેરો', es: 'Añadir más desde Leads' },
  'New qualifying leads will be enrolled automatically while the campaign runs.': {
    hi: 'कैंपेन चलने के दौरान नई योग्य लीड अपने-आप जुड़ जाएँगी।',
    gu: 'ઝુંબેશ ચાલે ત્યાં સુધી નવી લાયક લીડ આપમેળે ઉમેરાશે.',
    es: 'Los nuevos leads que cumplan los requisitos se darán de alta automáticamente mientras la campaña esté activa.'
  },
  'No leads enrolled.': { hi: 'कोई लीड नहीं जुड़ी।', gu: 'કોઈ લીડ ઉમેરાઈ નથી.', es: 'No hay leads inscritos.' },
  Attempts: { hi: 'प्रयास', gu: 'પ્રયાસો', es: 'Intentos' },
  'Next / callback': { hi: 'अगला / कॉलबैक', gu: 'આગળનું / કૉલબેક', es: 'Siguiente / devolución' },
  'Last call': { hi: 'पिछली कॉल', gu: 'છેલ્લો કૉલ', es: 'Última llamada' },
  Lead: { hi: 'लीड', gu: 'લીડ', es: 'Lead' },
  'default zone': { hi: 'डिफ़ॉल्ट ज़ोन', gu: 'ડિફોલ્ટ ઝોન', es: 'zona predeterminada' },
  'Callback {time}': { hi: 'कॉलबैक {time}', gu: 'કૉલબેક {time}', es: 'Devolución {time}' },
  'retrying — nobody answered': { hi: 'फिर कोशिश — किसी ने जवाब नहीं दिया', gu: 'ફરી પ્રયાસ — કોઈએ જવાબ ન આપ્યો', es: 'reintentando — nadie contestó' },
  'View call': { hi: 'कॉल देखें', gu: 'કૉલ જુઓ', es: 'Ver llamada' },
  'Remove from campaign': { hi: 'कैंपेन से हटाएँ', gu: 'ઝુંબેશમાંથી કાઢો', es: 'Quitar de la campaña' },
  'Recent calls': { hi: 'हाल की कॉल', gu: 'તાજેતરના કૉલ', es: 'Llamadas recientes' },
  "Schedule multilingual AI calls by the prospect's time zone, with retries, callbacks and voicemail.": {
    hi: 'प्रॉस्पेक्ट के समय क्षेत्र के हिसाब से बहुभाषी AI कॉल शेड्यूल करें — दोबारा कोशिश, कॉलबैक और वॉइसमेल के साथ।',
    gu: 'પ્રોસ્પેક્ટના સમય ઝોન પ્રમાણે બહુભાષી AI કૉલ શેડ્યૂલ કરો — ફરી પ્રયાસ, કૉલબેક અને વોઇસમેઇલ સાથે.',
    es: 'Programa llamadas de IA multilingües según la zona horaria del prospecto, con reintentos, devoluciones y buzón de voz.'
  },
  'New campaign': { hi: 'नया कैंपेन', gu: 'નવી ઝુંબેશ', es: 'Nueva campaña' },
  'Enable AI Calling': { hi: 'AI कॉलिंग चालू करें', gu: 'AI કૉલિંગ ચાલુ કરો', es: 'Activar llamadas de IA' },
  "AI Calling isn't part of your subscription yet.": { hi: 'AI कॉलिंग अभी आपकी सदस्यता में शामिल नहीं है।', gu: 'AI કૉલિંગ હજી તમારા સબ્સ્ક્રિપ્શનમાં નથી.', es: 'Las llamadas de IA aún no forman parte de tu suscripción.' },
  'Campaigns can be prepared now, but they launch only after your offering is approved for AI selling.': {
    hi: 'कैंपेन अभी तैयार किए जा सकते हैं, पर वे तभी शुरू होंगे जब आपकी ऑफ़रिंग AI बिक्री के लिए मंज़ूर हो जाए।',
    gu: 'ઝુંબેશ હમણાં તૈયાર કરી શકાય છે, પણ તમારી ઓફરિંગ AI વેચાણ માટે મંજૂર થાય પછી જ શરૂ થશે.',
    es: 'Puedes preparar campañas ya, pero solo se lanzan cuando tu oferta esté aprobada para la venta con IA.'
  },
  'Pick leads (discovered or imported), choose a language and calling window, and let the AI agent qualify them.': {
    hi: 'लीड चुनें (खोजी गई या आयात की गई), भाषा और कॉल का समय तय करें, और AI एजेंट को उन्हें परखने दें।',
    gu: 'લીડ પસંદ કરો (શોધાયેલી અથવા આયાત કરેલી), ભાષા અને કૉલનો સમય નક્કી કરો, અને AI એજન્ટને તેમની લાયકાત ચકાસવા દો.',
    es: 'Elige leads (descubiertos o importados), un idioma y un horario de llamadas, y deja que el agente de IA los califique.'
  },
  'Create your first campaign': { hi: 'अपना पहला कैंपेन बनाएँ', gu: 'તમારી પહેલી ઝુંબેશ બનાવો', es: 'Crea tu primera campaña' },
  'Leads + Calling': { hi: 'लीड + कॉलिंग', gu: 'લીડ + કૉલિંગ', es: 'Leads + llamadas' },
  'prospect time': { hi: 'प्रॉस्पेक्ट का समय', gu: 'પ્રોસ્પેક્ટનો સમય', es: 'hora del prospecto' },
  'next {time}': { hi: 'अगला {time}', gu: 'આગળનું {time}', es: 'siguiente {time}' },
  'What is driving this requirement right now?': { hi: 'अभी इस ज़रूरत के पीछे क्या वजह है?', gu: 'અત્યારે આ જરૂરિયાત પાછળ શું કારણ છે?', es: '¿Qué impulsa esta necesidad ahora mismo?' },
  'What timeline are you working towards?': { hi: 'आप किस समय-सीमा पर काम कर रहे हैं?', gu: 'તમે કઈ સમયમર્યાદા તરફ કામ કરો છો?', es: '¿Con qué plazo estás trabajando?' },
  'Is there a budget set aside, and who else is involved in the decision?': {
    hi: 'क्या बजट तय है, और फ़ैसले में और कौन शामिल है?',
    gu: 'શું બજેટ નક્કી છે, અને નિર્ણયમાં બીજું કોણ સામેલ છે?',
    es: '¿Hay un presupuesto reservado y quién más participa en la decisión?'
  },
  'Give the campaign a name.': { hi: 'कैंपेन को एक नाम दें।', gu: 'ઝુંબેશને નામ આપો.', es: 'Ponle un nombre a la campaña.' },
  'Select at least one lead to call.': { hi: 'कॉल करने के लिए कम से कम एक लीड चुनें।', gu: 'કૉલ કરવા ઓછામાં ઓછી એક લીડ પસંદ કરો.', es: 'Selecciona al menos un lead al que llamar.' },
  'New AI calling campaign': { hi: 'नया AI कॉलिंग कैंपेन', gu: 'નવી AI કૉલિંગ ઝુંબેશ', es: 'Nueva campaña de llamadas con IA' },
  'The AI agent uses your business profile and FAQs, plus the questions you set here.': {
    hi: 'AI एजेंट आपकी बिज़नेस प्रोफ़ाइल और FAQ के साथ यहाँ तय किए गए सवालों का उपयोग करता है।',
    gu: 'AI એજન્ટ તમારી બિઝનેસ પ્રોફાઇલ અને FAQ સાથે અહીં નક્કી કરેલા પ્રશ્નોનો ઉપયોગ કરે છે.',
    es: 'El agente de IA usa tu perfil de empresa y tus preguntas frecuentes, además de las preguntas que definas aquí.'
  },
  '1 · Campaign': { hi: '1 · कैंपेन', gu: '1 · ઝુંબેશ', es: '1 · Campaña' },
  Name: { hi: 'नाम', gu: 'નામ', es: 'Nombre' },
  'e.g. SharePoint migration — India Q4': { hi: 'जैसे SharePoint माइग्रेशन — भारत Q4', gu: 'દા.ત. SharePoint માઇગ્રેશન — ભારત Q4', es: 'p. ej. Migración a SharePoint — India T4' },
  Type: { hi: 'प्रकार', gu: 'પ્રકાર', es: 'Tipo' },
  'Agent name': { hi: 'एजेंट का नाम', gu: 'એજન્ટનું નામ', es: 'Nombre del agente' },
  'leads with their own language override this': { hi: 'जिन लीड की अपनी भाषा है, उन पर वही लागू होगी', gu: 'જે લીડની પોતાની ભાષા છે, તેમાં એ જ લાગુ પડશે', es: 'los leads con idioma propio lo sustituyen' },
  'Call language': { hi: 'कॉल की भाषा', gu: 'કૉલની ભાષા', es: 'Idioma de la llamada' },
  'optional · leave empty to call anywhere': { hi: 'वैकल्पिक · कहीं भी कॉल के लिए खाली छोड़ें', gu: 'વૈકલ્પિક · ગમે ત્યાં કૉલ માટે ખાલી રાખો', es: 'opcional · déjalo vacío para llamar a cualquier lugar' },
  'Target regions': { hi: 'लक्षित क्षेत्र', gu: 'લક્ષ્ય પ્રદેશો', es: 'Regiones objetivo' },
  'e.g. Gujarat, Maharashtra, United Kingdom': { hi: 'जैसे गुजरात, महाराष्ट्र, यूनाइटेड किंगडम', gu: 'દા.ત. ગુજરાત, મહારાષ્ટ્ર, યુનાઇટેડ કિંગડમ', es: 'p. ej. Gujarat, Maharashtra, Reino Unido' },
  'Leads known to be elsewhere are not enrolled. A city counts toward its state — Surat is in Gujarat. Leads with no location are kept, since nothing shows they are outside.': {
    hi: 'जो लीड कहीं और की मानी जाती हैं, वे नहीं जुड़तीं। शहर अपने राज्य में गिना जाता है — सूरत गुजरात में है। बिना स्थान वाली लीड रखी जाती हैं, क्योंकि कुछ नहीं दिखाता कि वे बाहर हैं।',
    gu: 'જે લીડ બીજે હોવાનું જાણીતું છે તે ઉમેરાતી નથી. શહેર તેના રાજ્યમાં ગણાય છે — સુરત ગુજરાતમાં છે. સ્થાન વગરની લીડ રાખવામાં આવે છે, કારણ કે કંઈ બતાવતું નથી કે તે બહાર છે.',
    es: 'No se inscriben los leads que se sabe que están en otro lugar. Una ciudad cuenta para su estado: Surat está en Gujarat. Los leads sin ubicación se mantienen, porque nada indica que estén fuera.'
  },
  'what a successful call achieves': { hi: 'सफल कॉल से क्या हासिल होता है', gu: 'સફળ કૉલથી શું મળે છે', es: 'lo que consigue una llamada exitosa' },
  Objective: { hi: 'उद्देश्य', gu: 'ઉદ્દેશ', es: 'Objetivo' },
  'Qualify need, timeline and budget, and book a 30-minute call with our solutions architect.': {
    hi: 'ज़रूरत, समय-सीमा और बजट परखें, और हमारे सॉल्यूशन आर्किटेक्ट के साथ 30 मिनट की कॉल बुक करें।',
    gu: 'જરૂરિયાત, સમયમર્યાદા અને બજેટ ચકાસો, અને અમારા સોલ્યુશન આર્કિટેક્ટ સાથે 30 મિનિટનો કૉલ બુક કરો.',
    es: 'Calificar necesidad, plazo y presupuesto, y reservar una llamada de 30 minutos con nuestro arquitecto de soluciones.'
  },
  'Qualifying questions': { hi: 'योग्यता वाले सवाल', gu: 'લાયકાતના પ્રશ્નો', es: 'Preguntas de calificación' },
  'Remove question': { hi: 'सवाल हटाएँ', gu: 'પ્રશ્ન કાઢો', es: 'Quitar pregunta' },
  'Add question': { hi: 'सवाल जोड़ें', gu: 'પ્રશ્ન ઉમેરો', es: 'Añadir pregunta' },
  '2 · Who to call': { hi: '2 · किसे कॉल करें', gu: '2 · કોને કૉલ કરવો', es: '2 · A quién llamar' },
  'Auto-enroll discovered leads with fit ≥ {fit} (and a phone number)': {
    hi: 'फ़िट ≥ {fit} वाली खोजी गई लीड अपने-आप जोड़ें (फ़ोन नंबर हो तो)',
    gu: 'ફિટ ≥ {fit} વાળી શોધાયેલી લીડ આપમેળે ઉમેરો (ફોન નંબર હોય તો)',
    es: 'Inscribir automáticamente leads descubiertos con encaje ≥ {fit} (y con teléfono)'
  },
  'Filter leads…': { hi: 'लीड फ़िल्टर करें…', gu: 'લીડ ફિલ્ટર કરો…', es: 'Filtrar leads…' },
  'Select all': { hi: 'सभी चुनें', gu: 'બધું પસંદ કરો', es: 'Seleccionar todo' },
  Clear: { hi: 'साफ़ करें', gu: 'સાફ કરો', es: 'Borrar' },
  'No leads with phone numbers yet. Import a list or enrich discovered leads first.': {
    hi: 'अभी फ़ोन नंबर वाली कोई लीड नहीं। पहले सूची आयात करें या खोजी गई लीड एनरिच करें।',
    gu: 'હજી ફોન નંબરવાળી કોઈ લીડ નથી. પહેલાં યાદી આયાત કરો અથવા શોધાયેલી લીડ એનરિચ કરો.',
    es: 'Aún no hay leads con teléfono. Importa una lista o enriquece primero los leads descubiertos.'
  },
  'time zone unknown': { hi: 'समय क्षेत्र अज्ञात', gu: 'સમય ઝોન અજ્ઞાત', es: 'zona horaria desconocida' },
  '3 · When to call': { hi: '3 · कब कॉल करें', gu: '3 · ક્યારે કૉલ કરવો', es: '3 · Cuándo llamar' },
  'Start immediately': { hi: 'तुरंत शुरू करें', gu: 'તરત શરૂ કરો', es: 'Empezar de inmediato' },
  'Schedule start': { hi: 'शुरुआत शेड्यूल करें', gu: 'શરૂઆત શેડ્યૂલ કરો', es: 'Programar el inicio' },
  'Start at': { hi: 'शुरू होने का समय', gu: 'શરૂ થવાનો સમય', es: 'Empieza a las' },
  'Call window from': { hi: 'कॉल का समय — से', gu: 'કૉલનો સમય — થી', es: 'Horario de llamadas desde' },
  "when a lead's zone is unknown": { hi: 'जब लीड का ज़ोन पता न हो', gu: 'જ્યારે લીડનો ઝોન ખબર ન હોય', es: 'cuando se desconoce la zona del lead' },
  'Default time zone': { hi: 'डिफ़ॉल्ट समय क्षेत्र', gu: 'ડિફોલ્ટ સમય ઝોન', es: 'Zona horaria predeterminada' },
  "Call within each prospect's local business hours": { hi: 'हर प्रॉस्पेक्ट के स्थानीय कामकाजी घंटों में कॉल करें', gu: 'દરેક પ્રોસ્પેક્ટના સ્થાનિક કામકાજના કલાકોમાં કૉલ કરો', es: 'Llamar dentro del horario laboral local de cada prospecto' },
  "Uses the lead's time zone (from location or phone number). Weekends are skipped. Callbacks the prospect asks for are honoured at the agreed time.": {
    hi: 'लीड का समय क्षेत्र (स्थान या फ़ोन नंबर से) इस्तेमाल होता है। सप्ताहांत छोड़े जाते हैं। प्रॉस्पेक्ट के माँगे कॉलबैक तय समय पर ही होते हैं।',
    gu: 'લીડનો સમય ઝોન (સ્થાન અથવા ફોન નંબર પરથી) વપરાય છે. શનિ-રવિ છોડી દેવાય છે. પ્રોસ્પેક્ટે માંગેલા કૉલબેક નક્કી સમયે જ થાય છે.',
    es: 'Usa la zona horaria del lead (por ubicación o teléfono). Se omiten los fines de semana. Las devoluciones que pida el prospecto se respetan a la hora acordada.'
  },
  '4 · Retries, voicemail & repeat': { hi: '4 · दोबारा कोशिश, वॉइसमेल और दोहराव', gu: '4 · ફરી પ્રયાસ, વોઇસમેઇલ અને પુનરાવર્તન', es: '4 · Reintentos, buzón de voz y repetición' },
  'Routine retries stop after a prospect responds. Your team handles follow-up; only an explicit callback requested by the prospect can run automatically.': {
    hi: 'प्रॉस्पेक्ट के जवाब देने के बाद सामान्य दोबारा कोशिशें रुक जाती हैं। फ़ॉलो-अप आपकी टीम करती है; अपने-आप सिर्फ़ वही कॉलबैक चलता है जो प्रॉस्पेक्ट ने खुद माँगा हो।',
    gu: 'પ્રોસ્પેક્ટ જવાબ આપે પછી સામાન્ય ફરી પ્રયાસ બંધ થાય છે. ફોલો-અપ તમારી ટીમ કરે છે; આપમેળે માત્ર પ્રોસ્પેક્ટે પોતે માંગેલો કૉલબેક જ થાય છે.',
    es: 'Los reintentos normales se detienen cuando el prospecto responde. Tu equipo hace el seguimiento; solo una devolución pedida expresamente por el prospecto puede ejecutarse sola.'
  },
  'including the first call': { hi: 'पहली कॉल सहित', gu: 'પહેલા કૉલ સહિત', es: 'incluida la primera llamada' },
  'Max attempts per lead': { hi: 'हर लीड पर अधिकतम प्रयास', gu: 'દરેક લીડ પર વધુમાં વધુ પ્રયાસ', es: 'Máximo de intentos por lead' },
  'when nobody answers': { hi: 'जब कोई जवाब न दे', gu: 'જ્યારે કોઈ જવાબ ન આપે', es: 'cuando nadie contesta' },
  'Retry after': { hi: 'इतनी देर बाद फिर कोशिश', gu: 'આટલા સમય પછી ફરી પ્રયાસ', es: 'Reintentar tras' },
  'Repeat campaign': { hi: 'कैंपेन दोहराएँ', gu: 'ઝુંબેશ પુનરાવર્તન', es: 'Repetir campaña' },
  "Don't repeat": { hi: 'न दोहराएँ', gu: 'પુનરાવર્તન ન કરો', es: 'No repetir' },
  Daily: { hi: 'रोज़', gu: 'દરરોજ', es: 'Diaria' },
  Weekly: { hi: 'साप्ताहिक', gu: 'સાપ્તાહિક', es: 'Semanal' },
  'Monthly (calendar month)': { hi: 'मासिक (कैलेंडर महीना)', gu: 'માસિક (કેલેન્ડર મહિનો)', es: 'Mensual (mes natural)' },
  'After each run finishes, repeat next calendar month on the original start day and time in {zone}. Short months use their last day.': {
    hi: 'हर रन पूरा होने के बाद, अगले कैलेंडर महीने में {zone} में उसी दिन और समय पर दोहराएँ। छोटे महीनों में आख़िरी दिन लिया जाता है।',
    gu: 'દરેક રન પૂરો થયા પછી, આવતા કેલેન્ડર મહિને {zone} માં એ જ દિવસે અને સમયે ફરી ચલાવો. નાના મહિનામાં છેલ્લો દિવસ લેવાય છે.',
    es: 'Al terminar cada ejecución, se repite el mes natural siguiente el mismo día y hora de inicio en {zone}. Los meses cortos usan su último día.'
  },
  'Leave a voicemail when a machine answers': { hi: 'मशीन जवाब दे तो वॉइसमेल छोड़ें', gu: 'મશીન જવાબ આપે તો વોઇસમેઇલ મૂકો', es: 'Dejar un mensaje cuando conteste un contestador' },
  'leave empty and the AI writes one per prospect': { hi: 'खाली छोड़ें, AI हर प्रॉस्पेक्ट के लिए एक लिखेगा', gu: 'ખાલી રાખો, AI દરેક પ્રોસ્પેક્ટ માટે એક લખશે', es: 'déjalo vacío y la IA escribe uno por prospecto' },
  'Voicemail message': { hi: 'वॉइसमेल संदेश', gu: 'વોઇસમેઇલ સંદેશ', es: 'Mensaje de voz' },
  "Left empty, the AI writes the message for each prospect: who is calling, why — summarised from their own posted requirement — and the time of the next automatic attempt. It says it is an AI, speaks the campaign's language, and may only use facts from your profile and FAQs.": {
    hi: 'खाली छोड़ने पर AI हर प्रॉस्पेक्ट के लिए संदेश लिखता है: कौन कॉल कर रहा है, क्यों — उनकी अपनी पोस्ट की गई ज़रूरत के सार से — और अगली स्वचालित कोशिश का समय। यह बताता है कि यह AI है, कैंपेन की भाषा बोलता है, और सिर्फ़ आपकी प्रोफ़ाइल व FAQ के तथ्यों का उपयोग कर सकता है।',
    gu: 'ખાલી રાખો તો AI દરેક પ્રોસ્પેક્ટ માટે સંદેશ લખે છે: કોણ કૉલ કરે છે, શા માટે — તેમની પોતાની પોસ્ટ કરેલી જરૂરિયાતના સારાંશ સાથે — અને આગલા સ્વચાલિત પ્રયાસનો સમય. તે જણાવે છે કે તે AI છે, ઝુંબેશની ભાષા બોલે છે, અને માત્ર તમારી પ્રોફાઇલ અને FAQ ની હકીકતો જ વાપરી શકે છે.',
    es: 'Si lo dejas vacío, la IA escribe el mensaje para cada prospecto: quién llama, por qué —resumido de la necesidad que publicó— y la hora del próximo intento automático. Dice que es una IA, habla el idioma de la campaña y solo puede usar datos de tu perfil y tus preguntas frecuentes.'
  },
  '5 · When someone hangs up': { hi: '5 · जब कोई कॉल काट दे', gu: '5 · જ્યારે કોઈ કૉલ કાપી નાખે', es: '5 · Cuando alguien cuelga' },
  'A prospect who answers and rings off in a few seconds usually did not trust an unexpected automated call. Rather than redial, the platform emails them the context the call never got to, reads their reply, and books a time if they ask for one.': {
    hi: 'जो प्रॉस्पेक्ट जवाब देकर कुछ सेकंड में कॉल काट देता है, वह आमतौर पर अचानक आई स्वचालित कॉल पर भरोसा नहीं करता। दोबारा डायल करने के बजाय प्लेटफ़ॉर्म उसे वह संदर्भ ईमेल करता है जो कॉल में नहीं बताया जा सका, उसका जवाब पढ़ता है, और वह माँगे तो समय बुक करता है।',
    gu: 'જે પ્રોસ્પેક્ટ જવાબ આપીને થોડી સેકન્ડમાં કૉલ કાપી નાખે, તે સામાન્ય રીતે અચાનક આવેલા સ્વચાલિત કૉલ પર ભરોસો નથી કરતો. ફરી ડાયલ કરવાને બદલે પ્લેટફોર્મ તેને એ સંદર્ભ ઇમેઇલ કરે છે જે કૉલમાં કહી શકાયો નહીં, તેનો જવાબ વાંચે છે, અને તે માંગે તો સમય બુક કરે છે.',
    es: 'Un prospecto que contesta y cuelga a los pocos segundos normalmente desconfió de una llamada automática inesperada. En lugar de volver a marcar, la plataforma le envía por correo el contexto que la llamada no llegó a dar, lee su respuesta y reserva una hora si la pide.'
  },
  'Email prospects who hang up on the AI call': { hi: 'AI कॉल काटने वाले प्रॉस्पेक्ट को ईमेल करें', gu: 'AI કૉલ કાપનાર પ્રોસ્પેક્ટને ઇમેઇલ કરો', es: 'Enviar un correo a quien cuelgue la llamada de IA' },
  'answered, then gone without speaking': { hi: 'जवाब दिया, फिर बिना बोले चले गए', gu: 'જવાબ આપ્યો, પછી બોલ્યા વગર જતા રહ્યા', es: 'contestó y se fue sin hablar' },
  'Treat a hangup within': { hi: 'इतने समय में कॉल कटना माना जाए', gu: 'આટલા સમયમાં કૉલ કપાય તો ગણવું', es: 'Considerar un corte en menos de' },
  'gives the call time to settle': { hi: 'कॉल को स्थिर होने का समय देता है', gu: 'કૉલને સ્થિર થવાનો સમય આપે છે', es: 'da tiempo a que la llamada se asiente' },
  'Send the first email after': { hi: 'पहला ईमेल इतनी देर बाद भेजें', gu: 'પહેલો ઇમેઇલ આટલા સમય પછી મોકલો', es: 'Enviar el primer correo tras' },
  'Wait between follow-ups': { hi: 'फ़ॉलो-अप के बीच प्रतीक्षा', gu: 'ફોલો-અપ વચ્ચે રાહ', es: 'Espera entre seguimientos' },
  'after the first email; then it stops': { hi: 'पहले ईमेल के बाद; फिर रुक जाता है', gu: 'પહેલા ઇમેઇલ પછી; પછી બંધ થાય છે', es: 'tras el primer correo; luego se detiene' },
  'Maximum follow-ups': { hi: 'अधिकतम फ़ॉलो-अप', gu: 'વધુમાં વધુ ફોલો-અપ', es: 'Máximo de seguimientos' },
  'Book the callback automatically when a prospect names a time': { hi: 'प्रॉस्पेक्ट समय बताए तो कॉलबैक अपने-आप बुक करें', gu: 'પ્રોસ્પેક્ટ સમય કહે તો કૉલબેક આપમેળે બુક કરો', es: 'Reservar la devolución automáticamente cuando el prospecto indique una hora' },
  'Reply asking for a time when a prospect is interested but does not give one': {
    hi: 'प्रॉस्पेक्ट रुचि दिखाए पर समय न बताए तो समय पूछते हुए जवाब दें',
    gu: 'પ્રોસ્પેક્ટ રસ બતાવે પણ સમય ન કહે તો સમય પૂછતો જવાબ આપો',
    es: 'Responder pidiendo una hora cuando el prospecto muestre interés pero no la indique'
  },
  'Keep callbacks inside the calling window above': { hi: 'कॉलबैक ऊपर दिए कॉल-समय के भीतर ही रखें', gu: 'કૉલબેક ઉપરના કૉલ-સમયની અંદર જ રાખો', es: 'Mantener las devoluciones dentro del horario de arriba' },
  'Say the requirement was publicly posted': { hi: 'बताएँ कि ज़रूरत सार्वजनिक रूप से पोस्ट की गई थी', gu: 'જણાવો કે જરૂરિયાત જાહેરમાં પોસ્ટ કરાઈ હતી', es: 'Indicar que la necesidad se publicó abiertamente' },
  'Hold AI replies for my approval before they send': { hi: 'AI के जवाब भेजने से पहले मेरी मंज़ूरी के लिए रोकें', gu: 'AI ના જવાબ મોકલતા પહેલાં મારી મંજૂરી માટે રોકો', es: 'Retener las respuestas de la IA hasta que yo las apruebe' },
  'A prospect who declines, asks to be removed, or whose address bounces is never emailed again, and the lead comes back to you with the reason.': {
    hi: 'जो प्रॉस्पेक्ट मना करे, हटाने को कहे, या जिसका पता बाउंस हो, उसे फिर कभी ईमेल नहीं भेजा जाता, और लीड वजह के साथ आपके पास लौट आती है।',
    gu: 'જે પ્રોસ્પેક્ટ ના પાડે, દૂર કરવા કહે, અથવા જેનું સરનામું બાઉન્સ થાય, તેને ફરી ક્યારેય ઇમેઇલ મોકલાતો નથી, અને લીડ કારણ સાથે તમારી પાસે પાછી આવે છે.',
    es: 'A quien rechace, pida que lo quiten o cuya dirección rebote nunca se le vuelve a escribir, y el lead vuelve a ti con el motivo.'
  },
  'Save as draft': { hi: 'ड्राफ़्ट के रूप में सहेजें', gu: 'ડ્રાફ્ટ તરીકે સાચવો', es: 'Guardar como borrador' },
  'Schedule campaign': { hi: 'कैंपेन शेड्यूल करें', gu: 'ઝુંબેશ શેડ્યૂલ કરો', es: 'Programar campaña' },
  'Launch campaign': { hi: 'कैंपेन शुरू करें', gu: 'ઝુંબેશ શરૂ કરો', es: 'Lanzar campaña' }
};
