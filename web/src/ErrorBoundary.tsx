import { Component, type ErrorInfo, type ReactNode } from 'react'

type State = { error: Error | null }

/** Shows a way out instead of a blank page if something throws while rendering. */
export class ErrorBoundary extends Component<{ children: ReactNode }, State> {
  state: State = { error: null }

  static getDerivedStateFromError(error: Error): State {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('Board crashed:', error, info.componentStack)
  }

  render() {
    if (!this.state.error) return this.props.children
    return (
      <div role="alert" className="mx-auto mt-16 max-w-md rounded-xl border border-stone-800 bg-stone-900 p-6 text-stone-200">
        <p className="font-semibold text-stone-50">Something went wrong on the board.</p>
        <p className="mt-1 text-sm text-stone-400">{this.state.error.message}</p>
        <button
          type="button"
          onClick={() => window.location.reload()}
          className="mt-4 rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-stone-950 hover:bg-emerald-400 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-300"
        >
          Reload the board
        </button>
      </div>
    )
  }
}
