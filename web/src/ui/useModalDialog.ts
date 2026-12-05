import { type MouseEvent, type SyntheticEvent, useEffect, useRef, useState } from 'react'

import { useToastHost } from '../toast/context'

/** Optional entrance and exit animations. `exit` resolves when it's safe to close. */
export type DialogMotion = {
  enter: (dialog: HTMLDialogElement) => void
  exit: (dialog: HTMLDialogElement) => Promise<void>
}

type Options = { closeOnBackdrop?: boolean; motion?: DialogMotion }

/**
 * Opens a native <dialog> as a modal when the component mounts. The browser
 * then traps focus, closes it on Esc, makes the page behind it inert and
 * returns focus to whatever opened it, so no focus-trap library is needed.
 * Spread `dialogProps` onto the <dialog>.
 */
export function useModalDialog(onClose: () => void, { closeOnBackdrop = true, motion }: Options = {}) {
  const ref = useRef<HTMLDialogElement>(null)
  const [dialog, setDialog] = useState<HTMLDialogElement | null>(null)
  const closing = useRef(false)
  // Read inside effects and handlers, so a new object each render is fine.
  const motionRef = useRef(motion)
  useEffect(() => {
    motionRef.current = motion
  })

  // Toasts would be hidden behind the modal otherwise.
  useToastHost(dialog)

  useEffect(() => {
    const el = ref.current
    if (!el) return
    el.showModal()
    motionRef.current?.enter(el)
    setDialog(el)
    return () => el.close()
  }, [])

  // Every way of closing comes through here, so the exit animation always plays.
  const close = async () => {
    const el = ref.current
    if (!el?.open || closing.current) return
    closing.current = true
    await motionRef.current?.exit(el)
    el.close()
    closing.current = false
  }

  return {
    close: () => void close(),
    dialogProps: {
      ref,
      // The close event arrives a moment after close() runs. In dev, StrictMode
      // closes and reopens the dialog on mount, so only act if it's really shut.
      onClose: () => {
        if (!ref.current?.open) onClose()
      },
      // Esc: hold the browser's instant close and animate out first.
      onCancel: (e: SyntheticEvent<HTMLDialogElement>) => {
        if (!motionRef.current) return
        e.preventDefault()
        void close()
      },
      // A click on the backdrop lands on the <dialog> itself, not its contents.
      onClick: (e: MouseEvent<HTMLDialogElement>) => {
        if (closeOnBackdrop && e.target === e.currentTarget) void close()
      },
    },
  }
}
