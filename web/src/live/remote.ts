import { useSyncExternalStore } from 'react'

// Orders someone else just changed, waiting for the board to pulse their cards.
const pending = new Set<string>()
let version = 0
const listeners = new Set<() => void>()

export function markRemoteChange(orderId: string) {
  pending.add(orderId)
  version += 1
  for (const listener of listeners) listener()
}

/** Hands over the waiting ids and forgets them, so each change pulses once. */
export function takeRemoteChanges(): string[] {
  const ids = [...pending]
  pending.clear()
  return ids
}

/** Bumps whenever a remote change arrives, to re-run the board's animation effect. */
export function useRemoteVersion(): number {
  return useSyncExternalStore(
    (listener) => {
      listeners.add(listener)
      return () => listeners.delete(listener)
    },
    () => version,
  )
}
