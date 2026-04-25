import type { Config } from 'tailwindcss';

const config: Config = {
  content: [
    './app/**/*.{ts,tsx}',
    './components/**/*.{ts,tsx}',
    './lib/**/*.{ts,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        void: '#08090C',
        surface: '#0F1014',
        'surface-2': '#15171C',
        'surface-3': '#1B1D24',
        border: '#1E2028',
        'border-bright': '#2C2F3B',
        ink: '#F4F4F6',
        dim: '#9CA0AE',
        faint: '#5B5F6E',
        faithful: '#22E2A5',
        drift: '#F5B544',
        distorted: '#FF4B5C',
        critical: '#E1142F',
        ice: '#7FE3FF',
        plasma: '#C084FC',
      },
      fontFamily: {
        display: ['var(--font-display)', 'Georgia', 'serif'],
        sans: ['var(--font-sans)', 'system-ui', 'sans-serif'],
        mono: ['var(--font-mono)', 'ui-monospace', 'monospace'],
      },
      fontSize: {
        // Mono micro-labels — one canonical step each.
        'eyebrow': ['0.625rem', { lineHeight: '1', letterSpacing: '0.22em' }],   // 10px
        'label':   ['0.6875rem', { lineHeight: '1.1', letterSpacing: '0.18em' }], // 11px
        'meta':    ['0.75rem', { lineHeight: '1.3', letterSpacing: '0.08em' }],   // 12px
        // Body scale
        'caption': ['0.8125rem', { lineHeight: '1.55' }], // 13px
        'body-sm': ['0.875rem', { lineHeight: '1.6' }],   // 14px
        'body':    ['0.9375rem', { lineHeight: '1.65' }], // 15px
        'body-lg': ['1.0625rem', { lineHeight: '1.65' }], // 17px
        'lead':    ['1.1875rem', { lineHeight: '1.55' }], // 19px
        // Display scale
        'display-sm': ['clamp(1.5rem, 2.8vw, 2rem)',    { lineHeight: '1.15', letterSpacing: '-0.02em' }],
        'display-md': ['clamp(2rem, 4vw, 3rem)',        { lineHeight: '1.08', letterSpacing: '-0.025em' }],
        'display-lg': ['clamp(2rem, 4.5vw, 4rem)',      { lineHeight: '1.05', letterSpacing: '-0.03em' }],
        'display-xl': ['clamp(2.5rem, 6vw, 5.5rem)',    { lineHeight: '1',    letterSpacing: '-0.035em' }],
        'display-2xl': ['clamp(3.5rem, 9vw, 9rem)',     { lineHeight: '0.95', letterSpacing: '-0.04em' }],
      },
      spacing: {
        // Section rhythm tokens
        'section-sm': '5rem',  // 80
        'section':    '7rem',  // 112
        'section-lg': '9rem',  // 144
      },
      transitionTimingFunction: {
        'out-expo': 'cubic-bezier(0.22, 1, 0.36, 1)',
      },
      transitionDuration: {
        'base':   '200ms',
        'smooth': '300ms',
        'long':   '500ms',
      },
      animation: {
        'pulse-slow': 'pulse 4s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'chain-flow': 'chain-flow 2.5s linear infinite',
        'shimmer': 'shimmer 2.5s linear infinite',
        'float': 'float 6s ease-in-out infinite',
        'aurora': 'aurora 20s ease infinite',
        'scan': 'scan 3s ease-in-out infinite',
      },
      keyframes: {
        'chain-flow': {
          '0%': { strokeDashoffset: '40' },
          '100%': { strokeDashoffset: '0' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
        float: {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-10px)' },
        },
        aurora: {
          '0%, 100%': { transform: 'translate(0, 0) rotate(0deg)' },
          '33%': { transform: 'translate(30px, -30px) rotate(120deg)' },
          '66%': { transform: 'translate(-20px, 20px) rotate(240deg)' },
        },
        scan: {
          '0%, 100%': { opacity: '0.3' },
          '50%': { opacity: '0.8' },
        },
      },
      backgroundImage: {
        'grid-faint': "linear-gradient(to right, rgba(255,255,255,0.03) 1px, transparent 1px), linear-gradient(to bottom, rgba(255,255,255,0.03) 1px, transparent 1px)",
        'radial-glow': 'radial-gradient(circle at center, var(--tw-gradient-stops))',
      },
      boxShadow: {
        'glow-ice': '0 0 40px -8px rgba(127, 227, 255, 0.35)',
        'glow-faithful': '0 0 30px -6px rgba(34, 226, 165, 0.45)',
        'glow-distorted': '0 0 30px -6px rgba(255, 75, 92, 0.45)',
        'glow-drift': '0 0 30px -6px rgba(245, 181, 68, 0.4)',
        'inner-border': 'inset 0 0 0 1px rgba(255, 255, 255, 0.06)',
        'card':       '0 1px 0 0 rgba(255,255,255,0.04) inset, 0 8px 24px -12px rgba(0,0,0,0.6)',
        'card-hover': '0 1px 0 0 rgba(255,255,255,0.06) inset, 0 20px 60px -20px rgba(0,0,0,0.8)',
      },
      maxWidth: {
        'prose-lead': '62ch',
      },
    },
  },
  plugins: [],
};

export default config;
