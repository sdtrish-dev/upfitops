import { type MouseEvent, useEffect, useRef, useState } from 'react'

import { useToastHost } from '../toast/context'

/**
 * Opens a native <dialog> as a modal when the component mounts. The browser
 * then traps focus, closes it on Esc, makes the page behind it inert and
 * returns focus to whatever opened it, so no focus-trap library is needed.
 * Spread `dialogProps` onto the <dialog>.
 */
export function useModalDialog(onClose: () => void, { closeOnBackdrop = true } = {}) {
  const ref = useRef<HTMLDialogElement>(null)
  const [dialog, setDialog] = useState<HTMLDialogElement | null>(null)

  // Toasts would be hidden behind the modal otherwise.
  useToastHost(dialog)

  useEffect(() => {
    const el = ref.current
    if (!el) return
    el.showModal()
    setDialog(el)
    return () => el.close()
  }, [])

  return {
    close: () => ref.current?.close(),
    dialogProps: {
      ref,
      // The close event arrives a moment after close() runs. In dev, StrictMode
      // closes and reopens the dialog on mount, so only act if it's really shut.
      onClose: () => {
        if (!ref.current?.open) onClose()
      },
      // A click on the backdrop lands on the <dialog> itself, not its contents.
      onClick: (e: MouseEvent<HTMLDialogElement>) => {
        if (closeOnBackdrop && e.target === e.currentTarget) e.currentTarget.close()
      },
    },
  }
}
