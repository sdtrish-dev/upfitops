import { useOrderEvents } from '../api/queries'
import type { Bay, OrderEvent } from '../api/types'
import { STAGE_LABELS } from '../board/format'

const WHEN = new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' })

function describe(event: OrderEvent, bays: Map<number, Bay>): string {
  const bay = event.bay_id === null ? undefined : bays.get(event.bay_id)?.name
  switch (event.kind) {
    case 'created':
      return 'Created at intake'
    case 'transition': {
      const from = event.from_stage ? STAGE_LABELS[event.from_stage] : '?'
      const to = event.to_stage ? STAGE_LABELS[event.to_stage] : '?'
      if (event.to_stage === 'in_bay' && bay) return `${from} → ${bay}`
      if (event.from_stage === 'in_bay' && bay) return `Left ${bay} → ${to}`
      return `${from} → ${to}`
    }
    case 'override':
      return event.note ?? 'Specialty override'
    default:
      return event.note ?? ''
  }
}

const KIND_LABELS: Record<OrderEvent['kind'], string> = {
  created: 'Created',
  transition: 'Moved',
  parts_update: 'Parts',
  note: 'Note',
  override: 'Override',
}

export function Timeline({ orderId, bays }: { orderId: string; bays: Map<number, Bay> }) {
  const events = useOrderEvents(orderId)

  if (events.isPending) return <p className="text-sm text-stone-400">Loading history…</p>
  if (events.isError) return <p className="text-sm text-stone-400">Couldn't load the history.</p>

  return (
    <ol className="flex flex-col gap-3 border-l border-stone-700 pl-4">
      {events.data.map((event) => (
        <li key={event.id} className="relative">
          <span
            aria-hidden="true"
            className={`absolute top-1.5 -left-[21px] size-2.5 rounded-full ring-4 ring-stone-900 ${
              event.kind === 'override' ? 'bg-amber-400' : 'bg-stone-500'
            }`}
          />
          <p className="text-sm text-stone-100">
            <span className="font-medium">{KIND_LABELS[event.kind]}:</span> {describe(event, bays)}
          </p>
          <p className="text-xs text-stone-400">
            <time dateTime={event.created_at}>{WHEN.format(new Date(event.created_at))}</time> · {event.actor_role}
          </p>
        </li>
      ))}
    </ol>
  )
}
