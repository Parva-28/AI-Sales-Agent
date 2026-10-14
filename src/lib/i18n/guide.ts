import type { Translation } from '../i18n-text';

// The first-visit guided tour, and live transfers to a person (the transfer switch,
// Settings → Calling and the transfer steps on the call page).
export const TEXT_GUIDE: Record<string, Translation> = {
  // ── Guided tour (GuidedTour, lib/tour.ts) ──
  'Website walkthrough': { hi: 'वेबसाइट वॉकथ्रू', gu: 'વેબસાઇટ વોકથ્રૂ', es: 'Recorrido del sitio' },
  'What is KHOJ.AI?': { hi: 'KHOJ.AI क्या है?', gu: 'KHOJ.AI શું છે?', es: '¿Qué es KHOJ.AI?' },
  'KHOJ finds people who are already asking to buy what you sell, and helps you call them.': {
    hi: 'KHOJ उन लोगों को खोजता है जो पहले से वही खरीदना चाहते हैं जो आप बेचते हैं, और उन्हें कॉल करने में आपकी मदद करता है।',
    gu: 'KHOJ એવા લોકોને શોધે છે જે તમે વેચો છો તે ખરીદવા પહેલેથી પૂછી રહ્યા છે, અને તેમને કૉલ કરવામાં તમારી મદદ કરે છે.',
    es: 'KHOJ encuentra a personas que ya piden comprar lo que vendes, y te ayuda a llamarlas.'
  },
  'KHOJ finds work that matches your skills, and a personal AI agent answers companies who want to hire you.': {
    hi: 'KHOJ आपके कौशल से मेल खाता काम खोजता है, और एक निजी AI एजेंट उन कंपनियों को जवाब देता है जो आपको काम पर रखना चाहती हैं।',
    gu: 'KHOJ તમારી કુશળતા સાથે મેળ ખાતું કામ શોધે છે, અને એક અંગત AI એજન્ટ તમને કામ આપવા માંગતી કંપનીઓને જવાબ આપે છે.',
    es: 'KHOJ encuentra trabajo que encaja con tus habilidades, y un agente de IA personal responde a las empresas que quieren contratarte.'
  },
  'How it works': { hi: 'यह कैसे काम करता है', gu: 'તે કેવી રીતે કામ કરે છે', es: 'Cómo funciona' },
  'Nothing is sent and nobody is called until you press the button.': {
    hi: 'जब तक आप बटन नहीं दबाते, न कुछ भेजा जाता है और न किसी को कॉल किया जाता है।',
    gu: 'તમે બટન ન દબાવો ત્યાં સુધી કંઈ મોકલાતું નથી અને કોઈને કૉલ થતો નથી.',
    es: 'No se envía nada ni se llama a nadie hasta que pulses el botón.'
  },
  'The walkthrough takes about 2 minutes. You can skip it at any step, and replay it from the top bar.': {
    hi: 'वॉकथ्रू में लगभग 2 मिनट लगते हैं। आप इसे किसी भी चरण पर छोड़ सकते हैं, और ऊपर की पट्टी से दोबारा देख सकते हैं।',
    gu: 'વોકથ્રૂમાં લગભગ 2 મિનિટ લાગે છે. તમે તેને કોઈ પણ પગલે છોડી શકો છો, અને ઉપરની પટ્ટીમાંથી ફરી જોઈ શકો છો.',
    es: 'El recorrido dura unos 2 minutos. Puedes saltarlo en cualquier paso y repetirlo desde la barra superior.'
  },
  Later: { hi: 'बाद में', gu: 'પછી', es: 'Más tarde' },
  'Show me (2 min)': { hi: 'दिखाइए (2 मिनट)', gu: 'બતાવો (2 મિનિટ)', es: 'Muéstrame (2 min)' },
  'Step {n} of {total}': { hi: 'चरण {n} / {total}', gu: 'પગલું {n} / {total}', es: 'Paso {n} de {total}' },
  'Skip tour': { hi: 'टूर छोड़ें', gu: 'પ્રવાસ છોડો', es: 'Saltar la visita' },
  Skip: { hi: 'छोड़ें', gu: 'છોડો', es: 'Saltar' },
  Next: { hi: 'आगे', gu: 'આગળ', es: 'Siguiente' },
  Close: { hi: 'बंद करें', gu: 'બંધ કરો', es: 'Cerrar' },
  'In the menu': { hi: 'मेनू में', gu: 'મેનૂમાં', es: 'En el menú' },
  'You are here: {stage} ({n} of {total})': {
    hi: 'आप यहाँ हैं: {stage} ({n} / {total})',
    gu: 'તમે અહીં છો: {stage} ({n} / {total})',
    es: 'Estás aquí: {stage} ({n} de {total})'
  },
  'Journey complete': { hi: 'सफ़र पूरा', gu: 'સફર પૂર્ણ', es: 'Recorrido completo' },
  'Match score': { hi: 'मैच स्कोर', gu: 'મેચ સ્કોર', es: 'Puntuación de encaje' },
  'Their post': { hi: 'उनकी पोस्ट', gu: 'તેમની પોસ્ટ', es: 'Su publicación' },
  'Contact details': { hi: 'संपर्क विवरण', gu: 'સંપર્ક વિગતો', es: 'Datos de contacto' },

  // Stages of the journey
  Find: { hi: 'खोजें', gu: 'શોધો', es: 'Buscar' },
  Check: { hi: 'जाँचें', gu: 'તપાસો', es: 'Revisar' },
  Practise: { hi: 'अभ्यास', gu: 'અભ્યાસ', es: 'Practicar' },
  'Follow up': { hi: 'फ़ॉलो-अप', gu: 'ફોલો-અપ', es: 'Seguimiento' },
  'Find work': { hi: 'काम खोजें', gu: 'કામ શોધો', es: 'Buscar trabajo' },
  'Check fit': { hi: 'मेल जाँचें', gu: 'મેળ તપાસો', es: 'Ver encaje' },
  'Get contacted': { hi: 'संपर्क पाएँ', gu: 'સંપર્ક મેળવો', es: 'Recibir contactos' },
  Win: { hi: 'काम पाएँ', gu: 'કામ મેળવો', es: 'Ganar' },

  // Company steps
  'Find buyers': { hi: 'खरीदार खोजें', gu: 'ખરીદદારો શોધો', es: 'Encuentra compradores' },
  'Tell KHOJ what you sell and where. It searches public posts, tenders and job boards for people asking for exactly that.': {
    hi: 'KHOJ को बताएँ कि आप क्या और कहाँ बेचते हैं। यह सार्वजनिक पोस्ट, टेंडर और जॉब बोर्ड में ठीक वही माँगने वाले लोगों को खोजता है।',
    gu: 'KHOJ ને કહો કે તમે શું અને ક્યાં વેચો છો. તે જાહેર પોસ્ટ, ટેન્ડર અને જોબ બોર્ડમાં બરાબર તે જ માંગતા લોકોને શોધે છે.',
    es: 'Dile a KHOJ qué vendes y dónde. Busca en publicaciones públicas, licitaciones y bolsas de empleo a personas que piden justo eso.'
  },
  'Type your product and city, then press Search': {
    hi: 'अपना उत्पाद और शहर लिखें, फिर खोजें दबाएँ',
    gu: 'તમારું ઉત્પાદન અને શહેર લખો, પછી શોધો દબાવો',
    es: 'Escribe tu producto y ciudad, y pulsa Buscar'
  },
  'Every result links to the real post it came from': {
    hi: 'हर परिणाम उस असली पोस्ट से जुड़ा है जहाँ से वह आया',
    gu: 'દરેક પરિણામ જ્યાંથી આવ્યું તે અસલી પોસ્ટ સાથે જોડાયેલું છે',
    es: 'Cada resultado enlaza a la publicación real de la que salió'
  },
  'Nobody is contacted while it searches': {
    hi: 'खोज के दौरान किसी से संपर्क नहीं किया जाता',
    gu: 'શોધ દરમિયાન કોઈનો સંપર્ક થતો નથી',
    es: 'No se contacta a nadie mientras busca'
  },
  'You talk to people who already want to buy, not cold lists.': {
    hi: 'आप उन लोगों से बात करते हैं जो पहले से खरीदना चाहते हैं, ठंडी सूचियों से नहीं।',
    gu: 'તમે એવા લોકો સાથે વાત કરો છો જે પહેલેથી ખરીદવા માંગે છે, ઠંડી યાદીઓ સાથે નહીં.',
    es: 'Hablas con gente que ya quiere comprar, no con listas en frío.'
  },
  'Check who fits': { hi: 'देखें कौन सही है', gu: 'જુઓ કોણ યોગ્ય છે', es: 'Mira quién encaja' },
  'Every possible buyer it finds lands here, with a match score from 0 to 100 and the reasons behind it.': {
    hi: 'मिला हर संभावित खरीदार यहाँ आता है, 0 से 100 तक के मैच स्कोर और उसके कारणों के साथ।',
    gu: 'મળેલો દરેક સંભવિત ખરીદદાર અહીં આવે છે, 0 થી 100 સુધીના મેચ સ્કોર અને તેના કારણો સાથે.',
    es: 'Cada posible comprador que encuentra llega aquí, con una puntuación de 0 a 100 y sus motivos.'
  },
  'Open one to read the post they wrote': {
    hi: 'उनकी लिखी पोस्ट पढ़ने के लिए एक खोलें',
    gu: 'તેમણે લખેલી પોસ્ટ વાંચવા એક ખોલો',
    es: 'Abre uno para leer lo que escribió'
  },
  'Find contact details from their public website': {
    hi: 'उनकी सार्वजनिक वेबसाइट से संपर्क विवरण खोजें',
    gu: 'તેમની જાહેર વેબસાઇટ પરથી સંપર્ક વિગતો શોધો',
    es: 'Busca sus datos de contacto en su web pública'
  },
  'Add the good ones to a campaign': {
    hi: 'अच्छे खरीदारों को कैंपेन में जोड़ें',
    gu: 'સારા ખરીદદારોને ઝુંબેશમાં ઉમેરો',
    es: 'Añade los buenos a una campaña'
  },
  'You spend your time on the best matches first.': {
    hi: 'आपका समय पहले सबसे अच्छे मैच पर लगता है।',
    gu: 'તમારો સમય પહેલા શ્રેષ્ઠ મેચ પર જાય છે.',
    es: 'Dedicas tu tiempo primero a los que mejor encajan.'
  },
  'Practise first': { hi: 'पहले अभ्यास करें', gu: 'પહેલા અભ્યાસ કરો', es: 'Practica primero' },
  'Talk to your own AI sales agent in the browser, exactly as a buyer would hear it. Speak or type, in your language.': {
    hi: 'अपने AI सेल्स एजेंट से ब्राउज़र में बात करें, ठीक वैसे जैसे खरीदार सुनेगा। अपनी भाषा में बोलें या लिखें।',
    gu: 'તમારા AI સેલ્સ એજન્ટ સાથે બ્રાઉઝરમાં વાત કરો, બરાબર જેમ ખરીદદાર સાંભળશે. તમારી ભાષામાં બોલો અથવા લખો.',
    es: 'Habla con tu propio agente de ventas de IA en el navegador, tal como lo oiría un comprador. Habla o escribe, en tu idioma.'
  },
  'Free, and nobody real is called': {
    hi: 'मुफ़्त, और किसी असली व्यक्ति को कॉल नहीं होती',
    gu: 'મફત, અને કોઈ અસલી વ્યક્તિને કૉલ થતો નથી',
    es: 'Gratis, y no se llama a nadie de verdad'
  },
  'It only says what you approved about your business': {
    hi: 'यह आपके व्यवसाय के बारे में वही कहता है जो आपने मंज़ूर किया',
    gu: 'તે તમારા વ્યવસાય વિશે ફક્ત તમે મંજૂર કરેલું જ કહે છે',
    es: 'Solo dice lo que aprobaste sobre tu negocio'
  },
  'Got something wrong? Fix your details in Settings': {
    hi: 'कुछ गलत कहा? सेटिंग्स में अपनी जानकारी ठीक करें',
    gu: 'કંઈ ખોટું કહ્યું? સેટિંગ્સમાં તમારી વિગતો સુધારો',
    es: '¿Dijo algo mal? Corrige tus datos en Ajustes'
  },
  'You know what buyers will hear before any call goes out.': {
    hi: 'कोई भी कॉल जाने से पहले आप जानते हैं कि खरीदार क्या सुनेंगे।',
    gu: 'કોઈ પણ કૉલ જાય તે પહેલાં તમે જાણો છો કે ખરીદદારો શું સાંભળશે.',
    es: 'Sabes lo que oirán los compradores antes de que salga ninguna llamada.'
  },
  'Let the AI call': { hi: 'AI को कॉल करने दें', gu: 'AI ને કૉલ કરવા દો', es: 'Deja que llame la IA' },
  'A campaign is a list of buyers your AI agent calls for you. It says it is your assistant and that the call is recorded.': {
    hi: 'कैंपेन खरीदारों की एक सूची है जिन्हें आपका AI एजेंट आपके लिए कॉल करता है। वह बताता है कि वह आपका सहायक है और कॉल रिकॉर्ड हो रही है।',
    gu: 'ઝુંબેશ એ ખરીદદારોની યાદી છે જેમને તમારો AI એજન્ટ તમારા માટે કૉલ કરે છે. તે કહે છે કે તે તમારો સહાયક છે અને કૉલ રેકોર્ડ થાય છે.',
    es: 'Una campaña es una lista de compradores a los que tu agente de IA llama por ti. Dice que es tu asistente y que la llamada se graba.'
  },
  'It calls only the people in the campaign': {
    hi: 'यह केवल कैंपेन के लोगों को कॉल करता है',
    gu: 'તે ફક્ત ઝુંબેશના લોકોને જ કૉલ કરે છે',
    es: 'Solo llama a las personas de la campaña'
  },
  'Only at the hours you choose, skipping Do-Not-Call numbers': {
    hi: 'केवल आपके चुने समय पर, डू-नॉट-कॉल नंबर छोड़कर',
    gu: 'ફક્ત તમે પસંદ કરેલા સમયે, ડુ-નોટ-કૉલ નંબર છોડીને',
    es: 'Solo en las horas que elijas, saltando los números de No llamar'
  },
  'Calling unlocks once your business details are approved': {
    hi: 'आपके व्यवसाय की जानकारी मंज़ूर होने पर कॉलिंग चालू होती है',
    gu: 'તમારા વ્યવસાયની વિગતો મંજૂર થયા પછી કૉલિંગ ચાલુ થાય છે',
    es: 'Las llamadas se activan cuando se aprueban los datos de tu negocio'
  },
  'Many first conversations happen without you dialling once.': {
    hi: 'आपके एक बार भी नंबर मिलाए बिना कई पहली बातचीत हो जाती हैं।',
    gu: 'તમે એક વાર પણ નંબર લગાડ્યા વિના ઘણી પહેલી વાતચીત થઈ જાય છે.',
    es: 'Muchas primeras conversaciones ocurren sin que marques ni una vez.'
  },
  'See how each call went': { hi: 'देखें हर कॉल कैसी रही', gu: 'જુઓ દરેક કૉલ કેવો રહ્યો', es: 'Mira cómo fue cada llamada' },
  'After every call you get the whole conversation written out, a short summary, and what the buyer wants next.': {
    hi: 'हर कॉल के बाद आपको पूरी बातचीत लिखी हुई, एक छोटा सारांश, और खरीदार आगे क्या चाहता है, मिलता है।',
    gu: 'દરેક કૉલ પછી તમને આખી વાતચીત લખેલી, ટૂંકો સારાંશ, અને ખરીદદાર આગળ શું ઇચ્છે છે તે મળે છે.',
    es: 'Tras cada llamada tienes la conversación entera por escrito, un breve resumen y lo que quiere el comprador después.'
  },
  'Read the transcript or play the recording': {
    hi: 'बातचीत पढ़ें या रिकॉर्डिंग सुनें',
    gu: 'વાતચીત વાંચો અથવા રેકોર્ડિંગ સાંભળો',
    es: 'Lee la transcripción o escucha la grabación'
  },
  'See who asked to be called back, and when': {
    hi: 'देखें किसने और कब वापस कॉल करने को कहा',
    gu: 'જુઓ કોણે અને ક્યારે પાછો કૉલ કરવા કહ્યું',
    es: 'Mira quién pidió que le llamen y cuándo'
  },
  'If a buyer asks for a person, the call can come to you': {
    hi: 'अगर खरीदार किसी व्यक्ति से बात करना चाहे, तो कॉल आप तक आ सकती है',
    gu: 'જો ખરીદદાર કોઈ વ્યક્તિ સાથે વાત કરવા માંગે, તો કૉલ તમારી પાસે આવી શકે છે',
    es: 'Si un comprador pide hablar con una persona, la llamada puede pasarte a ti'
  },
  'Nothing a buyer says gets lost.': {
    hi: 'खरीदार की कही कोई बात नहीं छूटती।',
    gu: 'ખરીદદારે કહેલી કોઈ વાત ખોવાતી નથી.',
    es: 'No se pierde nada de lo que dice un comprador.'
  },
  'People who said yes': { hi: 'जिन्होंने हाँ कहा', gu: 'જેમણે હા કહી', es: 'Quienes dijeron que sí' },
  'Buyers who asked for a meeting, a price or a proposal on a call are collected here. The AI stops calling them, so you take over.': {
    hi: 'जिन खरीदारों ने कॉल पर मीटिंग, कीमत या प्रस्ताव माँगा, वे यहाँ इकट्ठा होते हैं। AI उन्हें कॉल करना बंद कर देता है, ताकि आप आगे संभालें।',
    gu: 'જે ખરીદદારોએ કૉલ પર મીટિંગ, કિંમત અથવા પ્રસ્તાવ માંગ્યો, તે અહીં ભેગા થાય છે. AI તેમને કૉલ કરવાનું બંધ કરે છે, જેથી તમે આગળ સંભાળો.',
    es: 'Aquí se reúnen los compradores que pidieron una reunión, un precio o una propuesta en una llamada. La IA deja de llamarles para que tú tomes el relevo.'
  },
  'Call back the most interested first': {
    hi: 'सबसे ज़्यादा रुचि वालों को पहले कॉल करें',
    gu: 'સૌથી વધુ રસ ધરાવનારને પહેલા કૉલ કરો',
    es: 'Llama primero a los más interesados'
  },
  'See what each one needs and the next step': {
    hi: 'देखें हर किसी को क्या चाहिए और अगला कदम क्या है',
    gu: 'જુઓ દરેકને શું જોઈએ છે અને આગળનું પગલું શું છે',
    es: 'Mira qué necesita cada uno y el siguiente paso'
  },
  'This is where calls turn into customers.': {
    hi: 'यहीं कॉल ग्राहकों में बदलती हैं।',
    gu: 'અહીં જ કૉલ ગ્રાહકોમાં બદલાય છે.',
    es: 'Aquí es donde las llamadas se convierten en clientes.'
  },
  'You are ready': { hi: 'आप तैयार हैं', gu: 'તમે તૈયાર છો', es: 'Ya estás listo' },
  'That is the whole journey: find, check, practise, call, review and follow up. Start with the first step. It takes about a minute.': {
    hi: 'यही पूरा सफ़र है: खोजें, जाँचें, अभ्यास करें, कॉल करें, समीक्षा करें और फ़ॉलो-अप करें। पहले चरण से शुरू करें। इसमें लगभग एक मिनट लगता है।',
    gu: 'આ જ આખી સફર છે: શોધો, તપાસો, અભ્યાસ કરો, કૉલ કરો, સમીક્ષા કરો અને ફોલો-અપ કરો. પહેલા પગલાથી શરૂ કરો. તેમાં લગભગ એક મિનિટ લાગે છે.',
    es: 'Ese es todo el recorrido: buscar, revisar, practicar, llamar, repasar y hacer seguimiento. Empieza por el primer paso. Lleva un minuto.'
  },
  'Replay this any time with Website walkthrough at the top': {
    hi: 'ऊपर "वेबसाइट वॉकथ्रू" से इसे कभी भी दोबारा देखें',
    gu: 'ઉપર "વેબસાઇટ વોકથ્રૂ" થી તેને ગમે ત્યારે ફરી જુઓ',
    es: 'Repítelo cuando quieras con «Recorrido del sitio» arriba'
  },
  'Find my first buyers': { hi: 'मेरे पहले खरीदार खोजें', gu: 'મારા પહેલા ખરીદદારો શોધો', es: 'Encontrar mis primeros compradores' },
  'Show my progress': { hi: 'मेरी प्रगति दिखाएँ', gu: 'મારી પ્રગતિ બતાવો', es: 'Ver mi progreso' },

  // The Overview page's three buttons
  'Button on your Overview page': { hi: 'आपके अवलोकन पेज पर बटन', gu: 'તમારા ઝાંખી પેજ પરનું બટન', es: 'Botón en tu página de Resumen' },
  'Shortcut: find buyers now': { hi: 'शॉर्टकट: अभी खरीदार खोजें', gu: 'શૉર્ટકટ: હમણાં ખરીદદારો શોધો', es: 'Atajo: busca compradores ya' },
  'This button opens Lead Discovery straight away, so you can start your first search from here.': {
    hi: 'यह बटन सीधे लीड डिस्कवरी खोलता है, ताकि आप अपनी पहली खोज यहीं से शुरू कर सकें।',
    gu: 'આ બટન સીધું લીડ શોધ ખોલે છે, જેથી તમે તમારી પહેલી શોધ અહીંથી જ શરૂ કરી શકો.',
    es: 'Este botón abre Descubrir leads al instante, para que empieces tu primera búsqueda desde aquí.'
  },
  'The same search as Lead Discovery in the menu': {
    hi: 'मेनू की लीड डिस्कवरी वाली ही खोज',
    gu: 'મેનૂમાંની લીડ શોધ જેવી જ શોધ',
    es: 'La misma búsqueda que Descubrir leads en el menú'
  },
  'Your first possible buyers, a minute from now.': {
    hi: 'आपके पहले संभावित खरीदार, बस एक मिनट में।',
    gu: 'તમારા પહેલા સંભવિત ખરીદદારો, બસ એક મિનિટમાં.',
    es: 'Tus primeros posibles compradores, en un minuto.'
  },
  'Already have a list?': { hi: 'पहले से सूची है?', gu: 'પહેલેથી યાદી છે?', es: '¿Ya tienes una lista?' },
  'Bring in buyers you already know from a spreadsheet. They join your leads, ready to check and call.': {
    hi: 'जिन खरीदारों को आप पहले से जानते हैं, उन्हें स्प्रेडशीट से लाएँ। वे आपकी लीड में जुड़ जाते हैं, जाँचने और कॉल करने के लिए तैयार।',
    gu: 'જે ખરીદદારોને તમે પહેલેથી ઓળખો છો તેમને સ્પ્રેડશીટમાંથી લાવો. તે તમારી લીડમાં જોડાય છે, તપાસવા અને કૉલ કરવા તૈયાર.',
    es: 'Trae desde una hoja de cálculo a compradores que ya conoces. Se suman a tus leads, listos para revisar y llamar.'
  },
  'Upload a .csv or Excel file, up to 5,000 rows': {
    hi: '.csv या Excel फ़ाइल अपलोड करें, 5,000 पंक्तियों तक',
    gu: '.csv અથવા Excel ફાઇલ અપલોડ કરો, 5,000 પંક્તિઓ સુધી',
    es: 'Sube un archivo .csv o Excel, de hasta 5.000 filas'
  },
  'Each row needs a phone number or an email': {
    hi: 'हर पंक्ति में फ़ोन नंबर या ईमेल होना चाहिए',
    gu: 'દરેક પંક્તિમાં ફોન નંબર અથવા ઇમેઇલ જોઈએ',
    es: 'Cada fila necesita un teléfono o un correo'
  },
  'You match the columns before anything is saved': {
    hi: 'कुछ भी सहेजने से पहले आप कॉलम मिलाते हैं',
    gu: 'કંઈ પણ સાચવાય તે પહેલાં તમે કૉલમ મેળવો છો',
    es: 'Emparejas las columnas antes de guardar nada'
  },
  'Your existing contacts get the same AI agent.': {
    hi: 'आपके मौजूदा संपर्कों को भी वही AI एजेंट मिलता है।',
    gu: 'તમારા હાલના સંપર્કોને પણ એ જ AI એજન્ટ મળે છે.',
    es: 'Tus contactos de siempre tienen el mismo agente de IA.'
  },
  'Start calling': { hi: 'कॉल करना शुरू करें', gu: 'કૉલ કરવાનું શરૂ કરો', es: 'Empieza a llamar' },
  'Create a campaign: pick the buyers, choose the calling hours, and your AI agent calls them for you.': {
    hi: 'एक कैंपेन बनाएँ: खरीदार चुनें, कॉल का समय चुनें, और आपका AI एजेंट आपके लिए उन्हें कॉल करता है।',
    gu: 'એક ઝુંબેશ બનાવો: ખરીદદારો પસંદ કરો, કૉલનો સમય પસંદ કરો, અને તમારો AI એજન્ટ તમારા માટે તેમને કૉલ કરે છે.',
    es: 'Crea una campaña: elige a los compradores y el horario, y tu agente de IA les llama por ti.'
  },
  'You choose who is called and when': {
    hi: 'किसे और कब कॉल हो, आप चुनते हैं',
    gu: 'કોને અને ક્યારે કૉલ થાય, તે તમે પસંદ કરો છો',
    es: 'Tú eliges a quién se llama y cuándo'
  },
  'Do-Not-Call numbers are always skipped': {
    hi: 'डू-नॉट-कॉल नंबर हमेशा छोड़ दिए जाते हैं',
    gu: 'ડુ-નોટ-કૉલ નંબર હંમેશા છોડી દેવાય છે',
    es: 'Los números de No llamar siempre se saltan'
  },
  'Your AI agent starts the conversations, so you do not have to.': {
    hi: 'बातचीत आपका AI एजेंट शुरू करता है, आपको नहीं करनी पड़ती।',
    gu: 'વાતચીત તમારો AI એજન્ટ શરૂ કરે છે, તમારે કરવી પડતી નથી.',
    es: 'Tu agente de IA empieza las conversaciones, para que tú no tengas que hacerlo.'
  },

  // Freelancer steps
  'Tell KHOJ your skills. It searches freelance sites, job boards and tenders for clients asking for exactly that.': {
    hi: 'KHOJ को अपने कौशल बताएँ। यह फ्रीलांस साइटों, जॉब बोर्ड और टेंडर में ठीक वही माँगने वाले क्लाइंट खोजता है।',
    gu: 'KHOJ ને તમારી કુશળતા કહો. તે ફ્રીલાન્સ સાઇટ્સ, જોબ બોર્ડ અને ટેન્ડરમાં બરાબર તે જ માંગતા ક્લાયન્ટ શોધે છે.',
    es: 'Dile a KHOJ tus habilidades. Busca en sitios freelance, bolsas de empleo y licitaciones clientes que piden justo eso.'
  },
  'Every result links to the real post': {
    hi: 'हर परिणाम असली पोस्ट से जुड़ा है',
    gu: 'દરેક પરિણામ અસલી પોસ્ટ સાથે જોડાયેલું છે',
    es: 'Cada resultado enlaza a la publicación real'
  },
  'You reach clients who already need what you do.': {
    hi: 'आप उन क्लाइंट तक पहुँचते हैं जिन्हें पहले से आपके काम की ज़रूरत है।',
    gu: 'તમે એવા ક્લાયન્ટ સુધી પહોંચો છો જેમને પહેલેથી તમારા કામની જરૂર છે.',
    es: 'Llegas a clientes que ya necesitan lo que haces.'
  },
  'Check the fit': { hi: 'मेल जाँचें', gu: 'મેળ તપાસો', es: 'Mira si encaja' },
  'Each opportunity shows what the client needs and a match score that explains why it suits you.': {
    hi: 'हर अवसर बताता है कि क्लाइंट को क्या चाहिए और एक मैच स्कोर जो समझाता है कि यह आपके लिए क्यों सही है।',
    gu: 'દરેક તક બતાવે છે કે ક્લાયન્ટને શું જોઈએ છે અને એક મેચ સ્કોર જે સમજાવે છે કે તે તમારા માટે કેમ યોગ્ય છે.',
    es: 'Cada oportunidad muestra lo que necesita el cliente y una puntuación que explica por qué te conviene.'
  },
  'Read the original post': { hi: 'मूल पोस्ट पढ़ें', gu: 'મૂળ પોસ્ટ વાંચો', es: 'Lee la publicación original' },
  'Use the short pitch written for you': {
    hi: 'आपके लिए लिखा छोटा पिच इस्तेमाल करें',
    gu: 'તમારા માટે લખેલી ટૂંકી પિચ વાપરો',
    es: 'Usa la breve propuesta escrita para ti'
  },
  'You apply where you are most likely to win.': {
    hi: 'आप वहाँ आवेदन करते हैं जहाँ जीतने की सबसे ज़्यादा संभावना है।',
    gu: 'તમે ત્યાં અરજી કરો છો જ્યાં જીતવાની સૌથી વધુ શક્યતા છે.',
    es: 'Te presentas donde más probabilidades tienes de ganar.'
  },
  'Companies who want you': { hi: 'आपको चाहने वाली कंपनियाँ', gu: 'તમને ઇચ્છતી કંપનીઓ', es: 'Empresas que te quieren' },
  'When a company wants to work with you, your personal AI agent answers its first questions for you.': {
    hi: 'जब कोई कंपनी आपके साथ काम करना चाहती है, तो आपका निजी AI एजेंट आपके लिए उसके पहले सवालों के जवाब देता है।',
    gu: 'જ્યારે કોઈ કંપની તમારી સાથે કામ કરવા માંગે છે, ત્યારે તમારો અંગત AI એજન્ટ તમારા માટે તેના પહેલા પ્રશ્નોના જવાબ આપે છે.',
    es: 'Cuando una empresa quiere trabajar contigo, tu agente de IA personal responde por ti a sus primeras preguntas.'
  },
  'Read every conversation here': { hi: 'हर बातचीत यहाँ पढ़ें', gu: 'દરેક વાતચીત અહીં વાંચો', es: 'Lee cada conversación aquí' },
  'See which companies are interested': {
    hi: 'देखें कौन-सी कंपनियाँ रुचि रखती हैं',
    gu: 'જુઓ કઈ કંપનીઓ રસ ધરાવે છે',
    es: 'Mira qué empresas están interesadas'
  },
  'You never miss an interested client.': {
    hi: 'आप कोई इच्छुक क्लाइंट नहीं चूकते।',
    gu: 'તમે કોઈ રસ ધરાવતો ક્લાયન્ટ ચૂકતા નથી.',
    es: 'Nunca pierdes a un cliente interesado.'
  },
  'This is everything your AI agent knows about you. The better it is, the better your matches.': {
    hi: 'यह वह सब है जो आपका AI एजेंट आपके बारे में जानता है। यह जितना अच्छा, आपके मैच उतने अच्छे।',
    gu: 'આ તે બધું છે જે તમારો AI એજન્ટ તમારા વિશે જાણે છે. તે જેટલું સારું, તમારા મેચ એટલા સારા.',
    es: 'Esto es todo lo que tu agente de IA sabe de ti. Cuanto mejor sea, mejores serán tus coincidencias.'
  },
  'Keep your skills and experience up to date': {
    hi: 'अपने कौशल और अनुभव अपडेट रखें',
    gu: 'તમારી કુશળતા અને અનુભવ અપડેટ રાખો',
    es: 'Mantén al día tus habilidades y experiencia'
  },
  'Choose whether companies can find you': {
    hi: 'चुनें कि कंपनियाँ आपको ढूँढ सकें या नहीं',
    gu: 'પસંદ કરો કે કંપનીઓ તમને શોધી શકે કે નહીં',
    es: 'Elige si las empresas pueden encontrarte'
  },
  'A clear profile wins more work.': {
    hi: 'साफ़ प्रोफ़ाइल से ज़्यादा काम मिलता है।',
    gu: 'સ્પષ્ટ પ્રોફાઇલથી વધુ કામ મળે છે.',
    es: 'Un perfil claro consigue más trabajo.'
  },
  'That is the whole journey: find work, check the fit, get contacted and win. Start with the first step.': {
    hi: 'यही पूरा सफ़र है: काम खोजें, मेल जाँचें, संपर्क पाएँ और काम पाएँ। पहले चरण से शुरू करें।',
    gu: 'આ જ આખી સફર છે: કામ શોધો, મેળ તપાસો, સંપર્ક મેળવો અને કામ મેળવો. પહેલા પગલાથી શરૂ કરો.',
    es: 'Ese es todo el recorrido: buscar trabajo, ver si encaja, recibir contactos y ganar. Empieza por el primer paso.'
  },
  'Find my first gig': { hi: 'मेरा पहला काम खोजें', gu: 'મારું પહેલું કામ શોધો', es: 'Encontrar mi primer encargo' },
  'Go to my profile': { hi: 'मेरी प्रोफ़ाइल पर जाएँ', gu: 'મારી પ્રોફાઇલ પર જાઓ', es: 'Ir a mi perfil' },

  // ── Live transfer: the switch where AI calls are placed (TransferSwitch) ──
  'Transfers on': { hi: 'ट्रांसफ़र चालू', gu: 'ટ્રાન્સફર ચાલુ', es: 'Transferencias activas' },
  'Transfers off': { hi: 'ट्रांसफ़र बंद', gu: 'ટ્રાન્સફર બંધ', es: 'Transferencias desactivadas' },
  'You are taking live transfers. Tap to stop.': {
    hi: 'आप लाइव ट्रांसफ़र ले रहे हैं। रोकने के लिए टैप करें।',
    gu: 'તમે લાઇવ ટ્રાન્સફર લઈ રહ્યા છો. બંધ કરવા ટૅપ કરો.',
    es: 'Estás recibiendo transferencias en directo. Toca para parar.'
  },
  'Live transfers are off. Tap to take them.': {
    hi: 'लाइव ट्रांसफ़र बंद हैं। लेने के लिए टैप करें।',
    gu: 'લાઇવ ટ્રાન્સફર બંધ છે. લેવા માટે ટૅપ કરો.',
    es: 'Las transferencias en directo están desactivadas. Toca para recibirlas.'
  },

  // ── Live transfer: Settings → Calling ──
  'Your phone rings first and you hear who is waiting and why. Press 1 to take the call and the AI steps out. If you do not press 1, the AI comes back on the line and arranges a call back, so the caller is never dropped.': {
    hi: 'पहले आपका फ़ोन बजता है और आप सुनते हैं कि कौन इंतज़ार कर रहा है और क्यों। कॉल लेने के लिए 1 दबाएँ, फिर AI हट जाता है। 1 न दबाने पर AI लाइन पर लौटकर कॉल बैक तय करता है, इसलिए कॉल करने वाले की कॉल कभी नहीं कटती।',
    gu: 'પહેલા તમારો ફોન વાગે છે અને તમે સાંભળો છો કે કોણ રાહ જુએ છે અને કેમ. કૉલ લેવા 1 દબાવો, પછી AI હટી જાય છે. 1 ન દબાવો તો AI લાઇન પર પાછો આવીને કૉલ બેક નક્કી કરે છે, તેથી કૉલ કરનારનો કૉલ ક્યારેય કપાતો નથી.',
    es: 'Primero suena tu teléfono y oyes quién espera y por qué. Pulsa 1 para atender y la IA se retira. Si no pulsas 1, la IA vuelve a la línea y acuerda una llamada de vuelta, así que nadie se queda colgado.'
  },
  'Live transfers are on. A caller who asks for a person is put through to you now.': {
    hi: 'लाइव ट्रांसफ़र चालू हैं। जो कॉलर किसी व्यक्ति से बात करना चाहता है, उसे अभी आपसे जोड़ा जाएगा।',
    gu: 'લાઇવ ટ્રાન્સફર ચાલુ છે. જે કૉલર કોઈ વ્યક્તિ સાથે વાત કરવા માંગે છે તેને અત્યારે તમારી સાથે જોડવામાં આવશે.',
    es: 'Las transferencias en directo están activas. Quien pida hablar con una persona te será pasado ahora.'
  },
  'Outside your transfer hours. Callers who ask for a person are promised a call back.': {
    hi: 'आपके ट्रांसफ़र समय से बाहर। जो कॉलर किसी व्यक्ति से बात करना चाहते हैं, उनसे कॉल बैक का वादा किया जाता है।',
    gu: 'તમારા ટ્રાન્સફર સમયની બહાર. જે કૉલર કોઈ વ્યક્તિ સાથે વાત કરવા માંગે છે તેમને કૉલ બેકનું વચન અપાય છે.',
    es: 'Fuera de tu horario de transferencias. A quien pida hablar con una persona se le promete una llamada de vuelta.'
  },
  'Live transfers are off. Callers who ask for a person are promised a call back.': {
    hi: 'लाइव ट्रांसफ़र बंद हैं। जो कॉलर किसी व्यक्ति से बात करना चाहते हैं, उनसे कॉल बैक का वादा किया जाता है।',
    gu: 'લાઇવ ટ્રાન્સફર બંધ છે. જે કૉલર કોઈ વ્યક્તિ સાથે વાત કરવા માંગે છે તેમને કૉલ બેકનું વચન અપાય છે.',
    es: 'Las transferencias en directo están desactivadas. A quien pida hablar con una persona se le promete una llamada de vuelta.'
  },
  'Who answers': { hi: 'कौन जवाब देगा', gu: 'કોણ જવાબ આપશે', es: 'Quién atiende' },
  'e.g. Parva': { hi: 'जैसे Parva', gu: 'જેમ કે Parva', es: 'p. ej. Parva' },
  'I am taking live transfers': { hi: 'मैं लाइव ट्रांसफ़र ले रहा/रही हूँ', gu: 'હું લાઇવ ટ્રાન્સફર લઉં છું', es: 'Estoy recibiendo transferencias en directo' },
  'Turn this off when you cannot pick up. You can also switch it when you place an AI call.': {
    hi: 'जब आप फ़ोन न उठा सकें तब इसे बंद करें। AI कॉल लगाते समय भी आप इसे बदल सकते हैं।',
    gu: 'જ્યારે તમે ફોન ઉપાડી ન શકો ત્યારે આ બંધ કરો. AI કૉલ કરતી વખતે પણ તમે તેને બદલી શકો છો.',
    es: 'Desactívalo cuando no puedas atender. También puedes cambiarlo al hacer una llamada con IA.'
  },
  'Only during set hours': { hi: 'केवल तय समय में', gu: 'ફક્ત નક્કી કરેલા સમયમાં', es: 'Solo en un horario' },
  'Outside these hours the AI promises a call back instead of putting the caller through.': {
    hi: 'इस समय के बाहर AI कॉलर को जोड़ने की बजाय कॉल बैक का वादा करता है।',
    gu: 'આ સમયની બહાર AI કૉલરને જોડવાને બદલે કૉલ બેકનું વચન આપે છે.',
    es: 'Fuera de este horario la IA promete una llamada de vuelta en lugar de pasar la llamada.'
  },
  From: { hi: 'से', gu: 'થી', es: 'Desde' },
  Until: { hi: 'तक', gu: 'સુધી', es: 'Hasta' },
  'Weekdays only': { hi: 'केवल सप्ताह के कार्यदिवस', gu: 'ફક્ત અઠવાડિયાના કામકાજના દિવસો', es: 'Solo entre semana' },

  // ── Live transfer: the call page (CallDetailPage) ──
  'A person': { hi: 'एक व्यक्ति', gu: 'એક વ્યક્તિ', es: 'Una persona' },
  'Putting the call through to {who}…': {
    hi: 'कॉल {who} से जोड़ी जा रही है…',
    gu: 'કૉલ {who} સાથે જોડાઈ રહ્યો છે…',
    es: 'Pasando la llamada a {who}…'
  },
  'the call ended during the transfer': {
    hi: 'ट्रांसफ़र के दौरान कॉल समाप्त हो गई',
    gu: 'ટ્રાન્સફર દરમિયાન કૉલ પૂરો થયો',
    es: 'la llamada terminó durante la transferencia'
  },
  '{who} took the call. The AI stepped out.': {
    hi: '{who} ने कॉल ली। AI बातचीत से हट गया।',
    gu: '{who} એ કૉલ લીધો. AI વાતચીતમાંથી હટી ગયો.',
    es: '{who} atendió la llamada. La IA se retiró.'
  },
  '{who} could not take the call. The AI came back on the line.': {
    hi: '{who} कॉल नहीं ले सके। AI लाइन पर लौट आया।',
    gu: '{who} કૉલ લઈ શક્યા નહીં. AI લાઇન પર પાછો આવ્યો.',
    es: '{who} no pudo atender. La IA volvió a la línea.'
  },
  '1 was not pressed': { hi: '1 नहीं दबाया गया', gu: '1 દબાવવામાં આવ્યું નહીં', es: 'no se pulsó 1' },
  'no answer': { hi: 'कोई जवाब नहीं', gu: 'કોઈ જવાબ નહીં', es: 'sin respuesta' },
  'line busy': { hi: 'लाइन व्यस्त', gu: 'લાઇન વ્યસ્ત', es: 'línea ocupada' },
  'number could not be reached': { hi: 'नंबर तक नहीं पहुँचा जा सका', gu: 'નંબર સુધી પહોંચી શકાયું નહીં', es: 'no se pudo contactar el número' }
};
