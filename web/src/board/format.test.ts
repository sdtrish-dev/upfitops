import { describe, expect, it } from 'vitest'

import type { Order } from '../api/types'
import { bayLoad, formatHours, groupByStage, hoursSince } from './format'

describe('formatHours', () => {
  it.each([
    [0.25, '15 min'],
    [-0.1, '0 min'],
    [5.5, '5.5 h'],
    [23.94, '23.9 h'],
    [24, '1 d'],
    [67.3, '2 d 19 h'],
    [47.8, '2 d'],
  ])('%s → %s', (hours, label) => {
    expect(formatHours(hours)).toBe(label)
  })
})

describe('hoursSince', () => {
  it('measures from the ISO timestamp to now', () => {
    expect(hoursSince('2026-12-04T10:00:00Z', Date.parse('2026-12-04T13:30:00Z'))).toBe(3.5)
  })
})

describe('bayLoad', () => {
  it.each([
    [0, 2, 'open'],
    [1, 2, 'busy'],
    [2, 2, 'full'],
    [0, 1, 'open'],
    [1, 1, 'full'],
    [1, 3, 'open'],
    [2, 3, 'busy'],
  ] as const)('%i of %i is %s', (active, max, load) => {
    expect(bayLoad(active, max)).toBe(load)
  })
})

describe('groupByStage', () => {
  it('puts every order in its lane and keeps empty lanes', () => {
    const orders = [
      { ro_number: 'RO-1', stage: 'intake' },
      { ro_number: 'RO-2', stage: 'in_bay' },
      { ro_number: 'RO-3', stage: 'intake' },
    ] as Order[]

    const lanes = groupByStage(orders)

    expect(lanes.intake.map((o) => o.ro_number)).toEqual(['RO-1', 'RO-3'])
    expect(lanes.in_bay).toHaveLength(1)
    expect(lanes.qa_alignment).toEqual([])
    expect(lanes.ready_pickup).toEqual([])
  })
})
