import { useGSAP } from '@gsap/react'
import { type ReactNode, useMemo, useRef, useState } from 'react'

import { useBoard, useMetrics } from '../api/queries'
import { STAGES } from '../api/types'
import { OrderDrawer } from '../drawer/OrderDrawer'
import { useRemoteVersion, takeRemoteChanges } from '../live/remote'
import { Flip, FULL_MOTION, gsap, prefersReducedMotion, REDUCED_MOTION } from '../motion'
import { BayStrip } from './BayStrip'
import { FlipLanes } from './FlipLanes'
import { groupByStage } from './format'
import { KpiBar } from './KpiBar'
import { Lane } from './Lane'
import { useNow } from './useNow'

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
  const remoteVersion = useRemoteVersion()

  // Which card sits where. When this changes, a card has changed lane (or a
  // new one appeared), and Flip animates everything to its new place.
  // FlipLanes records the old positions just before React moves anything.
  const layoutKey = STAGES.map((stage) => lanes[stage].map((o) => o.id).join(',')).join('|')
  const flipState = useRef<Flip.FlipState | null>(null)

  useGSAP(
    () => {
      if (!ready) return
      const mm = gsap.matchMedia()
      mm.add(FULL_MOTION, () => {
        gsap.from('[data-lane]', { y: 24, opacity: 0, stagger: 0.08, duration: 0.6, ease: 'power3.out' })
      })
      mm.add(REDUCED_MOTION, () => {
        gsap.from('[data-lane]', { opacity: 0, duration: 0.2 })
      })
    },
    { scope: root, dependencies: [ready] },
  )

  useGSAP(
    () => {
      const state = flipState.current
      flipState.current = null
      const pulses = takeRemoteChanges()
      const reduced = prefersReducedMotion()
      let settle = 0

      if (state && !reduced) {
        Flip.from(state, {
          targets: root.current?.querySelectorAll('[data-flip-id]'),
          duration: 0.6,
          ease: 'power2.inOut',
          zIndex: 10,
          // A brand-new card (created by anyone) fades in where it lands.
          onEnter: (cards) => gsap.fromTo(cards, { opacity: 0, scale: 0.96 }, { opacity: 1, scale: 1, duration: 0.4 }),
        })
        settle = 0.6
      }

      // Someone else changed these: a soft ring once the card has landed. With
      // reduced motion it's the same ring fading, without the spreading.
      for (const id of pulses) {
        const card = root.current?.querySelector(`[data-flip-id="${id}"]`)
        if (!card) continue
        gsap.fromTo(
          card,
          { boxShadow: '0 0 0 2px rgba(52, 211, 153, 0.9)' },
          {
            boxShadow: reduced ? '0 0 0 2px rgba(52, 211, 153, 0)' : '0 0 0 14px rgba(52, 211, 153, 0)',
            duration: reduced ? 1.5 : 1.2,
            delay: settle,
            ease: 'power1.out',
            clearProps: 'boxShadow',
          },
        )
      }
    },
    { scope: root, dependencies: [layoutKey, remoteVersion] },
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

  // The dialog hands focus back to the card that opened it, but if the build
  // changed lane meanwhile, that card is a new element and the old one is gone.
  // Then focus the build's card in its new lane instead of losing it.
  function closeDrawer() {
    const id = openId
    setOpenId(null)
    const active = document.activeElement
    if (id && (!active || active === document.body)) {
      root.current?.querySelector<HTMLElement>(`[data-flip-id="${id}"] h3 button`)?.focus()
    }
  }

  return (
    <div ref={root} className="flex flex-col gap-6">
      <KpiBar metrics={metrics.data} bays={board.data.bays} />
      <BayStrip bays={board.data.bays} />
      <FlipLanes
        layoutKey={layoutKey}
        snapshot={flipState}
        className="grid items-start gap-4 md:grid-cols-2 xl:grid-cols-4"
      >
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
      </FlipLanes>
      {openOrder && (
        <OrderDrawer
          key={openOrder.id}
          order={openOrder}
          bays={board.data.bays}
          now={now}
          onClose={closeDrawer}
        />
      )}
    </div>
  )
}
