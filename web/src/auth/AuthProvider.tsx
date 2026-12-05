import { type ReactNode, useCallback, useEffect, useMemo, useState } from 'react'

import { api, setAuth, unwrap } from '../api/client'
import type { DemoSession, Role } from '../api/types'
import { type Auth, AuthContext } from './context'
import { loadSession, saveSession } from './session'

const ENDED = 'Your demo session ended. Pick a role to keep going.'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<DemoSession | null>(() => {
    // Set the token straight away: child components' requests can run before
    // this component's effects do.
    const saved = loadSession()
    setAuth(saved?.access_token ?? null, null)
    return saved
  })
  const [notice, setNotice] = useState<string | null>(null)

  const signOut = useCallback((reason?: string) => {
    saveSession(null)
    setSession(null)
    setNotice(reason ?? null)
  }, [])

  const signIn = useCallback(async (role: Role) => {
    const next = unwrap(await api.POST('/api/auth/demo', { body: { role } }))
    setAuth(next.access_token, null)
    saveSession(next)
    setNotice(null)
    setSession(next)
  }, [])

  // Keep the API client's token in step, and end the session if the API rejects it.
  useEffect(() => {
    setAuth(session?.access_token ?? null, () => signOut(ENDED))
  }, [session, signOut])

  // Sign out on the dot when the token expires, rather than on the next failed click.
  useEffect(() => {
    if (!session) return
    const ms = Date.parse(session.expires_at) - Date.now()
    const id = setTimeout(() => signOut(ENDED), Math.max(0, ms))
    return () => clearTimeout(id)
  }, [session, signOut])

  const auth = useMemo<Auth>(() => ({ session, notice, signIn, signOut }), [session, notice, signIn, signOut])
  return <AuthContext value={auth}>{children}</AuthContext>
}
