/** @type {import('tailwindcss').Config} */
export default {
  content: [
    './src/renderer/index.html',
    './src/renderer/**/*.{js,ts,jsx,tsx}',
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#eff6ff',
          100: '#dbeafe',
          200: '#bfdbfe',
          300: '#93c5fd',
          400: '#60a5fa',
          500: '#3b82f6',
          600: '#2563eb',
          700: '#1d4ed8',
          800: '#1e40af',
          900: '#1e3a8a',
        },
        surface: {
          light: 'rgba(255, 255, 255, 0.85)',
          dark: 'rgba(17, 24, 39, 0.85)',
        },
      },
      backdropBlur: {
        glass: '30px',
      },
      borderRadius: {
        card: '1rem',
        pill: '9999px',
      },
      spacing: {
        '4': '0.25rem',
        '8': '0.5rem',
        '12': '0.75rem',
        '16': '1rem',
        '24': '1.5rem',
      },
      boxShadow: {
        soft: '0 8px 32px rgba(0, 0, 0, 0.15)',
        card: '0 4px 16px rgba(0, 0, 0, 0.1)',
      },
      fontSize: {
        base: ['15px', '1.5'],
        section: ['20px', '1.4'],
      },
      transitionDuration: {
        fast: '120ms',
        base: '180ms',
      },
    },
  },
  plugins: [],
};
