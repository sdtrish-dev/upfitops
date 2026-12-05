import { useGSAP } from '@gsap/react'
import { gsap } from 'gsap'
import { Flip } from 'gsap/Flip'

gsap.registerPlugin(useGSAP, Flip)

export const REDUCED_MOTION = '(prefers-reduced-motion: reduce)'
export const FULL_MOTION = '(prefers-reduced-motion: no-preference)'

/** Duration to use for a tween, collapsing to 0 when the user prefers reduced motion. */
export function duration(seconds: number, reduced: boolean): number {
  return reduced ? 0 : seconds
}

/** Checked at the moment an animation starts, so a settings change applies straight away. */
export function prefersReducedMotion(): boolean {
  return typeof window !== 'undefined' && window.matchMedia(REDUCED_MOTION).matches
}

export { Flip, gsap }
