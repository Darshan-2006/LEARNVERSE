import {
  Atom,
  BookOpen,
  Compass,
  FileCheck2,
  Film,
  Home,
  MessageSquare,
  Search,
  Settings,
  X,
} from 'lucide-react'
import * as React from 'react'
import { useNavigate } from 'react-router-dom'
import { useAppStore } from '@/stores/appStore'

const COMMANDS = [
  { label: 'Home — Learning Space', path: '/', keywords: 'home overview start', icon: Home },
  { label: 'AI Tutor Workspace', path: '/tutor', keywords: 'tutor chat question math', icon: MessageSquare },
  { label: 'Video Lesson Studio', path: '/video-studio', keywords: 'video lesson blueprint', icon: Film },
  { label: 'Interactive 3D Laboratory', path: '/lab', keywords: '3d lab physics chemistry', icon: Atom },
  { label: 'Practice & Assessment', path: '/practice', keywords: 'quiz exam flashcards', icon: FileCheck2 },
  { label: 'My Learning Library', path: '/library', keywords: 'documents notes library', icon: BookOpen },
  { label: 'Knowledge Space', path: '/knowledge', keywords: 'graph map prerequisites', icon: Compass },
  { label: 'Profile & Settings', path: '/settings', keywords: 'settings theme account', icon: Settings },
]

export function CommandPalette() {
  const open = useAppStore((s) => s.commandPaletteOpen)
  const setOpen = useAppStore((s) => s.setCommandPaletteOpen)
  const [query, setQuery] = React.useState('')
  const navigate = useNavigate()

  React.useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setOpen(!open)
      } else if (e.key === 'Escape' && open) {
        setOpen(false)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [open, setOpen])

  if (!open) return null

  const normalized = query.trim().toLowerCase()
  const filtered = COMMANDS.filter(
    (item) =>
      !normalized ||
      item.label.toLowerCase().includes(normalized) ||
      item.keywords.includes(normalized),
  )

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center pt-[14vh] px-4 bg-black/45 backdrop-blur-xs"
      onClick={() => setOpen(false)}
      role="dialog"
      aria-modal="true"
      aria-label="Global navigation search"
    >
      <div
        className="w-full max-w-lg rounded-2xl lv-surface shadow-2xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-3 px-4 py-3 border-b border-[var(--lv-border)]">
          <Search className="w-4 h-4 text-[var(--lv-ink-subtle)]" />
          <input
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Jump to workspace, 3D lab, quiz, or settings..."
            className="w-full bg-transparent text-sm text-[var(--lv-ink)] placeholder:text-[var(--lv-ink-subtle)] focus:outline-none"
          />
          <button
            type="button"
            onClick={() => setOpen(false)}
            className="p-1 rounded-lg text-[var(--lv-ink-subtle)] hover:text-[var(--lv-ink)] cursor-pointer"
            aria-label="Close command palette"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="p-2 max-h-80 overflow-y-auto space-y-0.5">
          {filtered.length === 0 ? (
            <p className="text-xs text-[var(--lv-ink-subtle)] text-center py-8">
              No matching workspaces found.
            </p>
          ) : (
            filtered.map((item) => (
              <button
                key={item.path}
                type="button"
                onClick={() => {
                  navigate(item.path)
                  setOpen(false)
                  setQuery('')
                }}
                className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-left text-sm text-[var(--lv-ink)] hover:bg-[var(--lv-surface-muted)] transition-colors cursor-pointer"
              >
                <item.icon className="w-4 h-4 text-[var(--lv-accent)]" />
                <span>{item.label}</span>
              </button>
            ))
          )}
        </div>
      </div>
    </div>
  )
}
