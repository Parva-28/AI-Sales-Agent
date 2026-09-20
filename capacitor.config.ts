import type { CapacitorConfig } from '@capacitor/cli';

// Native Android/iOS shells around the same React app. Build the web bundle with
// VITE_API_BASE_URL pointing at the deployed backend before `npx cap sync`.
const config: CapacitorConfig = {
  appId: 'com.aisalesagent.app',
  appName: 'KHOJ.AI',
  webDir: 'dist',
  server: {
    androidScheme: 'https'
  },
  android: {
    // The app is served from https://localhost inside the WebView. A backend reached
    // over plain http — a laptop on the same Wi-Fi during a demo — is mixed content
    // and is blocked without this. A deployed https API does not need it; see
    // network_security_config.xml, which still limits cleartext to private addresses.
    allowMixedContent: true
  }
};

export default config;
