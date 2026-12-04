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

type Props = { order: Order; bays: Bay[] }

export function StageActions({ order, bays }: Props) {
  const notify = useToast()
  const role = useRole()
  const transition = useTransition(order.id)
  const [choosingBay, setChoosingBay] = useState(false)
  const [bayId, setBayId] = useState<number | null>(null)
  // The API's 409 message, while waiting for the user to confirm the override.
  const [warning, setWarning] = useState<string | null>(null)
  const confirmRef = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    if (warning) confirmRef.current?.focus()
  }, [warning])

  function move(to: Stage, override = false) {
    transition.mutate(
      { to_stage: to, bay_id: to === 'in_bay' ? bayId : undefined, override },
      {
        onSuccess: (moved) => notify(`${moved.ro_number} moved to ${STAGE_LABELS[moved.stage]}.`),
        onError: (error) => {
          if (error instanceof ApiError && error.body.code === 'specialty_mismatch') {
            setWarning(error.body.message)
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

  if (warning) {
    return (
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
            ref={confirmRef}
            type="button"
            className={BUTTON}
            disabled={transition.isPending}
            onClick={() => move('in_bay', true)}
          >
            Move anyway
          </button>
          <button type="button" className={BUTTON_QUIET} onClick={() => setWarning(null)}>
            Pick another bay
          </button>
        </div>
      </div>
    )
  }

  if (choosingBay) {
    return (
      <form
        onSubmit={(e) => {
          e.preventDefault()
          move('in_bay')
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
                  className="flex cursor-pointer items-center gap-3 rounded-lg border border-stone-700 p-3 text-sm has-checked:border-emerald-400 has-disabled:cursor-not-allowed has-disabled:opacity-60"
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
          <button type="submit" className={BUTTON} disabled={bayId === null || transition.isPending}>
            Move here
          </button>
          <button type="button" className={BUTTON_QUIET} onClick={() => setChoosingBay(false)}>
            Cancel
          </button>
        </div>
      </form>
    )
  }

  return (
    <div className="flex flex-wrap gap-2">
      {order.next_stages.map((to) => (
        <button
          key={to}
          type="button"
          className={to === 'in_bay' && order.stage === 'qa_alignment' ? BUTTON_QUIET : BUTTON}
          disabled={transition.isPending}
          onClick={() => (to === 'in_bay' ? setChoosingBay(true) : move(to))}
        >
          {actionLabel(order, to)}
        </button>
      ))}
    </div>
  )
}
