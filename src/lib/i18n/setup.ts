import type { Translation } from '../i18n-text';

// Onboarding, the business profile editor, validation, the first opportunities,
// persona labels and plans.
export const TEXT_SETUP: Record<string, Translation> = {
  // ── First opportunities (OpportunityPreview) ──
  'You set up your profile without AI analysis, so there is nothing to search for yet. Continue to choose your plan; you can add services later under Settings to start discovering.': {
    hi: 'आपने AI विश्लेषण के बिना प्रोफ़ाइल बनाई है, इसलिए अभी खोजने को कुछ नहीं है। प्लान चुनने के लिए आगे बढ़ें; खोज शुरू करने के लिए बाद में सेटिंग्स में सेवाएँ जोड़ सकते हैं।',
    gu: 'તમે AI વિશ્લેષણ વગર પ્રોફાઇલ બનાવી છે, તેથી હજી શોધવા માટે કંઈ નથી. પ્લાન પસંદ કરવા આગળ વધો; શોધ શરૂ કરવા પછીથી સેટિંગ્સમાં સેવાઓ ઉમેરી શકો છો.',
    es: 'Configuraste tu perfil sin análisis de IA, así que aún no hay nada que buscar. Continúa para elegir tu plan; puedes añadir servicios más tarde en Configuración para empezar a descubrir.'
  },
  'Where your clients post': { hi: 'आपके क्लाइंट कहाँ पोस्ट करते हैं', gu: 'તમારા ક્લાયન્ટ ક્યાં પોસ્ટ કરે છે', es: 'Dónde publican tus clientes' },
  'Where your buyers post': { hi: 'आपके खरीदार कहाँ पोस्ट करते हैं', gu: 'તમારા ખરીદદારો ક્યાં પોસ્ટ કરે છે', es: 'Dónde publican tus compradores' },
  'Working out where your buyers post…': { hi: 'पता लगा रहे हैं कि आपके खरीदार कहाँ पोस्ट करते हैं…', gu: 'તમારા ખરીદદારો ક્યાં પોસ્ટ કરે છે તે શોધી રહ્યા છીએ…', es: 'Averiguando dónde publican tus compradores…' },
  'Searching: {list}': { hi: 'खोज रहे हैं: {list}', gu: 'શોધી રહ્યા છીએ: {list}', es: 'Buscando en: {list}' },
  '{n} posts': { hi: '{n} पोस्ट', gu: '{n} પોસ્ટ', es: '{n} publicaciones' },
  'Discovery running': { hi: 'खोज चल रही है', gu: 'શોધ ચાલુ છે', es: 'Descubrimiento en curso' },
  'Searching public sources…': { hi: 'सार्वजनिक स्रोत खोज रहे हैं…', gu: 'જાહેર સ્રોતો શોધી રહ્યા છીએ…', es: 'Buscando en fuentes públicas…' },
  'Qualifying posts with AI…': { hi: 'AI से पोस्ट परख रहे हैं…', gu: 'AI થી પોસ્ટ ચકાસી રહ્યા છીએ…', es: 'Calificando publicaciones con IA…' },
  'Scoring and saving your new leads…': { hi: 'आपकी नई लीड को स्कोर करके सेव कर रहे हैं…', gu: 'તમારી નવી લીડને સ્કોર કરીને સેવ કરી રહ્યા છીએ…', es: 'Puntuando y guardando tus nuevos leads…' },
  'Searching public sources and qualifying posts with AI…': { hi: 'सार्वजनिक स्रोत खोज रहे हैं और AI से पोस्ट परख रहे हैं…', gu: 'જાહેર સ્રોતો શોધી રહ્યા છીએ અને AI થી પોસ્ટ ચકાસી રહ્યા છીએ…', es: 'Buscando en fuentes públicas y calificando publicaciones con IA…' },
  '{n} opportunities found': { hi: '{n} अवसर मिले', gu: '{n} તકો મળી', es: '{n} oportunidades encontradas' },
  'Discovery failed': { hi: 'खोज विफल रही', gu: 'શોધ નિષ્ફળ ગઈ', es: 'El descubrimiento falló' },
  '{scanned} posts scanned · {relevant} relevant': { hi: '{scanned} पोस्ट जाँची · {relevant} प्रासंगिक', gu: '{scanned} પોસ્ટ તપાસી · {relevant} સંબંધિત', es: '{scanned} publicaciones revisadas · {relevant} relevantes' },
  'this usually takes one to two minutes': { hi: 'इसमें आमतौर पर एक-दो मिनट लगते हैं', gu: 'સામાન્ય રીતે એક-બે મિનિટ લાગે છે', es: 'suele tardar uno o dos minutos' },
  'Try again': { hi: 'फिर कोशिश करें', gu: 'ફરી પ્રયાસ કરો', es: 'Reintentar' },
  'Open the original post': { hi: 'मूल पोस्ट खोलें', gu: 'મૂળ પોસ્ટ ખોલો', es: 'Abrir la publicación original' },
  'No matching posts from the last 30 days in these sources right now. Continuous discovery keeps looking and notifies you when one appears.': {
    hi: 'इन स्रोतों में पिछले 30 दिनों की कोई मेल खाती पोस्ट अभी नहीं है। निरंतर खोज जारी रहती है और कोई मिलते ही आपको सूचित करती है।',
    gu: 'આ સ્રોતોમાં છેલ્લા 30 દિવસની કોઈ મેળ ખાતી પોસ્ટ હમણાં નથી. સતત શોધ ચાલુ રહે છે અને કોઈ મળે કે તરત તમને જણાવે છે.',
    es: 'Ahora mismo no hay publicaciones de los últimos 30 días que encajen en estas fuentes. El descubrimiento continuo sigue buscando y te avisa cuando aparezca alguna.'
  },
  'Showing the best {n} of {total}. All of them are in your workspace.': {
    hi: '{total} में से सबसे अच्छे {n} दिखा रहे हैं। सभी आपके वर्कस्पेस में हैं।',
    gu: '{total} માંથી શ્રેષ્ઠ {n} બતાવીએ છીએ. બધી તમારા વર્કસ્પેસમાં છે.',
    es: 'Mostrando las {n} mejores de {total}. Todas están en tu espacio de trabajo.'
  },

  // ── Business profile editor ──
  'Target industries': { hi: 'लक्षित उद्योग', gu: 'લક્ષ્ય ઉદ્યોગો', es: 'Sectores objetivo' },
  'who buys from you': { hi: 'आपसे कौन खरीदता है', gu: 'તમારી પાસેથી કોણ ખરીદે છે', es: 'quién te compra' },
  'Company sizes': { hi: 'कंपनी का आकार', gu: 'કંપનીનું કદ', es: 'Tamaños de empresa' },
  'Target locations': { hi: 'लक्षित स्थान', gu: 'લક્ષ્ય સ્થાનો', es: 'Ubicaciones objetivo' },
  'countries, regions or "Global"': { hi: 'देश, क्षेत्र या "Global"', gu: 'દેશો, પ્રદેશો અથવા "Global"', es: 'países, regiones o "Global"' },
  'Buyer job titles': { hi: 'खरीदारों के पद', gu: 'ખરીદદારોના હોદ્દા', es: 'Cargos de los compradores' },
  'decision makers': { hi: 'फ़ैसला लेने वाले', gu: 'નિર્ણય લેનારા', es: 'quienes deciden' },
  'Buying keywords': { hi: 'खरीद से जुड़े शब्द', gu: 'ખરીદીના કીવર્ડ', es: 'Palabras clave de compra' },
  'terms buyers use': { hi: 'खरीदार जो शब्द इस्तेमाल करते हैं', gu: 'ખરીદદારો જે શબ્દો વાપરે છે', es: 'términos que usan los compradores' },
  'Excluded industries': { hi: 'बाहर रखे उद्योग', gu: 'બાકાત ઉદ્યોગો', es: 'Sectores excluidos' },
  'never target': { hi: 'कभी लक्ष्य न करें', gu: 'ક્યારેય લક્ષ્ય ન કરો', es: 'nunca como objetivo' },
  'Client industries': { hi: 'क्लाइंट के उद्योग', gu: 'ક્લાયન્ટના ઉદ્યોગો', es: 'Sectores de los clientes' },
  'who hires you': { hi: 'आपको कौन काम देता है', gu: 'તમને કોણ કામ આપે છે', es: 'quién te contrata' },
  'Client sizes': { hi: 'क्लाइंट का आकार', gu: 'ક્લાયન્ટનું કદ', es: 'Tamaño de los clientes' },
  'e.g. startups, 1-10, individuals': { hi: 'जैसे स्टार्टअप, 1-10, व्यक्ति', gu: 'દા.ત. સ્ટાર્ટઅપ, 1-10, વ્યક્તિઓ', es: 'p. ej. startups, 1-10, particulares' },
  'Where you work': { hi: 'आप कहाँ काम करते हैं', gu: 'તમે ક્યાં કામ કરો છો', es: 'Dónde trabajas' },
  'countries, "Remote" or "Global"': { hi: 'देश, "Remote" या "Global"', gu: 'દેશો, "Remote" અથવા "Global"', es: 'países, "Remote" o "Global"' },
  'Who hires you': { hi: 'आपको कौन काम देता है', gu: 'તમને કોણ કામ આપે છે', es: 'Quién te contrata' },
  'founder, CTO, hiring manager': { hi: 'संस्थापक, CTO, हायरिंग मैनेजर', gu: 'સ્થાપક, CTO, હાયરિંગ મેનેજર', es: 'fundador, CTO, responsable de contratación' },
  'Keywords clients use': { hi: 'क्लाइंट जो शब्द इस्तेमाल करते हैं', gu: 'ક્લાયન્ટ જે કીવર્ડ વાપરે છે', es: 'Palabras que usan los clientes' },
  'terms in project posts': { hi: 'प्रोजेक्ट पोस्ट के शब्द', gu: 'પ્રોજેક્ટ પોસ્ટના શબ્દો', es: 'términos de las ofertas de proyectos' },
  'Your profile': { hi: 'आपकी प्रोफ़ाइल', gu: 'તમારી પ્રોફાઇલ', es: 'Tu perfil' },
  'Name or brand': { hi: 'नाम या ब्रांड', gu: 'નામ અથવા બ્રાન્ડ', es: 'Nombre o marca' },
  Website: { hi: 'वेबसाइट', gu: 'વેબસાઇટ', es: 'Sitio web' },
  'Field / specialism': { hi: 'क्षेत्र / विशेषज्ञता', gu: 'ક્ષેત્ર / નિષ્ણાતતા', es: 'Campo / especialidad' },
  Industry: { hi: 'उद्योग', gu: 'ઉદ્યોગ', es: 'Sector' },
  Location: { hi: 'स्थान', gu: 'સ્થાન', es: 'Ubicación' },
  'What you do': { hi: 'आप क्या करते हैं', gu: 'તમે શું કરો છો', es: 'Qué haces' },
  'the AI agent uses these on calls': { hi: 'AI एजेंट कॉल पर इन्हें इस्तेमाल करता है', gu: 'AI એજન્ટ કૉલ પર આ વાપરે છે', es: 'el agente de IA los usa en las llamadas' },
  'Value propositions': { hi: 'मूल्य प्रस्ताव', gu: 'મૂલ્ય પ્રસ્તાવ', es: 'Propuestas de valor' },
  'Type and press Enter': { hi: 'लिखें और Enter दबाएँ', gu: 'લખો અને Enter દબાવો', es: 'Escribe y pulsa Enter' },
  'Skills & services': { hi: 'कौशल और सेवाएँ', gu: 'કૌશલ્યો અને સેવાઓ', es: 'Habilidades y servicios' },
  'Products & services': { hi: 'उत्पाद और सेवाएँ', gu: 'ઉત્પાદનો અને સેવાઓ', es: 'Productos y servicios' },
  'No services yet — add what you sell.': { hi: 'अभी कोई सेवा नहीं — जो आप बेचते हैं वह जोड़ें।', gu: 'હજી કોઈ સેવા નથી — તમે જે વેચો છો તે ઉમેરો.', es: 'Aún no hay servicios: añade lo que vendes.' },
  'Service name': { hi: 'सेवा का नाम', gu: 'સેવાનું નામ', es: 'Nombre del servicio' },
  'Remove service': { hi: 'सेवा हटाएँ', gu: 'સેવા કાઢો', es: 'Quitar servicio' },
  'Short description': { hi: 'छोटा विवरण', gu: 'ટૂંકું વર્ણન', es: 'Descripción breve' },
  'Skills and titles clients search for': { hi: 'क्लाइंट जिन कौशलों और पदों को खोजते हैं', gu: 'ક્લાયન્ટ જે કૌશલ્યો અને હોદ્દા શોધે છે', es: 'Habilidades y cargos que buscan los clientes' },
  'Keywords buyers use': { hi: 'खरीदार जो शब्द इस्तेमाल करते हैं', gu: 'ખરીદદારો જે કીવર્ડ વાપરે છે', es: 'Palabras que usan los compradores' },
  'Ideal client': { hi: 'आदर्श क्लाइंट', gu: 'આદર્શ ક્લાયન્ટ', es: 'Cliente ideal' },
  'Ideal customer profile': { hi: 'आदर्श ग्राहक प्रोफ़ाइल', gu: 'આદર્શ ગ્રાહક પ્રોફાઇલ', es: 'Perfil de cliente ideal' },
  'how the AI searches public sources': { hi: 'AI सार्वजनिक स्रोतों में कैसे खोजता है', gu: 'AI જાહેર સ્રોતોમાં કેવી રીતે શોધે છે', es: 'cómo busca la IA en fuentes públicas' },
  'Discovery search phrases': { hi: 'खोज वाक्यांश', gu: 'શોધ વાક્યો', es: 'Frases de búsqueda' },
  'e.g. "need a freelance React developer"': { hi: 'जैसे "need a freelance React developer"', gu: 'દા.ત. "need a freelance React developer"', es: 'p. ej. "need a freelance React developer"' },
  'e.g. "looking for SharePoint partner"': { hi: 'जैसे "looking for SharePoint partner"', gu: 'દા.ત. "looking for SharePoint partner"', es: 'p. ej. "looking for SharePoint partner"' },
  'FAQs for the AI voice agent': { hi: 'AI वॉइस एजेंट के लिए FAQ', gu: 'AI વોઇસ એજન્ટ માટે FAQ', es: 'Preguntas frecuentes para el agente de voz' },
  'The agent only states facts from these answers — review them carefully.': {
    hi: 'एजेंट सिर्फ़ इन्हीं जवाबों के तथ्य बताता है — इन्हें ध्यान से जाँचें।',
    gu: 'એજન્ટ માત્ર આ જવાબોની હકીકતો જ કહે છે — તેમને ધ્યાનથી તપાસો.',
    es: 'El agente solo afirma lo que dicen estas respuestas: revísalas con cuidado.'
  },
  Question: { hi: 'सवाल', gu: 'પ્રશ્ન', es: 'Pregunta' },
  'Remove FAQ': { hi: 'FAQ हटाएँ', gu: 'FAQ કાઢો', es: 'Quitar pregunta frecuente' },
  Answer: { hi: 'जवाब', gu: 'જવાબ', es: 'Respuesta' },

  // ── Validation card ──
  'Approved for AI selling': { hi: 'AI बिक्री के लिए मंज़ूर', gu: 'AI વેચાણ માટે મંજૂર', es: 'Aprobado para venta con IA' },
  'Not approved for AI calling': { hi: 'AI कॉलिंग के लिए मंज़ूर नहीं', gu: 'AI કૉલિંગ માટે મંજૂર નથી', es: 'No aprobado para llamadas de IA' },
  'Waiting for administrator review': { hi: 'एडमिन की समीक्षा का इंतज़ार', gu: 'એડમિનની સમીક્ષાની રાહ', es: 'Pendiente de revisión del administrador' },
  'Not validated yet': { hi: 'अभी सत्यापित नहीं', gu: 'હજી ચકાસાયું નથી', es: 'Aún sin validar' },
  'AI confidence {n}%': { hi: 'AI विश्वास {n}%', gu: 'AI વિશ્વાસ {n}%', es: 'Confianza de la IA {n}%' },
  'You can discover and import leads now. AI calling unlocks once an administrator approves.': {
    hi: 'आप अभी लीड खोज और आयात कर सकते हैं। एडमिन की मंज़ूरी के बाद AI कॉलिंग खुल जाएगी।',
    gu: 'તમે હમણાં લીડ શોધી અને આયાત કરી શકો છો. એડમિન મંજૂરી આપે પછી AI કૉલિંગ ખુલશે.',
    es: 'Ya puedes descubrir e importar leads. Las llamadas de IA se habilitan cuando un administrador lo apruebe.'
  },
  'Request manual review': { hi: 'मैन्युअल समीक्षा का अनुरोध करें', gu: 'મેન્યુઅલ સમીક્ષાની વિનંતી કરો', es: 'Solicitar revisión manual' },
  'Reviewed by {name}': { hi: '{name} द्वारा समीक्षा', gu: '{name} દ્વારા સમીક્ષા', es: 'Revisado por {name}' },

  // ── Persona labels (lib/persona.ts) ──
  Tender: { hi: 'टेंडर', gu: 'ટેન્ડર', es: 'Licitación' },
  'Freelance project': { hi: 'फ़्रीलांस प्रोजेक्ट', gu: 'ફ્રીલાન્સ પ્રોજેક્ટ', es: 'Proyecto freelance' },
  'Job / contract role': { hi: 'नौकरी / अनुबंध भूमिका', gu: 'નોકરી / કરાર ભૂમિકા', es: 'Empleo / puesto por contrato' },
  'Public post': { hi: 'सार्वजनिक पोस्ट', gu: 'જાહેર પોસ્ટ', es: 'Publicación pública' },
  'Available now': { hi: 'अभी उपलब्ध', gu: 'હમણાં ઉપલબ્ધ', es: 'Disponible ahora' },
  'Open to offers': { hi: 'ऑफ़र के लिए खुले', gu: 'ઓફર માટે ખુલ્લા', es: 'Abierto a ofertas' },
  'Not looking': { hi: 'नहीं खोज रहे', gu: 'શોધતા નથી', es: 'Sin buscar' },
  'Full-time': { hi: 'पूर्णकालिक', gu: 'પૂર્ણ-સમય', es: 'Jornada completa' },
  'Part-time': { hi: 'अंशकालिक', gu: 'અંશ-સમય', es: 'Media jornada' },
  Contract: { hi: 'अनुबंध', gu: 'કરાર', es: 'Contrato' },
  Freelance: { hi: 'फ़्रीलांस', gu: 'ફ્રીલાન્સ', es: 'Freelance' },
  New: { hi: 'नया', gu: 'નવું', es: 'Nuevo' },
  'Agent spoke': { hi: 'एजेंट ने बात की', gu: 'એજન્ટે વાત કરી', es: 'El agente habló' },
  'Meeting proposed': { hi: 'मीटिंग प्रस्तावित', gu: 'મીટિંગ પ્રસ્તાવિત', es: 'Reunión propuesta' },
  'Meeting confirmed': { hi: 'मीटिंग पक्की', gu: 'મીટિંગ પાકી', es: 'Reunión confirmada' },
  Declined: { hi: 'अस्वीकार', gu: 'નામંજૂર', es: 'Rechazada' },
  Closed: { hi: 'बंद', gu: 'બંધ', es: 'Cerrada' },

  // ── Onboarding ──
  'Reading your website and documents…': { hi: 'आपकी वेबसाइट और दस्तावेज़ पढ़ रहे हैं…', gu: 'તમારી વેબસાઇટ અને દસ્તાવેજો વાંચી રહ્યા છીએ…', es: 'Leyendo tu sitio web y documentos…' },
  'Identifying your products and services…': { hi: 'आपके उत्पाद और सेवाएँ पहचान रहे हैं…', gu: 'તમારા ઉત્પાદનો અને સેવાઓ ઓળખી રહ્યા છીએ…', es: 'Identificando tus productos y servicios…' },
  'Defining your ideal customer profile…': { hi: 'आपकी आदर्श ग्राहक प्रोफ़ाइल तय कर रहे हैं…', gu: 'તમારી આદર્શ ગ્રાહક પ્રોફાઇલ નક્કી કરી રહ્યા છીએ…', es: 'Definiendo tu perfil de cliente ideal…' },
  'Writing search phrases buyers use…': { hi: 'खरीदार जो वाक्यांश खोजते हैं, वे लिख रहे हैं…', gu: 'ખરીદદારો જે વાક્યો શોધે છે તે લખી રહ્યા છીએ…', es: 'Escribiendo las frases de búsqueda de los compradores…' },
  'Preparing call FAQs and validating your offering…': { hi: 'कॉल के FAQ तैयार कर रहे हैं और आपकी ऑफ़रिंग सत्यापित कर रहे हैं…', gu: 'કૉલ માટે FAQ તૈયાર કરી રહ્યા છીએ અને તમારી ઓફરિંગ ચકાસી રહ્યા છીએ…', es: 'Preparando las preguntas frecuentes y validando tu oferta…' },
  'Reading your profile, CV and portfolio…': { hi: 'आपकी प्रोफ़ाइल, CV और पोर्टफ़ोलियो पढ़ रहे हैं…', gu: 'તમારી પ્રોફાઇલ, CV અને પોર્ટફોલિયો વાંચી રહ્યા છીએ…', es: 'Leyendo tu perfil, CV y portafolio…' },
  'Identifying your skills and services…': { hi: 'आपके कौशल और सेवाएँ पहचान रहे हैं…', gu: 'તમારા કૌશલ્યો અને સેવાઓ ઓળખી રહ્યા છીએ…', es: 'Identificando tus habilidades y servicios…' },
  'Working out who hires people like you…': { hi: 'पता लगा रहे हैं कि आप जैसे लोगों को कौन काम देता है…', gu: 'તમારા જેવા લોકોને કોણ કામ આપે છે તે શોધી રહ્યા છીએ…', es: 'Averiguando quién contrata a personas como tú…' },
  'Writing search phrases clients use…': { hi: 'क्लाइंट जो वाक्यांश खोजते हैं, वे लिख रहे हैं…', gu: 'ક્લાયન્ટ જે વાક્યો શોધે છે તે લખી રહ્યા છીએ…', es: 'Escribiendo las frases de búsqueda de los clientes…' },
  'Preparing FAQs and validating your offering…': { hi: 'FAQ तैयार कर रहे हैं और आपकी ऑफ़रिंग सत्यापित कर रहे हैं…', gu: 'FAQ તૈયાર કરી રહ્યા છીએ અને તમારી ઓફરિંગ ચકાસી રહ્યા છીએ…', es: 'Preparando preguntas frecuentes y validando tu oferta…' },
  "Some pages couldn't be read: {pages}": { hi: 'कुछ पेज पढ़े नहीं जा सके: {pages}', gu: 'કેટલાક પેજ વાંચી શકાયા નહીં: {pages}', es: 'No se pudieron leer algunas páginas: {pages}' },
  'Your business': { hi: 'आपका बिज़नेस', gu: 'તમારો બિઝનેસ', es: 'Tu empresa' },
  Review: { hi: 'समीक्षा', gu: 'સમીક્ષા', es: 'Revisión' },
  Opportunities: { hi: 'अवसर', gu: 'તકો', es: 'Oportunidades' },
  'Teach the AI about your work': { hi: 'AI को अपने काम के बारे में बताएँ', gu: 'AI ને તમારા કામ વિશે જણાવો', es: 'Explícale a la IA tu trabajo' },
  'Teach the AI about your business': { hi: 'AI को अपने बिज़नेस के बारे में बताएँ', gu: 'AI ને તમારા બિઝનેસ વિશે જણાવો', es: 'Explícale a la IA tu empresa' },
  'Share your portfolio or personal website, a short description of what you do, or your CV. The AI works out your skills, who hires people like you, and where clients post projects, contracts and roles.': {
    hi: 'अपना पोर्टफ़ोलियो या निजी वेबसाइट, अपने काम का छोटा विवरण, या अपना CV साझा करें। AI आपके कौशल, आप जैसे लोगों को काम देने वालों, और क्लाइंट कहाँ प्रोजेक्ट, अनुबंध और भूमिकाएँ पोस्ट करते हैं — यह सब समझ लेता है।',
    gu: 'તમારો પોર્ટફોલિયો અથવા અંગત વેબસાઇટ, તમારા કામનું ટૂંકું વર્ણન, અથવા તમારો CV શેર કરો. AI તમારા કૌશલ્યો, તમારા જેવા લોકોને કોણ કામ આપે છે, અને ક્લાયન્ટ ક્યાં પ્રોજેક્ટ, કરાર અને ભૂમિકાઓ પોસ્ટ કરે છે તે સમજી લે છે.',
    es: 'Comparte tu portafolio o web personal, una breve descripción de lo que haces o tu CV. La IA deduce tus habilidades, quién contrata a personas como tú y dónde publican los clientes proyectos, contratos y puestos.'
  },
  'Share your website, a short description, or documents (brochures, service decks, price lists). The AI works out what you sell, who buys it and where they post their requirements.': {
    hi: 'अपनी वेबसाइट, छोटा विवरण, या दस्तावेज़ (ब्रोशर, सर्विस डेक, मूल्य सूची) साझा करें। AI समझ लेता है कि आप क्या बेचते हैं, कौन खरीदता है और वे अपनी ज़रूरतें कहाँ पोस्ट करते हैं।',
    gu: 'તમારી વેબસાઇટ, ટૂંકું વર્ણન, અથવા દસ્તાવેજો (બ્રોશર, સર્વિસ ડેક, ભાવ યાદી) શેર કરો. AI સમજી લે છે કે તમે શું વેચો છો, કોણ ખરીદે છે અને તેઓ પોતાની જરૂરિયાતો ક્યાં પોસ્ટ કરે છે.',
    es: 'Comparte tu sitio web, una breve descripción o documentos (folletos, presentaciones de servicios, listas de precios). La IA deduce qué vendes, quién lo compra y dónde publica sus necesidades.'
  },
  'Portfolio or personal website': { hi: 'पोर्टफ़ोलियो या निजी वेबसाइट', gu: 'પોર્ટફોલિયો અથવા અંગત વેબસાઇટ', es: 'Portafolio o web personal' },
  'Company website': { hi: 'कंपनी वेबसाइट', gu: 'કંપનીની વેબસાઇટ', es: 'Sitio web de la empresa' },
  'optional if you give a website': { hi: 'वेबसाइट दी हो तो वैकल्पिक', gu: 'વેબસાઇટ આપી હોય તો વૈકલ્પિક', es: 'opcional si das un sitio web' },
  'Describe your skills and services': { hi: 'अपने कौशल और सेवाओं का वर्णन करें', gu: 'તમારા કૌશલ્યો અને સેવાઓનું વર્ણન કરો', es: 'Describe tus habilidades y servicios' },
  'Describe your products / services': { hi: 'अपने उत्पाद / सेवाओं का वर्णन करें', gu: 'તમારા ઉત્પાદનો / સેવાઓનું વર્ણન કરો', es: 'Describe tus productos / servicios' },
  "e.g. Freelance Power BI and SQL developer with 6 years' experience. I build dashboards and data models for startups and SMEs, remote, 20 hours a week. You can paste your LinkedIn About and Experience sections here.": {
    hi: 'जैसे 6 साल के अनुभव वाला फ़्रीलांस Power BI और SQL डेवलपर। मैं स्टार्टअप और छोटे-मझोले व्यवसायों के लिए डैशबोर्ड और डेटा मॉडल बनाता हूँ, रिमोट, हफ़्ते में 20 घंटे। आप यहाँ अपने LinkedIn के About और Experience हिस्से चिपका सकते हैं।',
    gu: 'દા.ત. 6 વર્ષના અનુભવ સાથે ફ્રીલાન્સ Power BI અને SQL ડેવલપર. હું સ્ટાર્ટઅપ અને નાના-મધ્યમ વ્યવસાયો માટે ડેશબોર્ડ અને ડેટા મોડલ બનાવું છું, રિમોટ, અઠવાડિયે 20 કલાક. તમે અહીં તમારા LinkedIn ના About અને Experience વિભાગ ચોંટાડી શકો છો.',
    es: 'p. ej. Desarrollador freelance de Power BI y SQL con 6 años de experiencia. Creo paneles y modelos de datos para startups y pymes, en remoto, 20 horas a la semana. Puedes pegar aquí las secciones Acerca de y Experiencia de LinkedIn.'
  },
  'e.g. We are an IT company specialising in Microsoft 365 and SharePoint: migrations, intranets, Power Automate workflows, for mid-size companies in India and the UK.': {
    hi: 'जैसे हम Microsoft 365 और SharePoint में विशेषज्ञ IT कंपनी हैं: माइग्रेशन, इंट्रानेट, Power Automate वर्कफ़्लो — भारत और यूके की मझोली कंपनियों के लिए।',
    gu: 'દા.ત. અમે Microsoft 365 અને SharePoint માં નિષ્ણાત IT કંપની છીએ: માઇગ્રેશન, ઇન્ટ્રાનેટ, Power Automate વર્કફ્લો — ભારત અને યુકેની મધ્યમ કદની કંપનીઓ માટે.',
    es: 'p. ej. Somos una empresa de TI especializada en Microsoft 365 y SharePoint: migraciones, intranets y flujos de Power Automate para empresas medianas de India y Reino Unido.'
  },
  'PDF, DOCX, TXT, CSV, XLSX · up to 5 files, 10 MB each': { hi: 'PDF, DOCX, TXT, CSV, XLSX · अधिकतम 5 फ़ाइलें, हर एक 10 MB', gu: 'PDF, DOCX, TXT, CSV, XLSX · વધુમાં વધુ 5 ફાઇલ, દરેક 10 MB', es: 'PDF, DOCX, TXT, CSV, XLSX · hasta 5 archivos de 10 MB cada uno' },
  'CV, portfolio or service sheet': { hi: 'CV, पोर्टफ़ोलियो या सेवा-पत्र', gu: 'CV, પોર્ટફોલિયો અથવા સેવા-પત્રક', es: 'CV, portafolio o ficha de servicios' },
  'Business documents': { hi: 'व्यावसायिक दस्तावेज़', gu: 'વ્યવસાયિક દસ્તાવેજો', es: 'Documentos de la empresa' },
  'Choose files': { hi: 'फ़ाइलें चुनें', gu: 'ફાઇલો પસંદ કરો', es: 'Elegir archivos' },
  'Remove {name}': { hi: '{name} हटाएँ', gu: '{name} કાઢો', es: 'Quitar {name}' },
  'This usually takes 20–40 seconds.': { hi: 'इसमें आमतौर पर 20–40 सेकंड लगते हैं।', gu: 'સામાન્ય રીતે 20–40 સેકન્ડ લાગે છે.', es: 'Suele tardar entre 20 y 40 segundos.' },
  'Back to review': { hi: 'समीक्षा पर लौटें', gu: 'સમીક્ષા પર પાછા જાઓ', es: 'Volver a la revisión' },
  'Continue without AI': { hi: 'AI के बिना आगे बढ़ें', gu: 'AI વગર આગળ વધો', es: 'Continuar sin IA' },
  'Analyze my profile': { hi: 'मेरी प्रोफ़ाइल का विश्लेषण करें', gu: 'મારી પ્રોફાઇલનું વિશ્લેષણ કરો', es: 'Analizar mi perfil' },
  'Analyze my business': { hi: 'मेरे बिज़नेस का विश्लेषण करें', gu: 'મારા બિઝનેસનું વિશ્લેષણ કરો', es: 'Analizar mi empresa' },
  'Bringing your own list for AI calling? Write what you sell above and choose {button}. Your description is saved as you wrote it, and an administrator reviews the offering before calling is enabled.': {
    hi: 'AI कॉलिंग के लिए अपनी सूची ला रहे हैं? ऊपर लिखें कि आप क्या बेचते हैं और {button} चुनें। आपका विवरण जैसा लिखा वैसा ही सहेजा जाता है, और कॉलिंग चालू होने से पहले एडमिन ऑफ़रिंग की समीक्षा करता है।',
    gu: 'AI કૉલિંગ માટે તમારી પોતાની યાદી લાવો છો? ઉપર લખો કે તમે શું વેચો છો અને {button} પસંદ કરો. તમારું વર્ણન જેમ લખ્યું તેમ જ સચવાય છે, અને કૉલિંગ ચાલુ થાય તે પહેલાં એડમિન ઓફરિંગની સમીક્ષા કરે છે.',
    es: '¿Traes tu propia lista para las llamadas de IA? Escribe arriba qué vendes y elige {button}. Tu descripción se guarda tal cual, y un administrador revisa la oferta antes de habilitar las llamadas.'
  },
  "Here's what the AI understood": { hi: 'AI ने यह समझा', gu: 'AI એ આ સમજ્યું', es: 'Esto es lo que entendió la IA' },
  "Correct anything that's off — this drives lead discovery, scoring and every AI call.": {
    hi: 'जो गलत हो उसे ठीक करें — इसी से लीड खोज, स्कोरिंग और हर AI कॉल चलती है।',
    gu: 'જે ખોટું હોય તે સુધારો — આના આધારે જ લીડ શોધ, સ્કોરિંગ અને દરેક AI કૉલ ચાલે છે.',
    es: 'Corrige lo que no esté bien: esto guía el descubrimiento de leads, la puntuación y cada llamada de IA.'
  },
  'Read from:': { hi: 'इनसे पढ़ा:', gu: 'આમાંથી વાંચ્યું:', es: 'Leído de:' },
  'Save & continue': { hi: 'सहेजें और आगे बढ़ें', gu: 'સાચવો અને આગળ વધો', es: 'Guardar y continuar' },
  'Opportunities for you, right now': { hi: 'अभी आपके लिए अवसर', gu: 'હમણાં તમારા માટે તકો', es: 'Oportunidades para ti ahora mismo' },
  'Opportunities for your business, right now': { hi: 'अभी आपके बिज़नेस के लिए अवसर', gu: 'હમણાં તમારા બિઝનેસ માટે તકો', es: 'Oportunidades para tu empresa ahora mismo' },
  'The AI worked out where clients who need your skills post, and is searching there now. These are real, public posts, each linked to the original.': {
    hi: 'AI ने पता लगाया कि आपके कौशल की ज़रूरत वाले क्लाइंट कहाँ पोस्ट करते हैं, और अभी वहीं खोज रहा है। ये असली, सार्वजनिक पोस्ट हैं, हर एक मूल से जुड़ी।',
    gu: 'AI એ શોધ્યું કે તમારા કૌશલ્યની જરૂરવાળા ક્લાયન્ટ ક્યાં પોસ્ટ કરે છે, અને હમણાં ત્યાં જ શોધે છે. આ સાચી, જાહેર પોસ્ટ છે, દરેક મૂળ સાથે જોડાયેલી.',
    es: 'La IA averiguó dónde publican los clientes que necesitan tus habilidades y está buscando ahí ahora. Son publicaciones reales y públicas, cada una enlazada a la original.'
  },
  'The AI worked out where buyers of what you sell post their requirements, and is searching there now. These are real, public posts, each linked to the original.': {
    hi: 'AI ने पता लगाया कि आपके उत्पाद के खरीदार अपनी ज़रूरतें कहाँ पोस्ट करते हैं, और अभी वहीं खोज रहा है। ये असली, सार्वजनिक पोस्ट हैं, हर एक मूल से जुड़ी।',
    gu: 'AI એ શોધ્યું કે તમે જે વેચો છો તેના ખરીદદારો પોતાની જરૂરિયાતો ક્યાં પોસ્ટ કરે છે, અને હમણાં ત્યાં જ શોધે છે. આ સાચી, જાહેર પોસ્ટ છે, દરેક મૂળ સાથે જોડાયેલી.',
    es: 'La IA averiguó dónde publican sus necesidades los compradores de lo que vendes y está buscando ahí ahora. Son publicaciones reales y públicas, cada una enlazada a la original.'
  },
  'Continue while it searches': { hi: 'खोज चलने तक आगे बढ़ें', gu: 'શોધ ચાલે ત્યાં સુધી આગળ વધો', es: 'Continuar mientras busca' },
  'Choose your plan': { hi: 'अपना प्लान चुनें', gu: 'તમારો પ્લાન પસંદ કરો', es: 'Elige tu plan' },
  'What do you want the AI to do?': { hi: 'आप AI से क्या करवाना चाहते हैं?', gu: 'તમે AI પાસે શું કરાવવા માંગો છો?', es: '¿Qué quieres que haga la IA?' },
  'You can change this any time in Plans.': { hi: 'इसे आप कभी भी प्लान में बदल सकते हैं।', gu: 'તમે આ ગમે ત્યારે પ્લાનમાં બદલી શકો છો.', es: 'Puedes cambiarlo cuando quieras en Planes.' },
  'Lead Generation': { hi: 'लीड जनरेशन', gu: 'લીડ જનરેશન', es: 'Generación de leads' },
  'Find freelance projects, contract and remote roles, tenders and requests that match your skills, each with its source link.': {
    hi: 'अपने कौशल से मेल खाते फ़्रीलांस प्रोजेक्ट, अनुबंध और रिमोट भूमिकाएँ, टेंडर और अनुरोध खोजें — हर एक अपने स्रोत लिंक के साथ।',
    gu: 'તમારા કૌશલ્ય સાથે મેળ ખાતા ફ્રીલાન્સ પ્રોજેક્ટ, કરાર અને રિમોટ ભૂમિકાઓ, ટેન્ડર અને વિનંતીઓ શોધો — દરેક તેની સ્રોત લિંક સાથે.',
    es: 'Encuentra proyectos freelance, puestos por contrato y en remoto, licitaciones y solicitudes que encajen con tus habilidades, cada uno con su enlace de origen.'
  },
  'Continuously discover public requirements, enrich and qualify prospects with source links.': {
    hi: 'लगातार सार्वजनिक ज़रूरतें खोजें, प्रॉस्पेक्ट को एनरिच करें और परखें — स्रोत लिंक के साथ।',
    gu: 'સતત જાહેર જરૂરિયાતો શોધો, પ્રોસ્પેક્ટને એનરિચ કરો અને લાયકાત ચકાસો — સ્રોત લિંક સાથે.',
    es: 'Descubre continuamente necesidades públicas y enriquece y califica prospectos con enlaces de origen.'
  },
  'AI Calling': { hi: 'AI कॉलिंग', gu: 'AI કૉલિંગ', es: 'Llamadas de IA' },
  'A multilingual AI voice agent calls your own client list, qualifies interest and books calls for you.': {
    hi: 'एक बहुभाषी AI वॉइस एजेंट आपकी अपनी क्लाइंट सूची को कॉल करता है, रुचि परखता है और आपके लिए कॉल बुक करता है।',
    gu: 'બહુભાષી AI વોઇસ એજન્ટ તમારી પોતાની ક્લાયન્ટ યાદીને કૉલ કરે છે, રસ ચકાસે છે અને તમારા માટે કૉલ બુક કરે છે.',
    es: 'Un agente de voz de IA multilingüe llama a tu propia lista de clientes, califica su interés y te reserva llamadas.'
  },
  'Multilingual AI voice agent calls your leads (or your uploaded list), qualifies them and books follow-ups.': {
    hi: 'बहुभाषी AI वॉइस एजेंट आपकी लीड (या आपकी अपलोड की गई सूची) को कॉल करता है, उन्हें परखता है और फ़ॉलो-अप बुक करता है।',
    gu: 'બહુભાષી AI વોઇસ એજન્ટ તમારી લીડ (અથવા તમે અપલોડ કરેલી યાદી) ને કૉલ કરે છે, તેમની લાયકાત ચકાસે છે અને ફોલો-અપ બુક કરે છે.',
    es: 'Un agente de voz de IA multilingüe llama a tus leads (o a la lista que subas), los califica y reserva seguimientos.'
  },
  '✓ Included': { hi: '✓ शामिल', gu: '✓ સામેલ', es: '✓ Incluido' },
  'Not included': { hi: 'शामिल नहीं', gu: 'સામેલ નથી', es: 'No incluido' },
  'Leads + Calling: the AI discovers leads and calls the best ones automatically.': {
    hi: 'लीड + कॉलिंग: AI लीड खोजता है और सबसे अच्छी लीड को अपने-आप कॉल करता है।',
    gu: 'લીડ + કૉલિંગ: AI લીડ શોધે છે અને શ્રેષ્ઠ લીડને આપમેળે કૉલ કરે છે.',
    es: 'Leads + llamadas: la IA descubre leads y llama automáticamente a los mejores.'
  },
  'Calling only: upload your own leads (CSV/Excel) and let the AI call them.': {
    hi: 'सिर्फ़ कॉलिंग: अपनी लीड (CSV/Excel) अपलोड करें और AI को उन्हें कॉल करने दें।',
    gu: 'માત્ર કૉલિંગ: તમારી લીડ (CSV/Excel) અપલોડ કરો અને AI ને તેમને કૉલ કરવા દો.',
    es: 'Solo llamadas: sube tus propios leads (CSV/Excel) y deja que la IA los llame.'
  },
  'Lead generation only: discover, qualify and export leads.': {
    hi: 'सिर्फ़ लीड जनरेशन: लीड खोजें, परखें और एक्सपोर्ट करें।',
    gu: 'માત્ર લીડ જનરેશન: લીડ શોધો, ચકાસો અને એક્સપોર્ટ કરો.',
    es: 'Solo generación de leads: descubre, califica y exporta leads.'
  },
  'Choose at least one product.': { hi: 'कम से कम एक उत्पाद चुनें।', gu: 'ઓછામાં ઓછું એક ઉત્પાદન પસંદ કરો.', es: 'Elige al menos un producto.' },
  'Re-scan public sources automatically — daily on the free trial, more often on larger plans — and notify you about new opportunities.': {
    hi: 'सार्वजनिक स्रोतों को अपने-आप फिर से खोजें — फ़्री ट्रायल पर रोज़, बड़े प्लान पर ज़्यादा बार — और नए अवसरों की सूचना दें।',
    gu: 'જાહેર સ્રોતો આપમેળે ફરી તપાસો — ફ્રી ટ્રાયલમાં દરરોજ, મોટા પ્લાનમાં વધુ વાર — અને નવી તકોની જાણ કરો.',
    es: 'Vuelve a revisar las fuentes públicas automáticamente —a diario en la prueba gratuita y con más frecuencia en planes mayores— y te avisa de nuevas oportunidades.'
  },
  'Let companies find me': { hi: 'कंपनियों को मुझे खोजने दें', gu: 'કંપનીઓને મને શોધવા દો', es: 'Dejar que las empresas me encuentren' },
  'Companies searching for your skills can reach your AI agent. Your email and phone are never shown — you decide whether to meet. You can switch this off any time.': {
    hi: 'आपके कौशल खोजने वाली कंपनियाँ आपके AI एजेंट तक पहुँच सकती हैं। आपका ईमेल और फ़ोन कभी नहीं दिखाया जाता — मिलना है या नहीं, आप तय करते हैं। इसे कभी भी बंद कर सकते हैं।',
    gu: 'તમારા કૌશલ્ય શોધતી કંપનીઓ તમારા AI એજન્ટ સુધી પહોંચી શકે છે. તમારો ઇમેઇલ અને ફોન ક્યારેય બતાવાતા નથી — મળવું કે નહીં તે તમે નક્કી કરો છો. આ ગમે ત્યારે બંધ કરી શકો છો.',
    es: 'Las empresas que buscan tus habilidades pueden contactar con tu agente de IA. Tu correo y teléfono nunca se muestran: tú decides si reunirte. Puedes desactivarlo cuando quieras.'
  },
  'Your name, headline, skills and availability become visible to companies on this platform.': {
    hi: 'आपका नाम, हेडलाइन, कौशल और उपलब्धता इस प्लेटफ़ॉर्म की कंपनियों को दिखने लगती है।',
    gu: 'તમારું નામ, હેડલાઇન, કૌશલ્યો અને ઉપલબ્ધતા આ પ્લેટફોર્મની કંપનીઓને દેખાય છે.',
    es: 'Tu nombre, titular, habilidades y disponibilidad pasan a ser visibles para las empresas de esta plataforma.'
  },
  Free: { hi: 'मुफ़्त', gu: 'મફત', es: 'Gratis' },
  '{leads} leads · {minutes} voice minutes a month': { hi: '{leads} लीड · हर महीने {minutes} वॉइस मिनट', gu: '{leads} લીડ · દર મહિને {minutes} વોઇસ મિનિટ', es: '{leads} leads · {minutes} minutos de voz al mes' },
  Selected: { hi: 'चुना गया', gu: 'પસંદ કરેલું', es: 'Seleccionado' },
  'Paid plans go to secure card checkout. The free trial needs no card.': {
    hi: 'भुगतान वाले प्लान सुरक्षित कार्ड चेकआउट पर जाते हैं। फ़्री ट्रायल के लिए कार्ड नहीं चाहिए।',
    gu: 'ચુકવણીવાળા પ્લાન સુરક્ષિત કાર્ડ ચેકઆઉટ પર જાય છે. ફ્રી ટ્રાયલ માટે કાર્ડની જરૂર નથી.',
    es: 'Los planes de pago van a un pago con tarjeta seguro. La prueba gratuita no requiere tarjeta.'
  },
  'Paid plans apply straight away and are billed by invoice. No card is charged here.': {
    hi: 'भुगतान वाले प्लान तुरंत लागू होते हैं और इनवॉइस से बिल होते हैं। यहाँ कोई कार्ड चार्ज नहीं होता।',
    gu: 'ચુકવણીવાળા પ્લાન તરત લાગુ પડે છે અને ઇન્વૉઇસથી બિલ થાય છે. અહીં કોઈ કાર્ડ ચાર્જ થતું નથી.',
    es: 'Los planes de pago se aplican al momento y se facturan. Aquí no se cobra ninguna tarjeta.'
  },
  'Paid plans need payment processing, which this server has not set up. Start on the free trial; you can upgrade later under Plans.': {
    hi: 'भुगतान वाले प्लान के लिए पेमेंट प्रोसेसिंग चाहिए, जो इस सर्वर पर सेट नहीं है। फ़्री ट्रायल से शुरू करें; बाद में प्लान में अपग्रेड कर सकते हैं।',
    gu: 'ચુકવણીવાળા પ્લાન માટે પેમેન્ટ પ્રોસેસિંગ જોઈએ, જે આ સર્વર પર સેટ નથી. ફ્રી ટ્રાયલથી શરૂ કરો; પછીથી પ્લાનમાં અપગ્રેડ કરી શકો છો.',
    es: 'Los planes de pago necesitan un procesador de pagos, que este servidor no tiene configurado. Empieza con la prueba gratuita; puedes mejorar el plan más tarde en Planes.'
  },
  'Go to my workspace': { hi: 'मेरे वर्कस्पेस पर जाएँ', gu: 'મારા વર્કસ્પેસ પર જાઓ', es: 'Ir a mi espacio de trabajo' },

  // ── Plans ──
  'Payment received — your plan is active.': { hi: 'भुगतान मिल गया — आपका प्लान सक्रिय है।', gu: 'ચુકવણી મળી ગઈ — તમારો પ્લાન સક્રિય છે.', es: 'Pago recibido: tu plan está activo.' },
  "You're on {plan}. It is billed by invoice; no card was charged.": {
    hi: 'आप {plan} पर हैं। इसका बिल इनवॉइस से होता है; कोई कार्ड चार्ज नहीं हुआ।',
    gu: 'તમે {plan} પર છો. તેનું બિલ ઇન્વૉઇસથી થાય છે; કોઈ કાર્ડ ચાર્જ થયું નથી.',
    es: 'Estás en {plan}. Se factura; no se cobró ninguna tarjeta.'
  },
  'Your free trial has ended. Choose a plan to keep discovering and calling.': {
    hi: 'आपका फ़्री ट्रायल समाप्त हो गया। खोज और कॉलिंग जारी रखने के लिए प्लान चुनें।',
    gu: 'તમારી ફ્રી ટ્રાયલ પૂરી થઈ. શોધ અને કૉલિંગ ચાલુ રાખવા પ્લાન પસંદ કરો.',
    es: 'Tu prueba gratuita ha terminado. Elige un plan para seguir descubriendo y llamando.'
  },
  'Card payments are not connected. A plan you choose applies straight away and is billed by invoice; no card is charged here.': {
    hi: 'कार्ड भुगतान जुड़ा नहीं है। आपका चुना प्लान तुरंत लागू होता है और इनवॉइस से बिल होता है; यहाँ कोई कार्ड चार्ज नहीं होता।',
    gu: 'કાર્ડ ચુકવણી જોડાયેલી નથી. તમે પસંદ કરેલો પ્લાન તરત લાગુ પડે છે અને ઇન્વૉઇસથી બિલ થાય છે; અહીં કોઈ કાર્ડ ચાર્જ થતું નથી.',
    es: 'Los pagos con tarjeta no están conectados. El plan que elijas se aplica al momento y se factura; aquí no se cobra ninguna tarjeta.'
  },
  'Paid plan changes are unavailable because payment processing is not configured. Contact the platform administrator. Your current plan and usage limits have not changed.': {
    hi: 'पेमेंट प्रोसेसिंग कॉन्फ़िगर न होने से भुगतान वाले प्लान नहीं बदले जा सकते। प्लेटफ़ॉर्म एडमिन से संपर्क करें। आपका मौजूदा प्लान और उपयोग सीमा नहीं बदली है।',
    gu: 'પેમેન્ટ પ્રોસેસિંગ કોન્ફિગર ન હોવાથી ચુકવણીવાળા પ્લાન બદલી શકાતા નથી. પ્લેટફોર્મ એડમિનનો સંપર્ક કરો. તમારો હાલનો પ્લાન અને વપરાશ મર્યાદા બદલાઈ નથી.',
    es: 'No se puede cambiar a un plan de pago porque el procesador de pagos no está configurado. Contacta con el administrador de la plataforma. Tu plan actual y tus límites no han cambiado.'
  },
  'Current plan': { hi: 'मौजूदा प्लान', gu: 'હાલનો પ્લાન', es: 'Plan actual' },
  '{n} days left': { hi: '{n} दिन बाकी', gu: '{n} દિવસ બાકી', es: 'Quedan {n} días' },
  'Leads this month': { hi: 'इस महीने की लीड', gu: 'આ મહિનાની લીડ', es: 'Leads este mes' },
  'Voice minutes this month': { hi: 'इस महीने के वॉइस मिनट', gu: 'આ મહિનાની વોઇસ મિનિટ', es: 'Minutos de voz este mes' },
  '{ai} AI requests · {runs} discovery runs · {api} API calls this month': {
    hi: 'इस महीने {ai} AI अनुरोध · {runs} खोज रन · {api} API कॉल',
    gu: 'આ મહિને {ai} AI વિનંતીઓ · {runs} શોધ રન · {api} API કૉલ',
    es: '{ai} solicitudes de IA · {runs} búsquedas · {api} llamadas a la API este mes'
  },
  Products: { hi: 'उत्पाद', gu: 'ઉત્પાદનો', es: 'Productos' },
  'Discover, enrich and qualify public requirements with source links.': {
    hi: 'सार्वजनिक ज़रूरतें खोजें, एनरिच करें और परखें — स्रोत लिंक के साथ।',
    gu: 'જાહેર જરૂરિયાતો શોધો, એનરિચ કરો અને ચકાસો — સ્રોત લિંક સાથે.',
    es: 'Descubre, enriquece y califica necesidades públicas con enlaces de origen.'
  },
  'Multilingual AI voice agent for outbound and inbound qualification calls.': {
    hi: 'आउटबाउंड और इनबाउंड योग्यता कॉल के लिए बहुभाषी AI वॉइस एजेंट।',
    gu: 'આઉટબાઉન્ડ અને ઇનબાઉન્ડ લાયકાત કૉલ માટે બહુભાષી AI વોઇસ એજન્ટ.',
    es: 'Agente de voz de IA multilingüe para llamadas de calificación salientes y entrantes.'
  },
  'Automatic re-scans every {n} hours with your last search criteria.': {
    hi: 'आपके पिछले खोज मानदंडों के साथ हर {n} घंटे में अपने-आप फिर से खोज।',
    gu: 'તમારા છેલ્લા શોધ માપદંડો સાથે દર {n} કલાકે આપમેળે ફરી શોધ.',
    es: 'Nuevas búsquedas automáticas cada {n} horas con tus últimos criterios.'
  },
  'Available on Growth and above.': { hi: 'Growth और उससे ऊपर के प्लान पर उपलब्ध।', gu: 'Growth અને તેનાથી ઉપરના પ્લાનમાં ઉપલબ્ધ.', es: 'Disponible en Growth y superiores.' },
  '/mo': { hi: '/महीना', gu: '/મહિનો', es: '/mes' },
  'Choose {plan}': { hi: '{plan} चुनें', gu: '{plan} પસંદ કરો', es: 'Elegir {plan}' },
  'Payment unavailable': { hi: 'भुगतान उपलब्ध नहीं', gu: 'ચુકવણી ઉપલબ્ધ નથી', es: 'Pago no disponible' }
};
