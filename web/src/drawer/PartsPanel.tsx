import { errorMessage } from '../api/client'
import { useUpdateOrder } from '../api/queries'
import type { Order, OrderUpdate, PartsStatus } from '../api/types'
import { PARTS_LABELS } from '../board/format'
import { useToast } from '../toast/context'

const STATUSES: PartsStatus[] = ['ordered', 'partial', 'on_shelf']

export function PartsPanel({ order }: { order: Order }) {
  const notify = useToast()
  const update = useUpdateOrder(order.id)
  // The fieldsets stay enabled while saving: disabling them would knock focus
  // off the checkbox that was just pressed. Presses during a save are ignored.
  const save = (body: OrderUpdate) => {
    if (update.isPending) return
    update.mutate(body, { onError: (e) => notify(errorMessage(e), 'error') })
  }
  const busy = update.isPending || undefined

  return (
    <div className="flex flex-col gap-4">
      <fieldset aria-busy={busy}>
        <legend className="text-sm font-medium text-stone-200">Parts status</legend>
        <div className="mt-2 grid grid-cols-3 gap-1 rounded-lg bg-stone-800 p-1">
          {STATUSES.map((status) => (
            <label
              key={status}
              className="cursor-pointer rounded-md px-2 py-1.5 text-center text-sm text-stone-300 has-checked:bg-stone-950 has-checked:font-semibold has-checked:text-stone-50 has-focus-visible:outline-2 has-focus-visible:outline-emerald-300"
            >
              <input
                type="radio"
                name="parts_status"
                className="sr-only"
                checked={order.parts_status === status}
                onChange={() => save({ parts_status: status })}
              />
              {PARTS_LABELS[status].replace('Parts ', '')}
            </label>
          ))}
        </div>
      </fieldset>

      <fieldset aria-busy={busy}>
        <legend className="text-sm font-medium text-stone-200">Checklist</legend>
        {order.parts_checklist.length === 0 ? (
          <p className="mt-1 text-sm text-stone-400">No parts listed for this build.</p>
        ) : (
          <ul className="mt-2 flex flex-col gap-1">
            {order.parts_checklist.map((item, index) => (
              <li key={`${item.label}-${index}`} data-reveal>
                <label className="flex cursor-pointer items-center gap-2 text-sm text-stone-200">
                  <input
                    type="checkbox"
                    checked={item.received}
                    className="size-4 accent-emerald-400"
                    onChange={() =>
                      save({
                        parts_checklist: order.parts_checklist.map((it, i) =>
                          i === index ? { ...it, received: !it.received } : it,
                        ),
                      })
                    }
                  />
                  <span className={item.received ? 'text-stone-400 line-through' : ''}>{item.label}</span>
                </label>
              </li>
            ))}
          </ul>
        )}
      </fieldset>
    </div>
  )
}
