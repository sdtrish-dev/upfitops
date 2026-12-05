import { StatusIcon } from '../board/StatusIcon'
import { useLiveStatus } from './status'

const LABELS = {
  live: { tone: 'good', text: 'Live' },
  connecting: { tone: 'warn', text: 'Connecting…' },
  reconnecting: { tone: 'warn', text: 'Reconnecting…' },
} as const

/** Whether other people's changes are arriving in real time. */
export function LiveIndicator() {
  const { tone, text } = LABELS[useLiveStatus()]
  return (
    <p
      className="flex items-center gap-1.5 text-sm text-stone-300"
      title={tone === 'good' ? 'Changes from everyone appear as they happen' : 'Checking for changes every 30 seconds'}
    >
      <StatusIcon tone={tone} />
      {text}
    </p>
  )
}
