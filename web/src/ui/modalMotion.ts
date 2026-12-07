import { gsap, prefersReducedMotion } from '../motion'
import type { DialogMotion } from './useModalDialog'

// fromTo, not from(), and opacity, not autoAlpha: see drawer/motion.ts for why.

/** Centered dialogs fade and settle into place; reduced motion fades only. */
export const modalMotion: DialogMotion = {
  enter(dialog) {
    const reduced = prefersReducedMotion()
    gsap.fromTo(
      dialog,
      { opacity: 0, scale: reduced ? 1 : 0.96 },
      { opacity: 1, scale: 1, duration: reduced ? 0.12 : 0.25, ease: 'power2.out', overwrite: true },
    )
  },
  exit(dialog) {
    return new Promise((resolve) => {
      const reduced = prefersReducedMotion()
      gsap.to(dialog, {
        opacity: 0,
        scale: reduced ? 1 : 0.97,
        duration: reduced ? 0.1 : 0.18,
        ease: 'power2.in',
        overwrite: true,
        onComplete: () => resolve(),
      })
    })
  },
}
