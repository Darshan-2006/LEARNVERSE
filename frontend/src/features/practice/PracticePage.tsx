import { useQuery, useQueryClient } from '@tanstack/react-query'
import {
  CheckCircle2,
  ClipboardCheck,
  HelpCircle,
  Lightbulb,
  Loader2,
  Sparkles,
  Target,
  XCircle,
} from 'lucide-react'
import * as React from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { CodeSandboxRunner } from '@/components/code/CodeSandboxRunner'
import { RichAcademicText } from '@/components/mathematics/MathRenderer'
import { Badge, Button, Input, LinkButton, Surface, Textarea } from '@/components/ui/primitives'
import { dynamicPracticeApi } from '@/services/learnverseApi'
import { useAppStore } from '@/stores/appStore'
import type { DynamicQuizItem, DynamicQuizSubmitResult } from '@/types/api'

const FORMAT_OPTIONS = [
  { id: 'multiple_choice', label: 'MCQ' },
  { id: 'short_answer', label: 'Short Answer' },
  { id: 'long_answer', label: 'Long Explanation' },
  { id: 'numerical', label: 'Numerical' },
  { id: 'coding', label: 'Coding Challenge' },
  { id: 'debugging', label: 'Debugging' },
  { id: 'case_study', label: 'Case Study' },
]

export function PracticePage() {
  const user = useAppStore((s) => s.user)
  const activeSessionId = useAppStore((s) => s.activeSessionId)
  const activeTopic = useAppStore((s) => s.activeTopic)
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const urlQuizId = searchParams.get('quiz')
  const urlSessionId = searchParams.get('session') || activeSessionId
  const urlTopic = searchParams.get('topic') || activeTopic || ''

  const [topicPrompt, setTopicPrompt] = React.useState(urlTopic)
  const [difficulty, setDifficulty] = React.useState('adaptive')
  const [questionCount, setQuestionCount] = React.useState(4)
  const [selectedFormats, setSelectedFormats] = React.useState<string[]>([])
  const [generating, setGenerating] = React.useState(false)
  const [genError, setGenError] = React.useState<string | null>(null)

  const [selectedQuizId, setSelectedQuizId] = React.useState<string | null>(urlQuizId)
  const [answers, setAnswers] = React.useState<Record<string, string>>({})
  const [hints, setHints] = React.useState<Record<string, string>>({})
  const [submitting, setSubmitting] = React.useState(false)
  const [result, setResult] = React.useState<DynamicQuizSubmitResult | null>(null)

  const quizzesQuery = useQuery({
    queryKey: ['dynamic-practice-list', user?.id],
    queryFn: () => dynamicPracticeApi.list(),
    enabled: Boolean(user),
  })

  const quizzes = React.useMemo(() => quizzesQuery.data?.data ?? [], [quizzesQuery.data?.data])
  const activeQuiz: DynamicQuizItem | null = React.useMemo(() => {
    if (selectedQuizId) {
      return quizzes.find((q) => q.id === selectedQuizId) || quizzes[0] || null
    }
    return quizzes[0] || null
  }, [quizzes, selectedQuizId])

  const initQuizRef = React.useRef<string | null>(null)
  React.useEffect(() => {
    if (urlQuizId && urlQuizId !== selectedQuizId) {
      setSelectedQuizId(urlQuizId)
    }
  }, [urlQuizId, selectedQuizId])

  React.useEffect(() => {
    if (!activeQuiz || initQuizRef.current === activeQuiz.id) return
    initQuizRef.current = activeQuiz.id
    const seed: Record<string, string> = {}
    for (const q of activeQuiz.questions) {
      if (q.starter_code) {
        seed[q.id] = q.starter_code
      }
    }
    setAnswers(seed)
    setHints({})
    setResult(null)
  }, [activeQuiz])

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!topicPrompt.trim() || generating || !user) return
    setGenerating(true)
    setGenError(null)
    try {
      const res = await dynamicPracticeApi.generate({
        topic_prompt: topicPrompt.trim(),
        session_id: urlSessionId || null,
        difficulty,
        question_count: questionCount,
        question_formats: selectedFormats,
      })
      setSelectedQuizId(res.data.id)
      void queryClient.invalidateQueries({ queryKey: ['dynamic-practice-list'] })
    } catch (err) {
      setGenError(err instanceof Error ? err.message : 'Unable to generate practice assessment.')
    } finally {
      setGenerating(false)
    }
  }

  const handleRequestHint = async (questionId: string) => {
    if (!activeQuiz) return
    const res = await dynamicPracticeApi.getHint(activeQuiz.id, questionId)
    setHints((prev) => ({ ...prev, [questionId]: res.data.hint }))
  }

  const handleSubmit = async () => {
    if (!activeQuiz || submitting) return
    setSubmitting(true)
    try {
      const payload = activeQuiz.questions.map((q) => ({
        question_id: q.id,
        selected_answer: answers[q.id] || '',
      }))
      const res = await dynamicPracticeApi.submit(activeQuiz.id, {
        answers: payload,
        mode: 'practice',
      })
      setResult(res.data)
      void queryClient.invalidateQueries({ queryKey: ['analytics-summary'] })
    } finally {
      setSubmitting(false)
    }
  }

  const handleFollowUp = async () => {
    if (!activeQuiz || !result || generating) return
    setGenerating(true)
    setGenError(null)
    try {
      const res = await dynamicPracticeApi.followUp(activeQuiz.id, {
        focus_concepts:
          result.weak_concepts.length > 0
            ? result.weak_concepts
            : [activeQuiz.topic_label || activeQuiz.title],
        question_count: 3,
      })
      setSelectedQuizId(res.data.id)
      void queryClient.invalidateQueries({ queryKey: ['dynamic-practice-list'] })
    } catch (err) {
      setGenError(err instanceof Error ? err.message : 'Unable to generate follow-up.')
    } finally {
      setGenerating(false)
    }
  }

  return (
    <div className="mx-auto max-w-[1360px] space-y-5">
      {/* Dynamic Generator Bar */}
      <Surface className="space-y-4 p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h1 className="font-display text-2xl text-[var(--lv-ink)]">
              Dynamic Practice & Adaptive Assessment Studio
            </h1>
            <p className="text-xs text-[var(--lv-ink-muted)]">
              Generate tailored questions, numerical problems, case studies, or executable Python coding & debugging challenges on any topic.
            </p>
          </div>
          <Badge tone="accent">Multi-Format + AI Grading</Badge>
        </div>

        {!user ? (
          <div className="flex items-center justify-between gap-3 rounded-xl bg-[var(--lv-surface-muted)] p-3.5">
            <p className="text-xs text-[var(--lv-ink-muted)]">
              Sign in to generate adaptive assessments and practice coding in the Python sandbox.
            </p>
            <LinkButton to="/auth" size="sm">
              Sign in / Register
            </LinkButton>
          </div>
        ) : (
          <form onSubmit={handleGenerate} className="space-y-3">
            <div className="flex flex-col gap-2 sm:flex-row">
              <Input
                value={topicPrompt}
                onChange={(e) => setTopicPrompt(e.target.value)}
                placeholder="Enter any topic or learning goal (e.g. 'Python decorators', 'Event horizon physics', 'Fourier transforms', 'CRISPR base editing')..."
                className="flex-1"
              />
              <select
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value)}
                className="rounded-xl border border-[var(--lv-border)] bg-[var(--lv-surface)] px-3 py-2 text-xs text-[var(--lv-ink)]"
              >
                <option value="adaptive">Adaptive Level</option>
                <option value="beginner">Beginner</option>
                <option value="foundation">Foundation</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
              <select
                value={questionCount}
                onChange={(e) => setQuestionCount(Number(e.target.value))}
                className="rounded-xl border border-[var(--lv-border)] bg-[var(--lv-surface)] px-3 py-2 text-xs text-[var(--lv-ink)]"
              >
                {[3, 4, 5, 6, 8].map((n) => (
                  <option key={n} value={n}>
                    {n} questions
                  </option>
                ))}
              </select>
              <Button type="submit" disabled={generating || topicPrompt.trim().length < 2}>
                {generating ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Generating…
                  </>
                ) : (
                  <>
                    <Sparkles className="h-4 w-4" />
                    Generate Practice
                  </>
                )}
              </Button>
            </div>

            <div className="flex flex-wrap items-center gap-1.5">
              <span className="text-[11px] font-medium text-[var(--lv-ink-subtle)]">Formats:</span>
              {FORMAT_OPTIONS.map((fmt) => {
                const active = selectedFormats.includes(fmt.id)
                return (
                  <button
                    key={fmt.id}
                    type="button"
                    onClick={() =>
                      setSelectedFormats((prev) =>
                        prev.includes(fmt.id) ? prev.filter((x) => x !== fmt.id) : [...prev, fmt.id],
                      )
                    }
                    className={`rounded-full border px-2.5 py-0.5 text-[11px] transition cursor-pointer ${
                      active
                        ? 'border-[var(--lv-accent)] bg-[var(--lv-accent-soft)] text-[var(--lv-accent)]'
                        : 'border-[var(--lv-border)] text-[var(--lv-ink-muted)]'
                    }`}
                  >
                    {fmt.label}
                  </button>
                )
              })}
            </div>
          </form>
        )}

        {genError && <p className="text-xs text-[var(--lv-danger)]">{genError}</p>}
      </Surface>

      <div className="grid gap-5 lg:grid-cols-[270px_minmax(0,1fr)]">
        {/* Saved Generated Practice Sets */}
        <Surface className="space-y-3 p-4">
          <p className="text-xs font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)]">
            Your Practice Sets ({quizzes.length})
          </p>
          {quizzes.length === 0 ? (
            <p className="text-xs text-[var(--lv-ink-muted)]">
              No practice sets generated yet. Enter any topic above to start practicing.
            </p>
          ) : (
            <div className="space-y-2">
              {quizzes.map((q) => (
                <button
                  key={q.id}
                  type="button"
                  onClick={() => setSelectedQuizId(q.id)}
                  className={`block w-full rounded-xl border p-2.5 text-left transition cursor-pointer ${
                    activeQuiz?.id === q.id
                      ? 'border-[var(--lv-accent)] bg-[var(--lv-accent-soft)]'
                      : 'border-[var(--lv-border)] hover:bg-[var(--lv-surface-muted)]'
                  }`}
                >
                  <p className="line-clamp-1 text-xs font-semibold text-[var(--lv-ink)]">{q.title}</p>
                  <p className="mt-0.5 text-[11px] text-[var(--lv-ink-subtle)]">
                    {q.difficulty_level} · {q.questions.length} items
                  </p>
                </button>
              ))}
            </div>
          )}
        </Surface>

        {/* Active Practice Runner */}
        <div className="space-y-4">
          {!activeQuiz ? (
            <Surface className="flex min-h-[340px] flex-col items-center justify-center gap-3 p-8 text-center">
              <ClipboardCheck className="h-9 w-9 text-[var(--lv-ink-subtle)]" />
              <p className="text-sm font-medium text-[var(--lv-ink)]">
                Adaptive Practice Workspace Ready
              </p>
              <p className="max-w-md text-xs text-[var(--lv-ink-muted)]">
                Generate a custom assessment for any topic above, practice coding inside the isolated sandbox,
                request hints, and get weak-concept diagnostics.
              </p>
            </Surface>
          ) : (
            <>
              <Surface className="space-y-2 p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone="accent">{activeQuiz.difficulty_level}</Badge>
                    {activeQuiz.topic_label && <Badge tone="neutral">{activeQuiz.topic_label}</Badge>}
                  </div>
                  {activeQuiz.session_id && (
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => navigate(`/tutor?session=${activeQuiz.session_id}`)}
                    >
                      Ask Tutor about this topic
                    </Button>
                  )}
                </div>
                <h2 className="font-display text-2xl text-[var(--lv-ink)]">{activeQuiz.title}</h2>
                <p className="text-xs text-[var(--lv-ink-muted)]">{activeQuiz.description}</p>
              </Surface>

              {/* Result Banner */}
              {result && (
                <Surface className="space-y-3 border-2 border-[var(--lv-accent)]/40 p-5">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <p className="text-xs font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)]">
                        Assessment Results
                      </p>
                      <h3 className="font-display text-2xl text-[var(--lv-ink)]">
                        {result.score_percent.toFixed(0)}% ({result.earned_points}/{result.total_points} pts)
                      </h3>
                    </div>
                    <Button size="sm" onClick={() => void handleFollowUp()} disabled={generating}>
                      <Target className="h-3.5 w-3.5" />
                      Generate Targeted Follow-Up Practice
                    </Button>
                  </div>

                  <p className="text-sm text-[var(--lv-ink-muted)]">{result.feedback_summary}</p>

                  <div className="flex flex-wrap gap-2">
                    {result.strong_concepts.map((c) => (
                      <Badge key={c} tone="success">
                        Strong: {c}
                      </Badge>
                    ))}
                    {result.weak_concepts.map((c) => (
                      <Badge key={c} tone="warning">
                        Needs Review: {c}
                      </Badge>
                    ))}
                  </div>
                </Surface>
              )}

              {/* Questions */}
              {activeQuiz.questions.map((q, idx) => {
                const feedbackRow = result?.answers.find((a) => a.question_id === q.id)
                const hintText = hints[q.id]
                const isCodeType = q.question_type === 'coding' || q.question_type === 'debugging'
                return (
                  <Surface key={q.id} className="space-y-3 p-5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge tone="neutral">
                          Q{idx + 1} · {q.question_type.replace('_', ' ')}
                        </Badge>
                        {q.concept_tag && <Badge tone="accent">{q.concept_tag}</Badge>}
                        <span className="text-[11px] text-[var(--lv-ink-subtle)]">{q.points} pts</span>
                      </div>
                      <Button
                        type="button"
                        size="sm"
                        variant="ghost"
                        onClick={() => void handleRequestHint(q.id)}
                      >
                        <Lightbulb className="h-3.5 w-3.5" /> Hint
                      </Button>
                    </div>

                    <div className="text-sm text-[var(--lv-ink)]">
                      <RichAcademicText content={q.prompt} />
                    </div>

                    {hintText && (
                      <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-xs text-[var(--lv-ink)]">
                        <strong>Hint:</strong> {hintText}
                      </div>
                    )}

                    {q.question_type === 'multiple_choice' && (
                      <div className="grid gap-2 sm:grid-cols-2">
                        {q.options.map((opt) => {
                          const chosen = answers[q.id] === opt
                          return (
                            <button
                              key={opt}
                              type="button"
                              onClick={() => setAnswers((p) => ({ ...p, [q.id]: opt }))}
                              className={`rounded-xl border px-3.5 py-2.5 text-left text-xs transition cursor-pointer ${
                                chosen
                                  ? 'border-[var(--lv-accent)] bg-[var(--lv-accent-soft)] font-semibold text-[var(--lv-accent)]'
                                  : 'border-[var(--lv-border)] hover:bg-[var(--lv-surface-muted)]'
                              }`}
                            >
                              {opt}
                            </button>
                          )
                        })}
                      </div>
                    )}

                    {q.question_type === 'numerical' && (
                      <Input
                        value={answers[q.id] || ''}
                        onChange={(e) => setAnswers((p) => ({ ...p, [q.id]: e.target.value }))}
                        placeholder="Enter numerical value (e.g. 42.5)..."
                      />
                    )}

                    {(q.question_type === 'short_answer' ||
                      q.question_type === 'long_answer' ||
                      q.question_type === 'case_study') && (
                      <Textarea
                        rows={q.question_type === 'short_answer' ? 2 : 4}
                        value={answers[q.id] || ''}
                        onChange={(e) => setAnswers((p) => ({ ...p, [q.id]: e.target.value }))}
                        placeholder="Write your clear explanation or reasoning..."
                      />
                    )}

                    {isCodeType && (
                      <CodeSandboxRunner
                        initialCode={q.starter_code || '# Write your Python solution here\n'}
                        value={answers[q.id] ?? (q.starter_code || '')}
                        onChange={(code) => setAnswers((p) => ({ ...p, [q.id]: code }))}
                        title="Test Your Solution in Python Sandbox"
                      />
                    )}

                    {feedbackRow && (
                      <div
                        className={`space-y-1.5 rounded-xl border p-3 text-xs ${
                          feedbackRow.is_correct
                            ? 'border-emerald-500/35 bg-emerald-500/10'
                            : 'border-rose-500/35 bg-rose-500/10'
                        }`}
                      >
                        <div className="flex items-center gap-1.5 font-semibold">
                          {feedbackRow.is_correct ? (
                            <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                          ) : (
                            <XCircle className="h-4 w-4 text-rose-500" />
                          )}
                          <span>
                            {feedbackRow.feedback} ({feedbackRow.points_awarded}/
                            {feedbackRow.max_points} pts)
                          </span>
                        </div>
                        <div className="text-[var(--lv-ink-muted)]">
                          <strong>Explanation:</strong>{' '}
                          <RichAcademicText content={feedbackRow.explanation} />
                        </div>
                      </div>
                    )}
                  </Surface>
                )
              })}

              <div className="flex justify-end">
                <Button size="lg" onClick={() => void handleSubmit()} disabled={submitting}>
                  {submitting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Evaluating Answers…
                    </>
                  ) : (
                    <>
                      <HelpCircle className="h-4 w-4" />
                      Submit Assessment for Grading
                    </>
                  )}
                </Button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
