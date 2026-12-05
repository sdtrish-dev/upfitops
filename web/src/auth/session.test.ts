import { beforeEach, describe, expect, it, vi } from 'vitest'

import { loadSession, saveSession } from './session'

const session = {
  access_token: 'token',
  token_type: 'bearer' as const,
  role: 'technician' as const,
  expires_at: '2026-12-04T20:00:00Z',
}

beforeEach(() => {
  const store = new Map<string, string>()
  vi.stubGlobal('sessionStorage', {
    getItem: (key: string) => store.get(key) ?? null,
    setItem: (key: string, value: string) => store.set(key, value),
    removeItem: (key: string) => store.delete(key),
  })
})

describe('demo session storage', () => {
  it('comes back after a refresh while it is still valid', () => {
    saveSession(session)
    expect(loadSession(Date.parse('2026-12-04T19:00:00Z'))).toEqual(session)
  })

  it('is ignored once it has expired', () => {
    saveSession(session)
    expect(loadSession(Date.parse('2026-12-04T20:00:01Z'))).toBeNull()
  })

  it('is gone after signing out', () => {
    saveSession(session)
    saveSession(null)
    expect(loadSession(0)).toBeNull()
  })

  it('survives junk in storage', () => {
    sessionStorage.setItem('upfitops.session', '{not json')
    expect(loadSession()).toBeNull()
  })
})
