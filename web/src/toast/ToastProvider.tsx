import { type ReactNode, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { createPortal } from 'react-dom'

import { StatusIcon } from '../board/StatusIcon'
import { ToastContext, type ToastTone } from './context'

type Toast = { id: number; message: string; tone: ToastTone }

// Errors stay up longer: they usually need reading, not just noticing.
const SHOW_MS: Record<ToastTone, number> = { info: 6000, error: 10000 }
let nextId = 1

/**
 * One toast. Its countdown stops while the pointer or keyboard focus is on the
 * toast stack, and starts over when it leaves, so nobody loses a message while
 * reading it or reaching for its Dismiss button (WCAG 2.2.1, Timing Adjustable).
 */
function ToastItem({ toast, paused, dismiss }: { toast: Toast; paused: boolean; dismiss: (id: number) => void }) {
  useEffect(() => {
    if (paused) return
    const timer = setTimeout(() => dismiss(toast.id), SHOW_MS[toast.tone])
    return () => clearTimeout(timer)
  }, [paused, toast, dismiss])

  return (
    <div className="pointer-events-auto flex items-start gap-3 rounded-lg border border-stone-700 bg-stone-900 p-3 text-sm text-stone-100 shadow-lg">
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
  )
}

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([])
  const [host, setHost] = useState<HTMLElement | null>(null)
  const [hovered, setHovered] = useState(false)
  const [focused, setFocused] = useState(false)
  const paused = hovered || focused
  const stack = useRef<HTMLDivElement>(null)

  // Dismissing the focused toast removes its button without a blur event, which
  // would leave every countdown paused. Check where focus really is.
  useEffect(() => {
    if (focused && !stack.current?.contains(document.activeElement)) setFocused(false)
  }, [toasts, focused])

  const dismiss = useCallback((id: number) => setToasts((all) => all.filter((t) => t.id !== id)), [])

  const notify = useCallback((message: string, tone: ToastTone = 'info') => {
    const id = nextId++
    setToasts((all) => [...all, { id, message, tone }])
  }, [])
  const api = useMemo(() => ({ notify, setHost }), [notify])

  const list = (tone: ToastTone) =>
    toasts
      .filter((t) => t.tone === tone)
      .map((t) => <ToastItem key={t.id} toast={t} paused={paused} dismiss={dismiss} />)

  // Two live regions that are always in the page (screen readers only announce
  // changes to regions that already exist). Blocking errors interrupt; status
  // messages wait their turn.
  return (
    <ToastContext value={api}>
      {children}
      {createPortal(
        <div
          ref={stack}
          className="pointer-events-none fixed right-4 bottom-4 z-50 flex w-80 max-w-[calc(100vw-2rem)] flex-col gap-2"
          onPointerEnter={() => setHovered(true)}
          onPointerLeave={() => setHovered(false)}
          onFocus={() => setFocused(true)}
          onBlur={(e) => {
            if (!e.currentTarget.contains(e.relatedTarget)) setFocused(false)
          }}
        >
          <div role="alert" aria-live="assertive" className="flex flex-col gap-2">
            {list('error')}
          </div>
          <div role="status" aria-live="polite" className="flex flex-col gap-2">
            {list('info')}
          </div>
        </div>,
        host ?? document.body,
      )}
    </ToastContext>
  )
}
