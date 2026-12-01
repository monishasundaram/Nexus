import { Component, type ErrorInfo, type ReactNode } from 'react'

interface Props {
  children: ReactNode
}

interface State {
  failed: boolean
}

/** Shows a message instead of a blank screen when one page crashes. The navigation around it keeps working. */
export default class ErrorBoundary extends Component<Props, State> {
  state: State = { failed: false }

  static getDerivedStateFromError(): State {
    return { failed: true }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('Page crashed:', error, info.componentStack)
  }

  render() {
    if (!this.state.failed) return this.props.children
    return (
      <div role="alert" className="rounded-xl border border-danger/40 bg-danger/10 p-6 text-sm text-red-200">
        <p className="font-medium">Something went wrong on this page.</p>
        <p className="mt-1 text-red-200/80">Your saved data is not affected. Use the menu to go to another page, or reload this one.</p>
        <button className="mt-3 rounded-md border border-white/20 px-3 py-1.5 text-slate-100 hover:bg-white/10"
          onClick={() => window.location.reload()}>Reload the page</button>
      </div>
    )
  }
}
