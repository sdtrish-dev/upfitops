import { useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'

import { CLIENT_ID, liveUrl } from '../api/client'
import { boardKey, eventsKey, metricsKey } from '../api/queries'
import type { Board } from '../api/types'
import { useToast } from '../toast/context'
import { describeChange, type LiveEvent, RESET_ANNOUNCEMENT, reconnectDelay, withOrder } from './messages'
import { markRemoteChange } from './remote'
import { setLiveStatus } from './status'

// Proxies (Render's included) close websockets that stay silent for too long.
const PING_MS = 25_000

/**
 * Keeps one websocket to /ws/board open while the board is on screen. Each
 * message updates the card at once, then refetches what depends on it (bay
 * counts, KPIs, that build's history). Changes made in other tabs are
 * announced politely, never moving focus.
 */
export function useLiveBoard() {
  const queryClient = useQueryClient()
  const notify = useToast()

  useEffect(() => {
    let socket: WebSocket | null = null
    let ping: ReturnType<typeof setInterval> | undefined
    let retry: ReturnType<typeof setTimeout> | undefined
    let attempt = 0
    let stopped = false

    const refreshAll = () => {
      void queryClient.invalidateQueries({ queryKey: boardKey })
      void queryClient.invalidateQueries({ queryKey: metricsKey })
    }

    const onMessage = (event: MessageEvent<string>) => {
      const message = JSON.parse(event.data) as LiveEvent
      if (message.type === 'board_reset') {
        // Every build was replaced (new ids), so nothing cached is worth keeping.
        void queryClient.invalidateQueries()
        notify(RESET_ANNOUNCEMENT)
        return
      }
      const { order } = message
      const remote = message.client_id !== CLIENT_ID
      // Marked before the cache changes, so the same render can pulse the card.
      if (remote) markRemoteChange(order.id)
      queryClient.setQueryData<Board>(boardKey, (board) =>
        board ? { ...board, orders: withOrder(board.orders, order) } : board,
      )
      refreshAll()
      void queryClient.invalidateQueries({ queryKey: eventsKey(order.id) })

      if (remote) {
        const bays = new Map((queryClient.getQueryData<Board>(boardKey)?.bays ?? []).map((b) => [b.id, b]))
        notify(describeChange(message, bays))
      }
    }

    const connect = () => {
      socket = new WebSocket(liveUrl())
      socket.onopen = () => {
        // Anything that changed while disconnected was missed: catch up once.
        if (attempt > 0) refreshAll()
        attempt = 0
        setLiveStatus('live')
        ping = setInterval(() => socket?.send('ping'), PING_MS)
      }
      socket.onmessage = onMessage
      socket.onclose = () => {
        clearInterval(ping)
        if (stopped) return
        setLiveStatus('reconnecting')
        retry = setTimeout(connect, reconnectDelay(attempt))
        attempt += 1
      }
    }

    connect()
    return () => {
      stopped = true
      clearInterval(ping)
      clearTimeout(retry)
      socket?.close()
      setLiveStatus('connecting')
    }
  }, [queryClient, notify])
}
