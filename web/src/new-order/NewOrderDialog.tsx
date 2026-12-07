import { type ReactNode, useEffect, useId, useRef, useState } from 'react'

import { ApiError, errorMessage } from '../api/client'
import { useCreateOrder, useVinLookup } from '../api/queries'
import type { PartsStatus, Specialty, VinDecode } from '../api/types'
import { PARTS_LABELS, SPECIALTY_LABELS } from '../board/format'
import { StatusIcon } from '../board/StatusIcon'
import { BUTTON, BUTTON_QUIET } from '../drawer/styles'
import { useToast } from '../toast/context'
import { modalMotion } from '../ui/modalMotion'
import { useModalDialog } from '../ui/useModalDialog'
import { cleanVin, parseChecklist, topField, VIN_PATTERN } from './fields'

const INPUT =
  'mt-1 block w-full rounded-lg border border-stone-700 bg-stone-950 px-3 py-2 text-sm text-stone-100 placeholder:text-stone-400 aria-invalid:border-rose-400 focus-visible:outline-2 focus-visible:outline-emerald-300'

type FieldName =
  | 'vin'
  | 'vehicle_title'
  | 'customer_name'
  | 'upfit_package'
  | 'specialty_required'
  | 'est_hours'
  | 'parts_status'
  | 'parts_checklist'

type Form = {
  vin: string
  vehicle_title: string
  customer_name: string
  upfit_package: string
  specialty_required: Specialty
  est_hours: string
  parts_status: PartsStatus
  parts_checklist: string
}

const EMPTY: Form = {
  vin: '',
  vehicle_title: '',
  customer_name: '',
  upfit_package: '',
  specialty_required: 'general',
  est_hours: '',
  parts_status: 'ordered',
  parts_checklist: '',
}

type FieldProps = {
  name: FieldName
  label: string
  hint?: string
  error?: string
  children: (props: { id: string; 'aria-describedby'?: string; 'aria-invalid'?: true }) => ReactNode
}

/** Label, input, hint and error wired together for screen readers. */
function Field({ name, label, hint, error, children }: FieldProps) {
  const id = `new-order-${name}`
  const described = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(' ')
  return (
    <div>
      <label htmlFor={id} className="text-sm font-medium text-stone-200">
        {label}
      </label>
      {children({ id, 'aria-describedby': described || undefined, 'aria-invalid': error ? true : undefined })}
      {hint && (
        <p id={`${id}-hint`} className="mt-1 text-xs text-stone-400">
          {hint}
        </p>
      )}
      {error && (
        <p id={`${id}-error`} className="mt-1 flex items-center gap-1.5 text-sm text-rose-300">
          <StatusIcon tone="bad" />
          {error}
        </p>
      )}
    </div>
  )
}

export function NewOrderDialog({ onClose }: { onClose: () => void }) {
  // Backdrop clicks don't close this one: losing a half-typed order hurts.
  const { dialogProps, close } = useModalDialog(onClose, { closeOnBackdrop: false, motion: modalMotion })
  const notify = useToast()
  const create = useCreateOrder()
  const lookup = useVinLookup()
  const titleId = useId()
  const formRef = useRef<HTMLFormElement>(null)

  const [form, setForm] = useState<Form>(EMPTY)
  const [errors, setErrors] = useState<Partial<Record<FieldName, string>>>({})
  const [found, setFound] = useState<VinDecode | null>(null)
  // Bumped when a submit fails, so focus moves to the first bad field then,
  // and only then. Clearing one error as the user types must not move focus.
  const [focusRequest, setFocusRequest] = useState(0)

  const set = <K extends keyof Form>(key: K, value: Form[K]) => {
    setForm((f) => ({ ...f, [key]: value }))
    setErrors((e) => ({ ...e, [key]: undefined }))
  }

  // After a failed submit, move focus to the first field with an error.
  useEffect(() => {
    if (focusRequest === 0) return
    formRef.current?.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus()
  }, [focusRequest])

  function lookUp(vin: string) {
    setFound(null)
    lookup.mutate(vin, {
      onSuccess: (decoded) => {
        setFound(decoded)
        setForm((f) => ({ ...f, vehicle_title: decoded.vehicle_title }))
        setErrors((e) => ({ ...e, vin: undefined, vehicle_title: undefined }))
      },
      // A failed lookup isn't blocking: the message says to type it in.
      onError: (error) => setErrors((e) => ({ ...e, vin: errorMessage(error) })),
    })
  }

  function onVinChange(value: string) {
    set('vin', value)
    setFound(null)
    // Look it up as soon as a complete, valid VIN is typed or pasted.
    const vin = cleanVin(value)
    if (VIN_PATTERN.test(vin) && vin !== found?.vin) lookUp(vin)
  }

  function submit() {
    // Catch the obvious gaps here, all at once. The API still checks everything.
    const missing: Partial<Record<FieldName, string>> = {}
    if (!form.vehicle_title.trim()) missing.vehicle_title = 'Enter the vehicle.'
    if (!form.customer_name.trim()) missing.customer_name = 'Enter the customer.'
    if (!form.upfit_package.trim()) missing.upfit_package = 'Describe the upfit package.'
    if (form.est_hours.trim() === '') missing.est_hours = 'Enter the quoted hours.'
    if (Object.keys(missing).length > 0) {
      setErrors(missing)
      setFocusRequest((n) => n + 1)
      return
    }
    if (create.isPending) return

    const vin = cleanVin(form.vin)
    create.mutate(
      {
        vin: vin || null,
        vehicle_title: form.vehicle_title,
        customer_name: form.customer_name,
        upfit_package: form.upfit_package,
        specialty_required: form.specialty_required,
        est_hours: Number(form.est_hours),
        parts_status: form.parts_status,
        parts_checklist: parseChecklist(form.parts_checklist, form.parts_status === 'on_shelf'),
      },
      {
        onSuccess: (order) => {
          notify(`${order.ro_number} created at intake.`)
          close()
        },
        onError: (error) => {
          const field = error instanceof ApiError ? topField(error.body.field) : undefined
          if (field && field in EMPTY) {
            setErrors({ [field]: errorMessage(error) })
            setFocusRequest((n) => n + 1)
          } else notify(errorMessage(error), 'error')
        },
      },
    )
  }

  return (
    <dialog
      {...dialogProps}
      aria-labelledby={titleId}
      className="m-auto w-full max-w-lg rounded-xl bg-stone-900 p-0 text-stone-100 backdrop:bg-stone-950/70"
    >
      <form
        ref={formRef}
        noValidate
        onSubmit={(e) => {
          e.preventDefault()
          submit()
        }}
        className="flex flex-col gap-4 p-5"
      >
        <header className="flex items-start justify-between gap-3">
          <div>
            <h2 id={titleId} className="text-xl font-bold">
              New build order
            </h2>
            <p className="text-sm text-stone-400">It starts at intake and gets the next RO number.</p>
          </div>
          <button type="button" onClick={close} className={BUTTON_QUIET}>
            Cancel
          </button>
        </header>

        <Field
          name="vin"
          label="VIN (optional)"
          hint="Enter all 17 characters to fill in the vehicle automatically."
          error={errors.vin}
        >
          {(props) => (
            <div className="flex gap-2">
              <input
                {...props}
                value={form.vin}
                onChange={(e) => onVinChange(e.target.value)}
                maxLength={17}
                autoComplete="off"
                spellCheck={false}
                className={`${INPUT} font-mono uppercase`}
              />
              <button
                type="button"
                className={`mt-1 shrink-0 ${BUTTON_QUIET}`}
                disabled={!VIN_PATTERN.test(cleanVin(form.vin))}
                aria-disabled={lookup.isPending || undefined}
                onClick={() => {
                  if (!lookup.isPending) lookUp(cleanVin(form.vin))
                }}
              >
                {lookup.isPending ? 'Looking up…' : 'Look up'}
              </button>
            </div>
          )}
        </Field>
        {/* Always in the page, even when empty: screen readers only announce
            changes to a live region that already exists. When empty it has no
            height, and the negative margin cancels the form's gap. */}
        <p role="status" className="-mt-2 text-sm text-stone-300 empty:-mt-4">
          {found && (
            <span className="flex items-center gap-1.5">
              <StatusIcon tone="good" />
              Found: {found.vehicle_title}
              {found.body_class ? ` · ${found.body_class}` : ''}
            </span>
          )}
        </p>

        <Field name="vehicle_title" label="Vehicle" error={errors.vehicle_title}>
          {(props) => (
            <input
              {...props}
              required
              maxLength={120}
              placeholder="Year, make and model"
              value={form.vehicle_title}
              onChange={(e) => set('vehicle_title', e.target.value)}
              className={INPUT}
            />
          )}
        </Field>
        <Field name="customer_name" label="Customer" error={errors.customer_name}>
          {(props) => (
            <input
              {...props}
              required
              maxLength={120}
              value={form.customer_name}
              onChange={(e) => set('customer_name', e.target.value)}
              className={INPUT}
            />
          )}
        </Field>
        <Field name="upfit_package" label="Upfit package" error={errors.upfit_package}>
          {(props) => (
            <input
              {...props}
              required
              maxLength={120}
              placeholder="What the shop is building"
              value={form.upfit_package}
              onChange={(e) => set('upfit_package', e.target.value)}
              className={INPUT}
            />
          )}
        </Field>

        <div className="grid gap-4 sm:grid-cols-3">
          <Field name="specialty_required" label="Specialty" error={errors.specialty_required}>
            {(props) => (
              <select
                {...props}
                value={form.specialty_required}
                onChange={(e) => set('specialty_required', e.target.value as Specialty)}
                className={INPUT}
              >
                {Object.entries(SPECIALTY_LABELS).map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            )}
          </Field>
          <Field name="est_hours" label="Quoted hours" error={errors.est_hours}>
            {(props) => (
              <input
                {...props}
                required
                type="number"
                inputMode="decimal"
                min={0}
                max={500}
                step={0.5}
                value={form.est_hours}
                onChange={(e) => set('est_hours', e.target.value)}
                className={INPUT}
              />
            )}
          </Field>
          <Field name="parts_status" label="Parts" error={errors.parts_status}>
            {(props) => (
              <select
                {...props}
                value={form.parts_status}
                onChange={(e) => set('parts_status', e.target.value as PartsStatus)}
                className={INPUT}
              >
                {Object.entries(PARTS_LABELS).map(([value, label]) => (
                  <option key={value} value={value}>
                    {label.replace('Parts ', '')}
                  </option>
                ))}
              </select>
            )}
          </Field>
        </div>

        <Field
          name="parts_checklist"
          label="Parts checklist (optional)"
          hint="One part per line."
          error={errors.parts_checklist}
        >
          {(props) => (
            <textarea
              {...props}
              rows={3}
              value={form.parts_checklist}
              onChange={(e) => set('parts_checklist', e.target.value)}
              className={INPUT}
            />
          )}
        </Field>

        <div className="flex justify-end gap-2 border-t border-stone-800 pt-4">
          <button type="submit" className={BUTTON} aria-disabled={create.isPending || undefined}>
            {create.isPending ? 'Creating…' : 'Create build order'}
          </button>
        </div>
      </form>
    </dialog>
  )
}
