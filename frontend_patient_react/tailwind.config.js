/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        tngov: {
          blue: '#003366',
          darkblue: '#002244',
          lightblue: '#E6F0FA',
          green: '#008040',
          lightgreen: '#E6F4EA',
          gold: '#D4AF37',
          red: '#D32F2F',
        }
      },
      fontFamily: {
        tamil: ['"Noto Sans Tamil"', 'sans-serif'],
        heading: ['Inter', 'sans-serif']
      }
    },
  },
  plugins: [],
}
