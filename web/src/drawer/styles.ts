const FOCUS = 'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-300'

// Busy buttons use aria-disabled (styled the same as disabled) instead of the
// disabled attribute: the browser drops focus from a control the moment it
// becomes disabled, so a keyboard or screen reader user who just pressed it
// would be thrown back to the top of the page. Their handlers ignore presses
// while busy instead.
const DISABLED =
  'disabled:cursor-not-allowed disabled:opacity-50 aria-disabled:cursor-not-allowed aria-disabled:opacity-50'

export const BUTTON = `rounded-lg bg-emerald-500 px-3 py-2 text-sm font-semibold text-stone-950 hover:bg-emerald-400 aria-disabled:hover:bg-emerald-500 ${DISABLED} ${FOCUS}`

export const BUTTON_QUIET = `rounded-lg border border-stone-600 px-3 py-2 text-sm font-medium text-stone-100 hover:bg-stone-800 aria-disabled:hover:bg-transparent ${DISABLED} ${FOCUS}`
