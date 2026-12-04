import { useQuery } from '@tanstack/react-query'

import { api, unwrap } from './client'

export const boardKey = ['board'] as const
export const metricsKey = ['metrics'] as const

// Polling keeps the shared demo board roughly current until the websocket
// feed (Phase 3) pushes changes instead.
const REFRESH_MS = 30_000

export function useBoard() {
  return useQuery({
    queryKey: boardKey,
    queryFn: async () => unwrap(await api.GET('/api/board')),
    refetchInterval: REFRESH_MS,
  })
}

export function useMetrics() {
  return useQuery({
    queryKey: metricsKey,
    queryFn: async () => unwrap(await api.GET('/api/metrics')),
    refetchInterval: REFRESH_MS,
  })
}
