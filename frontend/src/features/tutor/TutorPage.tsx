import { useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Box,
  Check,
  ChevronDown,
  ChevronUp,
  Copy,
  Edit3,
  FileText,
  Film,
  HelpCircle,
  Network,
  Paperclip,
  Plus,
  RotateCcw,
  Search,
  Send,
  Sigma,
  Sparkles,
  Square,
  Trash2,
} from 'lucide-react'
import * as React from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { CodeSandboxRunner } from '@/components/code/CodeSandboxRunner'
import { MathLivePad } from '@/components/mathematics/MathLivePad'
import { RichAcademicText } from '@/components/mathematics/MathRenderer'
import { HonestStatusBanner } from '@/components/shared/ErrorBoundary'
import { Badge, Button, Input, LinkButton, Surface, Textarea } from '@/components/ui/primitives'
import { curriculumApi, documentsApi, tutorApi } from '@/services/learnverseApi'
import { useAppStore } from '@/stores/appStore'
import type { Conversation, TutorCitation, TutorMessage, TutorMode } from '@/types/api'

const TUTOR_MODES: Array<{ id: TutorMode; label: string; desc: string }> = [
  { id: 'tutor_me', label: 'Tutor Me', desc: 'Step-by-step intuition, examples & checks' },
  { id: 'direct_answer', label: 'Direct Answer', desc: 'Answer first with concise reasoning' },
  { id: 'socratic', label: 'Socratic', desc: 'Guided discovery through questions' },
  { id: 'exam_prep', label: 'Exam Prep', desc: 'Revision notes & practice checks' },
  { id: 'code_tutor', label: 'Code Tutor', desc: 'Line-by-line code & debugging help' },
  { id: 'math_tutor', label: 'Math Tutor', desc: 'Symbolic SymPy + step-by-step proofs' },
  { id: 'custom_instruction', label: 'Custom', desc: 'Your own pedagogical rules' },
]

export function TutorPage() {
  const user = useAppStore((s) => s.user)
  const activeSessionId = useAppStore((s) => s.activeSessionId)
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const sessionParam = searchParams.get('session') || activeSessionId

  const [selectedConvoId, setSelectedConvoId] = React.useState<string | null>(
    searchParams.get('conversation'),
  )
  const [convoSearch, setConvoSearch] = React.useState('')
  const [renamingId, setRenamingId] = React.useState<string | null>(null)
  const [renameDraft, setRenameDraft] = React.useState('')

  const [tutorMode, setTutorMode] = React.useState<TutorMode>(
    user?.preference?.default_tutor_mode || 'tutor_me',
  )
  const [subjectId, setSubjectId] = React.useState<string>('')
  const [customInstruction, setCustomInstruction] = React.useState('')
  const [selectedProvider, setSelectedProvider] = React.useState<string>(
    user?.preference?.preferred_ai_provider || '',
  )
  const [selectedModel, setSelectedModel] = React.useState<string>(
    user?.preference?.preferred_ai_model || '',
  )

  const [promptInput, setPromptInput] = React.useState(searchParams.get('prompt') || '')
  const [showMathPad, setShowMathPad] = React.useState(false)
  const [latexDraft, setLatexDraft] = React.useState('')
  const [selectedDocIds, setSelectedDocIds] = React.useState<string[]>(() => {
    const docParam = searchParams.get('document')
    return docParam ? [docParam] : []
  })
  const [uploadingFile, setUploadingFile] = React.useState(false)

  const [isStreaming, setIsStreaming] = React.useState(false)
  const [streamingContent, setStreamingContent] = React.useState('')
  const [streamingUserMsg, setStreamingUserMsg] = React.useState<string | null>(null)
  const [streamingMeta, setStreamingMeta] = React.useState<{
    intent?: string
    retrieved_chunks?: number
    sympy_used?: boolean
    provider?: string
    model?: string
  } | null>(null)
  const [copiedId, setCopiedId] = React.useState<string | null>(null)
  const [expandedCitations, setExpandedCitations] = React.useState<Record<string, boolean>>({})
  const [error, setError] = React.useState<string | null>(null)

  const abortRef = React.useRef<AbortController | null>(null)
  const fileInputRef = React.useRef<HTMLInputElement>(null)
  const messagesEndRef = React.useRef<HTMLDivElement>(null)

  const statusQuery = useQuery({
    queryKey: ['tutor-status', user?.id],
    queryFn: () => tutorApi.getStatus(),
  })

  const providersQuery = useQuery({
    queryKey: ['tutor-providers', user?.id],
    queryFn: () => tutorApi.listProviders(),
  })

  const subjectsQuery = useQuery({
    queryKey: ['subjects'],
    queryFn: () => curriculumApi.listSubjects(),
  })

  const documentsQuery = useQuery({
    queryKey: ['documents'],
    queryFn: () => documentsApi.list(),
    enabled: Boolean(user),
  })

  const conversationsQuery = useQuery({
    queryKey: ['conversations', convoSearch],
    queryFn: () => tutorApi.listConversations(convoSearch || undefined),
    enabled: Boolean(user),
  })

  const activeConvoQuery = useQuery({
    queryKey: ['conversation', selectedConvoId],
    queryFn: () => tutorApi.getConversation(selectedConvoId!),
    enabled: Boolean(user && selectedConvoId),
  })

  const providers = React.useMemo(
    () => providersQuery.data?.data ?? [],
    [providersQuery.data?.data],
  )
  const conversations = React.useMemo(
    () => conversationsQuery.data?.data ?? [],
    [conversationsQuery.data?.data],
  )
  const userDocs = React.useMemo(
    () => documentsQuery.data?.data ?? [],
    [documentsQuery.data?.data],
  )
  const activeConvo: Conversation | undefined =
    activeConvoQuery.data?.data ||
    conversations.find((c) => c.id === selectedConvoId) ||
    conversations[0]

  React.useEffect(() => {
    if (!selectedConvoId && conversations.length > 0) {
      setSelectedConvoId(conversations[0].id)
    }
  }, [conversations, selectedConvoId])

  React.useEffect(() => {
    const engine = statusQuery.data?.data
    if (!selectedProvider && engine?.provider) {
      setSelectedProvider(engine.provider)
      setSelectedModel(engine.model)
    }
  }, [statusQuery.data?.data, selectedProvider])

  React.useEffect(() => {
    if (typeof messagesEndRef.current?.scrollIntoView === 'function') {
      messagesEndRef.current.scrollIntoView({ behavior: 'smooth', block: 'end' })
    }
  }, [activeConvo?.messages?.length, streamingContent])

  const activeProviderObj = providers.find((p) => p.id === selectedProvider) || providers[0]
  const activeModels = activeProviderObj?.models ?? []

  const handleNewConversation = async () => {
    if (!user) return
    setError(null)
    try {
      const res = await tutorApi.createConversation({
        title: `Study session · ${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`,
        subject_id: subjectId || null,
        tutor_mode: tutorMode,
        custom_instruction: tutorMode === 'custom_instruction' ? customInstruction : null,
      })
      await queryClient.invalidateQueries({ queryKey: ['conversations'] })
      setSelectedConvoId(res.data.id)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to create session.')
    }
  }

  const handleRenameSubmit = async (id: string) => {
    if (!renameDraft.trim()) {
      setRenamingId(null)
      return
    }
    await tutorApi.updateConversation(id, { title: renameDraft.trim() })
    setRenamingId(null)
    await queryClient.invalidateQueries({ queryKey: ['conversations'] })
    await queryClient.invalidateQueries({ queryKey: ['conversation', id] })
  }

  const handleFileAttach = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file || !user) return
    setError(null)
    setUploadingFile(true)
    try {
      const res = await documentsApi.upload(file, file.name, subjectId || undefined)
      const doc = res.data.document
      setSelectedDocIds((prev) => (prev.includes(doc.id) ? prev : [...prev, doc.id]))
      await queryClient.invalidateQueries({ queryKey: ['documents'] })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to upload document.')
    } finally {
      setUploadingFile(false)
      e.target.value = ''
    }
  }

  const runStreamingTurn = async (promptText: string) => {
    if (!user || !promptText.trim() || isStreaming) return
    setError(null)
    setIsStreaming(true)
    setStreamingContent('')
    setStreamingUserMsg(promptText.trim())
    setStreamingMeta(null)

    const controller = new AbortController()
    abortRef.current = controller

    try {
      let targetId = activeConvo?.id
      if (!targetId) {
        const created = await tutorApi.createConversation({
          title: promptText.trim().slice(0, 54),
          subject_id: subjectId || null,
          session_id: sessionParam || null,
          tutor_mode: tutorMode,
          custom_instruction: tutorMode === 'custom_instruction' ? customInstruction : null,
        })
        targetId = created.data.id
        setSelectedConvoId(targetId)
      }

      await tutorApi.streamMessage(
        targetId,
        {
          content: promptText.trim(),
          tutor_mode: tutorMode,
          custom_instruction: tutorMode === 'custom_instruction' ? customInstruction : null,
          attachment_ids: selectedDocIds,
          selected_document_ids: selectedDocIds,
          provider: selectedProvider || undefined,
          model: selectedModel || undefined,
        },
        {
          onStatus: (meta) => setStreamingMeta(meta),
          onToken: (delta) => setStreamingContent((prev) => prev + delta),
          onError: (err) => setError(err.message),
          onDone: async () => {
            await queryClient.invalidateQueries({ queryKey: ['conversation', targetId] })
            await queryClient.invalidateQueries({ queryKey: ['conversations'] })
          },
        },
        controller.signal,
      )
    } catch (err) {
      if ((err as Error).name !== 'AbortError') {
        setError(err instanceof Error ? err.message : 'Unable to complete tutor turn.')
      }
      if (activeConvo?.id) {
        await queryClient.invalidateQueries({ queryKey: ['conversation', activeConvo.id] })
      }
    } finally {
      setIsStreaming(false)
      setStreamingContent('')
      setStreamingUserMsg(null)
      abortRef.current = null
    }
  }

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault()
    const trimmed = promptInput.trim()
    if (!trimmed) return
    setPromptInput('')
    await runStreamingTurn(trimmed)
  }

  const handleStop = async () => {
    abortRef.current?.abort()
    if (activeConvo?.id) {
      await tutorApi.cancelStream(activeConvo.id).catch(() => undefined)
      await queryClient.invalidateQueries({ queryKey: ['conversation', activeConvo.id] })
    }
    setIsStreaming(false)
  }

  const handleRetryLast = async () => {
    const msgs = activeConvo?.messages ?? []
    const lastUser = [...msgs].reverse().find((m) => m.role === 'user')
    if (lastUser) {
      await runStreamingTurn(lastUser.content)
    }
  }

  const handleCopy = async (id: string, text: string) => {
    await navigator.clipboard?.writeText(text).catch(() => undefined)
    setCopiedId(id)
    window.setTimeout(() => setCopiedId((cur) => (cur === id ? null : cur)), 1800)
  }

  const toggleDocSelection = (id: string) => {
    setSelectedDocIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id],
    )
  }

  const engineStatus = statusQuery.data?.data
  const selectedProviderReady = activeProviderObj?.configured ?? engineStatus?.provider_configured ?? false

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-semibold">AI Tutor Workspace</h1>
          <p className="text-sm text-[var(--lv-ink-muted)]">
            LangGraph reasoning, SymPy verification, hybrid document RAG, and live SSE streaming.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone={selectedProviderReady ? 'success' : 'warning'}>
            <Sparkles className="w-3 h-3" />
            {selectedProviderReady
              ? `${activeProviderObj?.display_name || selectedProvider} · Ready`
              : `${activeProviderObj?.display_name || selectedProvider || 'Provider'} · Setup Required`}
          </Badge>
          {engineStatus?.langfuse_enabled && <Badge tone="cyan">Langfuse Tracing</Badge>}
        </div>
      </div>

      {!selectedProviderReady && (
        <HonestStatusBanner
          title="Configure an LLM Provider to stream live responses"
          description={
            engineStatus?.notice ||
            'No API key or local endpoint is active for the selected provider. Add credentials in Settings or choose a configured provider.'
          }
          stageLabel="Credentials Missing"
          action={
            user ? (
              <LinkButton to="/settings" size="sm">
                Configure Providers
              </LinkButton>
            ) : (
              <LinkButton to="/auth" size="sm">
                Sign in
              </LinkButton>
            )
          }
        />
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left Sidebar: Sessions & Study Documents */}
        <div className="lg:col-span-3 space-y-4">
          <Surface className="p-4 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)]">
                Sessions
              </span>
              <Button size="sm" variant="secondary" onClick={handleNewConversation} disabled={!user}>
                <Plus className="w-3.5 h-3.5" />
                New
              </Button>
            </div>

            {user && (
              <div className="relative">
                <Search className="w-3.5 h-3.5 text-[var(--lv-ink-subtle)] absolute left-2.5 top-2.5" />
                <Input
                  value={convoSearch}
                  onChange={(e) => setConvoSearch(e.target.value)}
                  placeholder="Search threads..."
                  className="h-8 pl-8 text-xs"
                />
              </div>
            )}

            {!user ? (
              <p className="text-xs text-[var(--lv-ink-muted)] py-3">
                Sign in to create, search, and revisit tutor conversations.
              </p>
            ) : conversations.length === 0 ? (
              <p className="text-xs text-[var(--lv-ink-subtle)] py-3">
                No sessions yet. Send a question to begin.
              </p>
            ) : (
              <div className="space-y-1 max-h-[260px] overflow-y-auto">
                {conversations.map((convo) => (
                  <div
                    key={convo.id}
                    className={`group flex items-center justify-between gap-1.5 px-2.5 py-2 rounded-xl text-xs cursor-pointer transition-colors ${
                      activeConvo?.id === convo.id
                        ? 'bg-[var(--lv-accent-soft)] text-[var(--lv-accent)] font-medium'
                        : 'hover:bg-[var(--lv-surface-muted)] text-[var(--lv-ink-muted)]'
                    }`}
                    onClick={() => setSelectedConvoId(convo.id)}
                  >
                    {renamingId === convo.id ? (
                      <input
                        autoFocus
                        value={renameDraft}
                        onClick={(e) => e.stopPropagation()}
                        onChange={(e) => setRenameDraft(e.target.value)}
                        onBlur={() => handleRenameSubmit(convo.id)}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter') handleRenameSubmit(convo.id)
                          if (e.key === 'Escape') setRenamingId(null)
                        }}
                        className="w-full bg-[var(--lv-surface)] text-[var(--lv-ink)] px-1.5 py-0.5 rounded border border-[var(--lv-accent)] text-xs"
                      />
                    ) : (
                      <>
                        <span className="truncate flex-1">{convo.title}</span>
                        <div className="flex items-center gap-0.5 opacity-0 group-hover:opacity-100">
                          <button
                            type="button"
                            aria-label="Rename conversation"
                            onClick={(e) => {
                              e.stopPropagation()
                              setRenamingId(convo.id)
                              setRenameDraft(convo.title)
                            }}
                            className="p-1 hover:text-[var(--lv-ink)] cursor-pointer"
                          >
                            <Edit3 className="w-3 h-3" />
                          </button>
                          <button
                            type="button"
                            aria-label="Delete conversation"
                            onClick={async (e) => {
                              e.stopPropagation()
                              await tutorApi.deleteConversation(convo.id)
                              if (selectedConvoId === convo.id) setSelectedConvoId(null)
                              await queryClient.invalidateQueries({ queryKey: ['conversations'] })
                            }}
                            className="p-1 hover:text-[var(--lv-danger)] cursor-pointer"
                          >
                            <Trash2 className="w-3 h-3" />
                          </button>
                        </div>
                      </>
                    )}
                  </div>
                ))}
              </div>
            )}
          </Surface>

          {/* Study Sources (RAG Document Scope) */}
          {user && (
            <Surface className="p-4 space-y-2.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)]">
                  Document Grounding
                </span>
                <span className="text-[11px] text-[var(--lv-ink-subtle)]">
                  {selectedDocIds.length} active
                </span>
              </div>
              {userDocs.length === 0 ? (
                <p className="text-xs text-[var(--lv-ink-subtle)]">
                  Attach a PDF, DOCX, PPTX, TXT, or image below to ground answers with citations.
                </p>
              ) : (
                <div className="space-y-1.5 max-h-[190px] overflow-y-auto">
                  {userDocs.map((doc) => {
                    const checked = selectedDocIds.includes(doc.id)
                    return (
                      <label
                        key={doc.id}
                        className={`flex items-start gap-2 p-2 rounded-xl border text-xs cursor-pointer transition-colors ${
                          checked
                            ? 'border-[var(--lv-accent)] bg-[var(--lv-accent-soft)]'
                            : 'border-[var(--lv-border)] hover:bg-[var(--lv-surface-muted)]'
                        }`}
                      >
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => toggleDocSelection(doc.id)}
                          className="mt-0.5 accent-[var(--lv-accent)]"
                        />
                        <div className="min-w-0 flex-1">
                          <p className="font-medium truncate">{doc.title}</p>
                          <p className="text-[10px] text-[var(--lv-ink-subtle)]">
                            {doc.processing_status}
                            {doc.page_count ? ` · ${doc.page_count}p` : ''}
                          </p>
                        </div>
                      </label>
                    )
                  })}
                </div>
              )}
            </Surface>
          )}
        </div>

        {/* Main Workspace */}
        <Surface className="lg:col-span-9 flex flex-col min-h-[600px] overflow-hidden">
          {/* Controls Bar: 7 Modes + Subject + Provider/Model */}
          <div className="p-3.5 border-b border-[var(--lv-border)] space-y-2.5 bg-[var(--lv-surface-muted)]">
            <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Tutor modes">
              {TUTOR_MODES.map((m) => (
                <button
                  key={m.id}
                  type="button"
                  role="tab"
                  aria-selected={tutorMode === m.id}
                  title={m.desc}
                  onClick={() => setTutorMode(m.id)}
                  className={`px-2.5 py-1.5 rounded-lg text-xs font-medium transition-colors cursor-pointer ${
                    tutorMode === m.id
                      ? 'bg-[var(--lv-accent)] text-white'
                      : 'bg-[var(--lv-surface)] text-[var(--lv-ink-muted)] border border-[var(--lv-border)] hover:text-[var(--lv-ink)]'
                  }`}
                >
                  {m.label}
                </button>
              ))}
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {activeConvo && (
                <>
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    onClick={() =>
                      navigate(
                        `/lab?prompt=${encodeURIComponent(activeConvo.title)}${sessionParam ? `&session=${sessionParam}` : ''}`,
                      )
                    }
                  >
                    <Box className="w-3.5 h-3.5" /> 3D Lab
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    onClick={() =>
                      navigate(
                        `/practice?topic=${encodeURIComponent(activeConvo.title)}${sessionParam ? `&session=${sessionParam}` : ''}`,
                      )
                    }
                  >
                    <HelpCircle className="w-3.5 h-3.5" /> Practice
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    onClick={() =>
                      navigate(
                        `/knowledge?topic=${encodeURIComponent(activeConvo.title)}${sessionParam ? `&session=${sessionParam}` : ''}`,
                      )
                    }
                  >
                    <Network className="w-3.5 h-3.5" /> Map
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    onClick={() =>
                      navigate(
                        `/video-studio?topic=${encodeURIComponent(activeConvo.title)}&conversation=${activeConvo.id}${sessionParam ? `&session=${sessionParam}` : ''}`,
                      )
                    }
                  >
                    <Film className="w-3.5 h-3.5" /> Video
                  </Button>
                </>
              )}
              <select
                value={subjectId}
                onChange={(e) => setSubjectId(e.target.value)}
                aria-label="Select subject"
                className="h-8 px-2.5 rounded-lg text-xs bg-[var(--lv-surface)] border border-[var(--lv-border)] text-[var(--lv-ink)]"
              >
                <option value="">All subjects</option>
                {(subjectsQuery.data?.data ?? []).map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>

              <select
                value={selectedProvider}
                onChange={(e) => {
                  const nextProv = e.target.value
                  setSelectedProvider(nextProv)
                  const pObj = providers.find((p) => p.id === nextProv)
                  if (pObj?.models[0]) {
                    setSelectedModel(pObj.models[0].model)
                  }
                }}
                aria-label="Select AI provider"
                className="h-8 px-2.5 rounded-lg text-xs bg-[var(--lv-surface)] border border-[var(--lv-border)] text-[var(--lv-ink)]"
              >
                {providers.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.display_name} {p.configured ? '✓' : '(unconfigured)'}
                  </option>
                ))}
              </select>

              {activeModels.length > 0 && (
                <select
                  value={selectedModel}
                  onChange={(e) => setSelectedModel(e.target.value)}
                  aria-label="Select AI model"
                  className="h-8 px-2.5 rounded-lg text-xs bg-[var(--lv-surface)] border border-[var(--lv-border)] text-[var(--lv-ink)]"
                >
                  {activeModels.map((m) => (
                    <option key={m.model} value={m.model}>
                      {m.display_name}
                    </option>
                  ))}
                </select>
              )}
            </div>
          </div>

          {tutorMode === 'custom_instruction' && (
            <div className="px-4 py-2.5 border-b border-[var(--lv-border)] bg-[var(--lv-surface)]">
              <Input
                value={customInstruction}
                onChange={(e) => setCustomInstruction(e.target.value)}
                placeholder="Custom pedagogical directive (e.g., Explain like an undergraduate linear algebra seminar)"
                className="h-9 text-xs"
              />
            </div>
          )}

          {/* Conversation Thread */}
          <div className="flex-1 p-5 space-y-4 overflow-y-auto max-h-[460px]">
            {!activeConvo?.messages?.length && !streamingUserMsg ? (
              <div className="h-full flex flex-col items-center justify-center text-center py-12 space-y-3 max-w-md mx-auto">
                <p className="font-display text-lg font-semibold">
                  Experience reasoning, step by step
                </p>
                <p className="text-xs text-[var(--lv-ink-muted)] leading-relaxed">
                  Ask conceptual, mathematical (SymPy-verified), or programming questions, or select
                  uploaded study documents for cited answers.
                </p>
              </div>
            ) : (
              <>
                {(activeConvo?.messages ?? []).map((msg) => (
                  <MessageBubble
                    key={msg.id}
                    msg={msg}
                    copied={copiedId === msg.id}
                    onCopy={() => handleCopy(msg.id, msg.content)}
                    onRetry={
                      msg.role !== 'user' && !isStreaming ? () => handleRetryLast() : undefined
                    }
                    citationsExpanded={Boolean(expandedCitations[msg.id])}
                    onToggleCitations={() =>
                      setExpandedCitations((prev) => ({ ...prev, [msg.id]: !prev[msg.id] }))
                    }
                  />
                ))}

                {streamingUserMsg && (
                  <div className="rounded-2xl p-4 ml-auto max-w-2xl bg-[var(--lv-accent-soft)] border border-[var(--lv-accent)]/20">
                    <span className="block text-[11px] font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)] mb-1.5">
                      You
                    </span>
                    <RichAcademicText content={streamingUserMsg} />
                  </div>
                )}

                {isStreaming && (
                  <div className="rounded-2xl p-4 mr-auto max-w-2xl bg-[var(--lv-surface-muted)] border border-[var(--lv-border)] space-y-2.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="text-[11px] font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)]">
                          LEARNVERSE Tutor
                        </span>
                        <Badge tone="cyan">Streaming</Badge>
                        {streamingMeta?.sympy_used && <Badge tone="accent">SymPy</Badge>}
                        {(streamingMeta?.retrieved_chunks ?? 0) > 0 && (
                          <Badge tone="neutral">
                            {streamingMeta?.retrieved_chunks} source chunk(s)
                          </Badge>
                        )}
                      </div>
                    </div>
                    {streamingContent ? (
                      <RichAcademicText content={streamingContent} />
                    ) : (
                      <p className="text-xs text-[var(--lv-ink-subtle)] animate-pulse">
                        Routing context and streaming response...
                      </p>
                    )}
                  </div>
                )}
              </>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Composer */}
          <form onSubmit={handleSend} className="p-4 border-t border-[var(--lv-border)] space-y-3">
            {showMathPad && (
              <div className="flex flex-col sm:flex-row gap-2 items-stretch sm:items-center">
                <div className="flex-1">
                  <MathLivePad value={latexDraft} onChange={setLatexDraft} />
                </div>
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  onClick={() => {
                    if (latexDraft.trim()) {
                      setPromptInput((prev) => `${prev}${prev ? ' ' : ''}$${latexDraft}$`)
                      setLatexDraft('')
                    }
                  }}
                >
                  Insert equation
                </Button>
              </div>
            )}

            {error && (
              <div className="text-xs text-[var(--lv-danger)] bg-red-500/10 border border-red-500/20 rounded-xl px-3 py-2">
                {error}
              </div>
            )}

            <Textarea
              rows={2}
              value={promptInput}
              onChange={(e) => setPromptInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault()
                  if (user && promptInput.trim() && !isStreaming) {
                    const text = promptInput.trim()
                    setPromptInput('')
                    void runStreamingTurn(text)
                  }
                }
              }}
              placeholder={
                user
                  ? 'Ask a question, paste LaTeX ($\\nabla f$), or ground in selected documents...'
                  : 'Sign in first to start tutoring...'
              }
              disabled={!user}
            />

            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf,.docx,.pptx,.txt,.md,.csv,.png,.jpg,.jpeg,.webp"
                  className="hidden"
                  onChange={handleFileAttach}
                />
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={!user || uploadingFile}
                  onClick={() => fileInputRef.current?.click()}
                >
                  <Paperclip className="w-3.5 h-3.5" />
                  {uploadingFile ? 'Indexing upload...' : 'Attach Study File'}
                </Button>
                <Button
                  type="button"
                  size="sm"
                  variant="ghost"
                  onClick={() => setShowMathPad((s) => !s)}
                >
                  <Sigma className="w-3.5 h-3.5" />
                  Math keyboard
                </Button>
              </div>

              <div className="flex items-center gap-2">
                {isStreaming ? (
                  <Button type="button" variant="danger" size="sm" onClick={handleStop}>
                    <Square className="w-3.5 h-3.5" />
                    Stop generation
                  </Button>
                ) : (
                  <Button type="submit" disabled={!user || !promptInput.trim()}>
                    <Send className="w-4 h-4" />
                    Send
                  </Button>
                )}
              </div>
            </div>
          </form>
        </Surface>
      </div>
    </div>
  )
}

function MessageBubble({
  msg,
  copied,
  onCopy,
  onRetry,
  citationsExpanded,
  onToggleCitations,
}: {
  msg: TutorMessage
  copied: boolean
  onCopy: () => void
  onRetry?: () => void
  citationsExpanded: boolean
  onToggleCitations: () => void
}) {
  const isUser = msg.role === 'user'
  const citations: TutorCitation[] = Array.isArray(msg.citations) ? msg.citations : []

  return (
    <div
      className={`rounded-2xl p-4 space-y-2.5 ${
        isUser
          ? 'ml-auto max-w-2xl bg-[var(--lv-accent-soft)] border border-[var(--lv-accent)]/20'
          : 'mr-auto max-w-2xl bg-[var(--lv-surface-muted)] border border-[var(--lv-border)]'
      }`}
    >
      <div className="flex items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)]">
            {isUser ? 'You' : 'LEARNVERSE Tutor'}
          </span>
          {msg.status === 'setup_required' && <Badge tone="warning">Setup Required</Badge>}
          {msg.status === 'partial' && <Badge tone="neutral">Stopped</Badge>}
          {Boolean(msg.metadata_json?.sympy_used) && <Badge tone="accent">SymPy Verified</Badge>}
        </div>

        {!isUser && (
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={onCopy}
              aria-label="Copy response"
              className="p-1 rounded-lg text-[var(--lv-ink-subtle)] hover:text-[var(--lv-ink)] cursor-pointer"
              title="Copy response"
            >
              {copied ? (
                <Check className="w-3.5 h-3.5 text-[var(--lv-success)]" />
              ) : (
                <Copy className="w-3.5 h-3.5" />
              )}
            </button>
            {onRetry && (
              <button
                type="button"
                onClick={onRetry}
                aria-label="Retry response"
                className="p-1 rounded-lg text-[var(--lv-ink-subtle)] hover:text-[var(--lv-ink)] cursor-pointer"
                title="Retry"
              >
                <RotateCcw className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
        )}
      </div>

      <RichAcademicText content={msg.content} />

      {!isUser && /```python\s*([\s\S]*?)```/i.test(msg.content) && (
        <CodeSandboxRunner
          initialCode={
            (msg.content.match(/```python\s*([\s\S]*?)```/i)?.[1] || '').trim()
          }
          title="Try This Code in Python Sandbox"
        />
      )}

      {msg.attachments?.length > 0 && (
        <div className="flex flex-wrap gap-1.5 pt-1">
          {msg.attachments.map((att, idx) => (
            <Badge key={idx} tone="neutral">
              <Paperclip className="w-3 h-3" />
              {att.title || 'Attachment'}
            </Badge>
          ))}
        </div>
      )}

      {citations.length > 0 && (
        <div className="pt-2 border-t border-[var(--lv-border)] space-y-2">
          <button
            type="button"
            onClick={onToggleCitations}
            className="flex items-center gap-1.5 text-xs font-medium text-[var(--lv-accent)] cursor-pointer"
          >
            <FileText className="w-3.5 h-3.5" />
            <span>
              {citations.length} Grounded Source{citations.length > 1 ? 's' : ''}
            </span>
            {citationsExpanded ? (
              <ChevronUp className="w-3.5 h-3.5" />
            ) : (
              <ChevronDown className="w-3.5 h-3.5" />
            )}
          </button>

          {citationsExpanded && (
            <div className="space-y-2">
              {citations.map((cit, idx) => (
                <div
                  key={`${cit.document_id}-${idx}`}
                  className="p-3 rounded-xl bg-[var(--lv-surface)] border border-[var(--lv-border)] text-xs space-y-1"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-semibold">
                      [Source {cit.source_index}] {cit.document_title}
                    </span>
                    <span className="text-[11px] text-[var(--lv-ink-subtle)]">
                      {cit.page_number ? `Page ${cit.page_number}` : 'Document'}
                      {cit.section_title ? ` · ${cit.section_title}` : ''}
                    </span>
                  </div>
                  <p className="text-[var(--lv-ink-muted)] leading-relaxed">{cit.excerpt}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
