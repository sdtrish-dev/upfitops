import { type ReactNode, useCallback, useMemo, useState } from 'react'
import { createPortal } from 'react-dom'

import { StatusIcon } from '../board/StatusIcon'
import { ToastContext, type ToastTone } from './context'

type Toast = { id: number; message: string; tone: ToastTone }

const SHOW_MS = 6000
let nextId = 1

function ToastList({ toasts, dismiss }: { toasts: Toast[]; dismiss: (id: number) => void }) {
  return toasts.map((toast) => (
    <div
      key={toast.id}
      className="pointer-events-auto flex items-start gap-3 rounded-lg border border-stone-700 bg-stone-900 p-3 text-sm text-stone-100 shadow-lg"
    >
      <span className="mt-1">
        <StatusIcon tone={toast.tone === 'error' ? 'bad' : 'good'} />
      </span>
      <p className="flex-1">{toast.message}</p>
      <button
        type="button"
        onClick={() => dismiss(toast.id)}
        className="rounded px-1 text-stone-400 hover:text-stone-100 focus-visible:outline-2 focus-visible:outline-emerald-300"
      >
        <span aria-hidden="true">✕</span>
        <span className="sr-only">Dismiss</span>
      </button>
    </div>
  ))
}

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([])
  const [host, setHost] = useState<HTMLElement | null>(null)

  const dismiss = useCallback((id: number) => setToasts((all) => all.filter((t) => t.id !== id)), [])

  const notify = useCallback(
    (message: string, tone: ToastTone = 'info') => {
      const id = nextId++
      setToasts((all) => [...all, { id, message, tone }])
      setTimeout(() => dismiss(id), SHOW_MS)
    },
    [dismiss],
  )
  const api = useMemo(() => ({ notify, setHost }), [notify])

  // Two live regions that are always in the page (screen readers only announce
  // changes to regions that already exist). Blocking errors interrupt; status
  // messages wait their turn.
  return (
    <ToastContext value={api}>
      {children}
      {createPortal(
      <div className="pointer-events-none fixed right-4 bottom-4 z-50 flex w-80 max-w-[calc(100vw-2rem)] flex-col gap-2">
        <div role="alert" aria-live="assertive" className="flex flex-col gap-2">
          <ToastList toasts={toasts.filter((t) => t.tone === 'error')} dismiss={dismiss} />
        </div>
        <div role="status" aria-live="polite" className="flex flex-col gap-2">
          <ToastList toasts={toasts.filter((t) => t.tone === 'info')} dismiss={dismiss} />
        </div>
      </div>,
        host ?? document.body,
      )}
    </ToastContext>
  )
}
