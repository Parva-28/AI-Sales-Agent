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
};
