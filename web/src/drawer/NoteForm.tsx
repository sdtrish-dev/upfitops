import { useId, useRef, useState } from 'react'

import { errorMessage } from '../api/client'
import { useUpdateOrder } from '../api/queries'
import { useToast } from '../toast/context'
import { BUTTON_QUIET } from './styles'

export function NoteForm({ orderId }: { orderId: string }) {
  const notify = useToast()
  const update = useUpdateOrder(orderId)
  const [note, setNote] = useState('')
  const id = useId()
  const field = useRef<HTMLTextAreaElement>(null)

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault()
        if (update.isPending || note.trim() === '') return
        update.mutate(
          { note },
          {
            // Emptying the box disables Save, which would drop focus: move it
            // back to the box first, ready for another note.
            onSuccess: () => {
              field.current?.focus()
              setNote('')
            },
            onError: (error) => notify(errorMessage(error), 'error'),
          },
        )
      }}
    >
      <label htmlFor={id} className="text-sm font-medium text-stone-200">
        Add a note
      </label>
      <textarea
        ref={field}
        id={id}
        value={note}
        maxLength={500}
        rows={2}
        onChange={(e) => setNote(e.target.value)}
        className="mt-1 block w-full rounded-lg border border-stone-700 bg-stone-950 p-2 text-sm text-stone-100 focus-visible:outline-2 focus-visible:outline-emerald-300"
      />
      <button
        type="submit"
        className={`mt-2 ${BUTTON_QUIET}`}
        disabled={note.trim() === ''}
        aria-disabled={update.isPending || undefined}
      >
        Save note
      </button>
    </form>
  )
}
