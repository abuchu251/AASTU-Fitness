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
          DEFAULT: '#CEFF00',
          dark: '#B6E600',
        },
        secondary: {
          DEFAULT: '#0A0A0A',
          light: '#1A1A1A',
        },
        background: '#F5F7FA',
        surface: '#FFFFFF',
        surfaceAlt: '#F0F2F5',
        textPrimary: '#0D0D0D',
        textSecondary: '#6F6F6F',
        border: '#E5E7EB',
        success: '#22C55E',
        warning: '#FACC15',
        danger: '#EF4444',
        graphGreen: '#00FF66',
        graphBlue: '#00D0FF',
      },
      borderRadius: {
        sm: '8px',
        md: '16px',
        lg: '24px',
        xl: '32px',
      },
      boxShadow: {
        card: '0px 4px 12px rgba(0,0,0,0.08)',
        soft: '0px 2px 6px rgba(0,0,0,0.05)',
        neon: '0px 4px 10px rgba(206,255,0,0.25)',
      },
      fontFamily: {
        sans: ['Inter', 'Poppins', 'sans-serif'],
      },
      fontSize: {
        xs: '12px',
        sm: '14px',
        md: '16px',
        lg: '20px',
        xl: '28px',
        '2xl': '40px',
      },
      spacing: {
        'sidebar': '260px',
        'header': '72px',
      },
    },
  },
  plugins: [],
}




