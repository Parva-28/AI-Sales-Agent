/** @type {import('tailwindcss').Config} */
// Shared terminal palette. Geometry and typography stay independent of colour.
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: '#FFF8E7',
        surface: '#FFFEF7',
        'surface-dim': '#EDE5D5',
        darknav: '#171717',
        ink: '#171717',
        'border-hairline': '#171717',
        'border-soft': '#D6CEBE',
        'text-primary': '#171717',
        'text-secondary': '#4B4842',
        'text-muted': '#4B4842',
        // Execution and success: bright fills, dark readable text on light surfaces.
        // Each tint is a pale wash of its own hue. They were all one beige, so every
        // banner tone looked the same and an objection in a transcript could not be told
        // from an agent line. All stay light enough that dark text on them reads easily.
        brand: '#37C978',
        'brand-hover': '#2DB96B',
        'brand-tint': '#DFF5E8',
        'brand-text': '#171717',
        success: '#17653B',
        'success-tint': '#DCEFE2',
        // AI and information. Large content panels retain a neutral ground.
        accent: '#2455F5',
        'accent-hover': '#1945D8',
        'accent-tint': '#E1E8FE',
        // Urgent fills and readable error text are deliberately separate.
        coral: '#EF4B46',
        'coral-hover': '#DF403B',
        'coral-tint': '#FDE3E2',
        danger: '#B42318',
        'danger-tint': '#FBE0DD',
        priority: '#FFD600',
        'priority-hover': '#ECC500',
        'priority-text': '#695200',
        schedule: '#FF922E',
        'schedule-hover': '#F18320',
        warning: '#8A3B00',
        'warning-tint': '#FCE9D6',
        evidence: '#171717',
        'evidence-hover': '#4B4842',
        'evidence-tint': '#E7E3DA',
      },
      // Noto comes after the Latin faces, never before. A browser picks a font per
      // character, so Latin keeps Inter and only Devanagari or Gujarati falls through
      // to Noto. Without them those scripts render as empty boxes — including a
      // prospect's own name on an otherwise English screen, and the logo itself.
      fontFamily: {
        display: ['Space Grotesk', 'Inter', 'Noto Sans Devanagari', 'Noto Sans Gujarati', 'system-ui', 'sans-serif'],
        sans: ['Inter', 'Noto Sans Devanagari', 'Noto Sans Gujarati', 'system-ui', '-apple-system', 'sans-serif'],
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
        xs: '2px 2px 0 0 #171717',
        card: 'none',
        elevated: '4px 4px 0 0 #171717',
        hard: '3px 3px 0 0 #171717',
        glow: '3px 3px 0 0 #171717',
        'glow-purple': '3px 3px 0 0 #2455F5',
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
