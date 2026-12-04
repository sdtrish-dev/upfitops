import { Board } from './board/Board'

export default function App() {
  return (
    <div className="min-h-screen bg-stone-950 text-stone-100">
      <header className="border-b border-stone-800 px-6 py-4">
        <div className="mx-auto flex max-w-7xl flex-wrap items-baseline justify-between gap-2">
          <div>
            <p className="text-xs font-medium tracking-widest text-emerald-400 uppercase">
              Backcountry Build Co.
            </p>
            <h1 className="text-2xl font-bold">UpfitOps dispatch board</h1>
          </div>
          <p className="text-sm text-stone-400">Demo shop · every customer and vehicle is fictional</p>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-6 py-6">
        <Board />
      </main>
    </div>
  )
}
