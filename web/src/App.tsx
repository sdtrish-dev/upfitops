import { useState } from 'react'

import type { DemoSession } from './api/types'
import { useAuth } from './auth/context'
import { LoginScreen } from './auth/LoginScreen'
import { ROLE_LABELS } from './auth/session'
import { Board } from './board/Board'
import { BUTTON, BUTTON_QUIET } from './drawer/styles'
import { LiveIndicator } from './live/LiveIndicator'
import { useLiveBoard } from './live/useLiveBoard'
import { NewOrderDialog } from './new-order/NewOrderDialog'
import { useApiAwake } from './wake/useApiAwake'
import { WakeScreen } from './wake/WakeScreen'

export default function App() {
  const { session } = useAuth()
  const awake = useApiAwake()

  // Wait for the API before anything else: signing in needs it too.
  if (awake.state === 'checking') return null
  if (awake.state !== 'awake') return <WakeScreen failed={awake.state === 'failed'} onRetry={awake.retry} />
  return session ? <Shop session={session} /> : <LoginScreen />
}

/** Everything behind the role picker. */
function Shop({ session }: { session: DemoSession }) {
  const { signOut } = useAuth()
  const [creating, setCreating] = useState(false)
  useLiveBoard()

  return (
    <div className="min-h-screen bg-stone-950 text-stone-100">
      {/* The header has several controls; this lets keyboard users go straight to the board. */}
      <a
        href="#board"
        className="sr-only rounded-lg bg-emerald-500 px-3 py-2 text-sm font-semibold text-stone-950 focus:not-sr-only focus:absolute focus:px-3 focus:py-2 focus:top-3 focus:left-3 focus:z-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-300"
      >
        Skip to the board
      </a>
      <header className="border-b border-stone-800 px-6 py-4">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs font-medium tracking-widest text-emerald-400 uppercase">
              Backcountry Build Co.
            </p>
            <h1 className="text-2xl font-bold">UpfitOps dispatch board</h1>
            <p className="text-sm text-stone-400">Demo shop · every customer and vehicle is fictional</p>
          </div>
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
            <LiveIndicator />
            <p className="text-sm text-stone-300">
              Signed in as <span className="font-semibold text-stone-50">{ROLE_LABELS[session.role]}</span>
            </p>
            <button type="button" className={BUTTON_QUIET} onClick={() => signOut()}>
              Switch role
            </button>
            {session.role === 'manager' && (
              <button type="button" className={BUTTON} onClick={() => setCreating(true)}>
                New build order
              </button>
            )}
          </div>
        </div>
      </header>
      <main id="board" tabIndex={-1} className="mx-auto max-w-7xl px-6 py-6 focus:outline-none">
        <Board />
      </main>
      {creating && <NewOrderDialog onClose={() => setCreating(false)} />}
    </div>
  )
}
