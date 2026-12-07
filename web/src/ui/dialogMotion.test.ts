import { beforeEach, describe, expect, it, vi } from 'vitest'

// Record every tween the dialog animations ask GSAP for, instead of running them.
const calls: { method: string; vars: Record<string, unknown>[] }[] = []
let reduced = false

vi.mock('../motion', () => {
  const record =
    (method: string) =>
    (_target: unknown, ...rest: unknown[]) => {
      calls.push({ method, vars: rest.filter((v): v is Record<string, unknown> => typeof v === 'object' && v !== null) })
      const vars = rest.at(-1) as { onComplete?: () => void } | undefined
      vars?.onComplete?.()
      return timeline
    }
  const timeline = { fromTo: record('timeline.fromTo'), to: record('timeline.to') }
  return {
    gsap: { fromTo: record('fromTo'), to: record('to'), timeline: () => timeline },
    prefersReducedMotion: () => reduced,
  }
})

const { drawerMotion } = await import('../drawer/motion')
const { modalMotion } = await import('./modalMotion')

const dialog = { querySelectorAll: () => [] } as unknown as HTMLDialogElement
const MOVEMENT = ['x', 'y', 'xPercent', 'yPercent', 'scale']

function animatedProps(): string[] {
  return calls.flatMap((c) => c.vars.flatMap((v) => Object.keys(v)))
}

function moves(): boolean {
  return calls.some((c) =>
    c.vars.some((v) => MOVEMENT.some((key) => key in v && v[key] !== 0 && v[key] !== 1)),
  )
}

describe.each([
  ['drawer', drawerMotion],
  ['modal', modalMotion],
])('%s motion', (_name, motion) => {
  beforeEach(() => {
    calls.length = 0
  })

  it.each([false, true])('never fades with visibility (reduced motion: %s)', async (isReduced) => {
    // autoAlpha sets visibility: hidden, and the browser drops focus from hidden
    // elements, which knocked focus out of the dialog the moment it opened.
    reduced = isReduced
    motion.enter(dialog)
    await motion.exit(dialog)
    expect(animatedProps()).not.toContain('autoAlpha')
    expect(animatedProps()).not.toContain('visibility')
  })

  it('only fades when the user prefers reduced motion', async () => {
    reduced = true
    motion.enter(dialog)
    await motion.exit(dialog)
    expect(animatedProps()).toContain('opacity')
    expect(moves()).toBe(false)
  })

  it('slides or scales with full motion', () => {
    reduced = false
    motion.enter(dialog)
    expect(moves()).toBe(true)
  })

  it('resolves exit so the dialog can close', async () => {
    reduced = false
    await expect(motion.exit(dialog)).resolves.toBeUndefined()
  })
})
