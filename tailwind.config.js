/** @type {import('tailwindcss').Config} */
// Neo-Terminal Intelligence — token names are unchanged so every screen picks up
// the new design language without touching its markup.
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: '#F4F4F0',
        surface: '#FFFFFF',
        'surface-dim': '#EAEAE5',
        darknav: '#0D0E11',
        ink: '#111111',
        // every border in the app becomes a structural black stroke
        'border-hairline': '#111111',
        'border-soft': '#D6D6CE',
        'text-primary': '#111111',
        'text-secondary': '#3F3F3A',
        'text-muted': '#737373',
        // electric lime — operational / positive
        brand: '#D4FF32',
        'brand-hover': '#C2ED20',
        'brand-tint': '#F2FFC7',
        'brand-text': '#111111',
        // tech violet — systemic intelligence
        accent: '#6936F5',
        'accent-hover': '#5A2BDC',
        'accent-tint': '#EDE8FF',
        // alert neon red — stop / competitor / risk
        coral: '#FF334B',
        'coral-hover': '#E62942',
        'coral-tint': '#FFE5E8',
        // graphite — neutral data
        evidence: '#2E323B',
        'evidence-hover': '#16181D',
        'evidence-tint': '#E2E4E9',
        success: '#4D7C0F',
        'success-tint': '#F2FFC7',
        warning: '#B45309',
        'warning-tint': '#FFF3D6',
        danger: '#FF334B',
        'danger-tint': '#FFE5E8',
      },
      fontFamily: {
        display: ['Space Grotesk', 'Inter', 'system-ui', 'sans-serif'],
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'IBM Plex Mono', 'SFMono-Regular', 'Consolas', 'monospace'],
      },
      // Sharp architecture: nothing is rounded except pill badges and avatars.
      borderRadius: {
        none: '0px',
        sm: '0px',
        DEFAULT: '0px',
        md: '0px',
        lg: '0px',
        xl: '0px',
        '2xl': '0px',
        '3xl': '0px',
        '4xl': '0px',
        ctrl: '0px',
        card: '0px',
        modal: '0px',
        full: '9999px',
      },
      // Hard-cast offsets only — zero blur anywhere.
      boxShadow: {
        xs: '2px 2px 0 0 #111111',
        card: 'none',
        elevated: '4px 4px 0 0 #111111',
        hard: '3px 3px 0 0 #111111',
        glow: '3px 3px 0 0 #111111',
        'glow-purple': '3px 3px 0 0 #6936F5',
        none: 'none',
      },
      borderWidth: {
        DEFAULT: '1px',
        '1.5': '1.5px',
        3: '3px',
      },
      letterSpacing: {
        term: '0.08em',
      },
    },
  },
  plugins: [],
}
