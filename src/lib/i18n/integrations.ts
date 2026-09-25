import type { Translation } from '../i18n-text';

// Settings → CRM & integrations. Product names (HubSpot, Zoho CRM, Pipedrive) and the
// labels printed on the CRMs' own screens (Client ID, Self Client) stay in English,
// so the words match what the person sees when they go to copy them.
export const TEXT_INTEGRATIONS: Record<string, Translation> = {
  'CRM integrations': { hi: 'CRM इंटीग्रेशन', gu: 'CRM ઇન્ટિગ્રેશન', es: 'Integraciones de CRM' },
  'Import contacts as leads, and every prospect who turns interested is sent to each connected CRM automatically, with the AI call summary as a note. Any other CRM can use the signed webhook below.': {
    hi: 'संपर्कों को लीड के रूप में आयात करें। जो भी प्रॉस्पेक्ट रुचि दिखाता है, वह AI कॉल के सारांश को नोट के रूप में लेकर हर जुड़े CRM में अपने-आप भेजा जाता है। कोई दूसरा CRM नीचे दिए साइन किए गए वेबहुक का उपयोग कर सकता है।',
    gu: 'સંપર્કોને લીડ તરીકે આયાત કરો. જે પણ પ્રોસ્પેક્ટ રસ બતાવે છે તે AI કોલના સારાંશને નોંધ તરીકે લઈને દરેક જોડાયેલા CRM માં આપમેળે મોકલાય છે. બીજું કોઈ CRM નીચેના સાઇન કરેલા વેબહુકનો ઉપયોગ કરી શકે છે.',
    es: 'Importa contactos como leads, y cada prospecto que muestra interés se envía automáticamente a cada CRM conectado, con el resumen de la llamada de IA como nota. Cualquier otro CRM puede usar el webhook firmado de abajo.'
  },
  Connected: { hi: 'जुड़ा हुआ', gu: 'જોડાયેલું', es: 'Conectado' },
  'Not connected': { hi: 'जुड़ा नहीं', gu: 'જોડાયેલું નથી', es: 'No conectado' },
  'Contacts and notes sync through your private-app token.': {
    hi: 'संपर्क और नोट्स आपके प्राइवेट-ऐप टोकन से सिंक होते हैं।',
    gu: 'સંપર્કો અને નોંધો તમારા પ્રાઇવેટ-એપ ટોકનથી સિંક થાય છે.',
    es: 'Los contactos y las notas se sincronizan con tu token de app privada.'
  },
  'Last sync {when}': { hi: 'पिछला सिंक {when}', gu: 'છેલ્લું સિંક {when}', es: 'Última sincronización {when}' },
  'Connected {when}. Nothing synced yet.': {
    hi: '{when} जुड़ा। अभी तक कुछ सिंक नहीं हुआ।',
    gu: '{when} જોડાયું. હજી સુધી કંઈ સિંક થયું નથી.',
    es: 'Conectado {when}. Aún no se ha sincronizado nada.'
  },
  'Imported {created} of {fetched} {crm} contacts ({duplicates} already here).': {
    hi: '{crm} के {fetched} में से {created} संपर्क आयात हुए ({duplicates} पहले से मौजूद थे)।',
    gu: '{crm} ના {fetched} માંથી {created} સંપર્કો આયાત થયા ({duplicates} પહેલેથી હતા).',
    es: 'Se importaron {created} de {fetched} contactos de {crm} ({duplicates} ya estaban aquí).'
  },
  'Import contacts': { hi: 'संपर्क आयात करें', gu: 'સંપર્કો આયાત કરો', es: 'Importar contactos' },
  Disconnect: { hi: 'डिस्कनेक्ट करें', gu: 'ડિસ્કનેક્ટ કરો', es: 'Desconectar' },
  Connect: { hi: 'कनेक्ट करें', gu: 'કનેક્ટ કરો', es: 'Conectar' },
  Copy: { hi: 'कॉपी करें', gu: 'કૉપિ કરો', es: 'Copiar' },
  'HubSpot connected.': { hi: 'HubSpot जुड़ गया।', gu: 'HubSpot જોડાઈ ગયું.', es: 'HubSpot conectado.' },
  'Zoho CRM connected.': { hi: 'Zoho CRM जुड़ गया।', gu: 'Zoho CRM જોડાઈ ગયું.', es: 'Zoho CRM conectado.' },
  'Pipedrive connected.': { hi: 'Pipedrive जुड़ गया।', gu: 'Pipedrive જોડાઈ ગયું.', es: 'Pipedrive conectado.' },
  'A private-app token with CRM contacts read/write scopes.': {
    hi: 'CRM संपर्कों को पढ़ने/लिखने की अनुमति वाला प्राइवेट-ऐप टोकन।',
    gu: 'CRM સંપર્કો વાંચવા/લખવાની પરવાનગી વાળો પ્રાઇવેટ-એપ ટોકન.',
    es: 'Un token de app privada con permisos de lectura y escritura de contactos del CRM.'
  },
  'Open the Zoho API console and add a Self Client.': {
    hi: 'Zoho API कंसोल खोलें और एक Self Client जोड़ें।',
    gu: 'Zoho API કન્સોલ ખોલો અને એક Self Client ઉમેરો.',
    es: 'Abre la consola de API de Zoho y añade un Self Client.'
  },
  'Copy its Client ID and Client Secret into the fields below.': {
    hi: 'उसका Client ID और Client Secret नीचे के खानों में कॉपी करें।',
    gu: 'તેનો Client ID અને Client Secret નીચેના ખાનામાં કૉપિ કરો.',
    es: 'Copia su Client ID y Client Secret en los campos de abajo.'
  },
  'Under Generate Code, paste this scope, pick 10 minutes, and paste the code here straight away:': {
    hi: 'Generate Code में यह स्कोप डालें, 10 मिनट चुनें, और मिला कोड तुरंत यहाँ डालें:',
    gu: 'Generate Code માં આ સ્કોપ નાખો, 10 મિનિટ પસંદ કરો, અને મળેલો કોડ તરત અહીં નાખો:',
    es: 'En Generate Code, pega este scope, elige 10 minutos y pega el código aquí enseguida:'
  },
  'Data centre': { hi: 'डेटा सेंटर', gu: 'ડેટા સેન્ટર', es: 'Centro de datos' },
  'Client ID': { hi: 'Client ID', gu: 'Client ID', es: 'Client ID' },
  'Client Secret': { hi: 'Client Secret', gu: 'Client Secret', es: 'Client Secret' },
  'Generated code': { hi: 'बनाया गया कोड', gu: 'બનાવેલો કોડ', es: 'Código generado' },
  'Your API token is under Settings → Personal preferences → API in Pipedrive.': {
    hi: 'आपका API टोकन Pipedrive में Settings → Personal preferences → API में है।',
    gu: 'તમારો API ટોકન Pipedrive માં Settings → Personal preferences → API માં છે.',
    es: 'Tu token de API está en Pipedrive, en Settings → Personal preferences → API.'
  },
  'Open it': { hi: 'खोलें', gu: 'ખોલો', es: 'Abrirlo' },
  'Company domain': { hi: 'कंपनी डोमेन', gu: 'કંપની ડોમેન', es: 'Dominio de la empresa' },
  'API token': { hi: 'API टोकन', gu: 'API ટોકન', es: 'Token de API' }
};
