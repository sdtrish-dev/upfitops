import { useEffect, useRef, useState } from 'react'

import { ApiError, errorMessage } from '../api/client'
import { useTransition } from '../api/queries'
import type { Bay, Order, Stage } from '../api/types'
import { bayLoad, SPECIALTY_LABELS, STAGE_LABELS } from '../board/format'
import { StatusIcon } from '../board/StatusIcon'
import { useRole } from '../auth/context'
import { useToast } from '../toast/context'
import { BUTTON, BUTTON_QUIET } from './styles'

function actionLabel(order: Order, to: Stage): string {
  if (to === 'in_bay') return order.stage === 'qa_alignment' ? 'Failed QA: back to a bay' : 'Move to a bay'
  if (to === 'qa_alignment') return 'Send to QA / alignment'
  return 'Mark ready for pickup'
}

function specialtyMismatch(order: Order, bay: Bay): boolean {
  return bay.specialty !== 'general' && bay.specialty !== order.specialty_required
}

/** The bay to focus when the picker opens: the chosen one, else the first free one. */
function firstBay(root: HTMLElement): HTMLElement | null {
  return (
    root.querySelector<HTMLElement>('input[name="bay"]:checked') ??
    root.querySelector<HTMLElement>('input[name="bay"]:not(:disabled)')
  )
}

type Props = { order: Order; bays: Bay[] }

export function StageActions({ order, bays }: Props) {
  const notify = useToast()
  const role = useRole()
  const transition = useTransition(order.id)
  const [choosingBay, setChoosingBay] = useState(false)
  const [bayId, setBayId] = useState<number | null>(null)
  // The API's 409 message, while waiting for the user to confirm the override.
  const [warning, setWarning] = useState<string | null>(null)
  const root = useRef<HTMLDivElement>(null)
  // Each step swaps the buttons for different ones, which would drop focus to
  // the page. A step names where focus should go, and it moves there once the
  // new controls are on screen.
  const focusNext = useRef<((root: HTMLElement) => HTMLElement | null) | null>(null)

  useEffect(() => {
    const find = focusNext.current
    focusNext.current = null
    if (find && root.current) find(root.current)?.focus()
  })

  function step(update: () => void, focus: (root: HTMLElement) => HTMLElement | null) {
    focusNext.current = focus
    update()
  }

  function move(to: Stage, override = false) {
    if (transition.isPending) return
    transition.mutate(
      { to_stage: to, bay_id: to === 'in_bay' ? bayId : undefined, override },
      {
        onSuccess: (moved) => notify(`${moved.ro_number} moved to ${STAGE_LABELS[moved.stage]}.`),
        onError: (error) => {
          if (error instanceof ApiError && error.body.code === 'specialty_mismatch') {
            step(
              () => setWarning(error.body.message),
              (el) => el.querySelector('[data-confirm]'),
            )
          } else {
            setWarning(null)
            notify(errorMessage(error), 'error')
          }
        },
      },
    )
  }

  // The API enforces this too; hiding the buttons just saves a pointless 403.
  if (role !== 'manager' && order.next_stages.length > 0) {
    return (
      <p className="text-sm text-stone-300">
        Only a shop manager can move builds. You can still update parts and add notes.
      </p>
    )
  }

  if (order.next_stages.length === 0) {
    return <p className="text-sm text-stone-300">Finished. Waiting for the customer to pick it up.</p>
  }

  const busy = transition.isPending || undefined
  let content

  if (warning) {
    content = (
      <div className="rounded-lg border border-amber-400/40 bg-amber-400/10 p-3">
        <p className="flex items-start gap-2 text-sm text-stone-100">
          <span className="mt-1">
            <StatusIcon tone="warn" />
          </span>
          {warning}
        </p>
        <p className="mt-1 text-sm text-stone-300">Overrides are logged in the audit trail.</p>
        <div className="mt-3 flex flex-wrap gap-2">
          <button
            data-confirm
            type="button"
            className={BUTTON}
            aria-disabled={busy}
            onClick={() => move('in_bay', true)}
          >
            Move anyway
          </button>
          <button type="button" className={BUTTON_QUIET} onClick={() => step(() => setWarning(null), firstBay)}>
            Pick another bay
          </button>
        </div>
      </div>
    )
  } else if (choosingBay) {
    content = (
      <form
        onSubmit={(e) => {
          e.preventDefault()
          if (bayId !== null) move('in_bay')
        }}
      >
        <fieldset>
          <legend className="text-sm font-medium text-stone-200">Pick a bay</legend>
          {order.parts_status !== 'on_shelf' && (
            <p className="mt-1 text-sm text-stone-400">
              Heads up: every part has to be on the shelf before a build can go into a bay.
            </p>
          )}
          <div className="mt-2 flex flex-col gap-2">
            {bays.map((bay) => {
              const full = bayLoad(bay.active_count, bay.max_concurrent) === 'full'
              return (
                <label
                  key={bay.id}
                  className="flex cursor-pointer items-center gap-3 rounded-lg border border-stone-700 p-3 text-sm has-checked:border-emerald-400 has-disabled:cursor-not-allowed has-disabled:opacity-60 has-focus-visible:outline-2 has-focus-visible:outline-emerald-300"
                >
                  <input
                    type="radio"
                    name="bay"
                    value={bay.id}
                    checked={bayId === bay.id}
                    disabled={full}
                    onChange={() => setBayId(bay.id)}
                    className="accent-emerald-400"
                  />
                  <span className="flex-1">
                    <span className="block font-medium text-stone-100">{bay.name}</span>
                    <span className="text-stone-400">
                      {SPECIALTY_LABELS[bay.specialty]} · {bay.active_count} of {bay.max_concurrent} slots
                    </span>
                  </span>
                  {full ? (
                    <span className="flex items-center gap-1 text-stone-300">
                      <StatusIcon tone="bad" /> Full
                    </span>
                  ) : (
                    specialtyMismatch(order, bay) && (
                      <span className="flex items-center gap-1 text-stone-300">
                        <StatusIcon tone="warn" /> Other specialty
                      </span>
                    )
                  )}
                </label>
              )
            })}
          </div>
        </fieldset>
        <div className="mt-3 flex flex-wrap gap-2">
          <button type="submit" className={BUTTON} disabled={bayId === null} aria-disabled={busy}>
            Move here
          </button>
          <button
            type="button"
            className={BUTTON_QUIET}
            onClick={() => step(() => setChoosingBay(false), (el) => el.querySelector('[data-action="in_bay"]'))}
          >
            Cancel
          </button>
        </div>
      </form>
    )
  } else {
    content = (
      <div className="flex flex-wrap gap-2">
        {order.next_stages.map((to) => (
          <button
            key={to}
            data-action={to}
            type="button"
            className={to === 'in_bay' && order.stage === 'qa_alignment' ? BUTTON_QUIET : BUTTON}
            aria-disabled={busy}
            onClick={() => (to === 'in_bay' ? step(() => setChoosingBay(true), firstBay) : move(to))}
          >
            {actionLabel(order, to)}
          </button>
        ))}
      </div>
    )
  }

  return <div ref={root}>{content}</div>
}
