import { type ReactNode, useId } from 'react'

import type { Bay, Order } from '../api/types'
import { formatHours, hoursSince, SPECIALTY_LABELS, STAGE_LABELS } from '../board/format'
import { useModalDialog } from '../ui/useModalDialog'
import { drawerMotion } from './motion'
import { NoteForm } from './NoteForm'
import { PartsPanel } from './PartsPanel'
import { StageActions } from './StageActions'
import { Timeline } from './Timeline'

type Props = { order: Order; bays: Bay[]; now: number; onClose: () => void }

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section data-reveal className="border-t border-stone-800 pt-4">
      <h3 className="mb-3 text-xs font-semibold tracking-wide text-stone-400 uppercase">{title}</h3>
      {children}
    </section>
  )
}

export function OrderDrawer({ order, bays, now, onClose }: Props) {
  const { dialogProps, close } = useModalDialog(onClose, { motion: drawerMotion })
  const titleId = useId()
  const baysById = new Map(bays.map((b) => [b.id, b]))
  const bay = order.bay_id === null ? undefined : baysById.get(order.bay_id)

  return (
    <dialog
      {...dialogProps}
      aria-labelledby={titleId}
      className="m-0 ml-auto h-dvh max-h-none w-full max-w-md overflow-y-auto bg-stone-900 p-0 text-stone-100 backdrop:bg-stone-950/70"
    >
      <div className="flex min-h-full flex-col gap-4 p-5">
        <header data-reveal className="flex items-start justify-between gap-3">
          <div>
            <p className="font-mono text-sm font-semibold text-emerald-300">{order.ro_number}</p>
            <h2 id={titleId} className="text-xl font-bold leading-tight">
              {order.vehicle_title}
            </h2>
            <p className="text-stone-300">{order.customer_name}</p>
          </div>
          <button
            type="button"
            onClick={close}
            className="rounded-lg border border-stone-700 px-2 py-1 text-sm text-stone-300 hover:bg-stone-800 focus-visible:outline-2 focus-visible:outline-emerald-300"
          >
            Close
          </button>
        </header>

        <dl data-reveal className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
          <div>
            <dt className="text-stone-400">Stage</dt>
            <dd>{bay ? bay.name : STAGE_LABELS[order.stage]}</dd>
          </div>
          <div>
            <dt className="text-stone-400">Time in stage</dt>
            <dd className="tabular-nums">{formatHours(hoursSince(order.stage_entered_at, now))}</dd>
          </div>
          <div>
            <dt className="text-stone-400">Package</dt>
            <dd>{order.upfit_package}</dd>
          </div>
          <div>
            <dt className="text-stone-400">Specialty</dt>
            <dd>{SPECIALTY_LABELS[order.specialty_required]}</dd>
          </div>
          <div>
            <dt className="text-stone-400">Quoted</dt>
            <dd className="tabular-nums">{formatHours(order.est_hours)}</dd>
          </div>
          <div>
            <dt className="text-stone-400">VIN</dt>
            <dd className="font-mono text-xs leading-5">{order.vin ?? '–'}</dd>
          </div>
        </dl>

        <Section title="Move">
          {/* Keyed by stage so the bay picker resets after every move. */}
          <StageActions key={order.stage} order={order} bays={bays} />
        </Section>
        <Section title="Parts">
          <PartsPanel order={order} />
        </Section>
        <Section title="History">
          <Timeline orderId={order.id} bays={baysById} />
          <div className="mt-4">
            <NoteForm orderId={order.id} />
          </div>
        </Section>
      </div>
    </dialog>
  )
}
