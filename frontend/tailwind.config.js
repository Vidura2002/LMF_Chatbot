/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          DEFAULT: '#cf1e21',
          50: '#fef2f2',
          100: '#fee2e2',
          200: '#fecaca',
          300: '#fca5a5',
          400: '#f87171',
          500: '#cf1e21',
          600: '#b91c1c',
          700: '#991b1b',
        },
        sidebar: {
          DEFAULT: '#1a1b21',
          light: '#22232b',
          border: '#2a2b33',
        },
        surface: {
          DEFAULT: '#f5f6f8',
          card: '#ffffff',
          muted: '#f6f7f9',
          border: '#e5e7eb',
        },
      },
    },
  },
  plugins: [],
};
