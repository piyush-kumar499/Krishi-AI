/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#e8f5e9',
          100: '#c8e6c9',
          200: '#a5d6a7',
          300: '#81c784',
          400: '#66bb6a',
          500: '#1B5E20',
          600: '#2E7D32',
          700: '#1B5E20',
          800: '#145218',
          900: '#0d3b11',
        },
        accent: '#2E7D32',
      },
    },
  },
  plugins: [],
}
