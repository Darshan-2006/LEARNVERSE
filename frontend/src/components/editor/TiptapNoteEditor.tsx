import { EditorContent, useEditor } from '@tiptap/react'
import StarterKit from '@tiptap/starter-kit'
import { Bold, Code, Heading2, Italic, List } from 'lucide-react'
import { cn } from '@/utils/cn'

export function TiptapNoteEditor({
  initialContent,
  onChange,
}: {
  initialContent?: string
  onChange: (text: string) => void
}) {
  const editor = useEditor({
    extensions: [StarterKit],
    content: initialContent || '<p>Write structured study notes, proofs, or derivations here...</p>',
    onUpdate: ({ editor: current }) => {
      onChange(current.getText())
    },
  })

  if (!editor) return null

  const buttons = [
    {
      label: 'Heading',
      icon: Heading2,
      active: editor.isActive('heading', { level: 2 }),
      action: () => editor.chain().focus().toggleHeading({ level: 2 }).run(),
    },
    {
      label: 'Bold',
      icon: Bold,
      active: editor.isActive('bold'),
      action: () => editor.chain().focus().toggleBold().run(),
    },
    {
      label: 'Italic',
      icon: Italic,
      active: editor.isActive('italic'),
      action: () => editor.chain().focus().toggleItalic().run(),
    },
    {
      label: 'Code',
      icon: Code,
      active: editor.isActive('code'),
      action: () => editor.chain().focus().toggleCode().run(),
    },
    {
      label: 'Bullet list',
      icon: List,
      active: editor.isActive('bulletList'),
      action: () => editor.chain().focus().toggleBulletList().run(),
    },
  ]

  return (
    <div className="rounded-xl border border-[var(--lv-border-strong)] bg-[var(--lv-surface)] overflow-hidden">
      <div className="flex items-center gap-1 px-2.5 py-1.5 border-b border-[var(--lv-border)] bg-[var(--lv-surface-muted)]">
        {buttons.map((btn) => (
          <button
            key={btn.label}
            type="button"
            title={btn.label}
            aria-label={btn.label}
            onClick={btn.action}
            className={cn(
              'p-1.5 rounded-lg text-xs transition-colors cursor-pointer',
              btn.active
                ? 'bg-[var(--lv-accent-soft)] text-[var(--lv-accent)]'
                : 'text-[var(--lv-ink-muted)] hover:text-[var(--lv-ink)]',
            )}
          >
            <btn.icon className="w-3.5 h-3.5" />
          </button>
        ))}
      </div>
      <EditorContent
        editor={editor}
        className="prose prose-sm max-w-none px-3.5 py-3 min-h-[110px] text-sm text-[var(--lv-ink)] focus:outline-none [&_.ProseMirror]:outline-none [&_.ProseMirror]:min-h-[84px]"
      />
    </div>
  )
}
