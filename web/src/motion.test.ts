import { describe, expect, it } from 'vitest'

import { duration } from './motion'

describe('duration', () => {
  it('keeps the duration when motion is allowed', () => {
    expect(duration(0.6, false)).toBe(0.6)
  })

  it('collapses to zero for reduced motion', () => {
    expect(duration(0.6, true)).toBe(0)
  })
})
