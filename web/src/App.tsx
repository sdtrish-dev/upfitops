import { useGSAP } from '@gsap/react'
import { useRef } from 'react'

import { FULL_MOTION, gsap, REDUCED_MOTION } from './motion'

gsap.registerPlugin(useGSAP)

const LANES = ['Intake', 'In bay', 'QA / alignment', 'Ready for pickup'] as const

export default function App() {
  const root = useRef<HTMLElement>(null)

  useGSAP(
    () => {
      const mm = gsap.matchMedia()
      mm.add(FULL_MOTION, () => {
        gsap.from('[data-lane]', { y: 24, autoAlpha: 0, stagger: 0.08, duration: 0.6, ease: 'power3.out' })
      })
      mm.add(REDUCED_MOTION, () => {
        gsap.from('[data-lane]', { autoAlpha: 0, duration: 0.2 })
      })
    },
    { scope: root },
  )

  return (
    <main ref={root} className="min-h-screen bg-stone-950 px-6 py-12 text-stone-100">
      <header className="mx-auto max-w-5xl">
        <p className="text-sm font-medium tracking-widest text-emerald-400 uppercase">
          Backcountry Build Co.
        </p>
        <h1 className="mt-2 text-4xl font-bold">UpfitOps</h1>
        <p className="mt-3 text-stone-300">
          Shop-floor dispatch board. Under construction: placeholder screen.
        </p>
      </header>

      <ol className="mx-auto mt-10 grid max-w-5xl gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {LANES.map((lane) => (
          <li
            key={lane}
            data-lane
            className="rounded-xl border border-stone-800 bg-stone-900 p-4 text-stone-200"
          >
            <h2 className="font-semibold">{lane}</h2>
            <p className="mt-2 text-sm text-stone-400">No builds yet.</p>
          </li>
        ))}
      </ol>
    </main>
  )
}
