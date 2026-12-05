import { describe, expect, it } from 'vitest'

import type { Bay, Order } from '../api/types'
import { describeChange, type LiveMessage, reconnectDelay, withOrder } from './messages'

const order = { id: 'a', ro_number: 'RO-1044', vehicle_title: '2022 Jeep Gladiator', stage: 'in_bay', bay_id: 4 } as Order
const bays = new Map([[4, { id: 4, name: 'Bay 4 · General' } as Bay]])

function message(type: LiveMessage['type'], actor: LiveMessage['actor_role'] = 'manager'): LiveMessage {
  return { type, order, actor_role: actor, client_id: null }
}

describe('describeChange', () => {
  it('names the bay for moves into one', () => {
    expect(describeChange(message('order_moved'), bays)).toBe('A shop manager moved RO-1044 to Bay 4 · General.')
  })

  it('names the stage otherwise', () => {
    const qa = { ...message('order_moved'), order: { ...order, stage: 'qa_alignment', bay_id: null } as Order }
    expect(describeChange(qa, bays)).toBe('A shop manager moved RO-1044 to QA / alignment.')
  })

  it('covers creates and updates', () => {
    expect(describeChange(message('order_created'), bays)).toBe('A shop manager created RO-1044: 2022 Jeep Gladiator.')
    expect(describeChange(message('order_updated', 'technician'), bays)).toBe('A technician updated RO-1044.')
  })
})

describe('withOrder', () => {
  it('replaces the matching order in place', () => {
    const other = { id: 'b' } as Order
    const moved = { ...order, stage: 'qa_alignment' } as Order
    expect(withOrder([order, other], moved)).toEqual([moved, other])
  })

  it('adds a new order at the end', () => {
    const other = { id: 'b' } as Order
    expect(withOrder([other], order)).toEqual([other, order])
  })
})

describe('reconnectDelay', () => {
  it('doubles from 1 s and stops at 30 s', () => {
    expect([0, 1, 2, 3, 10].map((n) => reconnectDelay(n, 0.5))).toEqual([1000, 2000, 4000, 8000, 30000])
  })

  it('adds up to 25% jitter either way', () => {
    expect(reconnectDelay(0, 0)).toBe(750)
    expect(reconnectDelay(0, 1)).toBe(1250)
  })
})
