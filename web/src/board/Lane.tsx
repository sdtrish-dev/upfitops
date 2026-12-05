import type { Bay, Order, Stage } from '../api/types'
import { BuildCard } from './BuildCard'
import { STAGE_LABELS } from './format'

type Props = {
  stage: Stage
  orders: Order[]
  bays: Map<number, Bay>
  now: number
  onOpen: (order: Order) => void
}

export function Lane({ stage, orders, bays, now, onOpen }: Props) {
  const headingId = `lane-${stage}`
  return (
    <section
      data-lane
      aria-labelledby={headingId}
      className="flex flex-col rounded-xl border border-stone-800 bg-stone-900/50 p-3"
    >
      <h2 id={headingId} className="flex items-center justify-between px-1 font-semibold text-stone-100">
        {STAGE_LABELS[stage]}
        <span className="rounded-full bg-stone-800 px-2 text-sm font-medium text-stone-300 tabular-nums">
          {orders.length}
          <span className="sr-only"> {orders.length === 1 ? 'build' : 'builds'}</span>
        </span>
      </h2>
      {orders.length === 0 ? (
        <p className="mt-3 px-1 text-sm text-stone-400">No builds here.</p>
      ) : (
        <ol className="mt-3 flex flex-col gap-2">
          {orders.map((order) => (
            <BuildCard
              key={order.id}
              order={order}
              bay={order.bay_id === null ? undefined : bays.get(order.bay_id)}
              now={now}
              onOpen={onOpen}
            />
          ))}
        </ol>
      )}
    </section>
  )
}
