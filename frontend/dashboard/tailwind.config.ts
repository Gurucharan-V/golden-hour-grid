import type { Config } from 'tailwindcss';

const config: Config = {
  content: [
    './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
    './src/components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: '#0066CC',
          light: '#0080FF',
          dark: '#004C99',
        },
        secondary: '#000000',
        background: '#FFFFFF',
        surface: '#F5F5F5',
        border: '#E0E0E0',
        text: '#1A1A1A',
        textMuted: '#666666',
        success: '#008000',
        warning: '#FF8C00',
        danger: '#CC0000',
        // Coverage bands
        coverageGood: '#008000',    // <30 min
        coverageAcceptable: '#FF8C00', // 30-60 min
        coverageDesert: '#CC0000',     // >60 min
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
    },
  },
  plugins: [],
};

export default config;