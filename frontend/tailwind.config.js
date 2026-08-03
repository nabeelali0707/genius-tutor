/**
 * Design tokens for Genius Tutor.
 *
 * The palette is deliberately neutral (zinc greys only). The single accent —
 * `accent` / zinc-500 — is reserved for the active mode button and the student
 * chat bubble. Nothing else in the UI is allowed to use colour, except the
 * 2-second copy confirmation (`ok`).
 */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        base: '#0a0a0b', // page background
        surface: '#131316', // cards, modals, inputs
        elevated: '#1f1f22', // hover fills, teacher bubbles, skeleton highlight
        line: '#232326', // every border and divider
        primary: '#f4f4f5', // primary text
        secondary: '#a1a1aa', // secondary text + icons
        accent: {
          DEFAULT: '#71717a', // active state only
          hover: '#52525b', // hover / focused border
        },
        ok: '#22c55e', // copy confirmation only
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
      },
      fontSize: {
        h1: ['1.75rem', { lineHeight: '1.5', fontWeight: '600' }],
        h2: ['1.25rem', { lineHeight: '1.5', fontWeight: '600' }],
        body: ['0.9375rem', { lineHeight: '1.5' }],
        caption: ['0.8125rem', { lineHeight: '1.5' }],
      },
      borderRadius: {
        card: '8px',
        control: '6px',
      },
      boxShadow: {
        // The only shadow in the system — no blur-heavy glows anywhere.
        card: '0 1px 2px rgba(0, 0, 0, 0.4)',
      },
      maxWidth: {
        content: '720px',
      },
      transitionDuration: {
        150: '150ms',
        200: '200ms',
      },
      keyframes: {
        'fade-in': {
          from: { opacity: '0', transform: 'translateY(4px)' },
          to: { opacity: '1', transform: 'translateY(0)' },
        },
        shimmer: {
          from: { backgroundPosition: '200% 0' },
          to: { backgroundPosition: '-200% 0' },
        },
      },
      animation: {
        'fade-in': 'fade-in 200ms ease-out both',
        shimmer: 'shimmer 1.4s ease-in-out infinite',
      },
    },
  },
  plugins: [],
}
