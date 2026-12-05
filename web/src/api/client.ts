import createClient from 'openapi-fetch'

import type { paths } from './schema'
import type { ErrorBody } from './types'

// Empty in dev (same origin, through the Vite proxy); the API's own URL in production.
const baseUrl = import.meta.env.VITE_API_URL ?? ''

export const api = createClient<paths>({ baseUrl })

/** The live board websocket, next to the API (ws:// or wss:// to match). */
export function liveUrl(): string {
  const http = baseUrl || window.location.origin
  return `${http.replace(/^http/, 'ws')}/ws/board`
}

// A random id for this browser tab, sent with every change. Live updates echo
// it back, so a tab can tell its own changes from other people's.
export const CLIENT_ID = crypto.randomUUID()

// The demo session token, kept here so every request can attach it. The auth
// provider sets it on sign-in and clears it on sign-out.
let authToken: string | null = null
let onUnauthorized: (() => void) | null = null

export function setAuth(token: string | null, whenRejected: (() => void) | null) {
  authToken = token
  onUnauthorized = whenRejected
}

api.use({
  onRequest({ request }) {
    if (authToken) request.headers.set('Authorization', `Bearer ${authToken}`)
    request.headers.set('X-Client-Id', CLIENT_ID)
    return request
  },
  onResponse({ request, response }) {
    // A 401 on a request that carried a token means the session ended (expired,
    // or the dev API restarted with a new secret): back to the role picker.
    if (response.status === 401 && request.headers.has('Authorization')) onUnauthorized?.()
    return response
  },
})

/** Thrown for any non-2xx response, carrying the API's `{code, message, field?}` body. */
export class ApiError extends Error {
  readonly status: number
  readonly body: ErrorBody

  constructor(status: number, body: ErrorBody) {
    super(body.message)
    this.name = 'ApiError'
    this.status = status
    this.body = body
  }
}

/** Turns an openapi-fetch result into data or a thrown ApiError, for TanStack Query. */
export function unwrap<T>(result: { data?: T; error?: unknown; response: Response }): T {
  if (result.data !== undefined) return result.data
  throw new ApiError(result.response.status, result.error as ErrorBody)
}

/** What to tell the user when a request fails. */
export function errorMessage(error: unknown): string {
  if (error instanceof ApiError && error.body?.message) return error.body.message
  return "Can't reach the shop. Check your connection and try again."
}
