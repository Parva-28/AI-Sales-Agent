import type { Translation } from '../i18n-text';

// The talent marketplace and the individual's screens: work radar, my profile,
// talent search, matches and meetings.
export const TEXT_TALENT: Record<string, Translation> = {
  // ── Individual dashboard ──
  'FREELANCE PROJECT': { hi: 'फ़्रीलांस प्रोजेक्ट', gu: 'ફ્રીલાન્સ પ્રોજેક્ટ', es: 'PROYECTO FREELANCE' },
  'A client posted a paid piece of work with a defined scope. Fastest to win and the shortest decision chain.': {
    hi: 'किसी क्लाइंट ने तय दायरे वाला भुगतान वाला काम पोस्ट किया। जीतना सबसे जल्दी और फ़ैसले की सबसे छोटी कड़ी।',
    gu: 'કોઈ ક્લાયન્ટે નક્કી વ્યાપવાળું ચુકવણીવાળું કામ પોસ્ટ કર્યું. જીતવામાં સૌથી ઝડપી અને નિર્ણયની સૌથી ટૂંકી સાંકળ.',
    es: 'Un cliente publicó un trabajo pagado con un alcance definido. El más rápido de ganar y con la cadena de decisión más corta.'
  },
  'PITCH: SCOPE + RATE': { hi: 'पिच: दायरा + दर', gu: 'પિચ: વ્યાપ + દર', es: 'PROPUESTA: ALCANCE + TARIFA' },
  'JOB / CONTRACT ROLE': { hi: 'नौकरी / अनुबंध भूमिका', gu: 'નોકરી / કરાર ભૂમિકા', es: 'EMPLEO / PUESTO POR CONTRATO' },
  'A company is hiring for your exact skills. Remote and contract roles can often be delivered as a contractor.': {
    hi: 'कोई कंपनी ठीक आपके कौशल के लिए भर्ती कर रही है। रिमोट और अनुबंध भूमिकाएँ अक्सर कॉन्ट्रैक्टर के रूप में की जा सकती हैं।',
    gu: 'કોઈ કંપની બરાબર તમારા કૌશલ્ય માટે ભરતી કરે છે. રિમોટ અને કરાર ભૂમિકાઓ ઘણી વાર કોન્ટ્રાક્ટર તરીકે કરી શકાય છે.',
    es: 'Una empresa busca exactamente tus habilidades. Los puestos en remoto y por contrato a menudo se pueden hacer como autónomo.'
  },
  'PITCH: AVAILABILITY': { hi: 'पिच: उपलब्धता', gu: 'પિચ: ઉપલબ્ધતા', es: 'PROPUESTA: DISPONIBILIDAD' },
  'PUBLIC TENDER': { hi: 'सार्वजनिक टेंडर', gu: 'જાહેર ટેન્ડર', es: 'LICITACIÓN PÚBLICA' },
  'A public body published a requirement. Small lots suit a sole trader; large multi-year lots rarely do.': {
    hi: 'किसी सरकारी संस्था ने ज़रूरत प्रकाशित की। छोटे लॉट अकेले काम करने वाले के लिए ठीक हैं; बड़े बहुवर्षीय लॉट शायद ही।',
    gu: 'કોઈ સરકારી સંસ્થાએ જરૂરિયાત પ્રકાશિત કરી. નાના લોટ એકલા કામ કરનાર માટે યોગ્ય છે; મોટા બહુવર્ષીય લોટ ભાગ્યે જ.',
    es: 'Un organismo público publicó una necesidad. Los lotes pequeños encajan con un autónomo; los grandes y plurianuales rara vez.'
  },
  'CHECK: LOT SIZE': { hi: 'जाँचें: लॉट का आकार', gu: 'તપાસો: લોટનું કદ', es: 'REVISAR: TAMAÑO DEL LOTE' },
  'PUBLIC REQUEST': { hi: 'सार्वजनिक अनुरोध', gu: 'જાહેર વિનંતી', es: 'SOLICITUD PÚBLICA' },
  'Someone asked a community for help or a recommendation with a problem you solve.': {
    hi: 'किसी ने किसी समुदाय से ऐसी समस्या में मदद या सलाह माँगी जिसे आप हल करते हैं।',
    gu: 'કોઈએ કોઈ સમુદાય પાસે એવી સમસ્યામાં મદદ અથવા ભલામણ માંગી જે તમે ઉકેલો છો.',
    es: 'Alguien pidió ayuda o una recomendación a una comunidad con un problema que tú resuelves.'
  },
  'REPLY: BE USEFUL': { hi: 'जवाब: काम का बनें', gu: 'જવાબ: ઉપયોગી બનો', es: 'RESPONDE: APORTA VALOR' },
  'Work radar // {name}': { hi: 'काम का रडार // {name}', gu: 'કામનું રડાર // {name}', es: 'Radar de trabajo // {name}' },
  'Opportunities matched to your skills, companies that asked for you, and everything your agent said on your behalf.': {
    hi: 'आपके कौशल से मेल खाते अवसर, आपको माँगने वाली कंपनियाँ, और आपके एजेंट ने आपकी ओर से जो कुछ कहा।',
    gu: 'તમારા કૌશલ્ય સાથે મેળ ખાતી તકો, તમને માંગનારી કંપનીઓ, અને તમારા એજન્ટે તમારા વતી જે કહ્યું તે બધું.',
    es: 'Oportunidades que encajan con tus habilidades, empresas que preguntaron por ti y todo lo que tu agente dijo en tu nombre.'
  },
  'Scan for work': { hi: 'काम खोजें', gu: 'કામ શોધો', es: 'Buscar trabajo' },
  'My profile': { hi: 'मेरी प्रोफ़ाइल', gu: 'મારી પ્રોફાઇલ', es: 'Mi perfil' },
  'SIGNAL STATUS // BROADCASTING': { hi: 'सिग्नल स्थिति // प्रसारण जारी', gu: 'સિગ્નલ સ્થિતિ // પ્રસારણ ચાલુ', es: 'ESTADO DE SEÑAL // EMITIENDO' },
  'SIGNAL STATUS // HIDDEN': { hi: 'सिग्नल स्थिति // छिपा हुआ', gu: 'સિગ્નલ સ્થિતિ // છુપાયેલું', es: 'ESTADO DE SEÑAL // OCULTO' },
  Availability: { hi: 'उपलब्धता', gu: 'ઉપલબ્ધતા', es: 'Disponibilidad' },
  'Go hidden': { hi: 'छिप जाएँ', gu: 'છુપાઈ જાઓ', es: 'Ocultarme' },
  'Go visible': { hi: 'दिखाई दें', gu: 'દૃશ્યમાન થાઓ', es: 'Hacerme visible' },
  'Companies searching your skills can reach your agent. Your email and phone stay private until you accept a meeting.': {
    hi: 'आपके कौशल खोजने वाली कंपनियाँ आपके एजेंट तक पहुँच सकती हैं। मीटिंग स्वीकार करने तक आपका ईमेल और फ़ोन निजी रहते हैं।',
    gu: 'તમારા કૌશલ્ય શોધતી કંપનીઓ તમારા એજન્ટ સુધી પહોંચી શકે છે. મીટિંગ સ્વીકારો ત્યાં સુધી તમારો ઇમેઇલ અને ફોન ખાનગી રહે છે.',
    es: 'Las empresas que buscan tus habilidades pueden contactar con tu agente. Tu correo y teléfono son privados hasta que aceptes una reunión.'
  },
  'You are not in company search results. Publish your profile to start receiving requests.': {
    hi: 'आप कंपनियों के खोज परिणामों में नहीं हैं। अनुरोध पाने के लिए अपनी प्रोफ़ाइल प्रकाशित करें।',
    gu: 'તમે કંપનીઓના શોધ પરિણામોમાં નથી. વિનંતીઓ મેળવવા તમારી પ્રોફાઇલ પ્રકાશિત કરો.',
    es: 'No apareces en las búsquedas de empresas. Publica tu perfil para empezar a recibir solicitudes.'
  },
  'OPPORTUNITY QUEUE': { hi: 'अवसरों की कतार', gu: 'તકોની કતાર', es: 'COLA DE OPORTUNIDADES' },
  'matched to your skills': { hi: 'आपके कौशल से मेल', gu: 'તમારા કૌશલ્ય સાથે મેળ', es: 'según tus habilidades' },
  'COMPANIES INTERESTED': { hi: 'रुचि रखने वाली कंपनियाँ', gu: 'રસ ધરાવતી કંપનીઓ', es: 'EMPRESAS INTERESADAS' },
  '{n} spoke to your agent': { hi: '{n} ने आपके एजेंट से बात की', gu: '{n} એ તમારા એજન્ટ સાથે વાત કરી', es: '{n} hablaron con tu agente' },
  '{n} awaiting your answer': { hi: '{n} आपके जवाब की प्रतीक्षा में', gu: '{n} તમારા જવાબની રાહમાં', es: '{n} esperan tu respuesta' },
  'PROFILE READINESS': { hi: 'प्रोफ़ाइल की तैयारी', gu: 'પ્રોફાઇલની તૈયારી', es: 'PERFIL COMPLETADO' },
  'CV, skills, headline, visible': { hi: 'CV, कौशल, हेडलाइन, दृश्यता', gu: 'CV, કૌશલ્યો, હેડલાઇન, દૃશ્યતા', es: 'CV, habilidades, titular, visible' },
  'complete it in My profile': { hi: 'मेरी प्रोफ़ाइल में पूरा करें', gu: 'મારી પ્રોફાઇલમાં પૂરું કરો', es: 'complétalo en Mi perfil' },
  'Opportunity signal feed': { hi: 'अवसर संकेत फ़ीड', gu: 'તક સંકેત ફીડ', es: 'Señales de oportunidades' },
  'SHOWING {shown} / {total} · SORTED BY FIT': { hi: '{shown} / {total} दिखा रहे हैं · फ़िट के क्रम में', gu: '{shown} / {total} બતાવીએ છીએ · ફિટ પ્રમાણે', es: 'MOSTRANDO {shown} / {total} · ORDENADO POR ENCAJE' },
  'NO SIGNALS YET': { hi: 'अभी कोई संकेत नहीं', gu: 'હજી કોઈ સંકેત નથી', es: 'AÚN NO HAY SEÑALES' },
  'Run a scan and the AI finds projects, contract roles and public requests that match your skills.': {
    hi: 'खोज चलाएँ और AI आपके कौशल से मेल खाते प्रोजेक्ट, अनुबंध भूमिकाएँ और सार्वजनिक अनुरोध ढूँढेगा।',
    gu: 'શોધ ચલાવો અને AI તમારા કૌશલ્ય સાથે મેળ ખાતા પ્રોજેક્ટ, કરાર ભૂમિકાઓ અને જાહેર વિનંતીઓ શોધશે.',
    es: 'Haz una búsqueda y la IA encontrará proyectos, puestos por contrato y solicitudes públicas que encajen con tus habilidades.'
  },
  Opportunity: { hi: 'अवसर', gu: 'તક', es: 'Oportunidad' },
  'FIT METER': { hi: 'फ़िट मीटर', gu: 'ફિટ મીટર', es: 'MEDIDOR DE ENCAJE' },
  'CONFIDENCE: {level}': { hi: 'विश्वसनीयता: {level}', gu: 'વિશ્વસનીયતા: {level}', es: 'CONFIANZA: {level}' },
  MEDIUM: { hi: 'मध्यम', gu: 'મધ્યમ', es: 'MEDIA' },
  'Companies interested': { hi: 'रुचि रखने वाली कंपनियाँ', gu: 'રસ ધરાવતી કંપનીઓ', es: 'Empresas interesadas' },
  'VIEW ALL': { hi: 'सभी देखें', gu: 'બધું જુઓ', es: 'VER TODO' },
  'NO INBOUND YET': { hi: 'अभी कोई आवक नहीं', gu: 'હજી કોઈ આવક નથી', es: 'AÚN NO HAY CONTACTOS' },
  'Companies that search your skills land here.': { hi: 'आपके कौशल खोजने वाली कंपनियाँ यहाँ आती हैं।', gu: 'તમારા કૌશલ્ય શોધતી કંપનીઓ અહીં આવે છે.', es: 'Aquí llegan las empresas que buscan tus habilidades.' },
  'Go visible so companies can find you.': { hi: 'दिखाई दें ताकि कंपनियाँ आपको ढूँढ सकें।', gu: 'દૃશ્યમાન થાઓ જેથી કંપનીઓ તમને શોધી શકે.', es: 'Hazte visible para que las empresas te encuentren.' },
  Meetings: { hi: 'मीटिंग', gu: 'મીટિંગ', es: 'Reuniones' },
  'NONE SCHEDULED': { hi: 'कोई शेड्यूल नहीं', gu: 'કોઈ શેડ્યૂલ નથી', es: 'NINGUNA PROGRAMADA' },
  'Invitations from companies appear here for you to accept or decline.': { hi: 'कंपनियों के निमंत्रण यहाँ दिखते हैं ताकि आप स्वीकार या अस्वीकार कर सकें।', gu: 'કંપનીઓના આમંત્રણ અહીં દેખાય છે જેથી તમે સ્વીકારી કે નકારી શકો.', es: 'Las invitaciones de empresas aparecen aquí para que las aceptes o rechaces.' },
  '{n} MIN': { hi: '{n} मिनट', gu: '{n} મિનિટ', es: '{n} MIN' },
  'Your agent // {name}': { hi: 'आपका एजेंट // {name}', gu: 'તમારો એજન્ટ // {name}', es: 'Tu agente // {name}' },
  'It answers companies from your profile and CV only — never inventing experience, and never agreeing a rate or start date.': {
    hi: 'यह कंपनियों को सिर्फ़ आपकी प्रोफ़ाइल और CV से जवाब देता है — कभी अनुभव नहीं गढ़ता, और कभी दर या शुरू होने की तारीख तय नहीं करता।',
    gu: 'તે કંપનીઓને માત્ર તમારી પ્રોફાઇલ અને CV પરથી જવાબ આપે છે — ક્યારેય અનુભવ ઉપજાવતો નથી, અને ક્યારેય દર અથવા શરૂઆતની તારીખ નક્કી કરતો નથી.',
    es: 'Responde a las empresas solo con tu perfil y tu CV: nunca inventa experiencia ni acuerda una tarifa o fecha de inicio.'
  },
  'RATE:': { hi: 'दर:', gu: 'દર:', es: 'TARIFA:' },
  'not set': { hi: 'तय नहीं', gu: 'નક્કી નથી', es: 'sin definir' },
  'NOTICE:': { hi: 'नोटिस:', gu: 'નોટિસ:', es: 'PREAVISO:' },
  'HOURS:': { hi: 'घंटे:', gu: 'કલાકો:', es: 'HORAS:' },
  '{n}/week': { hi: '{n}/सप्ताह', gu: '{n}/અઠવાડિયું', es: '{n}/semana' },
  'CV:': { hi: 'CV:', gu: 'CV:', es: 'CV:' },
  loaded: { hi: 'लोड हुआ', gu: 'લોડ થયું', es: 'cargado' },
  missing: { hi: 'नहीं है', gu: 'નથી', es: 'falta' },
  'Edit what it may say': { hi: 'यह क्या कह सकता है, बदलें', gu: 'તે શું કહી શકે તે બદલો', es: 'Editar lo que puede decir' },
  'Opportunity taxonomy // how to play each one': { hi: 'अवसरों के प्रकार // हर एक से कैसे निपटें', gu: 'તકોના પ્રકાર // દરેકને કેવી રીતે સંભાળવી', es: 'Tipos de oportunidad // cómo abordar cada una' },
  '4 SIGNAL CLASSES': { hi: '4 संकेत श्रेणियाँ', gu: '4 સંકેત વર્ગો', es: '4 CLASES DE SEÑAL' },
  'CLASS {code}': { hi: 'श्रेणी {code}', gu: 'વર્ગ {code}', es: 'CLASE {code}' },

  // ── My profile ──
  'What companies see when they search, and the only facts your AI agent may state about you.': {
    hi: 'खोजने पर कंपनियाँ क्या देखती हैं, और वे ही तथ्य जो आपका AI एजेंट आपके बारे में बता सकता है।',
    gu: 'શોધતી વખતે કંપનીઓ શું જુએ છે, અને તમારા વિશે તમારો AI એજન્ટ કહી શકે તે એકમાત્ર હકીકતો.',
    es: 'Lo que ven las empresas al buscar, y los únicos datos sobre ti que puede afirmar tu agente de IA.'
  },
  'Save profile': { hi: 'प्रोफ़ाइल सहेजें', gu: 'પ્રોફાઇલ સાચવો', es: 'Guardar perfil' },
  'Add my CV': { hi: 'मेरा CV जोड़ें', gu: 'મારો CV ઉમેરો', es: 'Añadir mi CV' },
  'Add your CV or profile and the AI fills this in for you — and your agent can answer questions about your experience.': {
    hi: 'अपना CV या प्रोफ़ाइल जोड़ें और AI इसे आपके लिए भर देगा — और आपका एजेंट आपके अनुभव से जुड़े सवालों के जवाब दे सकेगा।',
    gu: 'તમારો CV અથવા પ્રોફાઇલ ઉમેરો અને AI આ તમારા માટે ભરી દેશે — અને તમારો એજન્ટ તમારા અનુભવ વિશેના પ્રશ્નોના જવાબ આપી શકશે.',
    es: 'Añade tu CV o perfil y la IA rellenará esto por ti, y tu agente podrá responder preguntas sobre tu experiencia.'
  },
  'Visible to companies': { hi: 'कंपनियों को दिखता है', gu: 'કંપનીઓને દેખાય છે', es: 'Visible para las empresas' },
  'Hidden from companies': { hi: 'कंपनियों से छिपा', gu: 'કંપનીઓથી છુપાયેલું', es: 'Oculto para las empresas' },
  'Your email and phone are never shown. Companies talk to your agent, and you decide whether to meet.': {
    hi: 'आपका ईमेल और फ़ोन कभी नहीं दिखाए जाते। कंपनियाँ आपके एजेंट से बात करती हैं, और मिलना है या नहीं आप तय करते हैं।',
    gu: 'તમારો ઇમેઇલ અને ફોન ક્યારેય બતાવાતા નથી. કંપનીઓ તમારા એજન્ટ સાથે વાત કરે છે, અને મળવું કે નહીં તે તમે નક્કી કરો છો.',
    es: 'Tu correo y teléfono nunca se muestran. Las empresas hablan con tu agente y tú decides si reunirte.'
  },
  'About you': { hi: 'आपके बारे में', gu: 'તમારા વિશે', es: 'Sobre ti' },
  'one line companies see first': { hi: 'एक पंक्ति जो कंपनियाँ सबसे पहले देखती हैं', gu: 'એક લીટી જે કંપનીઓ સૌથી પહેલાં જુએ છે', es: 'una línea que las empresas ven primero' },
  Headline: { hi: 'हेडलाइन', gu: 'હેડલાઇન', es: 'Titular' },
  'e.g. Freelance React & Node developer, 6 years': { hi: 'जैसे फ़्रीलांस React और Node डेवलपर, 6 साल', gu: 'દા.ત. ફ્રીલાન્સ React અને Node ડેવલપર, 6 વર્ષ', es: 'p. ej. Desarrollador freelance de React y Node, 6 años' },
  'what you do, who you do it for': { hi: 'आप क्या करते हैं, किसके लिए करते हैं', gu: 'તમે શું કરો છો, કોના માટે કરો છો', es: 'qué haces y para quién' },
  'Years of experience': { hi: 'अनुभव के वर्ष', gu: 'અનુભવના વર્ષ', es: 'Años de experiencia' },
  Seniority: { hi: 'वरिष्ठता', gu: 'વરિષ્ઠતા', es: 'Nivel' },
  'Not set': { hi: 'तय नहीं', gu: 'નક્કી નથી', es: 'Sin definir' },
  'Portfolio or LinkedIn': { hi: 'पोर्टफ़ोलियो या LinkedIn', gu: 'પોર્ટફોલિયો અથવા LinkedIn', es: 'Portafolio o LinkedIn' },
  'the skills companies search for': { hi: 'कंपनियाँ जिन कौशलों को खोजती हैं', gu: 'કંપનીઓ જે કૌશલ્યો શોધે છે', es: 'las habilidades que buscan las empresas' },
  Skills: { hi: 'कौशल', gu: 'કૌશલ્યો', es: 'Habilidades' },
  'e.g. React, Node.js, PostgreSQL': { hi: 'जैसे React, Node.js, PostgreSQL', gu: 'દા.ત. React, Node.js, PostgreSQL', es: 'p. ej. React, Node.js, PostgreSQL' },
  'titles you would take': { hi: 'जो पद आप लेंगे', gu: 'તમે સ્વીકારો તેવા હોદ્દા', es: 'puestos que aceptarías' },
  Roles: { hi: 'भूमिकाएँ', gu: 'ભૂમિકાઓ', es: 'Puestos' },
  'e.g. Frontend developer': { hi: 'जैसे फ़्रंटएंड डेवलपर', gu: 'દા.ત. ફ્રન્ટએન્ડ ડેવલપર', es: 'p. ej. Desarrollador frontend' },
  '0 for full-time': { hi: 'पूर्णकालिक के लिए 0', gu: 'પૂર્ણ-સમય માટે 0', es: '0 para jornada completa' },
  'Hours per week': { hi: 'हर हफ़्ते घंटे', gu: 'દર અઠવાડિયે કલાકો', es: 'Horas por semana' },
  'Notice period': { hi: 'नोटिस अवधि', gu: 'નોટિસ સમયગાળો', es: 'Preaviso' },
  'e.g. 2 weeks': { hi: 'जैसे 2 हफ़्ते', gu: 'દા.ત. 2 અઠવાડિયા', es: 'p. ej. 2 semanas' },
  'Open to': { hi: 'किसके लिए खुले', gu: 'શેના માટે ખુલ્લા', es: 'Abierto a' },
  'what you tell companies up front': { hi: 'जो आप कंपनियों को पहले ही बताते हैं', gu: 'જે તમે કંપનીઓને પહેલેથી કહો છો', es: 'lo que dices a las empresas de entrada' },
  'Rate or salary expectation': { hi: 'दर या वेतन की अपेक्षा', gu: 'દર અથવા પગારની અપેક્ષા', es: 'Tarifa o salario esperado' },
  'e.g. $45/hour, or ₹18L per year': { hi: 'जैसे $45/घंटा, या ₹18 लाख प्रति वर्ष', gu: 'દા.ત. $45/કલાક, અથવા ₹18 લાખ પ્રતિ વર્ષ', es: 'p. ej. 45 $/hora, o ₹18L al año' },
  'e.g. Ahmedabad, India': { hi: 'जैसे अहमदाबाद, भारत', gu: 'દા.ત. અમદાવાદ, ભારત', es: 'p. ej. Ahmedabad, India' },
  'Open to remote work': { hi: 'रिमोट काम के लिए तैयार', gu: 'રિમોટ કામ માટે તૈયાર', es: 'Abierto al trabajo en remoto' },
  'Companies filter by this.': { hi: 'कंपनियाँ इससे फ़िल्टर करती हैं।', gu: 'કંપનીઓ આનાથી ફિલ્ટર કરે છે.', es: 'Las empresas filtran por esto.' },
  'Languages you work in': { hi: 'जिन भाषाओं में आप काम करते हैं', gu: 'જે ભાષાઓમાં તમે કામ કરો છો', es: 'Idiomas en los que trabajas' },
  'e.g. English, हिन्दी': { hi: 'जैसे English, हिन्दी', gu: 'દા.ત. English, हिन्दी', es: 'p. ej. English, हिन्दी' },
  'Your AI agent': { hi: 'आपका AI एजेंट', gu: 'તમારો AI એજન્ટ', es: 'Tu agente de IA' },
  'It speaks for you when a company wants to talk, using only the facts on this page and your CV. It never agrees to a rate or a start date — it books a meeting so you decide.': {
    hi: 'जब कोई कंपनी बात करना चाहती है, यह आपकी ओर से बोलता है — सिर्फ़ इस पेज और आपके CV के तथ्यों से। यह कभी दर या शुरू होने की तारीख तय नहीं करता — यह मीटिंग बुक करता है ताकि फ़ैसला आप करें।',
    gu: 'જ્યારે કોઈ કંપની વાત કરવા માંગે, તે તમારા વતી બોલે છે — માત્ર આ પેજ અને તમારા CV ની હકીકતોથી. તે ક્યારેય દર અથવા શરૂઆતની તારીખ નક્કી કરતો નથી — તે મીટિંગ બુક કરે છે જેથી નિર્ણય તમે કરો.',
    es: 'Habla por ti cuando una empresa quiere conversar, usando solo los datos de esta página y tu CV. Nunca acepta una tarifa ni una fecha de inicio: reserva una reunión para que decidas tú.'
  },
  'used for meeting times': { hi: 'मीटिंग के समय के लिए', gu: 'મીટિંગના સમય માટે', es: 'para las horas de reunión' },
  'Time zone': { hi: 'समय क्षेत्र', gu: 'સમય ઝોન', es: 'Zona horaria' },
  'Asia/Kolkata': { hi: 'Asia/Kolkata', gu: 'Asia/Kolkata', es: 'Asia/Kolkata' },
  'Your agent opens with something like:': { hi: 'आपका एजेंट कुछ इस तरह शुरू करता है:', gu: 'તમારો એજન્ટ કંઈક આ રીતે શરૂ કરે છે:', es: 'Tu agente empieza con algo así:' },
  "“Hello, I'm {agent}, {name}'s AI agent.": { hi: '“नमस्ते, मैं {agent} हूँ, {name} का AI एजेंट।', gu: '“નમસ્તે, હું {agent} છું, {name} નો AI એજન્ટ.', es: '“Hola, soy {agent}, el agente de IA de {name}.' },
  'your agent': { hi: 'आपका एजेंट', gu: 'તમારો એજન્ટ', es: 'tu agente' },
  'What does the role need?”': { hi: 'इस भूमिका में क्या चाहिए?”', gu: 'આ ભૂમિકામાં શું જોઈએ?”', es: '¿Qué necesita el puesto?”' },
  'How companies see you': { hi: 'कंपनियाँ आपको कैसे देखती हैं', gu: 'કંપનીઓ તમને કેવી રીતે જુએ છે', es: 'Cómo te ven las empresas' },
  'Add a headline': { hi: 'हेडलाइन जोड़ें', gu: 'હેડલાઇન ઉમેરો', es: 'Añade un titular' },
  'Add a summary so companies understand what you do.': { hi: 'सारांश जोड़ें ताकि कंपनियाँ समझें कि आप क्या करते हैं।', gu: 'સારાંશ ઉમેરો જેથી કંપનીઓ સમજે કે તમે શું કરો છો.', es: 'Añade un resumen para que las empresas entiendan lo que haces.' },
  '{n} years': { hi: '{n} वर्ष', gu: '{n} વર્ષ', es: '{n} años' },
  'Experience not set': { hi: 'अनुभव तय नहीं', gu: 'અનુભવ નક્કી નથી', es: 'Experiencia sin definir' },
  ' · Remote OK': { hi: ' · रिमोट ठीक है', gu: ' · રિમોટ ચાલે', es: ' · Remoto OK' },

  // ── Match detail ──
  'What the agent told you': { hi: 'एजेंट ने आपको क्या बताया', gu: 'એજન્ટે તમને શું કહ્યું', es: 'Lo que te dijo el agente' },
  '{name} needs to confirm:': { hi: '{name} को पुष्टि करनी है:', gu: '{name} એ ખાતરી કરવાની છે:', es: '{name} debe confirmar:' },
  'Next step:': { hi: 'अगला कदम:', gu: 'આગળનું પગલું:', es: 'Siguiente paso:' },
  'Talking to {agent}': { hi: '{agent} से बात हो रही है', gu: '{agent} સાથે વાત ચાલે છે', es: 'Hablando con {agent}' },
  'the agent': { hi: 'एजेंट', gu: 'એજન્ટ', es: 'el agente' },
  "Talk to {name}'s agent": { hi: '{name} के एजेंट से बात करें', gu: '{name} ના એજન્ટ સાથે વાત કરો', es: 'Habla con el agente de {name}' },
  "Ask about experience, availability, rate or fit. The agent answers only from {name}'s profile and CV, and books a meeting when you want to move forward.": {
    hi: 'अनुभव, उपलब्धता, दर या फ़िट के बारे में पूछें। एजेंट सिर्फ़ {name} की प्रोफ़ाइल और CV से जवाब देता है, और आगे बढ़ना चाहें तो मीटिंग बुक करता है।',
    gu: 'અનુભવ, ઉપલબ્ધતા, દર અથવા ફિટ વિશે પૂછો. એજન્ટ માત્ર {name} ની પ્રોફાઇલ અને CV પરથી જવાબ આપે છે, અને આગળ વધવું હોય ત્યારે મીટિંગ બુક કરે છે.',
    es: 'Pregunta por experiencia, disponibilidad, tarifa o encaje. El agente responde solo con el perfil y el CV de {name}, y reserva una reunión cuando quieras avanzar.'
  },
  'Start the conversation': { hi: 'बातचीत शुरू करें', gu: 'વાતચીત શરૂ કરો', es: 'Empezar la conversación' },
  'The agent closed the conversation. End it to get the summary.': { hi: 'एजेंट ने बातचीत समाप्त की। सारांश पाने के लिए इसे बंद करें।', gu: 'એજન્ટે વાતચીત પૂરી કરી. સારાંશ મેળવવા તેને બંધ કરો.', es: 'El agente cerró la conversación. Termínala para obtener el resumen.' },
  'Ask about experience, availability, rate…': { hi: 'अनुभव, उपलब्धता, दर के बारे में पूछें…', gu: 'અનુભવ, ઉપલબ્ધતા, દર વિશે પૂછો…', es: 'Pregunta por experiencia, disponibilidad, tarifa…' },
  'End and summarise': { hi: 'समाप्त करें और सारांश दें', gu: 'પૂરું કરો અને સારાંશ આપો', es: 'Terminar y resumir' },
  'Propose a meeting': { hi: 'मीटिंग प्रस्तावित करें', gu: 'મીટિંગ પ્રસ્તાવિત કરો', es: 'Proponer una reunión' },
  'your local time': { hi: 'आपका स्थानीय समय', gu: 'તમારો સ્થાનિક સમય', es: 'tu hora local' },
  Length: { hi: 'अवधि', gu: 'સમયગાળો', es: 'Duración' },
  'What you want to cover': { hi: 'आप किन बातों पर चर्चा करना चाहते हैं', gu: 'તમે શેની ચર્ચા કરવા માંગો છો', es: 'Qué quieres tratar' },
  'Send invitation': { hi: 'निमंत्रण भेजें', gu: 'આમંત્રણ મોકલો', es: 'Enviar invitación' },
  'All matches': { hi: 'सभी मैच', gu: 'બધા મેચ', es: 'Todas las coincidencias' },
  '{n} min · proposed by {who}': { hi: '{n} मिनट · {who} ने प्रस्तावित किया', gu: '{n} મિનિટ · {who} એ પ્રસ્તાવિત કર્યું', es: '{n} min · propuesta por {who}' },
  Accept: { hi: 'स्वीकार करें', gu: 'સ્વીકારો', es: 'Aceptar' },
  Decline: { hi: 'अस्वीकार करें', gu: 'નકારો', es: 'Rechazar' },
  Join: { hi: 'जुड़ें', gu: 'જોડાઓ', es: 'Unirse' },
  'What your agent said on your behalf': { hi: 'आपके एजेंट ने आपकी ओर से क्या कहा', gu: 'તમારા એજન્ટે તમારા વતી શું કહ્યું', es: 'Lo que dijo tu agente en tu nombre' },
  'Conversations with the agent': { hi: 'एजेंट के साथ बातचीत', gu: 'એજન્ટ સાથેની વાતચીત', es: 'Conversaciones con el agente' },
  'No conversation yet.': { hi: 'अभी कोई बातचीत नहीं।', gu: 'હજી કોઈ વાતચીત નથી.', es: 'Aún no hay conversación.' },
  'Read transcript': { hi: 'ट्रांसक्रिप्ट पढ़ें', gu: 'ટ્રાન્સક્રિપ્ટ વાંચો', es: 'Leer transcripción' },
  'To confirm:': { hi: 'पुष्टि करनी है:', gu: 'ખાતરી કરવાની છે:', es: 'Por confirmar:' },
  Agent: { hi: 'एजेंट', gu: 'એજન્ટ', es: 'Agente' },
  'Role fit': { hi: 'भूमिका से मेल', gu: 'ભૂમિકા સાથે મેળ', es: 'Encaje con el puesto' },
  Experience: { hi: 'अनुभव', gu: 'અનુભવ', es: 'Experiencia' },
  'Gaps:': { hi: 'कमियाँ:', gu: 'ખામીઓ:', es: 'Carencias:' },
  'Your profile as they see it': { hi: 'वे आपकी प्रोफ़ाइल कैसे देखते हैं', gu: 'તેઓ તમારી પ્રોફાઇલ કેવી રીતે જુએ છે', es: 'Tu perfil tal como lo ven' },
  'The role': { hi: 'भूमिका', gu: 'ભૂમિકા', es: 'El puesto' },

  // ── Matches ──
  'Companies interested in you': { hi: 'आपमें रुचि रखने वाली कंपनियाँ', gu: 'તમારામાં રસ ધરાવતી કંપનીઓ', es: 'Empresas interesadas en ti' },
  'People you are talking to': { hi: 'जिन लोगों से आप बात कर रहे हैं', gu: 'જે લોકો સાથે તમે વાત કરો છો', es: 'Personas con las que hablas' },
  'Every company that opened a conversation with your agent, and where each one stands.': {
    hi: 'हर कंपनी जिसने आपके एजेंट से बातचीत शुरू की, और हर एक कहाँ तक पहुँची।',
    gu: 'દરેક કંપની જેણે તમારા એજન્ટ સાથે વાતચીત શરૂ કરી, અને દરેક ક્યાં સુધી પહોંચી.',
    es: 'Cada empresa que abrió una conversación con tu agente y en qué punto está cada una.'
  },
  'Every conversation your team started with someone, and where each one stands.': {
    hi: 'आपकी टीम ने किसी से भी जो बातचीत शुरू की, और हर एक कहाँ तक पहुँची।',
    gu: 'તમારી ટીમે કોઈની સાથે શરૂ કરેલી દરેક વાતચીત, અને દરેક ક્યાં સુધી પહોંચી.',
    es: 'Cada conversación que tu equipo inició con alguien y en qué punto está cada una.'
  },
  'Find people': { hi: 'लोग खोजें', gu: 'લોકો શોધો', es: 'Buscar personas' },
  'No companies yet': { hi: 'अभी कोई कंपनी नहीं', gu: 'હજી કોઈ કંપની નથી', es: 'Aún no hay empresas' },
  'No conversations yet': { hi: 'अभी कोई बातचीत नहीं', gu: 'હજી કોઈ વાતચીત નથી', es: 'Aún no hay conversaciones' },
  'Publish your profile and companies searching for your skills will reach your agent here.': {
    hi: 'अपनी प्रोफ़ाइल प्रकाशित करें और आपके कौशल खोजने वाली कंपनियाँ यहाँ आपके एजेंट तक पहुँचेंगी।',
    gu: 'તમારી પ્રોફાઇલ પ્રકાશિત કરો અને તમારા કૌશલ્ય શોધતી કંપનીઓ અહીં તમારા એજન્ટ સુધી પહોંચશે.',
    es: 'Publica tu perfil y las empresas que buscan tus habilidades contactarán aquí con tu agente.'
  },
  'Find someone under Find people and talk to their AI agent.': { hi: '"लोग खोजें" में किसी को ढूँढें और उनके AI एजेंट से बात करें।', gu: '"લોકો શોધો" માં કોઈને શોધો અને તેમના AI એજન્ટ સાથે વાત કરો.', es: 'Busca a alguien en Buscar personas y habla con su agente de IA.' },
  '{n} agent conversation': { hi: 'एजेंट से {n} बातचीत', gu: 'એજન્ટ સાથે {n} વાતચીત', es: '{n} conversación con el agente' },
  '{n} agent conversations': { hi: 'एजेंट से {n} बातचीत', gu: 'એજન્ટ સાથે {n} વાતચીત', es: '{n} conversaciones con el agente' },
  'meeting {time}': { hi: 'मीटिंग {time}', gu: 'મીટિંગ {time}', es: 'reunión {time}' },
  'updated {when}': { hi: 'अपडेट {when}', gu: 'અપડેટ {when}', es: 'actualizado {when}' },

  // ── Meetings ──
  'Time not known': { hi: 'समय पता नहीं', gu: 'સમય ખબર નથી', es: 'Hora desconocida' },
  "The meeting link is in Calendly's confirmation email.": { hi: 'मीटिंग लिंक Calendly के पुष्टि ईमेल में है।', gu: 'મીટિંગ લિંક Calendly ના પુષ્ટિ ઇમેઇલમાં છે.', es: 'El enlace de la reunión está en el correo de confirmación de Calendly.' },
  'Cancelled in Calendly': { hi: 'Calendly में रद्द', gu: 'Calendly માં રદ', es: 'Cancelada en Calendly' },
  Upcoming: { hi: 'आने वाली', gu: 'આવનારી', es: 'Próximas' },
  Done: { hi: 'हो गई', gu: 'થઈ ગઈ', es: 'Hecha' },
  Call: { hi: 'कॉल', gu: 'કૉલ', es: 'Llamada' },
  'Sales meetings': { hi: 'सेल्स मीटिंग', gu: 'સેલ્સ મીટિંગ', es: 'Reuniones de ventas' },
  'Booked by prospects through the link the AI texted them. Times, meeting links and cancellations come from Calendly.': {
    hi: 'प्रॉस्पेक्ट ने AI के भेजे SMS लिंक से बुक कीं। समय, मीटिंग लिंक और रद्दीकरण Calendly से आते हैं।',
    gu: 'પ્રોસ્પેક્ટે AI એ મોકલેલી SMS લિંકથી બુક કરી. સમય, મીટિંગ લિંક અને રદ કરવાની માહિતી Calendly માંથી આવે છે.',
    es: 'Reservadas por prospectos con el enlace que la IA les envió por SMS. Horas, enlaces y cancelaciones vienen de Calendly.'
  },
  'No bookings yet. When a prospect asks for a person on a call and books through the texted link, the meeting appears here.': {
    hi: 'अभी कोई बुकिंग नहीं। जब कोई प्रॉस्पेक्ट कॉल पर किसी व्यक्ति से बात माँगे और SMS लिंक से बुक करे, मीटिंग यहाँ दिखेगी।',
    gu: 'હજી કોઈ બુકિંગ નથી. જ્યારે કોઈ પ્રોસ્પેક્ટ કૉલ પર વ્યક્તિ સાથે વાત માંગે અને SMS લિંકથી બુક કરે, ત્યારે મીટિંગ અહીં દેખાશે.',
    es: 'Aún no hay reservas. Cuando un prospecto pida hablar con una persona en una llamada y reserve con el enlace enviado por SMS, la reunión aparecerá aquí.'
  },
  'Nothing upcoming.': { hi: 'आगे कुछ नहीं।', gu: 'આગળ કંઈ નથી.', es: 'No hay nada próximo.' },
  'Past and cancelled': { hi: 'पिछली और रद्द', gu: 'પાછલી અને રદ', es: 'Pasadas y canceladas' },
  you: { hi: 'आप', gu: 'તમે', es: 'ti' },
  Open: { hi: 'खोलें', gu: 'ખોલો', es: 'Abrir' },
  'Interviews and intro calls companies proposed after talking to your agent.': {
    hi: 'आपके एजेंट से बात करने के बाद कंपनियों के प्रस्तावित इंटरव्यू और परिचय कॉल।',
    gu: 'તમારા એજન્ટ સાથે વાત કર્યા પછી કંપનીઓએ પ્રસ્તાવિત કરેલા ઇન્ટરવ્યુ અને પરિચય કૉલ.',
    es: 'Entrevistas y llamadas de presentación que las empresas propusieron tras hablar con tu agente.'
  },
  'Sales meetings prospects booked through the AI, and intro calls with people your team spoke to through their agent.': {
    hi: 'AI के ज़रिए प्रॉस्पेक्ट की बुक की सेल्स मीटिंग, और उन लोगों के साथ परिचय कॉल जिनसे आपकी टीम ने उनके एजेंट के ज़रिए बात की।',
    gu: 'AI દ્વારા પ્રોસ્પેક્ટે બુક કરેલી સેલ્સ મીટિંગ, અને જે લોકો સાથે તમારી ટીમે તેમના એજન્ટ દ્વારા વાત કરી તેમની સાથે પરિચય કૉલ.',
    es: 'Reuniones de ventas que los prospectos reservaron a través de la IA, y llamadas de presentación con personas con las que tu equipo habló mediante su agente.'
  },
  'Talent meetings': { hi: 'टैलेंट मीटिंग', gu: 'ટેલેન્ટ મીટિંગ', es: 'Reuniones de talento' },
  'No meetings yet': { hi: 'अभी कोई मीटिंग नहीं', gu: 'હજી કોઈ મીટિંગ નથી', es: 'Aún no hay reuniones' },
  'When a company wants to meet you, the invitation appears here for you to accept or decline.': {
    hi: 'जब कोई कंपनी आपसे मिलना चाहे, निमंत्रण यहाँ दिखेगा ताकि आप स्वीकार या अस्वीकार करें।',
    gu: 'જ્યારે કોઈ કંપની તમને મળવા માંગે, આમંત્રણ અહીં દેખાશે જેથી તમે સ્વીકારો કે નકારો.',
    es: 'Cuando una empresa quiera reunirse contigo, la invitación aparecerá aquí para que la aceptes o rechaces.'
  },
  'After talking to someone’s agent, propose a meeting from the match page.': {
    hi: 'किसी के एजेंट से बात करने के बाद मैच पेज से मीटिंग प्रस्तावित करें।',
    gu: 'કોઈના એજન્ટ સાથે વાત કર્યા પછી મેચ પેજ પરથી મીટિંગ પ્રસ્તાવિત કરો.',
    es: 'Tras hablar con el agente de alguien, propón una reunión desde la página de la coincidencia.'
  },
  'Nothing scheduled.': { hi: 'कुछ शेड्यूल नहीं।', gu: 'કંઈ શેડ્યૂલ નથી.', es: 'Nada programado.' },
  'Past and declined': { hi: 'पिछली और अस्वीकृत', gu: 'પાછલી અને નકારેલી', es: 'Pasadas y rechazadas' },

  // ── Talent search ──
  'SKILLS MATCH': { hi: 'कौशल मेल', gu: 'કૌશલ્ય મેળ', es: 'ENCAJE DE HABILIDADES' },
  'How far the listed skills and roles cover what your role needs. A missing core skill caps the score below 40.': {
    hi: 'सूचीबद्ध कौशल और भूमिकाएँ आपकी भूमिका की ज़रूरत को कितना पूरा करती हैं। कोई मुख्य कौशल न हो तो स्कोर 40 से नीचे सीमित रहता है।',
    gu: 'યાદીમાંના કૌશલ્યો અને ભૂમિકાઓ તમારી ભૂમિકાની જરૂરિયાતને કેટલી પૂરી કરે છે. કોઈ મુખ્ય કૌશલ્ય ખૂટે તો સ્કોર 40 થી નીચે મર્યાદિત રહે છે.',
    es: 'Hasta qué punto las habilidades y puestos indicados cubren lo que necesita tu puesto. Si falta una habilidad clave, la puntuación no pasa de 40.'
  },
  EXPERIENCE: { hi: 'अनुभव', gu: 'અનુભવ', es: 'EXPERIENCIA' },
  'Seniority and years against what the role asks for — judged only on what the person published.': {
    hi: 'भूमिका की माँग के मुकाबले वरिष्ठता और वर्ष — सिर्फ़ उसी पर आँका गया जो व्यक्ति ने प्रकाशित किया।',
    gu: 'ભૂમિકાની માંગની સામે વરિષ્ઠતા અને વર્ષો — માત્ર વ્યક્તિએ જે પ્રકાશિત કર્યું તેના પર આંકેલું.',
    es: 'Nivel y años frente a lo que pide el puesto, valorado solo con lo que la persona publicó.'
  },
  AVAILABILITY: { hi: 'उपलब्धता', gu: 'ઉપલબ્ધતા', es: 'DISPONIBILIDAD' },
  'Available now beats open to offers, and an exact engagement match (contract vs full-time) counts.': {
    hi: '"अभी उपलब्ध" "ऑफ़र के लिए खुले" से बेहतर है, और काम के प्रकार (अनुबंध बनाम पूर्णकालिक) का सटीक मेल भी गिना जाता है।',
    gu: '"હમણાં ઉપલબ્ધ" એ "ઓફર માટે ખુલ્લા" કરતાં સારું છે, અને કામના પ્રકાર (કરાર વિરુદ્ધ પૂર્ણ-સમય) નો ચોક્કસ મેળ પણ ગણાય છે.',
    es: '"Disponible ahora" puntúa más que "abierto a ofertas", y cuenta que el tipo de relación (contrato o jornada completa) coincida.'
  },
  'Give the role a title first — the agent needs to know what you are hiring for.': {
    hi: 'पहले भूमिका को एक शीर्षक दें — एजेंट को पता होना चाहिए कि आप किसके लिए भर्ती कर रहे हैं।',
    gu: 'પહેલાં ભૂમિકાને શીર્ષક આપો — એજન્ટને ખબર હોવી જોઈએ કે તમે શેના માટે ભરતી કરો છો.',
    es: 'Ponle primero un título al puesto: el agente necesita saber para qué contratas.'
  },
  'Talent radar': { hi: 'टैलेंट रडार', gu: 'ટેલેન્ટ રડાર', es: 'Radar de talento' },
  'People who published themselves as open to work, ranked against your role by skills, experience and availability.': {
    hi: 'वे लोग जिन्होंने खुद को काम के लिए उपलब्ध बताया है, आपकी भूमिका के हिसाब से कौशल, अनुभव और उपलब्धता से क्रमबद्ध।',
    gu: 'જે લોકોએ પોતાને કામ માટે ઉપલબ્ધ જાહેર કર્યા છે, તમારી ભૂમિકા પ્રમાણે કૌશલ્ય, અનુભવ અને ઉપલબ્ધતાથી ક્રમબદ્ધ.',
    es: 'Personas que se publicaron como disponibles, ordenadas según tu puesto por habilidades, experiencia y disponibilidad.'
  },
  "Everyone here chose to be visible. Contact details stay private — you talk to the person's AI agent first, then book a meeting if it fits.": {
    hi: 'यहाँ सभी ने खुद दिखना चुना है। संपर्क विवरण निजी रहते हैं — पहले आप उस व्यक्ति के AI एजेंट से बात करते हैं, फिर ठीक लगे तो मीटिंग बुक करते हैं।',
    gu: 'અહીં દરેકે પોતે દૃશ્યમાન થવાનું પસંદ કર્યું છે. સંપર્ક વિગતો ખાનગી રહે છે — પહેલાં તમે એ વ્યક્તિના AI એજન્ટ સાથે વાત કરો છો, પછી યોગ્ય લાગે તો મીટિંગ બુક કરો છો.',
    es: 'Todos aquí eligieron ser visibles. Los datos de contacto son privados: primero hablas con el agente de IA de la persona y, si encaja, reservas una reunión.'
  },
  '▪ SCAN PARAMETERS // ROLE SPEC': { hi: '▪ खोज मानदंड // भूमिका विवरण', gu: '▪ શોધ માપદંડ // ભૂમિકા વિગત', es: '▪ PARÁMETROS DE BÚSQUEDA // PERFIL DEL PUESTO' },
  'what you are hiring for': { hi: 'आप किसके लिए भर्ती कर रहे हैं', gu: 'તમે શેના માટે ભરતી કરો છો', es: 'para qué contratas' },
  'Role title': { hi: 'भूमिका का शीर्षक', gu: 'ભૂમિકાનું શીર્ષક', es: 'Título del puesto' },
  'e.g. Senior React developer (contract)': { hi: 'जैसे सीनियर React डेवलपर (अनुबंध)', gu: 'દા.ત. સિનિયર React ડેવલપર (કરાર)', es: 'p. ej. Desarrollador React sénior (contrato)' },
  'optional — sharpens the ranking': { hi: 'वैकल्पिक — क्रम को सटीक बनाता है', gu: 'વૈકલ્પિક — ક્રમને વધુ ચોક્કસ બનાવે છે', es: 'opcional: afina la clasificación' },
  'Must-have skills': { hi: 'ज़रूरी कौशल', gu: 'જરૂરી કૌશલ્યો', es: 'Habilidades imprescindibles' },
  'e.g. React, TypeScript': { hi: 'जैसे React, TypeScript', gu: 'દા.ત. React, TypeScript', es: 'p. ej. React, TypeScript' },
  'the AI scores every candidate against this': { hi: 'AI हर उम्मीदवार को इसी पर आँकता है', gu: 'AI દરેક ઉમેદવારને આની સામે આંકે છે', es: 'la IA puntúa a cada candidato con esto' },
  'What the role needs': { hi: 'भूमिका में क्या चाहिए', gu: 'ભૂમિકામાં શું જોઈએ', es: 'Qué necesita el puesto' },
  'e.g. Rebuild our customer portal in React and Node over 3 months, 20 hours a week, remote, start in October.': {
    hi: 'जैसे 3 महीनों में React और Node में हमारा ग्राहक पोर्टल फिर से बनाना, हफ़्ते में 20 घंटे, रिमोट, अक्टूबर से शुरू।',
    gu: 'દા.ત. 3 મહિનામાં React અને Node માં અમારું ગ્રાહક પોર્ટલ ફરી બનાવવું, અઠવાડિયે 20 કલાક, રિમોટ, ઓક્ટોબરથી શરૂ.',
    es: 'p. ej. Rehacer nuestro portal de clientes en React y Node en 3 meses, 20 horas a la semana, en remoto, empezando en octubre.'
  },
  'Available or open': { hi: 'उपलब्ध या खुले', gu: 'ઉપલબ્ધ અથવા ખુલ્લા', es: 'Disponible o abierto' },
  Engagement: { hi: 'काम का प्रकार', gu: 'કામનો પ્રકાર', es: 'Tipo de relación' },
  'Minimum experience': { hi: 'न्यूनतम अनुभव', gu: 'ન્યૂનતમ અનુભવ', es: 'Experiencia mínima' },
  '{n}+ years': { hi: '{n}+ वर्ष', gu: '{n}+ વર્ષ', es: '{n}+ años' },
  'Remote only': { hi: 'सिर्फ़ रिमोट', gu: 'માત્ર રિમોટ', es: 'Solo remoto' },
  'Scan talent pool': { hi: 'टैलेंट पूल खोजें', gu: 'ટેલેન્ટ પૂલ શોધો', es: 'Buscar en el talento' },
  'RANKING CANDIDATES AGAINST ROLE SPEC…': { hi: 'भूमिका के हिसाब से उम्मीदवारों को क्रम दे रहे हैं…', gu: 'ભૂમિકા પ્રમાણે ઉમેદવારોને ક્રમ આપી રહ્યા છીએ…', es: 'CLASIFICANDO CANDIDATOS SEGÚN EL PUESTO…' },
  '▪ Candidate telemetry //': { hi: '▪ उम्मीदवार विवरण //', gu: '▪ ઉમેદવાર વિગતો //', es: '▪ Datos de candidatos //' },
  '{n} person': { hi: '{n} व्यक्ति', gu: '{n} વ્યક્તિ', es: '{n} persona' },
  '{n} people': { hi: '{n} लोग', gu: '{n} લોકો', es: '{n} personas' },
  'RANKED AGAINST YOUR ROLE': { hi: 'आपकी भूमिका के हिसाब से क्रमबद्ध', gu: 'તમારી ભૂમિકા પ્રમાણે ક્રમબદ્ધ', es: 'CLASIFICADOS SEGÚN TU PUESTO' },
  'NO MATCH FOR THESE FILTERS': { hi: 'इन फ़िल्टर से कोई मेल नहीं', gu: 'આ ફિલ્ટરથી કોઈ મેળ નથી', es: 'NINGUNA COINCIDENCIA CON ESTOS FILTROS' },
  'NOBODY IS OPEN TO WORK YET': { hi: 'अभी कोई काम के लिए उपलब्ध नहीं', gu: 'હજી કોઈ કામ માટે ઉપલબ્ધ નથી', es: 'AÚN NADIE ESTÁ DISPONIBLE' },
  '{n} person is open to work right now, but none match these filters. Widen the experience, engagement or availability filters.': {
    hi: 'अभी {n} व्यक्ति काम के लिए उपलब्ध है, पर कोई इन फ़िल्टर से मेल नहीं खाता। अनुभव, काम के प्रकार या उपलब्धता के फ़िल्टर ढीले करें।',
    gu: 'હમણાં {n} વ્યક્તિ કામ માટે ઉપલબ્ધ છે, પણ કોઈ આ ફિલ્ટર સાથે મેળ ખાતું નથી. અનુભવ, કામના પ્રકાર અથવા ઉપલબ્ધતાના ફિલ્ટર વિસ્તારો.',
    es: 'Ahora mismo hay {n} persona disponible, pero no encaja con estos filtros. Amplía los filtros de experiencia, tipo de relación o disponibilidad.'
  },
  '{n} people are open to work right now, but none match these filters. Widen the experience, engagement or availability filters.': {
    hi: 'अभी {n} लोग काम के लिए उपलब्ध हैं, पर कोई इन फ़िल्टर से मेल नहीं खाता। अनुभव, काम के प्रकार या उपलब्धता के फ़िल्टर ढीले करें।',
    gu: 'હમણાં {n} લોકો કામ માટે ઉપલબ્ધ છે, પણ કોઈ આ ફિલ્ટર સાથે મેળ ખાતું નથી. અનુભવ, કામના પ્રકાર અથવા ઉપલબ્ધતાના ફિલ્ટર વિસ્તારો.',
    es: 'Ahora mismo hay {n} personas disponibles, pero ninguna encaja con estos filtros. Amplía los filtros de experiencia, tipo de relación o disponibilidad.'
  },
  'Nobody has published an open-to-work profile yet. People appear here the moment they do.': {
    hi: 'अभी किसी ने काम के लिए उपलब्ध प्रोफ़ाइल प्रकाशित नहीं की। जैसे ही कोई करेगा, वह यहाँ दिखेगा।',
    gu: 'હજી કોઈએ કામ માટે ઉપલબ્ધ પ્રોફાઇલ પ્રકાશિત કરી નથી. જેવું કોઈ કરશે, તે અહીં દેખાશે.',
    es: 'Aún nadie ha publicado un perfil disponible. Las personas aparecen aquí en cuanto lo hacen.'
  },
  'GAPS:': { hi: 'कमियाँ:', gu: 'ખામીઓ:', es: 'CARENCIAS:' },
  '{n}Y EXP': { hi: '{n} वर्ष अनुभव', gu: '{n} વર્ષ અનુભવ', es: '{n} AÑOS EXP' },
  'EXP N/A': { hi: 'अनुभव अज्ञात', gu: 'અનુભવ અજ્ઞાત', es: 'EXP N/D' },
  ' // REMOTE OK': { hi: ' // रिमोट ठीक', gu: ' // રિમોટ ચાલે', es: ' // REMOTO OK' },
  '{n}H PER WEEK': { hi: 'हफ़्ते में {n} घंटे', gu: 'અઠવાડિયે {n} કલાક', es: '{n} H POR SEMANA' },
  'NOTICE {period}': { hi: 'नोटिस {period}', gu: 'નોટિસ {period}', es: 'PREAVISO {period}' },
  'NOT RANKED // ADD A ROLE TITLE': { hi: 'क्रम नहीं // भूमिका का शीर्षक जोड़ें', gu: 'ક્રમ નથી // ભૂમિકાનું શીર્ષક ઉમેરો', es: 'SIN CLASIFICAR // AÑADE UN TÍTULO DE PUESTO' },
  'Talk to {agent}': { hi: '{agent} से बात करें', gu: '{agent} સાથે વાત કરો', es: 'Hablar con {agent}' },
  Portfolio: { hi: 'पोर्टफ़ोलियो', gu: 'પોર્ટફોલિયો', es: 'Portafolio' },
  '▪ Match scoring model // how a fit is calculated': { hi: '▪ मिलान स्कोरिंग मॉडल // फ़िट कैसे गिना जाता है', gu: '▪ મેળ સ્કોરિંગ મોડલ // ફિટ કેવી રીતે ગણાય છે', es: '▪ Modelo de puntuación // cómo se calcula el encaje' },
  'WEIGHTED · EXPLAINABLE': { hi: 'भारित · समझाने योग्य', gu: 'ભારિત · સમજાવી શકાય તેવું', es: 'PONDERADO · EXPLICABLE' }
};
