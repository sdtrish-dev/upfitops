import { useGSAP } from '@gsap/react'
import { useRef } from 'react'

import type { Bay } from '../api/types'
import { gsap, prefersReducedMotion } from '../motion'
import { bayLoad, formatHours, SPECIALTY_LABELS, type Load } from './format'
import { StatusIcon } from './StatusIcon'
import { TONE_FILL, type Tone } from './tone'

const LOAD: Record<Load, { tone: Tone; label: string }> = {
  open: { tone: 'good', label: 'Open' },
  busy: { tone: 'warn', label: 'Busy' },
  full: { tone: 'bad', label: 'Full' },
}

function BayCard({ bay }: { bay: Bay }) {
  const load = LOAD[bayLoad(bay.active_count, bay.max_concurrent)]
  const pct = Math.min(100, (bay.active_count / bay.max_concurrent) * 100)
  const fill = useRef<HTMLDivElement>(null)

  // The fill grows from empty on first load and glides to each new level.
  // Its color changes through a CSS transition: Tailwind's colors are oklch,
  // which GSAP can't reliably blend.
  useGSAP(
    () => {
      gsap.to(fill.current, {
        width: `${pct}%`,
        duration: prefersReducedMotion() ? 0 : 0.7,
        ease: 'power2.out',
      })
    },
    { dependencies: [pct] },
  )

  return (
    <li className="rounded-xl border border-stone-800 bg-stone-900 p-4">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h3 className="font-semibold text-stone-100">{bay.name}</h3>
          <p className="text-sm text-stone-400">{SPECIALTY_LABELS[bay.specialty]}</p>
        </div>
        <p className="flex items-center gap-1.5 text-sm font-medium text-stone-200">
          <StatusIcon tone={load.tone} />
          {load.label}
        </p>
      </div>
      <div
        role="meter"
        aria-label={`${bay.name} load`}
        aria-valuemin={0}
        aria-valuemax={bay.max_concurrent}
        aria-valuenow={bay.active_count}
        aria-valuetext={`${bay.active_count} of ${bay.max_concurrent} slots in use, ${load.label.toLowerCase()}`}
        className="mt-3 h-2 overflow-hidden rounded-full bg-stone-800"
      >
        <div
          ref={fill}
          className={`h-full w-0 rounded-full transition-colors duration-700 motion-reduce:transition-none ${TONE_FILL[load.tone]}`}
        />
      </div>
      <p className="mt-2 flex justify-between text-sm text-stone-400 tabular-nums">
        <span>
          {bay.active_count} of {bay.max_concurrent} slots
        </span>
        <span>{formatHours(bay.committed_hours)} committed</span>
      </p>
    </li>
  )
}

export function BayStrip({ bays }: { bays: Bay[] }) {
  return (
    <section aria-labelledby="bays-heading">
      <h2 id="bays-heading" className="sr-only">
        Bays
      </h2>
      <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {bays.map((bay) => (
          <BayCard key={bay.id} bay={bay} />
        ))}
      </ul>
    </section>
  )
}
