import { TONE_TEXT, type Tone } from './tone'

// Small shapes that pair with every status color, so state never relies on
// color alone: a filled dot (good), a half-filled dot (partway), a bar (blocked).
export function StatusIcon({ tone }: { tone: Tone }) {
  return (
    <svg viewBox="0 0 12 12" className={`size-3 shrink-0 ${TONE_TEXT[tone]}`} aria-hidden="true">
      {tone === 'good' && <circle cx="6" cy="6" r="5" fill="currentColor" />}
      {tone === 'warn' && (
        <>
          <circle cx="6" cy="6" r="4.25" fill="none" stroke="currentColor" strokeWidth="1.5" />
          <path d="M6 1.75a4.25 4.25 0 0 1 0 8.5z" fill="currentColor" />
        </>
      )}
      {tone === 'bad' && (
        <>
          <circle cx="6" cy="6" r="4.25" fill="none" stroke="currentColor" strokeWidth="1.5" />
          <path d="M3.5 6h5" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
        </>
      )}
    </svg>
  )
}
