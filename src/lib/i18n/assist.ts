import type { Translation } from '../i18n-text';

// Helping people along: the dashboard's journey tracker, Ask KHOJ, the "Show me"
// spotlight, and a call's key moments.
export const TEXT_ASSIST: Record<string, Translation> = {
  // ── "Show me" (PointerSpotlight) ──
  'Opening the page…': { hi: 'पेज खुल रहा है…', gu: 'પેજ ખુલી રહ્યું છે…', es: 'Abriendo la página…' },
  'Got it': { hi: 'समझ गया', gu: 'સમજાઈ ગયું', es: 'Entendido' },
  'Open it': { hi: 'इसे खोलें', gu: 'તેને ખોલો', es: 'Abrir' },
  'Here it is': { hi: 'यह रहा', gu: 'આ રહ્યું', es: 'Aquí está' },
  'Show me': { hi: 'मुझे दिखाएँ', gu: 'મને બતાવો', es: 'Muéstrame' },

  // ── Journey tracker (dashboard) ──
  'Your journey': { hi: 'आपका सफ़र', gu: 'તમારી સફર', es: 'Tu recorrido' },
  '{done} of {total} done': { hi: '{total} में से {done} पूरे', gu: '{total} માંથી {done} પૂર્ણ', es: '{done} de {total} hechos' },
  '{n} checked': { hi: '{n} जाँचे गए', gu: '{n} તપાસ્યા', es: '{n} revisados' },
  '{n} practice calls': { hi: '{n} अभ्यास कॉल', gu: '{n} અભ્યાસ કૉલ', es: '{n} llamadas de práctica' },
  '{n} conversations': { hi: '{n} बातचीत', gu: '{n} વાતચીત', es: '{n} conversaciones' },
  '{n} said yes': { hi: '{n} ने हाँ कहा', gu: '{n} એ હા કહી', es: '{n} dijeron que sí' },
  'Do this next': { hi: 'अब यह करें', gu: 'હવે આ કરો', es: 'Haz esto ahora' },
  'You have done the whole journey. Keep it going: every new search can find more buyers.': {
    hi: 'आपने पूरा सफ़र कर लिया है। इसे जारी रखें: हर नई खोज और खरीदार ला सकती है।',
    gu: 'તમે આખી સફર પૂરી કરી છે. તેને ચાલુ રાખો: દરેક નવી શોધ વધુ ખરીદદારો લાવી શકે છે.',
    es: 'Has completado todo el recorrido. Sigue así: cada nueva búsqueda puede encontrar más compradores.'
  },
  'Find your first buyers': { hi: 'अपने पहले खरीदार खोजें', gu: 'તમારા પહેલા ખરીદદારો શોધો', es: 'Encuentra tus primeros compradores' },
  'Search public posts for people asking for what you sell. It takes about a minute, and nobody is contacted.': {
    hi: 'सार्वजनिक पोस्ट में उन लोगों को खोजें जो वही माँग रहे हैं जो आप बेचते हैं। इसमें लगभग एक मिनट लगता है, और किसी से संपर्क नहीं होता।',
    gu: 'જાહેર પોસ્ટમાં એવા લોકોને શોધો જે તમે વેચો છો તે માંગે છે. તેમાં લગભગ એક મિનિટ લાગે છે, અને કોઈનો સંપર્ક થતો નથી.',
    es: 'Busca en publicaciones públicas a personas que piden lo que vendes. Tarda un minuto y no se contacta a nadie.'
  },
  'Bring in your first buyers': { hi: 'अपने पहले खरीदार लाएँ', gu: 'તમારા પહેલા ખરીદદારો લાવો', es: 'Trae a tus primeros compradores' },
  'Import a spreadsheet of buyers you already know. Each row needs a phone number or an email.': {
    hi: 'जिन खरीदारों को आप पहले से जानते हैं, उनकी स्प्रेडशीट इम्पोर्ट करें। हर पंक्ति में फ़ोन नंबर या ईमेल होना चाहिए।',
    gu: 'જે ખરીદદારોને તમે પહેલેથી ઓળખો છો તેમની સ્પ્રેડશીટ ઇમ્પોર્ટ કરો. દરેક પંક્તિમાં ફોન નંબર અથવા ઇમેઇલ જોઈએ.',
    es: 'Importa una hoja de cálculo con compradores que ya conoces. Cada fila necesita un teléfono o un correo.'
  },
  'Check your leads': { hi: 'अपनी लीड जाँचें', gu: 'તમારી લીડ તપાસો', es: 'Revisa tus leads' },
  'Open a lead, read the post it came from, and mark the good ones reviewed.': {
    hi: 'कोई लीड खोलें, जिस पोस्ट से वह आई उसे पढ़ें, और अच्छी लीड को समीक्षित चिह्नित करें।',
    gu: 'કોઈ લીડ ખોલો, જે પોસ્ટમાંથી તે આવી તે વાંચો, અને સારી લીડને સમીક્ષિત તરીકે ચિહ્નિત કરો.',
    es: 'Abre un lead, lee la publicación de la que salió y marca como revisados los buenos.'
  },
  'Hear your AI agent': { hi: 'अपने AI एजेंट को सुनें', gu: 'તમારા AI એજન્ટને સાંભળો', es: 'Escucha a tu agente de IA' },
  'Have a free practice call in the browser, exactly as a buyer would hear it. Nobody real is called.': {
    hi: 'ब्राउज़र में एक मुफ़्त अभ्यास कॉल करें, ठीक वैसे जैसे खरीदार सुनेगा। किसी असली व्यक्ति को कॉल नहीं होती।',
    gu: 'બ્રાઉઝરમાં એક મફત અભ્યાસ કૉલ કરો, બરાબર જેમ ખરીદદાર સાંભળશે. કોઈ અસલી વ્યક્તિને કૉલ થતો નથી.',
    es: 'Haz una llamada de práctica gratis en el navegador, tal como la oiría un comprador. No se llama a nadie de verdad.'
  },
  'Add AI calling to your plan': { hi: 'अपने प्लान में AI कॉलिंग जोड़ें', gu: 'તમારા પ્લાનમાં AI કૉલિંગ ઉમેરો', es: 'Añade llamadas con IA a tu plan' },
  'AI calling is not part of your current plan.': {
    hi: 'AI कॉलिंग आपके मौजूदा प्लान में शामिल नहीं है।',
    gu: 'AI કૉલિંગ તમારા હાલના પ્લાનમાં સામેલ નથી.',
    es: 'Las llamadas con IA no están en tu plan actual.'
  },
  'Waiting for approval': { hi: 'मंज़ूरी का इंतज़ार', gu: 'મંજૂરીની રાહ', es: 'Esperando aprobación' },
  'Our team is checking your business details. AI calling unlocks once they are approved. You can check what you sent here.': {
    hi: 'हमारी टीम आपके व्यवसाय की जानकारी जाँच रही है। मंज़ूरी मिलते ही AI कॉलिंग चालू होगी। आपने जो भेजा, वह यहाँ देख सकते हैं।',
    gu: 'અમારી ટીમ તમારા વ્યવસાયની વિગતો તપાસી રહી છે. મંજૂરી મળતાં જ AI કૉલિંગ ચાલુ થશે. તમે જે મોકલ્યું તે અહીં જોઈ શકો છો.',
    es: 'Nuestro equipo está revisando los datos de tu negocio. Las llamadas con IA se activan al aprobarlos. Aquí puedes ver lo que enviaste.'
  },
  'Your business details need changes': {
    hi: 'आपके व्यवसाय की जानकारी में बदलाव चाहिए',
    gu: 'તમારા વ્યવસાયની વિગતોમાં ફેરફાર જરૂરી છે',
    es: 'Los datos de tu negocio necesitan cambios'
  },
  'They were not approved for AI selling. Review them to unlock calling.': {
    hi: 'इन्हें AI बिक्री के लिए मंज़ूरी नहीं मिली। कॉलिंग चालू करने के लिए इनकी समीक्षा करें।',
    gu: 'તેમને AI વેચાણ માટે મંજૂરી મળી નથી. કૉલિંગ ચાલુ કરવા તેમની સમીક્ષા કરો.',
    es: 'No se aprobaron para vender con IA. Revísalos para activar las llamadas.'
  },
  'Set up calling': { hi: 'कॉलिंग सेट करें', gu: 'કૉલિંગ સેટ કરો', es: 'Configura las llamadas' },
  'Connect a phone line so your AI agent can make real calls.': {
    hi: 'एक फ़ोन लाइन जोड़ें ताकि आपका AI एजेंट असली कॉल कर सके।',
    gu: 'એક ફોન લાઇન જોડો જેથી તમારો AI એજન્ટ અસલી કૉલ કરી શકે.',
    es: 'Conecta una línea telefónica para que tu agente de IA pueda hacer llamadas reales.'
  },
  'Start your first campaign': { hi: 'अपना पहला कैंपेन शुरू करें', gu: 'તમારી પહેલી ઝુંબેશ શરૂ કરો', es: 'Empieza tu primera campaña' },
  'Pick the buyers and the calling hours. Your AI agent calls them for you and skips Do-Not-Call numbers.': {
    hi: 'खरीदार और कॉल का समय चुनें। आपका AI एजेंट आपके लिए उन्हें कॉल करता है और डू-नॉट-कॉल नंबर छोड़ देता है।',
    gu: 'ખરીદદારો અને કૉલનો સમય પસંદ કરો. તમારો AI એજન્ટ તમારા માટે તેમને કૉલ કરે છે અને ડુ-નોટ-કૉલ નંબર છોડી દે છે.',
    es: 'Elige a los compradores y el horario. Tu agente de IA les llama por ti y salta los números de No llamar.'
  },
  'Wait for your first conversation': { hi: 'अपनी पहली बातचीत का इंतज़ार करें', gu: 'તમારી પહેલી વાતચીતની રાહ જુઓ', es: 'Espera tu primera conversación' },
  'No buyer has talked to your AI agent yet. Call Outcomes shows every call, answered or missed.': {
    hi: 'अभी तक किसी खरीदार ने आपके AI एजेंट से बात नहीं की है। कॉल परिणाम में हर कॉल दिखती है, उठाई गई हो या छूटी हुई।',
    gu: 'હજુ સુધી કોઈ ખરીદદારે તમારા AI એજન્ટ સાથે વાત કરી નથી. કૉલ પરિણામમાં દરેક કૉલ દેખાય છે, ઉપાડેલો હોય કે ચૂકી ગયેલો.',
    es: 'Ningún comprador ha hablado aún con tu agente de IA. Resultados de llamadas muestra cada llamada, contestada o perdida.'
  },
  'Get your first yes': { hi: 'अपनी पहली हाँ पाएँ', gu: 'તમારી પહેલી હા મેળવો', es: 'Consigue tu primer sí' },
  'When a buyer asks for a meeting, a price or a proposal on a call, they appear in Qualification Review for you to follow up.': {
    hi: 'जब कोई खरीदार कॉल पर मीटिंग, कीमत या प्रस्ताव माँगता है, तो वह योग्यता समीक्षा में आपके फ़ॉलो-अप के लिए दिखता है।',
    gu: 'જ્યારે કોઈ ખરીદદાર કૉલ પર મીટિંગ, કિંમત અથવા પ્રસ્તાવ માંગે છે, ત્યારે તે લાયકાત સમીક્ષામાં તમારા ફોલો-અપ માટે દેખાય છે.',
    es: 'Cuando un comprador pide una reunión, un precio o una propuesta en una llamada, aparece en Revisión de calificación para que le hagas seguimiento.'
  },

  // ── Ask KHOJ ──
  'Ask KHOJ': { hi: 'KHOJ से पूछें', gu: 'KHOJ ને પૂછો', es: 'Pregunta a KHOJ' },
  'Ask how to do anything in KHOJ, in your own words. I will answer and show you where to click.': {
    hi: 'KHOJ में कुछ भी कैसे करें, अपने शब्दों में पूछें। मैं जवाब दूँगा और दिखाऊँगा कि कहाँ क्लिक करना है।',
    gu: 'KHOJ માં કંઈ પણ કેવી રીતે કરવું, તમારા શબ્દોમાં પૂછો. હું જવાબ આપીશ અને બતાવીશ કે ક્યાં ક્લિક કરવું.',
    es: 'Pregunta con tus palabras cómo hacer cualquier cosa en KHOJ. Te responderé y te mostraré dónde hacer clic.'
  },
  'How do I find buyers?': { hi: 'मैं खरीदार कैसे खोजूँ?', gu: 'હું ખરીદદારો કેવી રીતે શોધું?', es: '¿Cómo encuentro compradores?' },
  'How do I import my own list?': {
    hi: 'मैं अपनी सूची कैसे इम्पोर्ट करूँ?',
    gu: 'હું મારી યાદી કેવી રીતે ઇમ્પોર્ટ કરું?',
    es: '¿Cómo importo mi propia lista?'
  },
  'How does the AI call my leads?': {
    hi: 'AI मेरी लीड को कॉल कैसे करता है?',
    gu: 'AI મારી લીડને કૉલ કેવી રીતે કરે છે?',
    es: '¿Cómo llama la IA a mis leads?'
  },
  'Why is AI calling locked?': { hi: 'AI कॉलिंग बंद क्यों है?', gu: 'AI કૉલિંગ બંધ કેમ છે?', es: '¿Por qué están bloqueadas las llamadas con IA?' },
  'How do I find work?': { hi: 'मैं काम कैसे खोजूँ?', gu: 'હું કામ કેવી રીતે શોધું?', es: '¿Cómo encuentro trabajo?' },
  'How do companies contact me?': {
    hi: 'कंपनियाँ मुझसे संपर्क कैसे करती हैं?',
    gu: 'કંપનીઓ મારો સંપર્ક કેવી રીતે કરે છે?',
    es: '¿Cómo me contactan las empresas?'
  },
  'How do I update my profile?': {
    hi: 'मैं अपनी प्रोफ़ाइल कैसे अपडेट करूँ?',
    gu: 'હું મારી પ્રોફાઇલ કેવી રીતે અપડેટ કરું?',
    es: '¿Cómo actualizo mi perfil?'
  },
  'This answer is from the English help guide.': {
    hi: 'यह जवाब अंग्रेज़ी सहायता गाइड से है।',
    gu: 'આ જવાબ અંગ્રેજી સહાય માર્ગદર્શિકામાંથી છે.',
    es: 'Esta respuesta viene de la guía de ayuda en inglés.'
  },
  'I could not find that in the help guide. Try one of these:': {
    hi: 'सहायता गाइड में यह नहीं मिला। इनमें से कोई आज़माएँ:',
    gu: 'સહાય માર્ગદર્શિકામાં આ મળ્યું નહીં. આમાંથી કોઈ અજમાવો:',
    es: 'No encontré eso en la guía de ayuda. Prueba con una de estas:'
  },
  'Looking it up…': { hi: 'खोज रहा हूँ…', gu: 'શોધી રહ્યો છું…', es: 'Buscando…' },
  'e.g. How do I call my leads?': {
    hi: 'जैसे: मैं अपनी लीड को कॉल कैसे करूँ?',
    gu: 'જેમ કે: હું મારી લીડને કૉલ કેવી રીતે કરું?',
    es: 'p. ej. ¿Cómo llamo a mis leads?'
  },
  'Your question': { hi: 'आपका सवाल', gu: 'તમારો પ્રશ્ન', es: 'Tu pregunta' },
  Ask: { hi: 'पूछें', gu: 'પૂછો', es: 'Preguntar' },

  // ── A call's key moments (CallMoments, lib/moments.ts) ──
  'Key moments': { hi: 'मुख्य पल', gu: 'મુખ્ય ક્ષણો', es: 'Momentos clave' },
  '{n} moments': { hi: '{n} पल', gu: '{n} ક્ષણો', es: '{n} momentos' },
  'Choose a moment to jump to it in the transcript and see why the AI did what it did.': {
    hi: 'कोई पल चुनें, बातचीत में उस जगह पहुँचें और देखें कि AI ने ऐसा क्यों किया।',
    gu: 'કોઈ ક્ષણ પસંદ કરો, વાતચીતમાં તે જગ્યાએ પહોંચો અને જુઓ કે AI એ આવું કેમ કર્યું.',
    es: 'Elige un momento para ir a él en la transcripción y ver por qué la IA hizo lo que hizo.'
  },
  'Why the AI did this': { hi: 'AI ने ऐसा क्यों किया', gu: 'AI એ આવું કેમ કર્યું', es: 'Por qué lo hizo la IA' },
  Objection: { hi: 'आपत्ति', gu: 'વાંધો', es: 'Objeción' },
  'The buyer hesitated or pushed back. The agent acknowledged it and answered it briefly, as its rules say, then carried on.': {
    hi: 'खरीदार हिचकिचाया या आपत्ति जताई। एजेंट ने उसे स्वीकार किया और अपने नियमों के अनुसार संक्षेप में जवाब देकर बात आगे बढ़ाई।',
    gu: 'ખરીદદાર ખચકાયો અથવા વાંધો લીધો. એજન્ટે તે સ્વીકાર્યું અને તેના નિયમો મુજબ ટૂંકમાં જવાબ આપીને વાત આગળ વધારી.',
    es: 'El comprador dudó o puso una objeción. El agente la reconoció y la respondió brevemente, como dicen sus reglas, y siguió.'
  },
  'Showed interest': { hi: 'रुचि दिखाई', gu: 'રસ બતાવ્યો', es: 'Mostró interés' },
  'The buyer asked for a meeting, a price, details or a proposal. The agent stopped asking questions and arranged the next step with your team.': {
    hi: 'खरीदार ने मीटिंग, कीमत, जानकारी या प्रस्ताव माँगा। एजेंट ने सवाल पूछना बंद किया और आपकी टीम के साथ अगला कदम तय किया।',
    gu: 'ખરીદદારે મીટિંગ, કિંમત, વિગતો અથવા પ્રસ્તાવ માંગ્યો. એજન્ટે પ્રશ્નો પૂછવાનું બંધ કર્યું અને તમારી ટીમ સાથે આગળનું પગલું નક્કી કર્યું.',
    es: 'El comprador pidió una reunión, un precio, detalles o una propuesta. El agente dejó de preguntar y acordó el siguiente paso con tu equipo.'
  },
  'Asked for a callback': { hi: 'वापस कॉल माँगी', gu: 'પાછો કૉલ માંગ્યો', es: 'Pidió que le llamen' },
  'The buyer asked to talk later. The agent agreed and confirmed a time, so the call back is scheduled.': {
    hi: 'खरीदार ने बाद में बात करने को कहा। एजेंट ने हामी भरी और समय पक्का किया, इसलिए वापस कॉल तय है।',
    gu: 'ખરીદદારે પછી વાત કરવા કહ્યું. એજન્ટે સંમતિ આપી અને સમય નક્કી કર્યો, તેથી પાછો કૉલ નક્કી છે.',
    es: 'El comprador pidió hablar más tarde. El agente aceptó y confirmó una hora, así que la llamada está programada.'
  },
  'Asked for a person': { hi: 'किसी व्यक्ति से बात माँगी', gu: 'કોઈ વ્યક્તિ સાથે વાત માંગી', es: 'Pidió hablar con una persona' },
  'The buyer wanted a real person. The agent put them through if live transfers were on; otherwise it said your team will contact them shortly.': {
    hi: 'खरीदार किसी असली व्यक्ति से बात करना चाहता था। लाइव ट्रांसफ़र चालू थे तो एजेंट ने कॉल जोड़ी; नहीं तो कहा कि आपकी टीम जल्द संपर्क करेगी।',
    gu: 'ખરીદદાર કોઈ અસલી વ્યક્તિ સાથે વાત કરવા માંગતો હતો. લાઇવ ટ્રાન્સફર ચાલુ હતા તો એજન્ટે કૉલ જોડ્યો; નહીં તો કહ્યું કે તમારી ટીમ જલ્દી સંપર્ક કરશે.',
    es: 'El comprador quería hablar con una persona. El agente le pasó la llamada si las transferencias estaban activas; si no, dijo que tu equipo le contactará pronto.'
  },
  'The buyer was clearly not interested. The agent thanked them and ended the call without pushing.': {
    hi: 'खरीदार को साफ़ तौर पर रुचि नहीं थी। एजेंट ने धन्यवाद कहा और बिना दबाव डाले कॉल खत्म की।',
    gu: 'ખરીદદારને સ્પષ્ટપણે રસ ન હતો. એજન્ટે આભાર માન્યો અને દબાણ કર્યા વિના કૉલ પૂરો કર્યો.',
    es: 'El comprador claramente no estaba interesado. El agente le dio las gracias y terminó la llamada sin insistir.'
  },
  'Asked not to be called': { hi: 'कॉल न करने को कहा', gu: 'કૉલ ન કરવા કહ્યું', es: 'Pidió que no le llamen' },
  'The buyer asked not to be called again. The agent apologised, and the number went on your Do-Not-Call list.': {
    hi: 'खरीदार ने दोबारा कॉल न करने को कहा। एजेंट ने माफ़ी माँगी, और नंबर आपकी डू-नॉट-कॉल सूची में चला गया।',
    gu: 'ખરીદદારે ફરી કૉલ ન કરવા કહ્યું. એજન્ટે માફી માંગી, અને નંબર તમારી ડુ-નોટ-કૉલ યાદીમાં ગયો.',
    es: 'El comprador pidió que no le vuelvan a llamar. El agente se disculpó y el número pasó a tu lista de No llamar.'
  },
  'Unapproved claim stopped': { hi: 'बिना मंज़ूरी का दावा रोका गया', gu: 'મંજૂરી વગરનો દાવો રોકાયો', es: 'Afirmación no aprobada detenida' },
  'The agent began to say something that is not in your approved business details. KHOJ removed it before it was spoken.': {
    hi: 'एजेंट कुछ ऐसा कहने लगा जो आपकी मंज़ूर व्यवसाय जानकारी में नहीं है। KHOJ ने बोले जाने से पहले उसे हटा दिया।',
    gu: 'એજન્ટ કંઈક એવું કહેવા લાગ્યો જે તમારી મંજૂર વ્યવસાય વિગતોમાં નથી. KHOJ એ બોલાય તે પહેલાં તેને દૂર કર્યું.',
    es: 'El agente empezó a decir algo que no está en los datos aprobados de tu negocio. KHOJ lo quitó antes de que se dijera.'
  },
  'Put through to a person': { hi: 'व्यक्ति से जोड़ा गया', gu: 'વ્યક્તિ સાથે જોડાયું', es: 'Pasada a una persona' },
  'Transfer not taken': { hi: 'ट्रांसफ़र नहीं उठाया गया', gu: 'ટ્રાન્સફર ઉપાડાયો નહીં', es: 'Transferencia no atendida' },
  'Transfer started': { hi: 'ट्रांसफ़र शुरू हुआ', gu: 'ટ્રાન્સફર શરૂ થયો', es: 'Transferencia iniciada' },
  'Your colleague pressed 1 and took the call. The AI left the conversation.': {
    hi: 'आपके सहकर्मी ने 1 दबाकर कॉल ली। AI बातचीत से हट गया।',
    gu: 'તમારા સહકર્મીએ 1 દબાવીને કૉલ લીધો. AI વાતચીતમાંથી નીકળી ગયું.',
    es: 'Tu compañero pulsó 1 y atendió la llamada. La IA salió de la conversación.'
  },
  'Nobody took the transfer, so the AI came back on the line and arranged a call back.': {
    hi: 'किसी ने ट्रांसफ़र नहीं उठाया, इसलिए AI लाइन पर लौटा और वापस कॉल तय की।',
    gu: 'કોઈએ ટ્રાન્સફર ઉપાડ્યો નહીં, તેથી AI લાઇન પર પાછું આવ્યું અને પાછો કૉલ નક્કી કર્યો.',
    es: 'Nadie atendió la transferencia, así que la IA volvió a la línea y acordó devolver la llamada.'
  },
  'The buyer asked for a person and live transfers were on, so the AI rang your colleague.': {
    hi: 'खरीदार ने किसी व्यक्ति से बात माँगी और लाइव ट्रांसफ़र चालू थे, इसलिए AI ने आपके सहकर्मी को कॉल किया।',
    gu: 'ખરીદદારે કોઈ વ્યક્તિ સાથે વાત માંગી અને લાઇવ ટ્રાન્સફર ચાલુ હતા, તેથી AI એ તમારા સહકર્મીને કૉલ કર્યો.',
    es: 'El comprador pidió una persona y las transferencias estaban activas, así que la IA llamó a tu compañero.'
  },
  'The buyer agreed to get a link by text to pick a meeting time with your team.': {
    hi: 'खरीदार आपकी टीम के साथ मीटिंग का समय चुनने के लिए SMS से लिंक पाने को राज़ी हुआ।',
    gu: 'ખરીદદાર તમારી ટીમ સાથે મીટિંગનો સમય પસંદ કરવા SMS દ્વારા લિંક મેળવવા સંમત થયો.',
    es: 'El comprador aceptó recibir un enlace por SMS para elegir una hora de reunión con tu equipo.'
  },
  'The buyer did not agree to a text, so nothing was sent.': {
    hi: 'खरीदार SMS के लिए राज़ी नहीं हुआ, इसलिए कुछ नहीं भेजा गया।',
    gu: 'ખરીદદાર SMS માટે સંમત ન થયો, તેથી કંઈ મોકલાયું નહીં.',
    es: 'El comprador no aceptó el SMS, así que no se envió nada.'
  },
  'The booking link could not be texted, so the agent arranged for your team to follow up.': {
    hi: 'बुकिंग लिंक SMS से नहीं भेजा जा सका, इसलिए एजेंट ने आपकी टीम के फ़ॉलो-अप की व्यवस्था की।',
    gu: 'બુકિંગ લિંક SMS દ્વારા મોકલી શકાઈ નહીં, તેથી એજન્ટે તમારી ટીમના ફોલો-અપની વ્યવસ્થા કરી.',
    es: 'No se pudo enviar el enlace de reserva por SMS, así que el agente dejó el seguimiento a tu equipo.'
  },
  'Language switched': { hi: 'भाषा बदली', gu: 'ભાષા બદલાઈ', es: 'Cambio de idioma' },
  'The buyer spoke {language}, so the agent switched to it.': {
    hi: 'खरीदार ने {language} में बात की, इसलिए एजेंट भी उसी में बोलने लगा।',
    gu: 'ખરીદદારે {language} માં વાત કરી, તેથી એજન્ટ પણ તેમાં બોલવા લાગ્યો.',
    es: 'El comprador habló en {language}, así que el agente cambió a ese idioma.'
  },
  'Nobody answered, so the agent left a short voicemail.': {
    hi: 'किसी ने फ़ोन नहीं उठाया, इसलिए एजेंट ने एक छोटा वॉइसमेल छोड़ा।',
    gu: 'કોઈએ ફોન ઉપાડ્યો નહીં, તેથી એજન્ટે એક ટૂંકો વોઇસમેઇલ છોડ્યો.',
    es: 'Nadie contestó, así que el agente dejó un breve mensaje de voz.'
  }
};
