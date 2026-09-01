/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: '#F6F7FB',
        surface: '#FFFFFF',
        'border-hairline': '#E2E5EE',
        'text-primary': '#12172B',
        'text-secondary': '#5B6178',
        'text-muted': '#8A90A6',
        brand: '#2F4B9E',
        'brand-hover': '#24397C',
        'brand-tint': '#EAEEFA',
        evidence: '#0E7C86',
        'evidence-tint': '#E6F5F6',
        success: '#1E8E5A',
        'success-tint': '#E7F6EE',
        warning: '#B7791F',
        'warning-tint': '#FBF2E1',
        danger: '#C0392B',
        'danger-tint': '#FBEAE8',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['IBM Plex Mono', 'SFMono-Regular', 'Consolas', 'monospace'],
      },
      borderRadius: {
        ctrl: '6px',
        card: '10px',
        modal: '16px',
      },
      boxShadow: {
        elevated: '0 8px 24px rgba(18, 23, 43, 0.08)',
      },
    },
  },
  plugins: [],
}
