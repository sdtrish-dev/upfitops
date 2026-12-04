import { useGSAP } from '@gsap/react'
import { type ReactNode, useMemo, useRef, useState } from 'react'

import { useBoard, useMetrics } from '../api/queries'
import { STAGES } from '../api/types'
import { OrderDrawer } from '../drawer/OrderDrawer'
import { FULL_MOTION, gsap, REDUCED_MOTION } from '../motion'
import { BayStrip } from './BayStrip'
import { groupByStage } from './format'
import { KpiBar } from './KpiBar'
import { Lane } from './Lane'
import { useNow } from './useNow'

gsap.registerPlugin(useGSAP)

function Status({ children }: { children: ReactNode }) {
  return (
    <div role="status" className="rounded-xl border border-stone-800 bg-stone-900 p-6 text-stone-300">
      {children}
    </div>
  )
}

export function Board() {
  const board = useBoard()
  const metrics = useMetrics()
  const now = useNow()
  const root = useRef<HTMLDivElement>(null)
  // Store the id, not the order, so the drawer always shows the latest data.
  const [openId, setOpenId] = useState<string | null>(null)

  const lanes = useMemo(() => groupByStage(board.data?.orders ?? []), [board.data])
  const baysById = useMemo(() => new Map((board.data?.bays ?? []).map((b) => [b.id, b])), [board.data])
  const ready = board.data !== undefined && metrics.data !== undefined

  useGSAP(
    () => {
      if (!ready) return
      const mm = gsap.matchMedia()
      mm.add(FULL_MOTION, () => {
        gsap.from('[data-lane]', { y: 24, autoAlpha: 0, stagger: 0.08, duration: 0.6, ease: 'power3.out' })
      })
      mm.add(REDUCED_MOTION, () => {
        gsap.from('[data-lane]', { autoAlpha: 0, duration: 0.2 })
      })
    },
    { scope: root, dependencies: [ready] },
  )

  if (board.isError || metrics.isError) {
    return (
      <Status>
        <p className="font-semibold text-stone-100">Can't reach the shop right now.</p>
        <p className="mt-1 text-sm">The API may still be waking up. Try again in a few seconds.</p>
        <button
          type="button"
          onClick={() => {
            void board.refetch()
            void metrics.refetch()
          }}
          className="mt-4 rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-stone-950 hover:bg-emerald-400 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-300"
        >
          Try again
        </button>
      </Status>
    )
  }

  if (!ready) return <Status>Opening the shop…</Status>

  const openOrder = board.data.orders.find((o) => o.id === openId)

  return (
    <div ref={root} className="flex flex-col gap-6">
      <KpiBar metrics={metrics.data} bays={board.data.bays} />
      <BayStrip bays={board.data.bays} />
      <div className="grid items-start gap-4 md:grid-cols-2 xl:grid-cols-4">
        {STAGES.map((stage) => (
          <Lane
            key={stage}
            stage={stage}
            orders={lanes[stage]}
            bays={baysById}
            now={now}
            onOpen={(order) => setOpenId(order.id)}
          />
        ))}
      </div>
      {openOrder && (
        <OrderDrawer
          key={openOrder.id}
          order={openOrder}
          bays={board.data.bays}
          now={now}
          onClose={() => setOpenId(null)}
        />
      )}
    </div>
  )
}
