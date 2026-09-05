/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: '#F4F6FA',
        surface: '#FFFFFF',
        darknav: '#0B0F19',
        'border-hairline': '#EBF0F6',
        'text-primary': '#0F172A',
        'text-secondary': '#475569',
        'text-muted': '#64748B',
        brand: '#2563EB',
        'brand-hover': '#1D4ED8',
        'brand-tint': '#EFF6FF',
        evidence: '#0D9488',
        'evidence-tint': '#F0FDFA',
        success: '#047857',
        'success-tint': '#ECFDF5',
        warning: '#B45309',
        'warning-tint': '#FFFBEB',
        danger: '#DC2626',
        'danger-tint': '#FEF2F2',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['IBM Plex Mono', 'SFMono-Regular', 'Consolas', 'monospace'],
      },
      borderRadius: {
        ctrl: '12px',
        card: '22px',
        modal: '24px',
        '2xl': '18px',
        '3xl': '24px',
      },
      boxShadow: {
        card: '0 4px 24px -2px rgba(15, 23, 42, 0.04)',
        elevated: '0 12px 32px -4px rgba(15, 23, 42, 0.08)',
        xs: '0 1px 2px 0 rgba(0, 0, 0, 0.05)',
      },
    },
  },
  plugins: [],
}
