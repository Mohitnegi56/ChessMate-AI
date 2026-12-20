/** Palette: jet black, cerulean blue, neon rose. */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        jet: '#050506',
        panel: '#0e0f12',
        raised: '#15171b',
        line: '#23262d',
        mute: '#8b93a1',
        cerulean: { 300: '#8fcdf5', 400: '#3da5e8', 500: '#2a8bd0', 600: '#1f6fae', 900: '#0b2a44' },
        rose: { 300: '#ff9cc7', 400: '#ff5aa5', 500: '#ff2e88', 600: '#d41a6c', 900: '#46102c' },
      },
      fontFamily: {
        display: ['"Bricolage Grotesque"', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        sans: ['"IBM Plex Sans"', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
      boxShadow: { board: '0 30px 80px -30px rgba(42,139,208,0.35)' },
    },
  },
  plugins: [],
}
