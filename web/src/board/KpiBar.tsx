import type { Bay, Metrics } from '../api/types'
import { formatHours } from './format'

function Tile({ label, value, detail }: { label: string; value: string; detail: string }) {
  return (
    <div className="rounded-xl border border-stone-800 bg-stone-900 px-4 py-3">
      <dt className="text-xs font-medium tracking-wide text-stone-400 uppercase">{label}</dt>
      <dd className="mt-1 text-2xl font-semibold text-stone-50 tabular-nums">{value}</dd>
      <dd className="text-sm text-stone-400">{detail}</dd>
    </div>
  )
}

export function KpiBar({ metrics, bays }: { metrics: Metrics; bays: Bay[] }) {
  const slots = bays.reduce((sum, b) => sum + b.max_concurrent, 0)
  const active = bays.reduce((sum, b) => sum + b.active_count, 0)
  const intakeWait = metrics.avg_hours_in_stage.intake

  return (
    <section aria-labelledby="kpi-heading">
      <h2 id="kpi-heading" className="sr-only">
        Shop numbers
      </h2>
      <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      <Tile
        label="Bay utilization"
        value={`${metrics.bay_utilization_pct}%`}
        detail={`${active} of ${slots} slots in use`}
      />
      <Tile
        label="Blocked by parts"
        value={String(metrics.builds_blocked_by_parts)}
        detail={metrics.builds_blocked_by_parts === 1 ? 'build waiting at intake' : 'builds waiting at intake'}
      />
      <Tile
        label="Hours on the floor"
        value={formatHours(metrics.quoted_hours_on_floor)}
        detail="quoted for builds in bays"
      />
      <Tile
        label="Average wait at intake"
        value={intakeWait === null ? '–' : formatHours(intakeWait)}
        detail={intakeWait === null ? 'nothing waiting' : 'for builds there now'}
      />
      </dl>
    </section>
  )
}
