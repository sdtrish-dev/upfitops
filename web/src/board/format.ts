import type { Order, PartsStatus, Specialty, Stage } from '../api/types'

export const STAGE_LABELS: Record<Stage, string> = {
  intake: 'Intake',
  in_bay: 'In bay',
  qa_alignment: 'QA / alignment',
  ready_pickup: 'Ready for pickup',
}

export const SPECIALTY_LABELS: Record<Specialty, string> = {
  suspension: 'Suspension',
  electrical: '12V & lighting',
  body_wrap: 'Wrap',
  general: 'General',
}

export const PARTS_LABELS: Record<PartsStatus, string> = {
  ordered: 'Parts ordered',
  partial: 'Parts partial',
  on_shelf: 'Parts on shelf',
}

/** "45 min", "5.5 h", "2 d 19 h". */
export function formatHours(hours: number): string {
  if (hours < 1) return `${Math.max(0, Math.round(hours * 60))} min`
  if (hours < 24) return `${Number(hours.toFixed(1))} h`
  const days = Math.floor(hours / 24)
  const rest = Math.round(hours - days * 24)
  return rest === 24 ? `${days + 1} d` : rest === 0 ? `${days} d` : `${days} d ${rest} h`
}

export function hoursSince(iso: string, now: number): number {
  return (now - Date.parse(iso)) / 3_600_000
}

export function groupByStage(orders: readonly Order[]): Record<Stage, Order[]> {
  const lanes: Record<Stage, Order[]> = { intake: [], in_bay: [], qa_alignment: [], ready_pickup: [] }
  for (const order of orders) lanes[order.stage].push(order)
  return lanes
}

export type Load = 'open' | 'busy' | 'full'

/** How full a bay is: open (empty), busy (half or more), full (no slots left). */
export function bayLoad(active: number, max: number): Load {
  if (active >= max) return 'full'
  if (active / max >= 0.5) return 'busy'
  return 'open'
}
