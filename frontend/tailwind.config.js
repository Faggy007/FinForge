/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        alfa: {
          // Accent Primary
          red: '#EF3124',
          'red-hover': '#E32A17',
          'red-active': '#D72505',
          'red-light': '#FFEBEB',
          
          // Accent Secondary / Charcoal Dark
          dark: '#212124',
          'dark-hover': '#2F2F32',
          'dark-press': '#353539',
          'dark-text': '#121213',
          'dark-surface': '#1C1C1E',
          'dark-muted': '#29292C',
          
          // Neutrals (Bluetint)
          'neutral-0': '#FFFFFF',
          'neutral-100': '#F2F3F5',
          'neutral-200': '#EDEEF0',
          'neutral-300': '#E7E8EB',
          'neutral-400': '#D2D3D9',
          'neutral-500': '#BABBC2',
          'neutral-700': '#898991',
          'neutral-900': '#5F5F66',
          'neutral-1300': '#212124',
          'neutral-1500': '#121213',

          // Semantic aliases
          bg: '#F2F3F5',
          'bg-muted': '#EDEEF0',
          'bg-subtle': '#F8F9FA',
          border: '#E7E8EB',
          'border-hover': '#D2D3D9',
          'border-strong': '#BABBC2',
          slate: '#5F5F66',
          muted: '#898991',
          
          // Statuses
          green: '#17D055',
          'green-dark': '#0CC44D',
          'green-light': '#DFF8E5',
          'green-border': '#BBE8C3',
          
          orange: '#FA9313',
          'orange-hover': '#F18D0B',
          'orange-light': '#FFEFD9',
          'orange-border': '#F6D7AF',
          
          blue: '#2288FA',
          'blue-light': '#E4F0FF',
          'blue-border': '#C1DBF7',
          
          negative: '#FF4837',
          'negative-light': '#FFEBEB',
          'negative-border': '#F9CCCA'
        }
      },
      borderRadius: {
        '2': '2px',
        '4': '4px',
        '6': '6px',
        '8': '8px',
        '10': '10px',
        '12': '12px',
        '14': '14px',
        '16': '16px',
        '20': '20px',
        '24': '24px',
        '32': '32px'
      },
      boxShadow: {
        'alfa-xs': '0 4px 8px rgba(0, 0, 0, 0.04), 0 0 1px rgba(0, 0, 0, 0.04)',
        'alfa-s': '0 12px 16px rgba(0, 0, 0, 0.04), 0 4px 8px rgba(0, 0, 0, 0.04), 0 0 1px rgba(0, 0, 0, 0.04)',
        'alfa-m': '0 20px 24px rgba(0, 0, 0, 0.08), 0 12px 16px rgba(0, 0, 0, 0.04), 0 4px 8px rgba(0, 0, 0, 0.04), 0 0 1px rgba(0, 0, 0, 0.04)',
        'alfa-l': '0 24px 32px rgba(0, 0, 0, 0.08), 0 20px 24px rgba(0, 0, 0, 0.08), 0 12px 16px rgba(0, 0, 0, 0.04), 0 4px 8px rgba(0, 0, 0, 0.04), 0 0 1px rgba(0, 0, 0, 0.04)',
        'alfa-xl': '0 32px 40px rgba(0, 0, 0, 0.08), 0 24px 32px rgba(0, 0, 0, 0.08), 0 20px 24px rgba(0, 0, 0, 0.08), 0 12px 16px rgba(0, 0, 0, 0.04), 0 4px 8px rgba(0, 0, 0, 0.04), 0 0 1px rgba(0, 0, 0, 0.04)'
      },
      fontFamily: {
        styrene: ['Styrene UI', 'system-ui', '-apple-system', 'sans-serif'],
        sans: ['system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif']
      }
    },
  },
  plugins: [],
}
