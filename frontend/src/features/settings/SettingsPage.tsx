import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Check, KeyRound, Shield, Sliders, Trash2, User as UserIcon } from 'lucide-react'
import * as React from 'react'
import { Badge, Button, Input, LinkButton, Surface, Textarea } from '@/components/ui/primitives'
import { usersApi } from '@/services/learnverseApi'
import { type ThemeMode, useAppStore } from '@/stores/appStore'
import type { TutorMode } from '@/types/api'

export function SettingsPage() {
  const { user, setUser, theme, setTheme } = useAppStore()
  const queryClient = useQueryClient()

  const [fullName, setFullName] = React.useState(user?.full_name || '')
  const [bio, setBio] = React.useState(user?.bio || '')
  const [language, setLanguage] = React.useState(user?.preference?.language || 'en')
  const [tutorMode, setTutorMode] = React.useState<TutorMode>(
    user?.preference?.default_tutor_mode || 'tutor_me',
  )
  const [aiProvider, setAiProvider] = React.useState(
    user?.preference?.preferred_ai_provider || 'gemini',
  )
  const [aiModel, setAiModel] = React.useState(
    user?.preference?.preferred_ai_model || 'gemini/gemini-3.5-flash-lite',
  )
  const [reducedMotion, setReducedMotion] = React.useState(
    user?.preference?.reduced_motion || false,
  )
  const [telemetryOptIn, setTelemetryOptIn] = React.useState(
    user?.preference?.telemetry_opt_in || false,
  )
  const [dailyGoal, setDailyGoal] = React.useState(user?.preference?.daily_goal_minutes || 30)
  const [learningLevel, setLearningLevel] = React.useState(
    user?.preference?.learning_level || 'intermediate',
  )
  const [explanationStyle, setExplanationStyle] = React.useState(
    user?.preference?.explanation_style || 'balanced',
  )
  const [learningGoalsText, setLearningGoalsText] = React.useState(
    (user?.preference?.learning_goals ?? []).join(', '),
  )
  const [subjectInterestsText, setSubjectInterestsText] = React.useState(
    (user?.preference?.subject_interests ?? []).join(', '),
  )
  const [prefer3dVisuals, setPrefer3dVisuals] = React.useState(
    Boolean(user?.preference?.content_preferences?.prefer_3d_visuals ?? true),
  )
  const [preferCodeSandbox, setPreferCodeSandbox] = React.useState(
    Boolean(user?.preference?.content_preferences?.prefer_code_sandbox ?? true),
  )
  const [savedMessage, setSavedMessage] = React.useState<string | null>(null)
  const [saving, setSaving] = React.useState(false)

  // Provider credential form state (encrypted server-side; raw keys never returned)
  const [credProvider, setCredProvider] = React.useState('openai')
  const [credApiKey, setCredApiKey] = React.useState('')
  const [credBaseUrl, setCredBaseUrl] = React.useState('')
  const [credCustomModel, setCredCustomModel] = React.useState('')
  const [credFeedback, setCredFeedback] = React.useState<string | null>(null)

  const providersQuery = useQuery({
    queryKey: ['user-providers', user?.id],
    queryFn: () => usersApi.listProviders(),
    enabled: Boolean(user),
  })

  React.useEffect(() => {
    if (!user) return
    setFullName(user.full_name)
    setBio(user.bio || '')
    if (user.preference) {
      setLanguage(user.preference.language)
      setTutorMode(user.preference.default_tutor_mode)
      setAiProvider(user.preference.preferred_ai_provider)
      setAiModel(user.preference.preferred_ai_model)
      setReducedMotion(user.preference.reduced_motion)
      setTelemetryOptIn(user.preference.telemetry_opt_in)
      setDailyGoal(user.preference.daily_goal_minutes)
      if (user.preference.learning_level) setLearningLevel(user.preference.learning_level)
      if (user.preference.explanation_style) setExplanationStyle(user.preference.explanation_style)
      setLearningGoalsText((user.preference.learning_goals ?? []).join(', '))
      setSubjectInterestsText((user.preference.subject_interests ?? []).join(', '))
      setPrefer3dVisuals(Boolean(user.preference.content_preferences?.prefer_3d_visuals ?? true))
      setPreferCodeSandbox(
        Boolean(user.preference.content_preferences?.prefer_code_sandbox ?? true),
      )
    }
  }, [user])

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!user) return
    setSaving(true)
    setSavedMessage(null)
    try {
      const profileRes = await usersApi.updateProfile({ full_name: fullName, bio })
      const splitTags = (raw: string) =>
        raw
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean)
      const prefRes = await usersApi.updatePreferences({
        theme,
        language,
        default_tutor_mode: tutorMode,
        preferred_ai_provider: aiProvider,
        preferred_ai_model: aiModel,
        reduced_motion: reducedMotion,
        telemetry_opt_in: telemetryOptIn,
        daily_goal_minutes: dailyGoal,
        learning_level: learningLevel,
        explanation_style: explanationStyle,
        learning_goals: splitTags(learningGoalsText),
        subject_interests: splitTags(subjectInterestsText),
        content_preferences: {
          prefer_3d_visuals: prefer3dVisuals,
          prefer_code_sandbox: preferCodeSandbox,
        },
      })
      setUser({ ...profileRes.data, preference: prefRes.data })
      setSavedMessage('Profile and preferences saved to your account.')
      await queryClient.invalidateQueries({ queryKey: ['tutor-status'] })
    } finally {
      setSaving(false)
    }
  }

  const handleSaveCredential = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!user) return
    setCredFeedback(null)
    await usersApi.saveProviderCredential({
      provider: credProvider,
      api_key: credApiKey || undefined,
      base_url: credBaseUrl || undefined,
      custom_model: credCustomModel || undefined,
      is_active: true,
    })
    setCredApiKey('')
    setCredBaseUrl('')
    setCredCustomModel('')
    setCredFeedback(`Encrypted credential saved for ${credProvider}.`)
    await queryClient.invalidateQueries({ queryKey: ['user-providers'] })
    await queryClient.invalidateQueries({ queryKey: ['tutor-providers'] })
    await queryClient.invalidateQueries({ queryKey: ['tutor-status'] })
  }

  const providers = providersQuery.data?.data ?? []
  const selectedProviderObj = providers.find((p) => p.id === aiProvider)

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="font-display text-3xl font-semibold">Profile & Settings</h1>
        <p className="text-sm text-[var(--lv-ink-muted)]">
          Manage appearance, AI providers, encrypted credentials, privacy controls, and quotas.
        </p>
      </div>

      {/* Theme controls available even before login */}
      <Surface className="p-6 space-y-4">
        <div className="flex items-center gap-2 text-sm font-semibold">
          <Sliders className="w-4 h-4 text-[var(--lv-accent)]" />
          Workspace Appearance
        </div>
        <div className="flex flex-wrap gap-2">
          {(['light', 'dark', 'system'] as ThemeMode[]).map((mode) => (
            <Button
              key={mode}
              size="sm"
              variant={theme === mode ? 'primary' : 'secondary'}
              onClick={() => setTheme(mode)}
            >
              {mode.charAt(0).toUpperCase() + mode.slice(1)} theme
            </Button>
          ))}
        </div>
      </Surface>

      {!user ? (
        <Surface className="p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="space-y-1">
            <p className="text-sm font-semibold">Sign in to configure account preferences</p>
            <p className="text-xs text-[var(--lv-ink-muted)]">
              Profile details, AI model defaults, encrypted API keys, and usage quotas sync with
              your account.
            </p>
          </div>
          <LinkButton to="/auth" size="sm">
            Sign in / Register
          </LinkButton>
        </Surface>
      ) : (
        <>
          <form onSubmit={handleSave} className="space-y-6">
            <Surface className="p-6 space-y-4">
              <div className="flex items-center gap-2 text-sm font-semibold">
                <UserIcon className="w-4 h-4 text-[var(--lv-accent)]" />
                Learner Profile
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-[var(--lv-ink-muted)]">Full name</label>
                  <Input value={fullName} onChange={(e) => setFullName(e.target.value)} required />
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-[var(--lv-ink-muted)]">Email</label>
                  <Input value={user.email} disabled />
                </div>
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-[var(--lv-ink-muted)]">Bio / Focus</label>
                <Textarea
                  rows={2}
                  value={bio}
                  onChange={(e) => setBio(e.target.value)}
                  placeholder="Undergraduate studying physics and computational mathematics..."
                />
              </div>
            </Surface>

            <Surface className="p-6 space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-sm font-semibold">AI & Pedagogy Defaults</span>
                <Badge tone="cyan">LiteLLM + LangGraph</Badge>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-[var(--lv-ink-muted)]">
                    Default Tutor Mode
                  </label>
                  <select
                    value={tutorMode}
                    onChange={(e) => setTutorMode(e.target.value as TutorMode)}
                    className="w-full h-10 px-3 rounded-xl text-xs bg-[var(--lv-surface)] border border-[var(--lv-border-strong)]"
                  >
                    <option value="tutor_me">Tutor Me (Step-by-step)</option>
                    <option value="direct_answer">Direct Answer</option>
                    <option value="socratic">Socratic Mode</option>
                    <option value="exam_prep">Exam Preparation</option>
                    <option value="code_tutor">Code Tutor</option>
                    <option value="math_tutor">Math Tutor (SymPy)</option>
                    <option value="custom_instruction">Custom Instruction</option>
                  </select>
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-[var(--lv-ink-muted)]">Language</label>
                  <select
                    value={language}
                    onChange={(e) => setLanguage(e.target.value)}
                    className="w-full h-10 px-3 rounded-xl text-xs bg-[var(--lv-surface)] border border-[var(--lv-border-strong)]"
                  >
                    <option value="en">English</option>
                    <option value="es">Spanish</option>
                    <option value="fr">French</option>
                    <option value="de">German</option>
                  </select>
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-[var(--lv-ink-muted)]">
                    Preferred AI Provider
                  </label>
                  <select
                    value={aiProvider}
                    onChange={(e) => {
                      const next = e.target.value
                      setAiProvider(next)
                      const found = providers.find((p) => p.id === next)
                      if (found?.models[0]) setAiModel(found.models[0].model)
                    }}
                    className="w-full h-10 px-3 rounded-xl text-xs bg-[var(--lv-surface)] border border-[var(--lv-border-strong)]"
                  >
                    {providers.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.display_name} ({p.configured ? p.config_source : 'unconfigured'})
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-[var(--lv-ink-muted)]">
                    Preferred Model
                  </label>
                  {selectedProviderObj?.models.length ? (
                    <select
                      value={aiModel}
                      onChange={(e) => setAiModel(e.target.value)}
                      className="w-full h-10 px-3 rounded-xl text-xs bg-[var(--lv-surface)] border border-[var(--lv-border-strong)]"
                    >
                      {selectedProviderObj.models.map((m) => (
                        <option key={m.model} value={m.model}>
                          {m.display_name}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <Input value={aiModel} onChange={(e) => setAiModel(e.target.value)} />
                  )}
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-[var(--lv-ink-muted)]">
                    Daily study goal (minutes)
                  </label>
                  <Input
                    type="number"
                    min={5}
                    max={480}
                    value={dailyGoal}
                    onChange={(e) => setDailyGoal(Number(e.target.value) || 30)}
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-[var(--lv-ink-muted)]">
                    Learner Depth Level
                  </label>
                  <select
                    value={learningLevel}
                    onChange={(e) => setLearningLevel(e.target.value)}
                    className="w-full h-10 px-3 rounded-xl text-xs bg-[var(--lv-surface)] border border-[var(--lv-border-strong)]"
                  >
                    <option value="beginner">Beginner (intuitive basics first)</option>
                    <option value="foundation">Foundation (structured step-by-step)</option>
                    <option value="intermediate">Intermediate (balanced intuition & rigor)</option>
                    <option value="advanced">Advanced (first principles, derivations & depth)</option>
                  </select>
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-[var(--lv-ink-muted)]">
                    Preferred Explanation Style
                  </label>
                  <select
                    value={explanationStyle}
                    onChange={(e) => setExplanationStyle(e.target.value)}
                    className="w-full h-10 px-3 rounded-xl text-xs bg-[var(--lv-surface)] border border-[var(--lv-border-strong)]"
                  >
                    <option value="intuitive">Intuitive & Analogy-Driven</option>
                    <option value="balanced">Balanced (Theory + Examples)</option>
                    <option value="rigorous">Rigorous & Mathematical</option>
                    <option value="socratic">Socratic Guided Discovery</option>
                    <option value="code_first">Code-First & Executable</option>
                    <option value="visual_first">Visual & 3D Spatial First</option>
                  </select>
                </div>
                <div className="space-y-1.5 md:col-span-2">
                  <label className="text-xs font-medium text-[var(--lv-ink-muted)]">
                    Active Learning Goals (comma-separated)
                  </label>
                  <Input
                    value={learningGoalsText}
                    onChange={(e) => setLearningGoalsText(e.target.value)}
                    placeholder="e.g. Master Python internals, Understand astrophysics, Prepare for systems design"
                  />
                </div>
                <div className="space-y-1.5 md:col-span-2">
                  <label className="text-xs font-medium text-[var(--lv-ink-muted)]">
                    Subject Interests (comma-separated)
                  </label>
                  <Input
                    value={subjectInterestsText}
                    onChange={(e) => setSubjectInterestsText(e.target.value)}
                    placeholder="e.g. Physics, Aerospace, Computer Science, Applied Mathematics, Biology"
                  />
                </div>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2 border-t border-[var(--lv-border)]">
                <label className="flex items-center justify-between gap-3 text-xs cursor-pointer">
                  <span>Auto-prioritize 3D Lab & interactive models when helpful</span>
                  <input
                    type="checkbox"
                    checked={prefer3dVisuals}
                    onChange={(e) => setPrefer3dVisuals(e.target.checked)}
                    className="w-4 h-4 accent-[var(--lv-accent)]"
                  />
                </label>
                <label className="flex items-center justify-between gap-3 text-xs cursor-pointer">
                  <span>Include runnable Python examples for technical topics</span>
                  <input
                    type="checkbox"
                    checked={preferCodeSandbox}
                    onChange={(e) => setPreferCodeSandbox(e.target.checked)}
                    className="w-4 h-4 accent-[var(--lv-accent)]"
                  />
                </label>
              </div>
            </Surface>

            <Surface className="p-6 space-y-4">
              <div className="flex items-center gap-2 text-sm font-semibold">
                <Shield className="w-4 h-4 text-[var(--lv-accent)]" />
                Data, Privacy & Accessibility
              </div>
              <label className="flex items-center justify-between gap-4 text-xs cursor-pointer">
                <span>Prefer reduced motion across transitions</span>
                <input
                  type="checkbox"
                  checked={reducedMotion}
                  onChange={(e) => setReducedMotion(e.target.checked)}
                  className="w-4 h-4 accent-[var(--lv-accent)]"
                />
              </label>
              <label className="flex items-center justify-between gap-4 text-xs cursor-pointer">
                <span>Share anonymized learning telemetry to improve adaptive paths</span>
                <input
                  type="checkbox"
                  checked={telemetryOptIn}
                  onChange={(e) => setTelemetryOptIn(e.target.checked)}
                  className="w-4 h-4 accent-[var(--lv-accent)]"
                />
              </label>
            </Surface>

            {savedMessage && (
              <div className="flex items-center gap-2 text-xs text-[var(--lv-success)]">
                <Check className="w-4 h-4" />
                {savedMessage}
              </div>
            )}

            <div className="flex justify-end">
              <Button type="submit" disabled={saving}>
                {saving ? 'Saving...' : 'Save changes'}
              </Button>
            </div>
          </form>

          {/* Encrypted Per-User Provider Credentials */}
          <Surface className="p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-sm font-semibold">
                <KeyRound className="w-4 h-4 text-[var(--lv-accent)]" />
                Provider Credentials (Fernet-Encrypted)
              </div>
              <span className="text-[11px] text-[var(--lv-ink-subtle)]">
                Secrets are never returned to the browser
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              {providers.map((p) => (
                <div
                  key={p.id}
                  className="p-3 rounded-xl border border-[var(--lv-border)] flex items-center justify-between gap-2 text-xs"
                >
                  <div className="min-w-0">
                    <p className="font-semibold">{p.display_name}</p>
                    <p className="text-[11px] text-[var(--lv-ink-subtle)] truncate">
                      {p.configured
                        ? `Configured (${p.config_source}${p.key_hint ? ` · ${p.key_hint}` : ''})`
                        : 'Not configured'}
                    </p>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Badge tone={p.configured ? 'success' : 'neutral'}>
                      {p.configured ? 'Ready' : 'Missing'}
                    </Badge>
                    {p.config_source === 'user' && (
                      <button
                        type="button"
                        aria-label={`Remove ${p.id} credential`}
                        onClick={async () => {
                          await usersApi.deleteProviderCredential(p.id)
                          await queryClient.invalidateQueries({ queryKey: ['user-providers'] })
                          await queryClient.invalidateQueries({ queryKey: ['tutor-providers'] })
                          await queryClient.invalidateQueries({ queryKey: ['tutor-status'] })
                        }}
                        className="p-1 text-[var(--lv-ink-subtle)] hover:text-[var(--lv-danger)] cursor-pointer"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>

            <form onSubmit={handleSaveCredential} className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2">
              <select
                value={credProvider}
                onChange={(e) => setCredProvider(e.target.value)}
                aria-label="Credential provider"
                className="h-10 px-3 rounded-xl text-xs bg-[var(--lv-surface)] border border-[var(--lv-border-strong)]"
              >
                <option value="openai">OpenAI</option>
                <option value="anthropic">Anthropic Claude</option>
                <option value="gemini">Google Gemini</option>
                <option value="deepseek">DeepSeek</option>
                <option value="qwen">Qwen (DashScope)</option>
                <option value="openai_compatible">OpenAI-Compatible Endpoint</option>
                <option value="ollama">Ollama (Local)</option>
              </select>
              <Input
                type="password"
                value={credApiKey}
                onChange={(e) => setCredApiKey(e.target.value)}
                placeholder="API key (stored encrypted on server)"
              />
              <Input
                value={credBaseUrl}
                onChange={(e) => setCredBaseUrl(e.target.value)}
                placeholder="Optional Base URL (e.g. http://localhost:11434)"
              />
              <Input
                value={credCustomModel}
                onChange={(e) => setCredCustomModel(e.target.value)}
                placeholder="Optional default model ID"
              />
              <div className="sm:col-span-2 flex items-center justify-between">
                <span className="text-xs text-[var(--lv-success)]">{credFeedback}</span>
                <Button type="submit" size="sm" variant="secondary">
                  Save Encrypted Credential
                </Button>
              </div>
            </form>
          </Surface>

          {user.subscription && (
            <Surface muted className="p-6 flex flex-wrap items-center justify-between gap-4">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-semibold capitalize">
                    {user.subscription.plan_tier} Plan
                  </span>
                  <Badge tone="success">{user.subscription.status}</Badge>
                </div>
                <p className="text-xs text-[var(--lv-ink-muted)]">
                  AI credits: {user.subscription.credits_used} /{' '}
                  {user.subscription.monthly_ai_credits} · Storage quota:{' '}
                  {user.subscription.storage_quota_mb} MB
                </p>
              </div>
            </Surface>
          )}
        </>
      )}
    </div>
  )
}
