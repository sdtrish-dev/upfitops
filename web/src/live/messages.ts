import type { Bay, Order, Role } from '../api/types'
import { STAGE_LABELS } from '../board/format'

/** Mirrors LiveMessage in api/src/upfitops_api/live.py (websockets aren't in OpenAPI). */
export type LiveMessage = {
  type: 'order_created' | 'order_moved' | 'order_updated'
  order: Order
  actor_role: Role
  client_id: string | null
}

/** Mirrors BoardReset: the nightly reset replaced every build. */
export type BoardReset = { type: 'board_reset' }

/** Anything the board websocket sends. */
export type LiveEvent = LiveMessage | BoardReset

export const RESET_ANNOUNCEMENT = 'The demo board was reset to its starting builds.'

const ACTOR: Record<Role, string> = { manager: 'A shop manager', technician: 'A technician' }

/** The sentence announced when someone else changes the board. */
export function describeChange(message: LiveMessage, bays: Map<number, Bay>): string {
  const { order } = message
  const who = ACTOR[message.actor_role]
  switch (message.type) {
    case 'order_created':
      return `${who} created ${order.ro_number}: ${order.vehicle_title}.`
    case 'order_moved': {
      const bay = order.bay_id === null ? undefined : bays.get(order.bay_id)
      return `${who} moved ${order.ro_number} to ${bay ? bay.name : STAGE_LABELS[order.stage]}.`
    }
    case 'order_updated':
      return `${who} updated ${order.ro_number}.`
  }
}

/** The board with one order replaced (or added), for an instant update before the refetch. */
export function withOrder(orders: Order[], order: Order): Order[] {
  const index = orders.findIndex((o) => o.id === order.id)
  if (index === -1) return [...orders, order]
  return orders.map((o, i) => (i === index ? order : o))
}

/** Waits between reconnect attempts: 1 s, 2 s, 4 s … capped at 30 s, with jitter. */
export function reconnectDelay(attempt: number, random = Math.random()): number {
  const base = Math.min(1000 * 2 ** attempt, 30_000)
  return Math.round(base * (0.75 + random * 0.5))
}
