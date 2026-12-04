import createClient from 'openapi-fetch'

import type { paths } from './schema'
import type { ErrorBody } from './types'

// Empty in dev (same origin, through the Vite proxy); the API's own URL in production.
const baseUrl = import.meta.env.VITE_API_URL ?? ''

export const api = createClient<paths>({ baseUrl })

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
