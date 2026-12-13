import * as React from 'react'
import { useNavigate } from 'react-router-dom'
import { Button, Input, Surface } from '@/components/ui/primitives'
import { ApiError } from '@/services/apiClient'
import { authApi } from '@/services/learnverseApi'
import { useAppStore } from '@/stores/appStore'

export function AuthPage() {
  const [mode, setMode] = React.useState<'login' | 'register'>('login')
  const [email, setEmail] = React.useState('')
  const [fullName, setFullName] = React.useState('')
  const [password, setPassword] = React.useState('')
  const [error, setError] = React.useState<string | null>(null)
  const [loading, setLoading] = React.useState(false)
  const setAuth = useAppStore((s) => s.setAuth)
  const navigate = useNavigate()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const response =
        mode === 'login'
          ? await authApi.login({ email, password })
          : await authApi.register({ email, full_name: fullName, password })
      const { user, tokens } = response.data
      setAuth(user, tokens.access_token, tokens.refresh_token)
      navigate('/')
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to authenticate.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-md mx-auto py-8">
      <Surface className="p-8 space-y-6">
        <div className="space-y-2">
          <p className="text-xs font-medium uppercase tracking-widest text-[var(--lv-accent)]">
            LEARNVERSE Identity
          </p>
          <h1 className="font-display text-2xl font-semibold">
            {mode === 'login' ? 'Sign in to your workspace' : 'Create your learner account'}
          </h1>
          <p className="text-sm text-[var(--lv-ink-muted)]">
            Your conversations, documents, lesson blueprints, and mastery records are scoped securely
            to your account.
          </p>
        </div>

        <div className="grid grid-cols-2 gap-1 p-1 rounded-xl bg-[var(--lv-surface-muted)]">
          <button
            type="button"
            onClick={() => setMode('login')}
            className={`py-2 text-xs font-medium rounded-lg transition-colors cursor-pointer ${
              mode === 'login'
                ? 'bg-[var(--lv-surface)] text-[var(--lv-ink)] shadow-xs'
                : 'text-[var(--lv-ink-muted)]'
            }`}
          >
            Sign in
          </button>
          <button
            type="button"
            onClick={() => setMode('register')}
            className={`py-2 text-xs font-medium rounded-lg transition-colors cursor-pointer ${
              mode === 'register'
                ? 'bg-[var(--lv-surface)] text-[var(--lv-ink)] shadow-xs'
                : 'text-[var(--lv-ink-muted)]'
            }`}
          >
            Create account
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === 'register' && (
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-[var(--lv-ink-muted)]">Full name</label>
              <Input
                required
                minLength={2}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Ada Lovelace"
              />
            </div>
          )}
          <div className="space-y-1.5">
            <label className="text-xs font-medium text-[var(--lv-ink-muted)]">Email</label>
            <Input
              required
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="learner@university.edu"
            />
          </div>
          <div className="space-y-1.5">
            <label className="text-xs font-medium text-[var(--lv-ink-muted)]">Password</label>
            <Input
              required
              minLength={8}
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 8 characters"
            />
          </div>

          {error && (
            <p className="text-xs text-[var(--lv-danger)] bg-red-500/10 border border-red-500/20 rounded-xl px-3 py-2">
              {error}
            </p>
          )}

          <Button type="submit" className="w-full" disabled={loading}>
            {loading
              ? 'Authenticating...'
              : mode === 'login'
                ? 'Sign in'
                : 'Create account'}
          </Button>
        </form>
      </Surface>
    </div>
  )
}
