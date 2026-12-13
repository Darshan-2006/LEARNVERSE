import { useQuery, useQueryClient } from '@tanstack/react-query'
import {
  ArrowRight,
  Bookmark,
  Box,
  Compass,
  FileText,
  Film,
  GraduationCap,
  HelpCircle,
  Loader2,
  MessageSquare,
  Network,
  Sparkles,
  Trash2,
} from 'lucide-react'
import * as React from 'react'
import { useNavigate } from 'react-router-dom'
import { CodeSandboxRunner } from '@/components/code/CodeSandboxRunner'
import { RichAcademicText } from '@/components/mathematics/MathRenderer'
import { Badge, Button, LinkButton, Surface, Textarea } from '@/components/ui/primitives'
import { analyticsApi, documentsApi, experienceApi, sessionsApi } from '@/services/learnverseApi'
import { useAppStore } from '@/stores/appStore'
import type { DynamicExperienceLaunchResult, LearningSession } from '@/types/api'

const MODULE_INTENTS = [
  { id: 'auto', label: 'Auto Detect', modules: [] as string[] },
  { id: 'tutor', label: 'Tutor & Explain', modules: ['tutor'] },
  { id: 'lab', label: '3D Model / Simulation', modules: ['lab'] },
  { id: 'practice', label: 'Practice & Code Sandbox', modules: ['practice'] },
  { id: 'knowledge', label: 'Concept Knowledge Map', modules: ['knowledge'] },
  { id: 'video', label: 'Video Storyboard', modules: ['video'] },
]

export function HomePage() {
  const user = useAppStore((s) => s.user)
  const activeSessionId = useAppStore((s) => s.activeSessionId)
  const setActiveSession = useAppStore((s) => s.setActiveSession)
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const [prompt, setPrompt] = React.useState('')
  const [selectedIntent, setSelectedIntent] = React.useState('auto')
  const [selectedDocIds, setSelectedDocIds] = React.useState<string[]>([])
  const [launching, setLaunching] = React.useState(false)
  const [launchResult, setLaunchResult] = React.useState<DynamicExperienceLaunchResult | null>(null)
  const [launchError, setLaunchError] = React.useState<string | null>(null)

  const sessionsQuery = useQuery({
    queryKey: ['learning-sessions', user?.id],
    queryFn: () => sessionsApi.list(),
    enabled: Boolean(user),
  })

  const docsQuery = useQuery({
    queryKey: ['home-docs', user?.id],
    queryFn: () => documentsApi.list(),
    enabled: Boolean(user),
  })

  const analyticsQuery = useQuery({
    queryKey: ['analytics-summary', user?.id],
    queryFn: () => analyticsApi.getSummary(),
    enabled: Boolean(user),
  })

  const sessions = sessionsQuery.data?.data ?? []
  const docs = docsQuery.data?.data ?? []
  const analytics = analyticsQuery.data?.data
  const learnerLevel = user?.preference?.learning_level || 'intermediate'

  const handleLaunch = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!prompt.trim() || launching) return
    setLaunching(true)
    setLaunchError(null)
    try {
      const chosen = MODULE_INTENTS.find((m) => m.id === selectedIntent)
      const preferredModules = chosen?.modules ?? []
      const res = await experienceApi.launch({
        prompt: prompt.trim(),
        preferred_modules: preferredModules,
        document_ids: selectedDocIds,
        generate_practice: true,
        generate_knowledge_graph: true,
        generate_video_storyboard: selectedIntent === 'video',
        generate_lab: selectedIntent === 'lab' ? true : undefined,
      })
      setLaunchResult(res.data)
      setActiveSession(res.data.session.id, res.data.intent.topic)
      void queryClient.invalidateQueries({ queryKey: ['learning-sessions'] })
      void queryClient.invalidateQueries({ queryKey: ['analytics-summary'] })
    } catch (err) {
      setLaunchError(
        err instanceof Error ? err.message : 'Unable to launch learning experience.',
      )
    } finally {
      setLaunching(false)
    }
  }

  const handleDeleteSession = async (sessionId: string) => {
    await sessionsApi.remove(sessionId)
    if (activeSessionId === sessionId) {
      setActiveSession(null, null)
    }
    void queryClient.invalidateQueries({ queryKey: ['learning-sessions'] })
  }

  const openSessionModule = (
    sess: LearningSession,
    mod: 'tutor' | 'lab' | 'practice' | 'knowledge' | 'video',
  ) => {
    setActiveSession(sess.id, sess.topic)
    if (mod === 'tutor') {
      navigate(
        sess.active_conversation_id
          ? `/tutor?conversation=${sess.active_conversation_id}&session=${sess.id}`
          : `/tutor?session=${sess.id}&prompt=${encodeURIComponent(sess.root_prompt)}`,
      )
    } else if (mod === 'lab') {
      navigate(
        sess.active_scene_id
          ? `/lab?scene=${sess.active_scene_id}&session=${sess.id}`
          : `/lab?session=${sess.id}&prompt=${encodeURIComponent(sess.root_prompt)}`,
      )
    } else if (mod === 'practice') {
      navigate(
        sess.active_quiz_id
          ? `/practice?quiz=${sess.active_quiz_id}&session=${sess.id}`
          : `/practice?session=${sess.id}&topic=${encodeURIComponent(sess.topic)}`,
      )
    } else if (mod === 'knowledge') {
      navigate(
        sess.active_graph_id
          ? `/knowledge?graph=${sess.active_graph_id}&session=${sess.id}`
          : `/knowledge?session=${sess.id}&topic=${encodeURIComponent(sess.topic)}`,
      )
    } else {
      navigate(
        sess.active_lesson_id
          ? `/video-studio?lesson=${sess.active_lesson_id}&session=${sess.id}`
          : `/video-studio?session=${sess.id}&topic=${encodeURIComponent(sess.topic)}`,
      )
    }
  }

  return (
    <div className="mx-auto max-w-[1320px] space-y-8">
      {/* Dynamic AI-Native Workspace Launcher */}
      <Surface className="space-y-5 p-6 sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-[var(--lv-accent)]" />
            <span className="text-xs font-semibold uppercase tracking-[0.14em] text-[var(--lv-accent)]">
              Dynamic AI Learning Engine
            </span>
          </div>
          {user && (
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone="neutral">Level: {learnerLevel}</Badge>
              <Badge tone="accent">
                Style: {user.preference?.explanation_style || 'balanced'}
              </Badge>
              <LinkButton to="/settings" variant="ghost" size="sm">
                Personalize
              </LinkButton>
            </div>
          )}
        </div>

        <div className="space-y-1.5">
          <h1 className="font-display text-3xl leading-tight tracking-tight text-[var(--lv-ink)] sm:text-4xl">
            Ask, build, or explore any topic in {user ? user.full_name.split(' ')[0] : 'your'} workspace.
          </h1>
          <p className="max-w-3xl text-sm text-[var(--lv-ink-muted)]">
            Describe any scientific concept, engineering system, mathematical signal, programming skill,
            or uploaded document goal. LEARNVERSE generates synchronized explanations, 3D scenes,
            code sandboxes, concept graphs, and adaptive practice on demand.
          </p>
        </div>

        {!user ? (
          <div className="flex flex-wrap items-center gap-3 rounded-xl border border-[var(--lv-border)] bg-[var(--lv-surface-muted)] p-4">
            <p className="flex-1 text-xs text-[var(--lv-ink-muted)]">
              Sign in to generate personalized 3D simulations, AI tutor lessons, adaptive practice, and saved knowledge maps.
            </p>
            <LinkButton to="/auth">Sign in / Register</LinkButton>
          </div>
        ) : (
          <form onSubmit={handleLaunch} className="space-y-4">
            <Textarea
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              rows={3}
              placeholder="Try: 'Explain how black holes bend spacetime' · 'Create an interactive 3D jet engine' · 'Teach me Python decorators from beginner to advanced' · 'Visualize the Fourier transform with adjustable frequency' · or any custom topic..."
              className="text-base"
            />

            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap gap-1.5">
                {MODULE_INTENTS.map((item) => {
                  const active = selectedIntent === item.id
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => setSelectedIntent(item.id)}
                      className={`rounded-xl border px-3 py-1.5 text-xs font-medium transition cursor-pointer ${
                        active
                          ? 'border-[var(--lv-accent)] bg-[var(--lv-accent-soft)] text-[var(--lv-accent)]'
                          : 'border-[var(--lv-border)] text-[var(--lv-ink-muted)] hover:bg-[var(--lv-surface-muted)]'
                      }`}
                    >
                      {item.label}
                    </button>
                  )
                })}
              </div>

              <Button type="submit" size="lg" disabled={launching || prompt.trim().length < 2}>
                {launching ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Synthesizing Experience…
                  </>
                ) : (
                  <>
                    Launch Dynamic Experience
                    <ArrowRight className="h-4 w-4" />
                  </>
                )}
              </Button>
            </div>

            {docs.length > 0 && (
              <div className="flex flex-wrap items-center gap-2 border-t border-[var(--lv-border)] pt-3">
                <span className="flex items-center gap-1 text-xs font-medium text-[var(--lv-ink-subtle)]">
                  <FileText className="h-3.5 w-3.5" /> Ground with your documents:
                </span>
                {docs.slice(0, 6).map((doc) => {
                  const selected = selectedDocIds.includes(doc.id)
                  return (
                    <button
                      key={doc.id}
                      type="button"
                      onClick={() =>
                        setSelectedDocIds((prev) =>
                          prev.includes(doc.id) ? prev.filter((x) => x !== doc.id) : [...prev, doc.id],
                        )
                      }
                      className={`rounded-full border px-2.5 py-0.5 text-xs transition cursor-pointer ${
                        selected
                          ? 'border-[var(--lv-accent)] bg-[var(--lv-accent-soft)] text-[var(--lv-accent)]'
                          : 'border-[var(--lv-border)] text-[var(--lv-ink-muted)]'
                      }`}
                    >
                      {doc.title}
                    </button>
                  )
                })}
              </div>
            )}
          </form>
        )}

        {launchError && (
          <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-3 text-xs text-[var(--lv-danger)]">
            {launchError}
          </div>
        )}
      </Surface>

      {/* Live Generated Launch Result */}
      {launchResult && (
        <Surface className="space-y-4 border-2 border-[var(--lv-accent)]/35 p-6">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <Badge tone="accent">{launchResult.intent.subject_area}</Badge>
                <Badge tone="neutral">{launchResult.intent.intent_type}</Badge>
                {launchResult.model_used && (
                  <Badge tone="success">Live AI: {launchResult.model_used}</Badge>
                )}
              </div>
              <h2 className="mt-2 font-display text-2xl text-[var(--lv-ink)]">
                {launchResult.session.title}
              </h2>
            </div>

            <LinkButton to={launchResult.recommended_route} variant="primary" size="md">
              Open Recommended Workspace
              <ArrowRight className="h-4 w-4" />
            </LinkButton>
          </div>

          {launchResult.generation_notice && (
            <p className="rounded-xl bg-[var(--lv-surface-muted)] px-3 py-2 text-xs text-[var(--lv-ink-muted)]">
              {launchResult.generation_notice}
            </p>
          )}

          {launchResult.intent.learning_objectives.length > 0 && (
            <div className="grid gap-3 md:grid-cols-2">
              <div className="rounded-xl bg-[var(--lv-surface-muted)] p-3.5">
                <p className="text-xs font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)]">
                  Generated Learning Objectives
                </p>
                <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-[var(--lv-ink-muted)]">
                  {launchResult.intent.learning_objectives.map((obj, idx) => (
                    <li key={idx}>{obj}</li>
                  ))}
                </ul>
              </div>
              <div className="rounded-xl bg-[var(--lv-surface-muted)] p-3.5">
                <p className="text-xs font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)]">
                  Synchronized Modules Ready
                </p>
                <div className="mt-2 flex flex-wrap gap-2">
                  {launchResult.conversation_id && (
                    <LinkButton
                      to={`/tutor?conversation=${launchResult.conversation_id}&session=${launchResult.session.id}`}
                      variant="secondary"
                      size="sm"
                    >
                      <MessageSquare className="h-3.5 w-3.5" /> AI Tutor Lesson
                    </LinkButton>
                  )}
                  {launchResult.scene_id && (
                    <LinkButton
                      to={`/lab?scene=${launchResult.scene_id}&session=${launchResult.session.id}`}
                      variant="secondary"
                      size="sm"
                    >
                      <Box className="h-3.5 w-3.5" /> 3D Lab Model
                    </LinkButton>
                  )}
                  {launchResult.quiz_id && (
                    <LinkButton
                      to={`/practice?quiz=${launchResult.quiz_id}&session=${launchResult.session.id}`}
                      variant="secondary"
                      size="sm"
                    >
                      <HelpCircle className="h-3.5 w-3.5" /> Adaptive Practice
                    </LinkButton>
                  )}
                  {launchResult.knowledge_graph_id && (
                    <LinkButton
                      to={`/knowledge?graph=${launchResult.knowledge_graph_id}&session=${launchResult.session.id}`}
                      variant="secondary"
                      size="sm"
                    >
                      <Network className="h-3.5 w-3.5" /> Knowledge Graph
                    </LinkButton>
                  )}
                  <LinkButton
                    to={
                      launchResult.lesson_id
                        ? `/video-studio?lesson=${launchResult.lesson_id}&session=${launchResult.session.id}`
                        : `/video-studio?session=${launchResult.session.id}&topic=${encodeURIComponent(launchResult.intent.topic)}`
                    }
                    variant="secondary"
                    size="sm"
                  >
                    <Film className="h-3.5 w-3.5" /> Video Studio
                  </LinkButton>
                </div>
              </div>
            </div>
          )}

          {launchResult.tutor_summary && (
            <div className="max-h-72 overflow-y-auto rounded-xl border border-[var(--lv-border)] bg-[var(--lv-surface-muted)] p-4">
              <RichAcademicText content={launchResult.tutor_summary} />
            </div>
          )}

          {launchResult.runnable_code_example && (
            <CodeSandboxRunner
              initialCode={launchResult.runnable_code_example}
              title={`Executable Code Example — ${launchResult.intent.topic}`}
            />
          )}
        </Surface>
      )}

      {/* Workspace Snapshot Metrics */}
      {analytics && (
        <section className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Surface className="p-4">
            <p className="text-xs text-[var(--lv-ink-subtle)]">Learning Sessions</p>
            <p className="mt-1 font-display text-2xl text-[var(--lv-ink)]">{sessions.length}</p>
          </Surface>
          <Surface className="p-4">
            <p className="text-xs text-[var(--lv-ink-subtle)]">Tutor Conversations</p>
            <p className="mt-1 font-display text-2xl text-[var(--lv-ink)]">
              {analytics.conversations_count}
            </p>
          </Surface>
          <Surface className="p-4">
            <p className="text-xs text-[var(--lv-ink-subtle)]">Quiz Attempts</p>
            <p className="mt-1 font-display text-2xl text-[var(--lv-ink)]">
              {analytics.quiz_attempts_count}
            </p>
          </Surface>
          <Surface className="p-4">
            <p className="text-xs text-[var(--lv-ink-subtle)]">Saved Library Assets</p>
            <p className="mt-1 font-display text-2xl text-[var(--lv-ink)]">
              {analytics.saved_items_count}
            </p>
          </Surface>
        </section>
      )}

      {/* User's Recent Dynamic Learning Sessions */}
      {user && (
        <section className="space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="font-display text-2xl text-[var(--lv-ink)]">
                Your Recent Learning Sessions
              </h2>
              <p className="text-xs text-[var(--lv-ink-muted)]">
                Every session keeps Tutor, 3D Lab, Video Studio, Practice, and Knowledge Space synchronized.
              </p>
            </div>
            <LinkButton to="/library" variant="ghost" size="sm">
              <Bookmark className="h-3.5 w-3.5" /> View Full Library
            </LinkButton>
          </div>

          {sessions.length === 0 ? (
            <Surface className="flex flex-col items-center justify-center gap-2 py-12 text-center">
              <Compass className="h-8 w-8 text-[var(--lv-ink-subtle)]" />
              <p className="text-sm font-medium text-[var(--lv-ink)]">
                Your learning workspace starts blank by design.
              </p>
              <p className="max-w-md text-xs text-[var(--lv-ink-muted)]">
                Enter any question, technology, equation, or phenomenon above to generate your first personalized learning session.
              </p>
            </Surface>
          ) : (
            <div className="grid gap-3 md:grid-cols-2">
              {sessions.map((sess) => {
                const isCurrent = sess.id === activeSessionId
                return (
                  <Surface
                    key={sess.id}
                    className={`flex flex-col justify-between gap-3 p-4 ${
                      isCurrent ? 'border-2 border-[var(--lv-accent)]/50' : ''
                    }`}
                  >
                    <div className="space-y-1.5">
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Badge tone="accent">{sess.subject_area}</Badge>
                          <Badge tone="neutral">{sess.learner_level}</Badge>
                        </div>
                        <button
                          type="button"
                          onClick={() => void handleDeleteSession(sess.id)}
                          className="rounded p-1 text-[var(--lv-ink-subtle)] hover:bg-[var(--lv-surface-muted)] hover:text-[var(--lv-danger)] cursor-pointer"
                          title="Delete session"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                      <h3 className="font-display text-lg text-[var(--lv-ink)]">{sess.title}</h3>
                      <p className="line-clamp-2 text-xs text-[var(--lv-ink-muted)]">
                        {sess.root_prompt}
                      </p>
                    </div>

                    <div className="flex flex-wrap items-center gap-1.5 border-t border-[var(--lv-border)] pt-3">
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => openSessionModule(sess, 'tutor')}
                      >
                        <GraduationCap className="h-3.5 w-3.5" /> Tutor
                      </Button>
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => openSessionModule(sess, 'lab')}
                      >
                        <Box className="h-3.5 w-3.5" /> 3D Lab
                      </Button>
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => openSessionModule(sess, 'practice')}
                      >
                        <HelpCircle className="h-3.5 w-3.5" /> Practice
                      </Button>
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => openSessionModule(sess, 'knowledge')}
                      >
                        <Network className="h-3.5 w-3.5" /> Map
                      </Button>
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() => openSessionModule(sess, 'video')}
                      >
                        <Film className="h-3.5 w-3.5" /> Video
                      </Button>
                    </div>
                  </Surface>
                )
              })}
            </div>
          )}
        </section>
      )}
    </div>
  )
}
