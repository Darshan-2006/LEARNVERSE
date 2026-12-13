import { Play, RotateCcw, ShieldAlert, Terminal } from 'lucide-react'
import * as React from 'react'
import { Badge, Button, Surface, Textarea } from '@/components/ui/primitives'
import { sandboxApi } from '@/services/learnverseApi'
import type { PythonSandboxResult } from '@/types/api'

interface CodeSandboxRunnerProps {
  initialCode: string
  title?: string
  value?: string
  onChange?: (nextCode: string) => void
  onExecuted?: (result: PythonSandboxResult) => void
  readOnlyStarter?: boolean
}

export function CodeSandboxRunner({
  initialCode,
  title = 'Interactive Python Sandbox',
  value,
  onChange,
  onExecuted,
}: CodeSandboxRunnerProps) {
  const [internalCode, setInternalCode] = React.useState(initialCode)
  const code = value !== undefined ? value : internalCode
  const [running, setRunning] = React.useState(false)
  const [result, setResult] = React.useState<PythonSandboxResult | null>(null)
  const [error, setError] = React.useState<string | null>(null)

  React.useEffect(() => {
    if (value === undefined) {
      setInternalCode(initialCode)
    }
  }, [initialCode, value])

  const updateCode = (next: string) => {
    if (value === undefined) setInternalCode(next)
    onChange?.(next)
  }

  const handleRun = async () => {
    setRunning(true)
    setError(null)
    try {
      const res = await sandboxApi.runPython(code)
      setResult(res.data)
      onExecuted?.(res.data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to run sandbox.')
    } finally {
      setRunning(false)
    }
  }

  return (
    <Surface className="space-y-3 border border-[var(--lv-border)] p-3.5" muted>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Terminal className="h-4 w-4 text-[var(--lv-accent)]" />
          <span className="text-xs font-semibold uppercase tracking-wider text-[var(--lv-ink-muted)]">
            {title}
          </span>
          <Badge tone="neutral">Isolated Subprocess</Badge>
        </div>
        <div className="flex items-center gap-2">
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={() => updateCode(initialCode)}
            title="Reset snippet"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reset
          </Button>
          <Button type="button" size="sm" onClick={() => void handleRun()} disabled={running}>
            <Play className="h-3.5 w-3.5" />
            {running ? 'Running…' : 'Run Python'}
          </Button>
        </div>
      </div>

      <Textarea
        value={code}
        onChange={(e) => updateCode(e.target.value)}
        rows={Math.min(12, Math.max(5, code.split('\n').length + 1))}
        className="font-mono text-xs leading-relaxed"
        spellCheck={false}
      />

      {error && <p className="text-xs text-[var(--status-error)]">{error}</p>}

      {result && (
        <div className="rounded-[12px] border border-[var(--border-subtle)] bg-[#0B1220] p-3 text-xs text-slate-100">
          <div className="mb-1.5 flex items-center justify-between text-[11px] text-slate-400">
            <span>
              {result.blocked_reason
                ? 'Blocked by AST Safety Policy'
                : result.timed_out
                  ? 'Timed Out'
                  : `Exit ${result.exit_code ?? '?'} · ${result.execution_ms} ms`}
            </span>
          </div>
          {result.blocked_reason && (
            <div className="flex items-start gap-2 text-amber-300">
              <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" />
              <span>{result.blocked_reason}</span>
            </div>
          )}
          {result.stdout && (
            <pre className="whitespace-pre-wrap font-mono text-emerald-300">{result.stdout}</pre>
          )}
          {result.stderr && (
            <pre className="mt-1 whitespace-pre-wrap font-mono text-rose-300">{result.stderr}</pre>
          )}
          {!result.blocked_reason && !result.stdout && !result.stderr && (
            <span className="italic text-slate-400">(No stdout produced)</span>
          )}
        </div>
      )}
    </Surface>
  )
}
