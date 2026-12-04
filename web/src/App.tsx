import { useState } from 'react'

import { Board } from './board/Board'
import { BUTTON } from './drawer/styles'
import { NewOrderDialog } from './new-order/NewOrderDialog'

export default function App() {
  const [creating, setCreating] = useState(false)

  return (
    <div className="min-h-screen bg-stone-950 text-stone-100">
      <header className="border-b border-stone-800 px-6 py-4">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs font-medium tracking-widest text-emerald-400 uppercase">
              Backcountry Build Co.
            </p>
            <h1 className="text-2xl font-bold">UpfitOps dispatch board</h1>
            <p className="text-sm text-stone-400">Demo shop · every customer and vehicle is fictional</p>
          </div>
          <button type="button" className={BUTTON} onClick={() => setCreating(true)}>
            New build order
          </button>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-6 py-6">
        <Board />
      </main>
      {creating && <NewOrderDialog onClose={() => setCreating(false)} />}
    </div>
  )
}
