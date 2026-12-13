import * as React from 'react'
import { AlertTriangle, Info, RefreshCw } from 'lucide-react'
import { Button, Surface } from '@/components/ui/primitives'

interface ErrorBoundaryState {
  hasError: boolean
  message: string
}

export class ErrorBoundary extends React.Component<
  { children: React.ReactNode; fallbackTitle?: string },
  ErrorBoundaryState
> {
  constructor(props: { children: React.ReactNode; fallbackTitle?: string }) {
    super(props)
    this.state = { hasError: false, message: '' }
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, message: error.message || 'Unexpected workspace error.' }
  }

  render() {
    if (this.state.hasError) {
      return (
        <Surface className="p-8 max-w-xl mx-auto my-12 text-center space-y-4">
          <div className="w-11 h-11 rounded-2xl bg-amber-500/10 text-[var(--lv-warning)] flex items-center justify-center mx-auto">
            <AlertTriangle className="w-5 h-5" />
          </div>
          <h2 className="font-display text-xl font-semibold">
            {this.props.fallbackTitle || 'Workspace rendering interrupted'}
          </h2>
          <p className="text-sm text-[var(--lv-ink-muted)]">{this.state.message}</p>
          <Button onClick={() => this.setState({ hasError: false, message: '' })}>
            <RefreshCw className="w-4 h-4" />
            Retry view
          </Button>
        </Surface>
      )
    }
    return this.props.children
  }
}

export function PageLoader({ label = 'Loading workspace...' }: { label?: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-24 gap-3 text-[var(--lv-ink-subtle)]">
      <div className="w-7 h-7 rounded-full border-2 border-[var(--lv-border-strong)] border-t-[var(--lv-accent)] animate-spin" />
      <span className="text-xs tracking-wide uppercase font-medium">{label}</span>
    </div>
  )
}

export function HonestStatusBanner({
  title,
  description,
  stageLabel = 'Foundation Ready',
  action,
}: {
  title: string
  description: string
  stageLabel?: string
  action?: React.ReactNode
}) {
  return (
    <div className="rounded-2xl border border-[var(--lv-border-strong)] bg-[var(--lv-surface-muted)] px-5 py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div className="flex items-start gap-3.5">
        <div className="mt-0.5 w-8 h-8 rounded-xl bg-[var(--lv-accent-soft)] text-[var(--lv-accent)] flex items-center justify-center shrink-0">
          <Info className="w-4 h-4" />
        </div>
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-sm font-semibold text-[var(--lv-ink)]">{title}</span>
            <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-[var(--lv-surface)] border border-[var(--lv-border)] text-[var(--lv-ink-muted)]">
              {stageLabel}
            </span>
          </div>
          <p className="text-xs sm:text-sm text-[var(--lv-ink-muted)] leading-relaxed">
            {description}
          </p>
        </div>
      </div>
      {action ? <div className="shrink-0">{action}</div> : null}
    </div>
  )
}
