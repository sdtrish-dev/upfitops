import { useState } from 'react'

import { errorMessage } from '../api/client'
import type { Role } from '../api/types'
import { StatusIcon } from '../board/StatusIcon'
import { useAuth } from './context'

const CHOICES: { role: Role; title: string; can: string; cannot?: string }[] = [
  {
    role: 'manager',
    title: 'Enter as Shop Manager',
    can: 'Create build orders, move builds between stages, assign bays and approve specialty overrides.',
  },
  {
    role: 'technician',
    title: 'Enter as Technician',
    can: 'Check off parts, update parts status and add notes.',
    cannot: "Can't create builds or move them between stages.",
  },
]

export function LoginScreen() {
  const { signIn, notice } = useAuth()
  const [pending, setPending] = useState<Role | null>(null)
  const [error, setError] = useState<string | null>(null)

  async function choose(role: Role) {
    setPending(role)
    setError(null)
    try {
      await signIn(role)
    } catch (e) {
      setError(errorMessage(e))
      setPending(null)
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-stone-950 px-6 py-12 text-stone-100">
      <div className="w-full max-w-2xl">
        <p className="text-xs font-medium tracking-widest text-emerald-400 uppercase">Backcountry Build Co.</p>
        <h1 className="mt-1 text-3xl font-bold">UpfitOps dispatch board</h1>
        <p className="mt-2 text-stone-300">
          A demo shop with fictional customers and vehicles. Everyone shares the same board. Pick a role to
          see what each one can do.
        </p>

        {(notice || error) && (
          <p role="alert" className="mt-4 flex items-center gap-2 rounded-lg border border-stone-700 bg-stone-900 p-3 text-sm">
            <StatusIcon tone={error ? 'bad' : 'warn'} />
            {error ?? notice}
          </p>
        )}

        <ul className="mt-6 grid gap-4 sm:grid-cols-2">
          {CHOICES.map((choice) => (
            <li key={choice.role}>
              <button
                type="button"
                aria-disabled={pending !== null || undefined}
                onClick={() => {
                  if (pending === null) void choose(choice.role)
                }}
                className="flex h-full w-full flex-col items-start rounded-xl border border-stone-700 bg-stone-900 p-5 text-left hover:border-emerald-400 aria-disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-300"
              >
                <span className="text-lg font-semibold text-stone-50">
                  {pending === choice.role ? 'Opening the shop…' : choice.title}
                </span>
                <span className="mt-2 text-sm text-stone-300">{choice.can}</span>
                {choice.cannot && <span className="mt-1 text-sm text-stone-400">{choice.cannot}</span>}
              </button>
            </li>
          ))}
        </ul>
        <p className="mt-6 text-xs text-stone-400">
          Demo sign-in only: no accounts or passwords. A session lasts two hours.
        </p>
      </div>
    </main>
  )
}
