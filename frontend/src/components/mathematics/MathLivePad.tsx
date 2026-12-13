import * as React from 'react'
import { Input } from '@/components/ui/primitives'

/**
 * Wraps MathLive's interactive equation input when customElements are available,
 * falling back cleanly to a controlled LaTeX input in headless/test contexts.
 */
export function MathLivePad({
  value,
  onChange,
  placeholder = 'Insert LaTeX expression (e.g. \\nabla f(x, y))',
}: {
  value: string
  onChange: (latex: string) => void
  placeholder?: string
}) {
  const [ready, setReady] = React.useState(false)
  const fieldRef = React.useRef<HTMLElement | null>(null)

  React.useEffect(() => {
    let active = true
    import('mathlive')
      .then(() => {
        if (active && typeof customElements !== 'undefined') {
          setReady(true)
        }
      })
      .catch(() => {
        if (active) setReady(false)
      })
    return () => {
      active = false
    }
  }, [])

  React.useEffect(() => {
    const el = fieldRef.current as (HTMLElement & { value?: string }) | null
    if (!el || !ready) return
    if (el.value !== value) {
      el.value = value
    }
    const handleInput = () => {
      onChange(el.value || '')
    }
    el.addEventListener('input', handleInput)
    return () => el.removeEventListener('input', handleInput)
  }, [ready, value, onChange])

  if (!ready) {
    return (
      <Input
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        className="font-mono-code text-xs"
      />
    )
  }

  return (
    <div className="rounded-xl border border-[var(--lv-border-strong)] bg-[var(--lv-surface)] px-3 py-1.5">
      {/* @ts-expect-error math-field is registered by mathlive */}
      <math-field
        ref={fieldRef}
        style={{
          width: '100%',
          fontSize: '0.95rem',
          background: 'transparent',
          color: 'var(--lv-ink)',
          border: 'none',
          outline: 'none',
        }}
      >
        {value}
      {/* @ts-expect-error closing custom element */}
      </math-field>
    </div>
  )
}
