import type { CapacitorConfig } from '@capacitor/cli';

// Native Android/iOS shells around the same React app. Build the web bundle with
// VITE_API_BASE_URL pointing at the deployed backend before `npx cap sync`.
const config: CapacitorConfig = {
  appId: 'com.aisalesagent.app',
  appName: 'AI Sales Agent',
  webDir: 'dist',
  server: {
    androidScheme: 'https'
  }
};

export default config;
