import { useGSAP } from '@gsap/react'
import { useEffect, useRef, useState } from 'react'

import { BUTTON } from '../drawer/styles'
import { FULL_MOTION, gsap } from '../motion'

const SLOW_MS = 6000

/** A shop door rolling up and down while a sleeping free-tier API wakes up. */
export function WakeScreen({ failed, onRetry }: { failed: boolean; onRetry: () => void }) {
  const root = useRef<HTMLDivElement>(null)
  const [slow, setSlow] = useState(false)

  useEffect(() => {
    const id = setTimeout(() => setSlow(true), SLOW_MS)
    return () => clearTimeout(id)
  }, [])

  useGSAP(
    () => {
      // Reduced motion: the door simply stays put.
      gsap.matchMedia().add(FULL_MOTION, () => {
        gsap.to('[data-door]', {
          scaleY: 0.2,
          transformOrigin: '50% 0%',
          duration: 1.1,
          ease: 'power2.inOut',
          repeat: -1,
          yoyo: true,
          repeatDelay: 0.3,
        })
      })
    },
    { scope: root },
  )

  return (
    <main ref={root} className="flex min-h-screen items-center justify-center bg-stone-950 px-6 text-stone-100">
      <div className="max-w-sm text-center">
        <svg viewBox="0 0 120 90" className="mx-auto h-24 w-32" aria-hidden="true">
          <path d="M8 34 60 8l52 26v52H8z" fill="none" stroke="currentColor" strokeWidth="3" className="text-stone-500" />
          <g data-door>
            <rect x="26" y="42" width="68" height="44" rx="2" className="fill-emerald-400" />
            {[52, 62, 72].map((y) => (
              <line key={y} x1="26" x2="94" y1={y} y2={y} className="stroke-stone-950" strokeWidth="2" />
            ))}
          </g>
        </svg>
        <div role="status" className="mt-6">
          {failed ? (
            <>
              <p className="text-lg font-semibold">The shop didn't open.</p>
              <p className="mt-1 text-sm text-stone-300">The API isn't answering. It may be down for a moment.</p>
            </>
          ) : (
            <>
              <p className="text-lg font-semibold">Opening the shop…</p>
              {slow && (
                <p className="mt-1 text-sm text-stone-300">
                  This demo runs on free hosting that naps when nobody's around. Waking it can take up to a
                  minute.
                </p>
              )}
            </>
          )}
        </div>
        {failed && (
          <button type="button" className={`mt-4 ${BUTTON}`} onClick={onRetry}>
            Try again
          </button>
        )}
      </div>
    </main>
  )
}
