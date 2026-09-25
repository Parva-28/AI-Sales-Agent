import type { Translation } from '../i18n-text';

// Lead list, lead detail, import, saved segments, enrichment and prospects.
export const TEXT_LEADWORK: Record<string, Translation> = {
  // ── Add to campaign / enrichment / segments ──
  'Add to campaign': { hi: 'कैंपेन में जोड़ें', gu: 'ઝુંબેશમાં ઉમેરો', es: 'Añadir a campaña' },
  '{n} lead(s) selected': { hi: '{n} लीड चुनी गईं', gu: '{n} લીડ પસંદ કરી', es: '{n} lead(s) seleccionado(s)' },
  'Create a new campaign with these leads': { hi: 'इन लीड के साथ नया कैंपेन बनाएँ', gu: 'આ લીડ સાથે નવી ઝુંબેશ બનાવો', es: 'Crear una campaña nueva con estos leads' },
  'No campaigns yet.': { hi: 'अभी कोई कैंपेन नहीं।', gu: 'હજી કોઈ ઝુંબેશ નથી.', es: 'Aún no hay campañas.' },
  Add: { hi: 'जोड़ें', gu: 'ઉમેરો', es: 'Añadir' },
  'Enrichment progress': { hi: 'एनरिचमेंट की प्रगति', gu: 'એનરિચમેન્ટની પ્રગતિ', es: 'Progreso del enriquecimiento' },
  'Workspace enrichment': { hi: 'वर्कस्पेस एनरिचमेंट', gu: 'વર્કસ્પેસ એનરિચમેન્ટ', es: 'Enriquecimiento del espacio' },
  'Reads public company websites for missing email and phone fields. Existing contacts are kept; published contacts are not independently verified.': {
    hi: 'छूटे हुए ईमेल और फ़ोन के लिए कंपनियों की सार्वजनिक वेबसाइट पढ़ता है। मौजूदा संपर्क बने रहते हैं; प्रकाशित संपर्कों की अलग से पुष्टि नहीं होती।',
    gu: 'ખૂટતા ઇમેઇલ અને ફોન માટે કંપનીઓની જાહેર વેબસાઇટ વાંચે છે. હાલના સંપર્કો રહે છે; પ્રકાશિત સંપર્કોની અલગથી ખાતરી થતી નથી.',
    es: 'Lee las webs públicas de las empresas para completar correos y teléfonos que falten. Se conservan los contactos existentes; los publicados no se verifican por separado.'
  },
  'Background processing is disabled on this server. Queued jobs are saved and will wait until it is enabled.': {
    hi: 'इस सर्वर पर बैकग्राउंड प्रोसेसिंग बंद है। कतार के जॉब सहेजे गए हैं और चालू होने तक इंतज़ार करेंगे।',
    gu: 'આ સર્વર પર બેકગ્રાઉન્ડ પ્રોસેસિંગ બંધ છે. કતારના જોબ સચવાયેલા છે અને ચાલુ થાય ત્યાં સુધી રાહ જોશે.',
    es: 'El procesamiento en segundo plano está desactivado en este servidor. Las tareas en cola se guardan y esperarán a que se active.'
  },
  'No enrichment jobs yet.': { hi: 'अभी कोई एनरिचमेंट जॉब नहीं।', gu: 'હજી કોઈ એનરિચમેન્ટ જોબ નથી.', es: 'Aún no hay tareas de enriquecimiento.' },
  'Recent outcomes': { hi: 'हाल के परिणाम', gu: 'તાજેતરના પરિણામો', es: 'Resultados recientes' },
  'attempts {n}/3': { hi: 'प्रयास {n}/3', gu: 'પ્રયાસ {n}/3', es: 'intentos {n}/3' },
  'Retry enrichment': { hi: 'एनरिचमेंट फिर आज़माएँ', gu: 'એનરિચમેન્ટ ફરી અજમાવો', es: 'Reintentar enriquecimiento' },
  'Give the segment a name.': { hi: 'सेगमेंट को एक नाम दें।', gu: 'સેગમેન્ટને નામ આપો.', es: 'Ponle un nombre al segmento.' },
  'Segment saved for this workspace.': { hi: 'इस वर्कस्पेस के लिए सेगमेंट सहेजा गया।', gu: 'આ વર્કસ્પેસ માટે સેગમેન્ટ સચવાયો.', es: 'Segmento guardado para este espacio.' },
  'Delete this saved segment? Its leads will be kept.': { hi: 'यह सहेजा सेगमेंट हटाएँ? इसकी लीड बनी रहेंगी।', gu: 'આ સાચવેલો સેગમેન્ટ કાઢવો? તેની લીડ રહેશે.', es: '¿Eliminar este segmento guardado? Sus leads se conservan.' },
  'Segment deleted. Leads and current filters are unchanged.': { hi: 'सेगमेंट हटाया गया। लीड और मौजूदा फ़िल्टर वैसे ही हैं।', gu: 'સેગમેન્ટ કાઢ્યો. લીડ અને હાલના ફિલ્ટર એમ જ છે.', es: 'Segmento eliminado. Los leads y los filtros actuales no cambian.' },
  'Saved segments': { hi: 'सहेजे सेगमेंट', gu: 'સાચવેલા સેગમેન્ટ', es: 'Segmentos guardados' },
  'Save your current filters and reuse them for exports, enrichment or selecting campaign leads. Matches update as your leads change.': {
    hi: 'अपने मौजूदा फ़िल्टर सहेजें और एक्सपोर्ट, एनरिचमेंट या कैंपेन की लीड चुनने में दोबारा इस्तेमाल करें। लीड बदलने पर मिलान अपडेट होते हैं।',
    gu: 'તમારા હાલના ફિલ્ટર સાચવો અને એક્સપોર્ટ, એનરિચમેન્ટ અથવા ઝુંબેશની લીડ પસંદ કરવા ફરી વાપરો. લીડ બદલાય તેમ મેળ અપડેટ થાય છે.',
    es: 'Guarda tus filtros actuales y reutilízalos para exportar, enriquecer o elegir leads de campaña. Los resultados se actualizan a medida que cambian tus leads.'
  },
  'Saved segment': { hi: 'सहेजा सेगमेंट', gu: 'સાચવેલો સેગમેન્ટ', es: 'Segmento guardado' },
  'Choose a segment': { hi: 'सेगमेंट चुनें', gu: 'સેગમેન્ટ પસંદ કરો', es: 'Elige un segmento' },
  'Segment name': { hi: 'सेगमेंट का नाम', gu: 'સેગમેન્ટનું નામ', es: 'Nombre del segmento' },
  'Save as new': { hi: 'नए रूप में सहेजें', gu: 'નવા તરીકે સાચવો', es: 'Guardar como nuevo' },
  'Update segment': { hi: 'सेगमेंट अपडेट करें', gu: 'સેગમેન્ટ અપડેટ કરો', es: 'Actualizar segmento' },
  'Delete segment': { hi: 'सेगमेंट हटाएँ', gu: 'સેગમેન્ટ કાઢો', es: 'Eliminar segmento' },

  // ── Import ──
  'Import your leads': { hi: 'अपनी लीड आयात करें', gu: 'તમારી લીડ આયાત કરો', es: 'Importa tus leads' },
  "Upload a CSV or Excel file from your CRM or spreadsheet. Map the columns, and we'll deduplicate and validate phone numbers.": {
    hi: 'अपने CRM या स्प्रेडशीट से CSV या Excel फ़ाइल अपलोड करें। कॉलम मिलाएँ, और हम डुप्लिकेट हटाकर फ़ोन नंबर जाँचेंगे।',
    gu: 'તમારા CRM અથવા સ્પ્રેડશીટમાંથી CSV અથવા Excel ફાઇલ અપલોડ કરો. કૉલમ મેળવો, અને અમે ડુપ્લિકેટ દૂર કરીને ફોન નંબર ચકાસીશું.',
    es: 'Sube un archivo CSV o Excel de tu CRM u hoja de cálculo. Asigna las columnas y eliminaremos duplicados y validaremos los teléfonos.'
  },
  'Import from HubSpot': { hi: 'HubSpot से आयात करें', gu: 'HubSpot માંથી આયાત કરો', es: 'Importar desde HubSpot' },
  'Download template': { hi: 'टेम्पलेट डाउनलोड करें', gu: 'ટેમ્પ્લેટ ડાઉનલોડ કરો', es: 'Descargar plantilla' },
  'Choose a .csv or .xlsx file': { hi: '.csv या .xlsx फ़ाइल चुनें', gu: '.csv અથવા .xlsx ફાઇલ પસંદ કરો', es: 'Elige un archivo .csv o .xlsx' },
  'Up to 5,000 rows. Phone or email is required per row.': { hi: 'अधिकतम 5,000 पंक्तियाँ। हर पंक्ति में फ़ोन या ईमेल ज़रूरी है।', gu: 'વધુમાં વધુ 5,000 પંક્તિઓ. દરેક પંક્તિમાં ફોન અથવા ઇમેઇલ જરૂરી છે.', es: 'Hasta 5.000 filas. Cada fila necesita teléfono o correo.' },
  'Map columns · {n} rows': { hi: 'कॉलम मिलाएँ · {n} पंक्तियाँ', gu: 'કૉલમ મેળવો · {n} પંક્તિઓ', es: 'Asignar columnas · {n} filas' },
  '· only the first {n} will be imported': { hi: '· सिर्फ़ पहली {n} आयात होंगी', gu: '· માત્ર પહેલી {n} આયાત થશે', es: '· solo se importarán las primeras {n}' },
  'for numbers without one': { hi: 'बिना कोड वाले नंबरों के लिए', gu: 'કોડ વગરના નંબરો માટે', es: 'para números sin prefijo' },
  'Default country code': { hi: 'डिफ़ॉल्ट देश कोड', gu: 'ડિફોલ્ટ દેશ કોડ', es: 'Prefijo de país predeterminado' },
  'Your column': { hi: 'आपका कॉलम', gu: 'તમારો કૉલમ', es: 'Tu columna' },
  'Maps to': { hi: 'इससे मिलता है', gu: 'આની સાથે મેળ', es: 'Corresponde a' },
  'Sample values': { hi: 'नमूना मान', gu: 'નમૂના મૂલ્યો', es: 'Valores de ejemplo' },
  '— ignore —': { hi: '— अनदेखा करें —', gu: '— અવગણો —', es: '— ignorar —' },
  'Map at least a Phone or Email column.': { hi: 'कम से कम फ़ोन या ईमेल कॉलम मिलाएँ।', gu: 'ઓછામાં ઓછો ફોન અથવા ઇમેઇલ કૉલમ મેળવો.', es: 'Asigna al menos una columna de teléfono o correo.' },
  'Import {n} rows': { hi: '{n} पंक्तियाँ आयात करें', gu: '{n} પંક્તિઓ આયાત કરો', es: 'Importar {n} filas' },
  'Import complete': { hi: 'आयात पूरा हुआ', gu: 'આયાત પૂર્ણ', es: 'Importación completada' },
  Rows: { hi: 'पंक्तियाँ', gu: 'પંક્તિઓ', es: 'Filas' },
  Imported: { hi: 'आयात हुईं', gu: 'આયાત થઈ', es: 'Importadas' },
  Duplicates: { hi: 'डुप्लिकेट', gu: 'ડુપ્લિકેટ', es: 'Duplicados' },
  Invalid: { hi: 'अमान्य', gu: 'અમાન્ય', es: 'No válidas' },
  'Rows not added ({n})': { hi: 'नहीं जोड़ी गई पंक्तियाँ ({n})', gu: 'ન ઉમેરાયેલી પંક્તિઓ ({n})', es: 'Filas no añadidas ({n})' },
  '{n} rows use the same phone or email as an earlier row, so they would be skipped as duplicates.': {
    hi: '{n} पंक्तियों में किसी पिछली पंक्ति वाला ही फ़ोन या ईमेल है, इसलिए वे डुप्लिकेट मानकर छोड़ दी जाएँगी।',
    gu: '{n} પંક્તિઓમાં અગાઉની પંક્તિ જેવો જ ફોન કે ઇમેઇલ છે, તેથી તે ડુપ્લિકેટ તરીકે છોડી દેવાશે.',
    es: '{n} filas usan el mismo teléfono o email que una fila anterior, así que se omitirían como duplicadas.',
  },
  'Keep rows that share a phone number, one lead per company': {
    hi: 'एक ही फ़ोन नंबर वाली पंक्तियाँ रखें, हर कंपनी की एक लीड',
    gu: 'એક જ ફોન નંબર ધરાવતી પંક્તિઓ રાખો, દરેક કંપનીની એક લીડ',
    es: 'Conservar filas que comparten teléfono, un lead por empresa',
  },
  'For a test list where every lead rings the one phone you verified. Campaigns call that number one lead at a time.': {
    hi: 'ऐसी टेस्ट सूची के लिए जिसमें हर लीड आपके एक सत्यापित फ़ोन पर बजती है। कैंपेन उस नंबर पर एक-एक लीड करके कॉल करते हैं।',
    gu: 'એવી ટેસ્ટ યાદી માટે જેમાં દરેક લીડ તમારા એક ચકાસાયેલા ફોન પર વાગે છે. ઝુંબેશ એ નંબર પર એક પછી એક લીડને કૉલ કરે છે.',
    es: 'Para una lista de prueba en la que cada lead llama al único teléfono que verificaste. Las campañas llaman a ese número de un lead en uno.',
  },
  'Monthly lead limit reached': { hi: 'मासिक लीड सीमा पूरी हो गई', gu: 'માસિક લીડ મર્યાદા પૂરી થઈ', es: 'Se alcanzó el límite mensual de leads' },
  '{n} phone numbers were cut short by Excel (they look like 9.19877E+11) and cannot be imported. In Excel, format the Phone column as Text, re-enter the numbers and save the file again.': {
    hi: '{n} फ़ोन नंबर Excel ने छोटे कर दिए हैं (वे 9.19877E+11 जैसे दिखते हैं) और इम्पोर्ट नहीं हो सकते। Excel में Phone कॉलम को Text फ़ॉर्मैट करें, नंबर फिर से भरें और फ़ाइल दोबारा सेव करें।',
    gu: '{n} ફોન નંબર Excel એ ટૂંકા કરી દીધા છે (તે 9.19877E+11 જેવા દેખાય છે) અને ઇમ્પોર્ટ થઈ શકતા નથી. Excel માં Phone કૉલમને Text ફોર્મેટ કરો, નંબર ફરીથી લખો અને ફાઇલ ફરી સેવ કરો.',
    es: 'Excel acortó {n} números de teléfono (se ven como 9.19877E+11) y no se pueden importar. En Excel, da formato de Texto a la columna Phone, vuelve a escribir los números y guarda el archivo de nuevo.',
  },
  'Your plan allows {quota} new leads a month and {left} are left, so only the first {left} new contacts in this file will be added. Upgrade the plan to import the rest.': {
    hi: 'आपका प्लान महीने में {quota} नई लीड देता है और {left} बची हैं, इसलिए इस फ़ाइल के केवल पहले {left} नए संपर्क जोड़े जाएँगे। बाकी इम्पोर्ट करने के लिए प्लान अपग्रेड करें।',
    gu: 'તમારો પ્લાન મહિને {quota} નવી લીડ આપે છે અને {left} બાકી છે, તેથી આ ફાઇલના ફક્ત પહેલા {left} નવા સંપર્કો ઉમેરાશે. બાકીના ઇમ્પોર્ટ કરવા પ્લાન અપગ્રેડ કરો.',
    es: 'Tu plan permite {quota} leads nuevos al mes y quedan {left}, así que solo se añadirán los primeros {left} contactos nuevos de este archivo. Mejora el plan para importar el resto.',
  },
  '{n} rows were not added because this month\'s lead limit ({quota}) was reached. Upgrade the plan, then import the same file again: rows already added are skipped as duplicates.': {
    hi: '{n} पंक्तियाँ नहीं जोड़ी गईं क्योंकि इस महीने की लीड सीमा ({quota}) पूरी हो गई। प्लान अपग्रेड करें, फिर वही फ़ाइल दोबारा इम्पोर्ट करें: पहले से जोड़ी गई पंक्तियाँ डुप्लिकेट मानकर छोड़ दी जाएँगी।',
    gu: '{n} પંક્તિઓ ઉમેરાઈ નથી કારણ કે આ મહિનાની લીડ મર્યાદા ({quota}) પૂરી થઈ ગઈ. પ્લાન અપગ્રેડ કરો, પછી એ જ ફાઇલ ફરી ઇમ્પોર્ટ કરો: પહેલેથી ઉમેરાયેલી પંક્તિઓ ડુપ્લિકેટ તરીકે છોડી દેવાશે.',
    es: 'No se añadieron {n} filas porque se alcanzó el límite de leads de este mes ({quota}). Mejora el plan y vuelve a importar el mismo archivo: las filas ya añadidas se omiten como duplicadas.',
  },
  'Row {n}': { hi: 'पंक्ति {n}', gu: 'પંક્તિ {n}', es: 'Fila {n}' },
  'View imported leads': { hi: 'आयात की गई लीड देखें', gu: 'આયાત કરેલી લીડ જુઓ', es: 'Ver leads importados' },
  'Call them with AI': { hi: 'इन्हें AI से कॉल करें', gu: 'તેમને AI થી કૉલ કરો', es: 'Llamarlos con IA' },
  'Import another file': { hi: 'दूसरी फ़ाइल आयात करें', gu: 'બીજી ફાઇલ આયાત કરો', es: 'Importar otro archivo' },

  // ── Lead detail ──
  'from post': { hi: 'पोस्ट से', gu: 'પોસ્ટમાંથી', es: 'de la publicación' },
  Back: { hi: 'वापस', gu: 'પાછા', es: 'Volver' },
  'Unnamed requester': { hi: 'बिना नाम का अनुरोधकर्ता', gu: 'નામ વગરનો વિનંતીકર્તા', es: 'Solicitante sin nombre' },
  'Lead status': { hi: 'लीड की स्थिति', gu: 'લીડની સ્થિતિ', es: 'Estado del lead' },
  'Test call in browser': { hi: 'ब्राउज़र में टेस्ट कॉल', gu: 'બ્રાઉઝરમાં ટેસ્ટ કૉલ', es: 'Llamada de prueba en el navegador' },
  'Sent to {crm} with a note: the latest AI call summary, or the original post if there is no call yet.': {
    hi: '{crm} को नोट के साथ भेजा: सबसे नई AI कॉल का सारांश, या कॉल न हुई हो तो मूल पोस्ट।',
    gu: '{crm} ને નોંધ સાથે મોકલ્યું: સૌથી નવા AI કૉલનો સારાંશ, અથવા કૉલ ન થયો હોય તો મૂળ પોસ્ટ.',
    es: 'Enviado a {crm} con una nota: el resumen de la última llamada de IA, o la publicación original si aún no hay llamada.'
  },
  'Send to {crm}': { hi: '{crm} को भेजें', gu: '{crm} ને મોકલો', es: 'Enviar a {crm}' },
  'Add a phone number first': { hi: 'पहले फ़ोन नंबर जोड़ें', gu: 'પહેલાં ફોન નંબર ઉમેરો', es: 'Añade primero un teléfono' },
  'AI calling needs an approved offering': { hi: 'AI कॉलिंग के लिए मंज़ूर ऑफ़रिंग चाहिए', gu: 'AI કૉલિંગ માટે મંજૂર ઓફરિંગ જોઈએ', es: 'Las llamadas de IA requieren una oferta aprobada' },
  'Call now with AI': { hi: 'अभी AI से कॉल करें', gu: 'હમણાં AI થી કૉલ કરો', es: 'Llamar ahora con IA' },
  'This prospect responded positively — the AI has stopped contacting them. Your team owns the follow-up from here.': {
    hi: 'इस प्रॉस्पेक्ट ने सकारात्मक जवाब दिया — AI ने संपर्क करना बंद कर दिया है। अब फ़ॉलो-अप आपकी टीम की ज़िम्मेदारी है।',
    gu: 'આ પ્રોસ્પેક્ટે સકારાત્મક જવાબ આપ્યો — AI એ સંપર્ક કરવાનું બંધ કર્યું છે. હવે ફોલો-અપ તમારી ટીમની જવાબદારી છે.',
    es: 'Este prospecto respondió positivamente: la IA ha dejado de contactarlo. A partir de aquí el seguimiento es de tu equipo.'
  },
  'No public email or phone was found for this prospect, so the AI cannot call them.': {
    hi: 'इस प्रॉस्पेक्ट का कोई सार्वजनिक ईमेल या फ़ोन नहीं मिला, इसलिए AI उन्हें कॉल नहीं कर सकता।',
    gu: 'આ પ્રોસ્પેક્ટનો કોઈ જાહેર ઇમેઇલ અથવા ફોન મળ્યો નથી, તેથી AI તેમને કૉલ કરી શકતું નથી.',
    es: 'No se encontró correo ni teléfono público de este prospecto, así que la IA no puede llamarlo.'
  },
  ' Try Enrich below to read their company website, or reach them ': { hi: ' उनकी कंपनी वेबसाइट पढ़ने के लिए नीचे एनरिच आज़माएँ, या उनसे संपर्क करें ', gu: ' તેમની કંપનીની વેબસાઇટ વાંચવા નીચે એનરિચ અજમાવો, અથવા તેમનો સંપર્ક કરો ', es: ' Prueba Enriquecer abajo para leer la web de su empresa, o contacta con ellos ' },
  ' Reach them ': { hi: ' उनसे संपर्क करें ', gu: ' તેમનો સંપર્ક કરો ', es: ' Contacta con ellos ' },
  'the original post': { hi: 'मूल पोस्ट', gu: 'મૂળ પોસ્ટ', es: 'la publicación original' },
  ', where they published the requirement.': { hi: ' पर, जहाँ उन्होंने ज़रूरत प्रकाशित की।', gu: ' પર, જ્યાં તેમણે જરૂરિયાત પ્રકાશિત કરી.', es: ', donde publicaron la necesidad.' },
  'through the platform where they published the requirement.': { hi: 'उस प्लेटफ़ॉर्म के ज़रिए जहाँ उन्होंने ज़रूरत प्रकाशित की।', gu: 'જે પ્લેટફોર્મ પર તેમણે જરૂરિયાત પ્રકાશિત કરી ત્યાં.', es: 'a través de la plataforma donde publicaron la necesidad.' },
  Requirement: { hi: 'ज़रूरत', gu: 'જરૂરિયાત', es: 'Necesidad' },
  'Original post': { hi: 'मूल पोस्ट', gu: 'મૂળ પોસ્ટ', es: 'Publicación original' },
  'Source:': { hi: 'स्रोत:', gu: 'સ્રોત:', es: 'Fuente:' },
  'Posted:': { hi: 'पोस्ट किया:', gu: 'પોસ્ટ કર્યું:', es: 'Publicado:' },
  'Found:': { hi: 'मिला:', gu: 'મળ્યું:', es: 'Encontrado:' },
  'Data confidence:': { hi: 'डेटा विश्वसनीयता:', gu: 'ડેટા વિશ્વસનીયતા:', es: 'Fiabilidad de los datos:' },
  'No requirement text.': { hi: 'ज़रूरत का कोई विवरण नहीं।', gu: 'જરૂરિયાતનું કોઈ વર્ણન નથી.', es: 'Sin texto de la necesidad.' },
  'Why this lead — opportunity fit': { hi: 'यह लीड क्यों — अवसर फ़िट', gu: 'આ લીડ કેમ — તક ફિટ', es: 'Por qué este lead: encaje de la oportunidad' },
  'Re-score': { hi: 'फिर से स्कोर करें', gu: 'ફરી સ્કોર કરો', es: 'Volver a puntuar' },
  'Buying intent': { hi: 'खरीदने की मंशा', gu: 'ખરીદીનો ઇરાદો', es: 'Intención de compra' },
  'Fits who you serve': { hi: 'आपके ग्राहकों से मेल', gu: 'તમારા ગ્રાહકો સાથે મેળ', es: 'Encaja con tu público' },
  Urgency: { hi: 'तात्कालिकता', gu: 'તાકીદ', es: 'Urgencia' },
  Freshness: { hi: 'ताज़गी', gu: 'તાજગી', es: 'Actualidad' },
  'Recommended approach': { hi: 'सुझाया गया तरीका', gu: 'સૂચવેલો અભિગમ', es: 'Enfoque recomendado' },
  Regenerate: { hi: 'फिर से बनाएँ', gu: 'ફરી બનાવો', es: 'Regenerar' },
  'Generate with AI': { hi: 'AI से बनाएँ', gu: 'AI થી બનાવો', es: 'Generar con IA' },
  'Questions to ask': { hi: 'पूछने के सवाल', gu: 'પૂછવાના પ્રશ્નો', es: 'Preguntas que hacer' },
  'Likely objections': { hi: 'संभावित आपत्तियाँ', gu: 'સંભવિત વાંધા', es: 'Objeciones probables' },
  'Next action:': { hi: 'अगला कदम:', gu: 'આગળનું પગલું:', es: 'Siguiente acción:' },
  'best time:': { hi: 'सबसे अच्छा समय:', gu: 'શ્રેષ્ઠ સમય:', es: 'mejor momento:' },
  'Get an AI-written opening, questions and objection handling tailored to this requirement.': {
    hi: 'इस ज़रूरत के हिसाब से AI का लिखा शुरुआती संदेश, सवाल और आपत्तियों के जवाब पाएँ।',
    gu: 'આ જરૂરિયાત માટે AI એ લખેલી શરૂઆત, પ્રશ્નો અને વાંધાના જવાબ મેળવો.',
    es: 'Obtén una apertura, preguntas y respuestas a objeciones escritas por la IA para esta necesidad.'
  },
  'Market intelligence': { hi: 'बाज़ार जानकारी', gu: 'બજાર માહિતી', es: 'Inteligencia de mercado' },
  'Technology stack': { hi: 'तकनीकी स्टैक', gu: 'ટેકનોલોજી સ્ટેક', es: 'Tecnologías' },
  'Hiring signal': { hi: 'भर्ती का संकेत', gu: 'ભરતીનો સંકેત', es: 'Señal de contratación' },
  'No signals detected': { hi: 'कोई संकेत नहीं मिला', gu: 'કોઈ સંકેત મળ્યો નથી', es: 'No se detectaron señales' },
  'Funding signal': { hi: 'फ़ंडिंग का संकेत', gu: 'ભંડોળનો સંકેત', es: 'Señal de financiación' },
  'Competitor insight': { hi: 'प्रतिस्पर्धी जानकारी', gu: 'સ્પર્ધક માહિતી', es: 'Información de la competencia' },
  Observed: { hi: 'देखे गए', gu: 'જોયેલા', es: 'Observadas' },
  'signals were read from the linked page just now.': { hi: 'संकेत अभी जुड़े पेज से पढ़े गए।', gu: 'સંકેતો હમણાં જોડાયેલા પેજ પરથી વાંચ્યા.', es: 'señales se leyeron ahora mismo de la página enlazada.' },
  Inferred: { hi: 'अनुमानित', gu: 'અનુમાનિત', es: 'Deducidas' },
  "ones are the AI's reading of this requirement — treat those as a lead to check, not a fact.": {
    hi: 'संकेत इस ज़रूरत पर AI की समझ हैं — इन्हें जाँचने लायक सुराग मानें, तथ्य नहीं।',
    gu: 'સંકેતો આ જરૂરિયાત પર AI ની સમજ છે — તેમને ચકાસવા જેવો સંકેત ગણો, હકીકત નહીં.',
    es: 'son la interpretación de la IA sobre esta necesidad: tómalas como una pista que comprobar, no como un hecho.'
  },
  "Generate the recommended approach above. The same pass reads the prospect's own website and public job boards for their technology stack and hiring activity, and infers the rest.": {
    hi: 'ऊपर सुझाया गया तरीका बनाएँ। इसी दौरान प्रॉस्पेक्ट की अपनी वेबसाइट और सार्वजनिक जॉब बोर्ड से उनका तकनीकी स्टैक और भर्ती गतिविधि पढ़ी जाती है, और बाकी का अनुमान लगाया जाता है।',
    gu: 'ઉપર સૂચવેલો અભિગમ બનાવો. એ જ વખતે પ્રોસ્પેક્ટની પોતાની વેબસાઇટ અને જાહેર જોબ બોર્ડ પરથી તેમનો ટેકનોલોજી સ્ટેક અને ભરતી પ્રવૃત્તિ વંચાય છે, અને બાકીનું અનુમાન લગાવાય છે.',
    es: 'Genera arriba el enfoque recomendado. En el mismo paso se leen la web del prospecto y los portales de empleo públicos para ver sus tecnologías y contrataciones, y se deduce el resto.'
  },
  'Call history': { hi: 'कॉल इतिहास', gu: 'કૉલ ઇતિહાસ', es: 'Historial de llamadas' },
  'No calls yet.': { hi: 'अभी कोई कॉल नहीं।', gu: 'હજી કોઈ કૉલ નથી.', es: 'Aún no hay llamadas.' },
  'Browser test': { hi: 'ब्राउज़र टेस्ट', gu: 'બ્રાઉઝર ટેસ્ટ', es: 'Prueba en navegador' },
  'Contact & company': { hi: 'संपर्क और कंपनी', gu: 'સંપર્ક અને કંપની', es: 'Contacto y empresa' },
  Enrich: { hi: 'एनरिच करें', gu: 'એનરિચ કરો', es: 'Enriquecer' },
  'No public phone or email': { hi: 'कोई सार्वजनिक फ़ोन या ईमेल नहीं', gu: 'કોઈ જાહેર ફોન અથવા ઇમેઇલ નથી', es: 'Sin teléfono ni correo públicos' },
  'This prospect published the requirement without contact details, so none are shown or invented. Reach them where they posted it. If you find a contact, add it below.': {
    hi: 'इस प्रॉस्पेक्ट ने बिना संपर्क विवरण के ज़रूरत प्रकाशित की, इसलिए कोई दिखाया या गढ़ा नहीं जाता। जहाँ पोस्ट किया वहीं उनसे संपर्क करें। संपर्क मिले तो नीचे जोड़ें।',
    gu: 'આ પ્રોસ્પેક્ટે સંપર્ક વિગતો વગર જરૂરિયાત પ્રકાશિત કરી, તેથી કોઈ બતાવાતી કે ઉપજાવાતી નથી. જ્યાં પોસ્ટ કર્યું ત્યાં તેમનો સંપર્ક કરો. સંપર્ક મળે તો નીચે ઉમેરો.',
    es: 'Este prospecto publicó la necesidad sin datos de contacto, así que no se muestra ni se inventa ninguno. Contáctalo donde lo publicó. Si encuentras un contacto, añádelo abajo.'
  },
  'Contact on {platform}': { hi: '{platform} पर संपर्क करें', gu: '{platform} પર સંપર્ક કરો', es: 'Contactar en {platform}' },
  'e.g. Asia/Kolkata': { hi: 'जैसे Asia/Kolkata', gu: 'દા.ત. Asia/Kolkata', es: 'p. ej. Asia/Kolkata' },
  Notes: { hi: 'नोट्स', gu: 'નોંધો', es: 'Notas' },
  'Delete this lead?': { hi: 'यह लीड हटाएँ?', gu: 'આ લીડ કાઢવી?', es: '¿Eliminar este lead?' },
  'Delete lead': { hi: 'लीड हटाएँ', gu: 'લીડ કાઢો', es: 'Eliminar lead' },
  Save: { hi: 'सहेजें', gu: 'સાચવો', es: 'Guardar' },
  'Labels show where each value came from. Contact details are only kept when publicly available or provided by you.': {
    hi: 'लेबल बताते हैं कि हर मान कहाँ से आया। संपर्क विवरण तभी रखे जाते हैं जब वे सार्वजनिक हों या आपने दिए हों।',
    gu: 'લેબલ બતાવે છે કે દરેક મૂલ્ય ક્યાંથી આવ્યું. સંપર્ક વિગતો ત્યારે જ રખાય છે જ્યારે તે જાહેર હોય અથવા તમે આપી હોય.',
    es: 'Las etiquetas indican de dónde salió cada dato. Los contactos solo se guardan si son públicos o los aportas tú.'
  },
  'Call now with the AI agent': { hi: 'अभी AI एजेंट से कॉल करें', gu: 'હમણાં AI એજન્ટથી કૉલ કરો', es: 'Llamar ahora con el agente de IA' },
  "The AI will introduce itself as an assistant for your company, disclose recording, and hand the prospect to your team if they're interested.": {
    hi: 'AI खुद को आपकी कंपनी का सहायक बताएगा, रिकॉर्डिंग की जानकारी देगा, और प्रॉस्पेक्ट रुचि दिखाए तो उसे आपकी टीम को सौंप देगा।',
    gu: 'AI પોતાને તમારી કંપનીનો સહાયક તરીકે ઓળખાવશે, રેકોર્ડિંગની જાણ કરશે, અને પ્રોસ્પેક્ટ રસ બતાવે તો તેને તમારી ટીમને સોંપશે.',
    es: 'La IA se presentará como asistente de tu empresa, avisará de la grabación y pasará el prospecto a tu equipo si está interesado.'
  },
  'Place call': { hi: 'कॉल करें', gu: 'કૉલ કરો', es: 'Llamar' },
  'Add a lead': { hi: 'लीड जोड़ें', gu: 'લીડ ઉમેરો', es: 'Añadir un lead' },
  'with country code, or set default': { hi: 'देश कोड के साथ, या डिफ़ॉल्ट सेट करें', gu: 'દેશ કોડ સાથે, અથવા ડિફોલ્ટ સેટ કરો', es: 'con prefijo de país, o define uno predeterminado' },
  Phone: { hi: 'फ़ोन', gu: 'ફોન', es: 'Teléfono' },
  Country: { hi: 'देश', gu: 'દેશ', es: 'País' },
  'helps the AI agent': { hi: 'AI एजेंट की मदद करता है', gu: 'AI એજન્ટને મદદ કરે છે', es: 'ayuda al agente de IA' },
  'Their need': { hi: 'उनकी ज़रूरत', gu: 'તેમની જરૂરિયાત', es: 'Su necesidad' },
  'Add lead': { hi: 'लीड जोड़ें', gu: 'લીડ ઉમેરો', es: 'Añadir lead' },

  // ── Lead list ──
  'Delete {n} lead(s)? This cannot be undone.': { hi: '{n} लीड हटाएँ? यह वापस नहीं होगा।', gu: '{n} લીડ કાઢવી? આ પાછું નહીં થાય.', es: '¿Eliminar {n} lead(s)? No se puede deshacer.' },
  ' from this discovery run': { hi: ' इस खोज से', gu: ' આ શોધમાંથી', es: ' de esta búsqueda' },
  'Export CSV': { hi: 'CSV एक्सपोर्ट करें', gu: 'CSV એક્સપોર્ટ કરો', es: 'Exportar CSV' },
  'Export Excel': { hi: 'Excel एक्सपोर्ट करें', gu: 'Excel એક્સપોર્ટ કરો', es: 'Exportar Excel' },
  Import: { hi: 'आयात करें', gu: 'આયાત કરો', es: 'Importar' },
  'Smart Search — ask in plain words, in English, हिन्दी or ગુજરાતી': {
    hi: 'स्मार्ट सर्च — सीधे शब्दों में पूछें, English, हिन्दी या ગુજરાતી में',
    gu: 'સ્માર્ટ સર્ચ — સરળ શબ્દોમાં પૂછો, English, हिन्दी અથવા ગુજરાતીમાં',
    es: 'Búsqueda inteligente: pregunta con tus palabras, en English, हिन्दी o ગુજરાતી'
  },
  'e.g. Gujarat companies needing SharePoint, posted this month, that I can call': {
    hi: 'जैसे गुजरात की कंपनियाँ जिन्हें SharePoint चाहिए, इस महीने पोस्ट किया, जिन्हें मैं कॉल कर सकूँ',
    gu: 'દા.ત. ગુજરાતની કંપનીઓ જેમને SharePoint જોઈએ, આ મહિને પોસ્ટ કર્યું, જેમને હું કૉલ કરી શકું',
    es: 'p. ej. empresas de Gujarat que necesitan SharePoint, publicado este mes, a las que pueda llamar'
  },
  Search: { hi: 'खोजें', gu: 'શોધો', es: 'Buscar' },
  'Location: {value}': { hi: 'स्थान: {value}', gu: 'સ્થાન: {value}', es: 'Ubicación: {value}' },
  'Industry: {value}': { hi: 'उद्योग: {value}', gu: 'ઉદ્યોગ: {value}', es: 'Sector: {value}' },
  'Posted in the last {n} days': { hi: 'पिछले {n} दिनों में पोस्ट', gu: 'છેલ્લા {n} દિવસમાં પોસ્ટ', es: 'Publicado en los últimos {n} días' },
  'Remove filter {label}': { hi: 'फ़िल्टर हटाएँ: {label}', gu: 'ફિલ્ટર કાઢો: {label}', es: 'Quitar filtro {label}' },
  'Name, company, requirement…': { hi: 'नाम, कंपनी, ज़रूरत…', gu: 'નામ, કંપની, જરૂરિયાત…', es: 'Nombre, empresa, necesidad…' },
  Origin: { hi: 'स्रोत', gu: 'મૂળ', es: 'Origen' },
  Discovered: { hi: 'खोजी गई', gu: 'શોધાયેલી', es: 'Descubiertos' },
  'Min fit': { hi: 'न्यूनतम फ़िट', gu: 'ન્યૂનતમ ફિટ', es: 'Encaje mínimo' },
  Any: { hi: 'कोई भी', gu: 'કોઈ પણ', es: 'Cualquiera' },
  'Hot only': { hi: 'सिर्फ़ हॉट', gu: 'માત્ર હોટ', es: 'Solo calientes' },
  'Has phone': { hi: 'फ़ोन है', gu: 'ફોન છે', es: 'Con teléfono' },
  'Enrich filtered leads': { hi: 'फ़िल्टर की गई लीड एनरिच करें', gu: 'ફિલ્ટર કરેલી લીડ એનરિચ કરો', es: 'Enriquecer leads filtrados' },
  'All matching leads, across every page. Only missing contacts are enriched.': {
    hi: 'हर पेज की सभी मेल खाती लीड। सिर्फ़ छूटे संपर्क एनरिच होते हैं।',
    gu: 'દરેક પેજની બધી મેળ ખાતી લીડ. માત્ર ખૂટતા સંપર્કો જ એનરિચ થાય છે.',
    es: 'Todos los leads que coinciden, en todas las páginas. Solo se completan los contactos que faltan.'
  },
  'Enrich selected': { hi: 'चुनी हुई एनरिच करें', gu: 'પસંદ કરેલી એનરિચ કરો', es: 'Enriquecer seleccionados' },
  'Set status': { hi: 'स्थिति तय करें', gu: 'સ્થિતિ નક્કી કરો', es: 'Cambiar estado' },
  'Set status…': { hi: 'स्थिति तय करें…', gu: 'સ્થિતિ નક્કી કરો…', es: 'Cambiar estado…' },
  'No leads match': { hi: 'कोई लीड मेल नहीं खाती', gu: 'કોઈ લીડ મેળ ખાતી નથી', es: 'Ningún lead coincide' },
  'Run a discovery, import your own list, or clear the filters.': { hi: 'खोज चलाएँ, अपनी सूची आयात करें, या फ़िल्टर हटाएँ।', gu: 'શોધ ચલાવો, તમારી યાદી આયાત કરો, અથવા ફિલ્ટર દૂર કરો.', es: 'Ejecuta una búsqueda, importa tu lista o quita los filtros.' },
  'Import CSV / Excel': { hi: 'CSV / Excel आयात करें', gu: 'CSV / Excel આયાત કરો', es: 'Importar CSV / Excel' },
  Fit: { hi: 'फ़िट', gu: 'ફિટ', es: 'Encaje' },
  'Requirement & source': { hi: 'ज़रूरत और स्रोत', gu: 'જરૂરિયાત અને સ્રોત', es: 'Necesidad y fuente' },
  Contact: { hi: 'संपर्क', gu: 'સંપર્ક', es: 'Contacto' },
  Found: { hi: 'मिला', gu: 'મળ્યું', es: 'Encontrado' },
  'Select lead': { hi: 'लीड चुनें', gu: 'લીડ પસંદ કરો', es: 'Seleccionar lead' },
  'No phone': { hi: 'फ़ोन नहीं', gu: 'ફોન નથી', es: 'Sin teléfono' },
  'Has email': { hi: 'ईमेल है', gu: 'ઇમેઇલ છે', es: 'Con correo' },
  'No email': { hi: 'ईमेल नहीं', gu: 'ઇમેઇલ નથી', es: 'Sin correo' },

  // ── Prospects ──
  'AI will call back {time}': { hi: 'AI {time} पर फिर कॉल करेगा', gu: 'AI {time} એ ફરી કૉલ કરશે', es: 'La IA devolverá la llamada {time}' },
  'Call details': { hi: 'कॉल का विवरण', gu: 'કૉલની વિગતો', es: 'Detalles de la llamada' },
  'Mark followed up': { hi: 'फ़ॉलो-अप हुआ चिह्नित करें', gu: 'ફોલો-અપ થયું ચિહ્નિત કરો', es: 'Marcar como atendido' },
  'Prospects who responded positively on an AI call. The AI has stopped contacting them — follow up personally.': {
    hi: 'वे प्रॉस्पेक्ट जिन्होंने AI कॉल पर सकारात्मक जवाब दिया। AI ने संपर्क बंद कर दिया है — खुद फ़ॉलो-अप करें।',
    gu: 'જે પ્રોસ્પેક્ટે AI કૉલ પર સકારાત્મક જવાબ આપ્યો. AI એ સંપર્ક બંધ કર્યો છે — જાતે ફોલો-અપ કરો.',
    es: 'Prospectos que respondieron positivamente en una llamada de IA. La IA ha dejado de contactarlos: haz tú el seguimiento.'
  },
  'No interested prospects yet': { hi: 'अभी कोई रुचि रखने वाला प्रॉस्पेक्ट नहीं', gu: 'હજી કોઈ રસ ધરાવતો પ્રોસ્પેક્ટ નથી', es: 'Aún no hay prospectos interesados' },
  'When a prospect asks for a meeting, proposal or pricing on an AI call, they show up here instantly.': {
    hi: 'जब कोई प्रॉस्पेक्ट AI कॉल पर मीटिंग, प्रस्ताव या कीमत पूछता है, वह तुरंत यहाँ दिखता है।',
    gu: 'જ્યારે કોઈ પ્રોસ્પેક્ટ AI કૉલ પર મીટિંગ, પ્રસ્તાવ અથવા કિંમત પૂછે, ત્યારે તે તરત અહીં દેખાય છે.',
    es: 'Cuando un prospecto pide una reunión, una propuesta o precios en una llamada de IA, aparece aquí al instante.'
  },
  'Callbacks scheduled by the AI': { hi: 'AI द्वारा शेड्यूल किए कॉलबैक', gu: 'AI એ શેડ્યૂલ કરેલા કૉલબેક', es: 'Devoluciones programadas por la IA' }
};
