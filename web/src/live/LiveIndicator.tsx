import { StatusIcon } from '../board/StatusIcon'
import { useLiveStatus } from './status'

const LIVE_HINT = 'Changes from everyone appear as they happen'
const POLL_HINT = 'Checking for changes every 30 seconds'

const LABELS = {
  live: { tone: 'good', text: 'Live', hint: LIVE_HINT },
  connecting: { tone: 'warn', text: 'Connecting…', hint: POLL_HINT },
  reconnecting: { tone: 'warn', text: 'Reconnecting…', hint: POLL_HINT },
} as const

/** Whether other people's changes are arriving in real time. */
export function LiveIndicator() {
  const { tone, text, hint } = LABELS[useLiveStatus()]
  // The title is only a mouse tooltip; the sr-only text gives screen readers the same hint.
  return (
    <p className="flex items-center gap-1.5 text-sm text-stone-300" title={hint}>
      <StatusIcon tone={tone} />
      {text}
      <span className="sr-only">: {hint.toLowerCase()}</span>
    </p>
  )
}
