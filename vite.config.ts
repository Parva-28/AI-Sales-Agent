import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    // Listen on every interface so the app works via localhost, 127.0.0.1 and from a
    // phone on the same network (needed for the Capacitor build).
    host: true,
    // In development the browser talks only to this origin and Vite forwards /api to
    // the backend. That removes CORS from the picture entirely, and sidesteps Windows
    // resolving "localhost" to IPv6 ::1 while the API listens on IPv4.
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
})
