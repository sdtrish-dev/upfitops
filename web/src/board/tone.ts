// Status colors. Always shown with a StatusIcon shape and a text label too.
export type Tone = 'good' | 'warn' | 'bad'

export const TONE_TEXT: Record<Tone, string> = {
  good: 'text-emerald-400',
  warn: 'text-amber-400',
  bad: 'text-rose-400',
}

export const TONE_FILL: Record<Tone, string> = {
  good: 'bg-emerald-400',
  warn: 'bg-amber-400',
  bad: 'bg-rose-400',
}
