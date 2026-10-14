import type { Translation } from '../i18n-text';

// The first-visit guided tour, and live transfers to a person (the top-bar switch,
// Settings → Calling and the transfer steps on the call page).
export const TEXT_GUIDE: Record<string, Translation> = {
  // ── Guided tour (GuidedTour) ──
  'Guided tour': { hi: 'गाइडेड टूर', gu: 'માર્ગદર્શિત પ્રવાસ', es: 'Visita guiada' },
  'New here? Take a quick tour': {
    hi: 'पहली बार आए हैं? एक छोटा टूर लें',
    gu: 'પહેલી વાર આવ્યા છો? એક નાનો પ્રવાસ કરો',
    es: '¿Eres nuevo? Haz una visita rápida'
  },
  'In four short steps we show you where to find buyers, how to check them, and how your AI agent talks to them. It takes about a minute.': {
    hi: 'चार छोटे चरणों में हम दिखाएँगे कि खरीदार कहाँ मिलते हैं, उन्हें कैसे जाँचें, और आपका AI एजेंट उनसे कैसे बात करता है। इसमें लगभग एक मिनट लगता है।',
    gu: 'ચાર નાના પગલાંમાં અમે બતાવીશું કે ખરીદદારો ક્યાં મળે છે, તેમને કેવી રીતે તપાસવા, અને તમારો AI એજન્ટ તેમની સાથે કેવી રીતે વાત કરે છે. તેમાં લગભગ એક મિનિટ લાગે છે.',
    es: 'En cuatro pasos cortos te mostramos dónde encontrar compradores, cómo revisarlos y cómo les habla tu agente de IA. Tarda alrededor de un minuto.'
  },
  'You can replay it any time from the Website walkthrough button at the top.': {
    hi: 'आप इसे कभी भी ऊपर दिए "वेबसाइट वॉकथ्रू" बटन से दोबारा देख सकते हैं।',
    gu: 'તમે તેને ગમે ત્યારે ઉપરના "વેબસાઇટ વોકથ્રૂ" બટનથી ફરી જોઈ શકો છો.',
    es: 'Puedes repetirla cuando quieras desde el botón «Recorrido del sitio» de arriba.'
  },
  'No thanks': { hi: 'नहीं, धन्यवाद', gu: 'ના, આભાર', es: 'No, gracias' },
  'Show me around': { hi: 'मुझे दिखाइए', gu: 'મને બતાવો', es: 'Muéstrame' },
  'Step {n} of {total}': { hi: 'चरण {n} / {total}', gu: 'પગલું {n} / {total}', es: 'Paso {n} de {total}' },
  'Skip tour': { hi: 'टूर छोड़ें', gu: 'પ્રવાસ છોડો', es: 'Saltar la visita' },
  Skip: { hi: 'छोड़ें', gu: 'છોડો', es: 'Saltar' },
  Next: { hi: 'आगे', gu: 'આગળ', es: 'Siguiente' },
  Finish: { hi: 'पूरा करें', gu: 'પૂર્ણ કરો', es: 'Terminar' },
  'Website walkthrough': { hi: 'वेबसाइट वॉकथ्रू', gu: 'વેબસાઇટ વોકથ્રૂ', es: 'Recorrido del sitio' },

  // Company steps
  'Step 1 · Find buyers': { hi: 'चरण 1 · खरीदार खोजें', gu: 'પગલું 1 · ખરીદદારો શોધો', es: 'Paso 1 · Encuentra compradores' },
  'Lead Discovery searches public tenders, job boards and online communities for people asking for what you sell. Every result links to the original post, so you can check it yourself.': {
    hi: 'लीड डिस्कवरी सार्वजनिक टेंडर, जॉब बोर्ड और ऑनलाइन समुदायों में उन लोगों को खोजती है जो वही माँग रहे हैं जो आप बेचते हैं। हर परिणाम मूल पोस्ट से जुड़ा होता है, ताकि आप खुद जाँच सकें।',
    gu: 'લીડ શોધ જાહેર ટેન્ડર, જોબ બોર્ડ અને ઓનલાઇન સમુદાયોમાં એવા લોકોને શોધે છે જે તમે વેચો છો તે માંગે છે. દરેક પરિણામ મૂળ પોસ્ટ સાથે જોડાયેલું છે, જેથી તમે જાતે તપાસી શકો.',
    es: 'Descubrir leads busca en licitaciones públicas, bolsas de empleo y comunidades en línea a personas que piden lo que vendes. Cada resultado enlaza a la publicación original, para que puedas comprobarla tú mismo.'
  },
  'Step 2 · Check your leads': { hi: 'चरण 2 · अपनी लीड जाँचें', gu: 'પગલું 2 · તમારી લીડ તપાસો', es: 'Paso 2 · Revisa tus leads' },
  'Each lead shows who is asking, what they need, and a score that explains why it fits you. Open one to see the original post and the contact details found for it.': {
    hi: 'हर लीड बताती है कि कौन पूछ रहा है, उसे क्या चाहिए, और एक स्कोर जो समझाता है कि यह आपके लिए क्यों सही है। मूल पोस्ट और मिले संपर्क विवरण देखने के लिए कोई लीड खोलें।',
    gu: 'દરેક લીડ બતાવે છે કે કોણ પૂછે છે, તેમને શું જોઈએ છે, અને એક સ્કોર જે સમજાવે છે કે તે તમારા માટે કેમ યોગ્ય છે. મૂળ પોસ્ટ અને મળેલી સંપર્ક વિગતો જોવા માટે લીડ ખોલો.',
    es: 'Cada lead muestra quién pregunta, qué necesita y una puntuación que explica por qué encaja contigo. Abre uno para ver la publicación original y los datos de contacto encontrados.'
  },
  'Step 3 · Hear your AI agent': { hi: 'चरण 3 · अपने AI एजेंट को सुनें', gu: 'પગલું 3 · તમારા AI એજન્ટને સાંભળો', es: 'Paso 3 · Escucha a tu agente de IA' },
  'Talk to your AI sales agent in the browser before it calls anyone. Speak or type, in your own language. It only says what you have approved.': {
    hi: 'किसी को कॉल करने से पहले अपने AI सेल्स एजेंट से ब्राउज़र में बात करें। अपनी भाषा में बोलें या लिखें। यह वही कहता है जो आपने मंज़ूर किया है।',
    gu: 'કોઈને કૉલ કરે તે પહેલાં તમારા AI સેલ્સ એજન્ટ સાથે બ્રાઉઝરમાં વાત કરો. તમારી ભાષામાં બોલો અથવા લખો. તે ફક્ત તમે મંજૂર કરેલું જ કહે છે.',
    es: 'Habla con tu agente de ventas de IA en el navegador antes de que llame a nadie. Habla o escribe, en tu idioma. Solo dice lo que tú has aprobado.'
  },
  'Step 4 · Meet interested buyers': { hi: 'चरण 4 · इच्छुक खरीदारों से मिलें', gu: 'પગલું 4 · રસ ધરાવતા ખરીદદારોને મળો', es: 'Paso 4 · Conoce a los compradores interesados' },
  'When someone on a call says they are interested, they appear here with a short summary and the next step, ready for you to follow up.': {
    hi: 'जब कॉल पर कोई कहता है कि उसे रुचि है, तो वह यहाँ एक छोटे सारांश और अगले कदम के साथ दिखता है, ताकि आप आगे बात कर सकें।',
    gu: 'જ્યારે કૉલ પર કોઈ કહે કે તેમને રસ છે, ત્યારે તે ટૂંકા સારાંશ અને આગળના પગલા સાથે અહીં દેખાય છે, જેથી તમે આગળ વાત કરી શકો.',
    es: 'Cuando alguien en una llamada dice que le interesa, aparece aquí con un breve resumen y el siguiente paso, listo para que hagas el seguimiento.'
  },

  // Individual steps
  'Step 1 · Find work': { hi: 'चरण 1 · काम खोजें', gu: 'પગલું 1 · કામ શોધો', es: 'Paso 1 · Encuentra trabajo' },
  'Find Opportunities searches freelance sites, job boards and tenders for work that matches your skills. Every result links to the original post.': {
    hi: 'अवसर खोजें फ्रीलांस साइटों, जॉब बोर्ड और टेंडर में आपके कौशल से मेल खाता काम खोजता है। हर परिणाम मूल पोस्ट से जुड़ा होता है।',
    gu: 'તકો શોધો ફ્રીલાન્સ સાઇટ્સ, જોબ બોર્ડ અને ટેન્ડરમાં તમારી કુશળતા સાથે મેળ ખાતું કામ શોધે છે. દરેક પરિણામ મૂળ પોસ્ટ સાથે જોડાયેલું છે.',
    es: 'Buscar oportunidades busca en sitios freelance, bolsas de empleo y licitaciones trabajo que encaje con tus habilidades. Cada resultado enlaza a la publicación original.'
  },
  'Step 2 · Pick your opportunities': { hi: 'चरण 2 · अपने अवसर चुनें', gu: 'પગલું 2 · તમારી તકો પસંદ કરો', es: 'Paso 2 · Elige tus oportunidades' },
  'Each opportunity shows what the client needs and a score that explains why it suits you, with a short pitch you can use.': {
    hi: 'हर अवसर बताता है कि क्लाइंट को क्या चाहिए और एक स्कोर जो समझाता है कि यह आपके लिए क्यों सही है, साथ में एक छोटा पिच जिसे आप इस्तेमाल कर सकते हैं।',
    gu: 'દરેક તક બતાવે છે કે ક્લાયન્ટને શું જોઈએ છે અને એક સ્કોર જે સમજાવે છે કે તે તમારા માટે કેમ યોગ્ય છે, સાથે એક ટૂંકી પિચ જે તમે વાપરી શકો.',
    es: 'Cada oportunidad muestra lo que necesita el cliente y una puntuación que explica por qué te conviene, con una breve propuesta que puedes usar.'
  },
  'Step 3 · Companies interested in you': { hi: 'चरण 3 · आप में रुचि रखने वाली कंपनियाँ', gu: 'પગલું 3 · તમારામાં રસ ધરાવતી કંપનીઓ', es: 'Paso 3 · Empresas interesadas en ti' },
  'When a company wants to work with you, your personal AI agent answers its questions first. You can read every conversation here.': {
    hi: 'जब कोई कंपनी आपके साथ काम करना चाहती है, तो पहले आपका निजी AI एजेंट उसके सवालों के जवाब देता है। आप हर बातचीत यहाँ पढ़ सकते हैं।',
    gu: 'જ્યારે કોઈ કંપની તમારી સાથે કામ કરવા માંગે છે, ત્યારે પહેલા તમારો અંગત AI એજન્ટ તેના પ્રશ્નોના જવાબ આપે છે. તમે દરેક વાતચીત અહીં વાંચી શકો છો.',
    es: 'Cuando una empresa quiere trabajar contigo, tu agente de IA personal responde primero a sus preguntas. Puedes leer cada conversación aquí.'
  },
  'Step 4 · Your profile': { hi: 'चरण 4 · आपकी प्रोफ़ाइल', gu: 'પગલું 4 · તમારી પ્રોફાઇલ', es: 'Paso 4 · Tu perfil' },
  'This is everything your AI agent knows about you. Keep it up to date, and choose whether companies can find you.': {
    hi: 'यह वह सब है जो आपका AI एजेंट आपके बारे में जानता है। इसे अपडेट रखें, और चुनें कि कंपनियाँ आपको ढूँढ सकें या नहीं।',
    gu: 'આ તે બધું છે જે તમારો AI એજન્ટ તમારા વિશે જાણે છે. તેને અપડેટ રાખો, અને પસંદ કરો કે કંપનીઓ તમને શોધી શકે કે નહીં.',
    es: 'Esto es todo lo que tu agente de IA sabe de ti. Mantenlo al día y elige si las empresas pueden encontrarte.'
  },

  // ── Live transfer: the top-bar switch (AppLayout) ──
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
  'Turn this off when you cannot pick up. You can also switch it from the top bar.': {
    hi: 'जब आप फ़ोन न उठा सकें तब इसे बंद करें। आप इसे ऊपर की पट्टी से भी बदल सकते हैं।',
    gu: 'જ્યારે તમે ફોન ઉપાડી ન શકો ત્યારે આ બંધ કરો. તમે તેને ઉપરની પટ્ટીમાંથી પણ બદલી શકો છો.',
    es: 'Desactívalo cuando no puedas atender. También puedes cambiarlo desde la barra superior.'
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
