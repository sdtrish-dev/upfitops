import { createContext, useContext } from 'react'

import type { DemoSession, Role } from '../api/types'

export type Auth = {
  session: DemoSession | null
  /** Why the last session ended, shown on the role picker. */
  notice: string | null
  signIn: (role: Role) => Promise<void>
  signOut: (notice?: string) => void
}

export const AuthContext = createContext<Auth | null>(null)

export function useAuth(): Auth {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('useAuth needs an <AuthProvider> above it')
  return auth
}

/** The signed-in role. Only call below the sign-in gate. */
export function useRole(): Role {
  const { session } = useAuth()
  if (!session) throw new Error('useRole called while signed out')
  return session.role
}
