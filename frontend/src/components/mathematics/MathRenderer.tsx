import katex from 'katex'
import * as React from 'react'

export function MathFormula({
  latex,
  display = false,
  className = '',
}: {
  latex: string
  display?: boolean
  className?: string
}) {
  const html = React.useMemo(() => {
    try {
      return katex.renderToString(latex, {
        displayMode: display,
        throwOnError: false,
        strict: false,
      })
    } catch {
      return latex
    }
  }, [latex, display])

  return (
    <span
      className={className}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  )
}

/**
 * Lightweight editorial renderer supporting inline/block KaTeX ($...$ / $$...$$),
 * fenced code blocks (```), and bold emphasis without pulling unverified HTML.
 */
export function RichAcademicText({ content }: { content: string }) {
  const blocks = React.useMemo(() => content.split(/(```[\s\S]*?```|\$\$[\s\S]*?\$\$)/g), [content])

  return (
    <div className="space-y-3 text-sm leading-relaxed text-[var(--lv-ink)]">
      {blocks.map((block, index) => {
        if (!block) return null
        if (block.startsWith('```') && block.endsWith('```')) {
          const lines = block.slice(3, -3).split('\n')
          const lang = lines[0]?.trim() || 'code'
          const codeBody = lines.slice(1).join('\n')
          return (
            <pre
              key={index}
              className="rounded-xl p-4 overflow-x-auto bg-[#0b1220] text-slate-100 text-xs font-mono-code border border-white/10"
            >
              <div className="text-[10px] uppercase tracking-wider text-slate-400 mb-2">{lang}</div>
              <code>{codeBody || block.slice(3, -3)}</code>
            </pre>
          )
        }
        if (block.startsWith('$$') && block.endsWith('$$')) {
          return (
            <div key={index} className="py-2 px-3 rounded-xl bg-[var(--lv-surface-muted)] overflow-x-auto text-center">
              <MathFormula latex={block.slice(2, -2).trim()} display />
            </div>
          )
        }

        const segments = block.split(/(\$[^$\n]+\$|\*\*[^*]+\*\*)/g)
        return (
          <p key={index} className="whitespace-pre-wrap">
            {segments.map((seg, i) => {
              if (seg.startsWith('$') && seg.endsWith('$') && seg.length > 2) {
                return <MathFormula key={i} latex={seg.slice(1, -1)} />
              }
              if (seg.startsWith('**') && seg.endsWith('**') && seg.length > 4) {
                return (
                  <strong key={i} className="font-semibold text-[var(--lv-ink)]">
                    {seg.slice(2, -2)}
                  </strong>
                )
              }
              return <React.Fragment key={i}>{seg}</React.Fragment>
            })}
          </p>
        )
      })}
    </div>
  )
}
