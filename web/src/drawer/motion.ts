import { gsap, prefersReducedMotion } from '../motion'
import type { DialogMotion } from '../ui/useModalDialog'

// fromTo with explicit end values, never from(): in dev, StrictMode opens the
// dialog twice, and a second from() would animate towards wherever the first
// one had just put it (off screen), leaving the drawer stuck at the edge.
// overwrite: true makes a repeat call replace the earlier tween.

/** The drawer slides in from the right, then its sections and checklist rows follow. */
export const drawerMotion: DialogMotion = {
  enter(dialog) {
    const reveal = dialog.querySelectorAll('[data-reveal]')
    if (prefersReducedMotion()) {
      gsap.fromTo(dialog, { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.15, overwrite: true })
      return
    }
    gsap
      .timeline()
      .fromTo(dialog, { xPercent: 100 }, { xPercent: 0, duration: 0.45, ease: 'power3.out', overwrite: true })
      .fromTo(
        reveal,
        { y: 12, autoAlpha: 0 },
        { y: 0, autoAlpha: 1, duration: 0.3, stagger: 0.04, ease: 'power2.out', overwrite: true },
        '-=0.2',
      )
  },
  exit(dialog) {
    return new Promise((resolve) => {
      const reduced = prefersReducedMotion()
      gsap.to(dialog, {
        ...(reduced ? { autoAlpha: 0, duration: 0.12 } : { xPercent: 100, duration: 0.3, ease: 'power2.in' }),
        overwrite: true,
        onComplete: () => resolve(),
      })
    })
  },
}
