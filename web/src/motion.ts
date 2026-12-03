import { gsap } from 'gsap'

export const REDUCED_MOTION = '(prefers-reduced-motion: reduce)'
export const FULL_MOTION = '(prefers-reduced-motion: no-preference)'

/** Duration to use for a tween, collapsing to 0 when the user prefers reduced motion. */
export function duration(seconds: number, reduced: boolean): number {
  return reduced ? 0 : seconds
}

export { gsap }
