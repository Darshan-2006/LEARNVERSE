import {
  Atom,
  BookOpen,
  ChevronLeft,
  ChevronRight,
  Compass,
  FileCheck2,
  Film,
  Home,
  LogIn,
  LogOut,
  Menu,
  MessageSquare,
  Moon,
  Search,
  Settings,
  Sun,
  X,
} from 'lucide-react'
import * as React from 'react'
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import { CommandPalette } from '@/components/navigation/CommandPalette'
import { Button, LinkButton } from '@/components/ui/primitives'
import { cn } from '@/utils/cn'
import { authApi } from '@/services/learnverseApi'
import { useAppStore } from '@/stores/appStore'

const NAV_ITEMS = [
  { label: 'Home', to: '/', icon: Home, end: true },
  { label: 'AI Tutor', to: '/tutor', icon: MessageSquare },
  { label: 'Video Studio', to: '/video-studio', icon: Film },
  { label: 'Interactive Lab', to: '/lab', icon: Atom },
  { label: 'Practice', to: '/practice', icon: FileCheck2 },
  { label: 'My Library', to: '/library', icon: BookOpen },
  { label: 'Knowledge Space', to: '/knowledge', icon: Compass },
  { label: 'Settings', to: '/settings', icon: Settings },
]

export function AppLayout() {
  const {
    theme,
    setTheme,
    sidebarCollapsed,
    toggleSidebar,
    setCommandPaletteOpen,
    user,
    refreshToken,
    clearAuth,
  } = useAppStore()
  const [mobileMenuOpen, setMobileMenuOpen] = React.useState(false)
  const navigate = useNavigate()

  const handleLogout = async () => {
    if (refreshToken) {
      await authApi.logout(refreshToken).catch(() => undefined)
    }
    clearAuth()
    navigate('/auth')
  }

  const nextTheme = theme === 'dark' ? 'light' : 'dark'

  return (
    <div className="min-h-screen flex bg-[var(--lv-bg)] text-[var(--lv-ink)]">
      <CommandPalette />

      {/* Desktop Navigation Rail */}
      <aside
        className={cn(
          'hidden lg:flex flex-col shrink-0 border-r border-[var(--lv-border)] bg-[var(--lv-surface)] transition-[width] duration-200 sticky top-0 h-screen',
          sidebarCollapsed ? 'w-[72px]' : 'w-[244px]',
        )}
      >
        <div className="h-16 px-4 flex items-center justify-between border-b border-[var(--lv-border)]">
          <Link to="/" className="flex items-center gap-2.5 min-w-0">
            <div className="w-8 h-8 rounded-xl bg-[var(--lv-accent)] text-white flex items-center justify-center font-display font-semibold text-sm shrink-0">
              L
            </div>
            {!sidebarCollapsed && (
              <span className="font-display font-semibold tracking-tight text-base truncate">
                LEARNVERSE
              </span>
            )}
          </Link>
          <button
            type="button"
            onClick={toggleSidebar}
            className="p-1.5 rounded-lg text-[var(--lv-ink-subtle)] hover:text-[var(--lv-ink)] hover:bg-[var(--lv-surface-muted)] cursor-pointer"
            aria-label={sidebarCollapsed ? 'Expand navigation' : 'Collapse navigation'}
          >
            {sidebarCollapsed ? (
              <ChevronRight className="w-4 h-4" />
            ) : (
              <ChevronLeft className="w-4 h-4" />
            )}
          </button>
        </div>

        <nav className="flex-1 p-3 space-y-1 overflow-y-auto" aria-label="Main navigation">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                cn(
                  'flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-[var(--lv-accent-soft)] text-[var(--lv-accent)]'
                    : 'text-[var(--lv-ink-muted)] hover:text-[var(--lv-ink)] hover:bg-[var(--lv-surface-muted)]',
                )
              }
            >
              <item.icon className="w-4 h-4 shrink-0" />
              {!sidebarCollapsed && <span className="truncate">{item.label}</span>}
            </NavLink>
          ))}
        </nav>

        <div className="p-3 border-t border-[var(--lv-border)] space-y-2">
          {user ? (
            <div className="flex items-center justify-between gap-2 px-2 py-1.5 rounded-xl bg-[var(--lv-surface-muted)]">
              {!sidebarCollapsed && (
                <div className="min-w-0">
                  <p className="text-xs font-semibold truncate">{user.full_name}</p>
                  <p className="text-[11px] text-[var(--lv-ink-subtle)] truncate">{user.email}</p>
                </div>
              )}
              <button
                type="button"
                onClick={handleLogout}
                className="p-1.5 rounded-lg text-[var(--lv-ink-subtle)] hover:text-[var(--lv-danger)] cursor-pointer shrink-0"
                title="Sign out"
                aria-label="Sign out"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <LinkButton to="/auth" variant="secondary" size="sm" className="w-full justify-center">
              <LogIn className="w-4 h-4" />
              {!sidebarCollapsed && <span>Sign in</span>}
            </LinkButton>
          )}
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-40 lg:hidden bg-black/40 backdrop-blur-xs"
          onClick={() => setMobileMenuOpen(false)}
        >
          <aside
            className="w-72 h-full bg-[var(--lv-surface)] border-r border-[var(--lv-border)] p-4 flex flex-col"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between pb-4 border-b border-[var(--lv-border)]">
              <span className="font-display font-semibold text-base">LEARNVERSE</span>
              <button
                type="button"
                onClick={() => setMobileMenuOpen(false)}
                className="p-1.5 rounded-lg text-[var(--lv-ink-muted)]"
                aria-label="Close navigation menu"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <nav className="flex-1 py-4 space-y-1">
              {NAV_ITEMS.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  onClick={() => setMobileMenuOpen(false)}
                  className={({ isActive }) =>
                    cn(
                      'flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium',
                      isActive
                        ? 'bg-[var(--lv-accent-soft)] text-[var(--lv-accent)]'
                        : 'text-[var(--lv-ink-muted)] hover:bg-[var(--lv-surface-muted)]',
                    )
                  }
                >
                  <item.icon className="w-4 h-4" />
                  <span>{item.label}</span>
                </NavLink>
              ))}
            </nav>
            <div className="pt-3 border-t border-[var(--lv-border)]">
              {user ? (
                <Button variant="outline" className="w-full" onClick={handleLogout}>
                  <LogOut className="w-4 h-4" />
                  Sign out ({user.full_name})
                </Button>
              ) : (
                <LinkButton
                  to="/auth"
                  className="w-full"
                  onClick={() => setMobileMenuOpen(false)}
                >
                  <LogIn className="w-4 h-4" />
                  Sign in / Register
                </LinkButton>
              )}
            </div>
          </aside>
        </div>
      )}

      {/* Main Content Column */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="h-16 px-4 sm:px-8 border-b border-[var(--lv-border)] bg-[var(--lv-surface-glass)] backdrop-blur-md sticky top-0 z-30 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden p-2 rounded-xl border border-[var(--lv-border)] text-[var(--lv-ink)]"
              aria-label="Open navigation menu"
            >
              <Menu className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={() => setCommandPaletteOpen(true)}
              className="flex items-center gap-2.5 px-3 py-1.5 rounded-xl border border-[var(--lv-border)] bg-[var(--lv-surface)] text-xs text-[var(--lv-ink-subtle)] hover:border-[var(--lv-border-strong)] transition-colors cursor-pointer"
            >
              <Search className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Search workspaces & tools</span>
              <span className="sm:hidden">Search</span>
              <kbd className="hidden md:inline px-1.5 py-0.5 rounded bg-[var(--lv-surface-muted)] text-[10px] font-mono-code">
                Ctrl K
              </kbd>
            </button>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setTheme(nextTheme)}
              className="p-2 rounded-xl border border-[var(--lv-border)] bg-[var(--lv-surface)] text-[var(--lv-ink-muted)] hover:text-[var(--lv-ink)] transition-colors cursor-pointer"
              aria-label={`Switch to ${nextTheme} theme`}
              title={`Switch to ${nextTheme} theme`}
            >
              {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
            {!user && (
              <LinkButton to="/auth" size="sm" variant="primary">
                Sign in
              </LinkButton>
            )}
          </div>
        </header>

        <main className="flex-1 w-full max-w-[1280px] mx-auto px-4 sm:px-8 py-8">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
