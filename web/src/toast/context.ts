import { createContext, useContext, useEffect } from 'react'

export type ToastTone = 'info' | 'error'

export type Notify = (message: string, tone?: ToastTone) => void

type ToastApi = { notify: Notify; setHost: (host: HTMLElement | null) => void }

export const ToastContext = createContext<ToastApi | null>(null)

function useToastApi(): ToastApi {
  const api = useContext(ToastContext)
  if (!api) throw new Error('Toasts need a <ToastProvider> above them')
  return api
}

export function useToast(): Notify {
  return useToastApi().notify
}

/**
 * A modal <dialog> makes the rest of the page inert, which would hide toasts
 * from sight and from screen readers. While a dialog is open it calls this so
 * toasts render inside it instead.
 */
export function useToastHost(host: HTMLElement | null) {
  const { setHost } = useToastApi()
  useEffect(() => {
    if (!host) return
    setHost(host)
    return () => setHost(null)
  }, [host, setHost])
}
