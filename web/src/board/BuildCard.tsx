import type { Bay, Order, PartsStatus } from '../api/types'
import { formatHours, hoursSince, PARTS_LABELS, SPECIALTY_LABELS } from './format'
import { StatusIcon } from './StatusIcon'
import type { Tone } from './tone'

const PARTS_TONE: Record<PartsStatus, Tone> = { ordered: 'bad', partial: 'warn', on_shelf: 'good' }

export function BuildCard({ order, bay, now }: { order: Order; bay: Bay | undefined; now: number }) {
  return (
    <li data-card className="rounded-lg border border-stone-800 bg-stone-900 p-3 shadow-sm">
      <div className="flex items-baseline justify-between gap-2 text-xs">
        <span className="font-mono font-semibold text-emerald-300">{order.ro_number}</span>
        <span className="text-stone-400 tabular-nums" title="Time in this stage">
          {formatHours(hoursSince(order.stage_entered_at, now))} in stage
        </span>
      </div>
      <h3 className="mt-1 font-semibold leading-snug text-stone-100">{order.vehicle_title}</h3>
      <p className="text-sm text-stone-300">{order.customer_name}</p>
      <p className="mt-1 text-sm text-stone-400">{order.upfit_package}</p>
      <ul className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-stone-300">
        <li className="flex items-center gap-1">
          <StatusIcon tone={PARTS_TONE[order.parts_status]} />
          {PARTS_LABELS[order.parts_status]}
        </li>
        <li className="tabular-nums">{formatHours(order.est_hours)} quoted</li>
        <li className="text-stone-400">{bay ? bay.name : SPECIALTY_LABELS[order.specialty_required]}</li>
      </ul>
    </li>
  )
}
