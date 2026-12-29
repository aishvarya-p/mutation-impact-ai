/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: '#F5F7F6',
        mist: '#E7EFEC',
        line: '#D8E1DD',
        ink: {
          DEFAULT: '#183B36',
          muted: '#52645F',
        },
        teal: {
          DEFAULT: '#176B5B',
          dark: '#125548',
          soft: '#E7EFEC',
        },
        coral: {
          DEFAULT: '#D77A68',
          dark: '#B85D4C',
          soft: '#FAF0ED',
        },
        // Compatibility aliases so untouched pages continue compiling seamlessly
        scientific: {
          950: '#102A26',
          900: '#183B36',
          800: '#176B5B',
          700: '#1E7E6C',
          600: '#2A917E',
          500: '#3EA390',
          400: '#64B8A8',
          300: '#94CFC4',
          200: '#C4E3DC',
          100: '#E7EFEC',
          50: '#F5F7F6',
        },
        ivory: {
          50: '#FFFFFF',
          100: '#F5F7F6',
          200: '#E7EFEC',
          300: '#D8E1DD',
        },
        slate: {
          850: '#183B36',
          950: '#102A26',
        }
      },
      fontFamily: {
        serif: ['Newsreader', 'Georgia', 'Cambria', 'serif'],
        sans: ['"Plus Jakarta Sans"', '-apple-system', 'BlinkMacSystemFont', '"Segoe UI"', 'sans-serif'],
        mono: ['"IBM Plex Mono"', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'Monaco', 'Consolas', 'monospace'],
      }
    },
  },
  plugins: [],
}
