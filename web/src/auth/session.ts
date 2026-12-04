import type { DemoSession } from '../api/types'

const KEY = 'upfitops.session'

// sessionStorage, not localStorage: the demo session survives a refresh but
// ends with the tab, and the token itself expires after 2 hours anyway.
export function loadSession(now = Date.now()): DemoSession | null {
  try {
    const raw = sessionStorage.getItem(KEY)
    if (!raw) return null
    const session = JSON.parse(raw) as DemoSession
    return Date.parse(session.expires_at) > now ? session : null
  } catch {
    return null
  }
}

export function saveSession(session: DemoSession | null) {
  if (session) sessionStorage.setItem(KEY, JSON.stringify(session))
  else sessionStorage.removeItem(KEY)
}

export const ROLE_LABELS = { manager: 'Shop manager', technician: 'Technician' } as const
