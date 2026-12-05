import { type QueryClient, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { isLive } from '../live/status'
import { api, unwrap } from './client'
import type { OrderCreate, OrderUpdate, TransitionRequest } from './types'

export const boardKey = ['board'] as const
export const metricsKey = ['metrics'] as const
export const eventsKey = (orderId: string) => ['events', orderId] as const

// The websocket pushes every change. Polling is only the fallback for when
// that connection is down (TanStack re-reads this function after each fetch).
const REFRESH_MS = 30_000
const refetchInterval = () => (isLive() ? false : REFRESH_MS)

export function useBoard() {
  return useQuery({
    queryKey: boardKey,
    queryFn: async () => unwrap(await api.GET('/api/board')),
    refetchInterval,
  })
}

export function useMetrics() {
  return useQuery({
    queryKey: metricsKey,
    queryFn: async () => unwrap(await api.GET('/api/metrics')),
    refetchInterval,
  })
}

export function useOrderEvents(orderId: string) {
  return useQuery({
    queryKey: eventsKey(orderId),
    queryFn: async () =>
      unwrap(await api.GET('/api/orders/{order_id}/events', { params: { path: { order_id: orderId } } })),
  })
}

// Any change to a build can change the cards, the bay counts, the KPIs and
// its audit trail, so all four refetch. Also runs after a failed move: the
// board may have changed under us (someone else took the last slot).
function refreshAfterChange(queryClient: QueryClient, orderId: string) {
  return Promise.all([
    queryClient.invalidateQueries({ queryKey: boardKey }),
    queryClient.invalidateQueries({ queryKey: metricsKey }),
    queryClient.invalidateQueries({ queryKey: eventsKey(orderId) }),
  ])
}

export function useTransition(orderId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: TransitionRequest) =>
      unwrap(
        await api.PATCH('/api/orders/{order_id}/transition', {
          params: { path: { order_id: orderId } },
          body,
        }),
      ),
    onSettled: () => refreshAfterChange(queryClient, orderId),
  })
}

export function useUpdateOrder(orderId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: OrderUpdate) =>
      unwrap(await api.PATCH('/api/orders/{order_id}', { params: { path: { order_id: orderId } }, body })),
    onSettled: () => refreshAfterChange(queryClient, orderId),
  })
}

export function useCreateOrder() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: OrderCreate) => unwrap(await api.POST('/api/orders', { body })),
    onSuccess: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: boardKey }),
        queryClient.invalidateQueries({ queryKey: metricsKey }),
      ]),
  })
}

// A mutation rather than a query: a lookup runs when the user asks for it
// (or finishes typing), not whenever the form renders.
export function useVinLookup() {
  return useMutation({
    mutationFn: async (vin: string) =>
      unwrap(await api.GET('/api/vin/{vin}', { params: { path: { vin } } })),
  })
}
