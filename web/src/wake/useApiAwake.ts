import { useCallback, useEffect, useState } from 'react'

import { api } from '../api/client'

export type WakeState = 'checking' | 'waking' | 'awake' | 'failed'

const POLL_MS = 2000
// Render's free tier usually wakes in 30 to 60 seconds.
const GIVE_UP_MS = 90_000
// Only show the wake-up screen if the API is actually slow, so a fast answer
// doesn't flash it.
const SHOW_AFTER_MS = 400

/** Polls /api/health until the API (and its database) answer. */
export function useApiAwake() {
  const [state, setState] = useState<WakeState>('checking')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let stopped = false
    let timer: ReturnType<typeof setTimeout> | undefined
    const started = Date.now()
    const showScreen = setTimeout(() => setState((s) => (s === 'checking' ? 'waking' : s)), SHOW_AFTER_MS)

    const check = async () => {
      try {
        const { data } = await api.GET('/api/health')
        if (stopped) return
        // Render answering isn't enough: wait for Neon too.
        if (data?.database === 'ok') return setState('awake')
      } catch {
        // Not up yet (or the network blinked): keep polling.
      }
      if (stopped) return
      if (Date.now() - started > GIVE_UP_MS) return setState('failed')
      timer = setTimeout(check, POLL_MS)
    }

    void check()
    return () => {
      stopped = true
      clearTimeout(timer)
      clearTimeout(showScreen)
    }
  }, [attempt])

  const retry = useCallback(() => {
    setState('waking')
    setAttempt((n) => n + 1)
  }, [])

  return { state, retry }
}
