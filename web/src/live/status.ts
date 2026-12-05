import { useSyncExternalStore } from 'react'

export type LiveStatus = 'connecting' | 'live' | 'reconnecting'

// A tiny store outside React, so the query hooks can check it without a context.
let status: LiveStatus = 'connecting'
const listeners = new Set<() => void>()

export function setLiveStatus(next: LiveStatus) {
  if (next === status) return
  status = next
  for (const listener of listeners) listener()
}

export function isLive(): boolean {
  return status === 'live'
}

export function useLiveStatus(): LiveStatus {
  return useSyncExternalStore(
    (listener) => {
      listeners.add(listener)
      return () => listeners.delete(listener)
    },
    () => status,
  )
}
