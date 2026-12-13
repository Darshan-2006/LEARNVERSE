import { useQuery, useQueryClient } from '@tanstack/react-query'
import {
  ArrowDown,
  ArrowUp,
  Download,
  FileText,
  Film,
  Layers,
  Play,
  RefreshCw,
  Save,
  Sparkles,
  Square,
  Subtitles,
  Trash2,
} from 'lucide-react'
import * as React from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { HonestStatusBanner } from '@/components/shared/ErrorBoundary'
import { Badge, Button, Input, LinkButton, Surface, Textarea } from '@/components/ui/primitives'
import {
  curriculumApi,
  documentsApi,
  dynamicKnowledgeApi,
  dynamicLabApi,
  lessonsApi,
  tutorApi,
} from '@/services/learnverseApi'
import { useAppStore } from '@/stores/appStore'
import type { StoryboardScene } from '@/types/api'

type CreationWorkflow =
  | 'topic'
  | 'document'
  | 'conversation'
  | 'lab_scene'
  | 'knowledge_graph'
  | 'custom'

export function VideoStudioPage() {
  const user = useAppStore((s) => s.user)
  const activeSessionId = useAppStore((s) => s.activeSessionId)
  const [searchParams] = useSearchParams()
  const queryClient = useQueryClient()

  const urlSceneId = searchParams.get('scene') || ''
  const urlAssetId = searchParams.get('asset') || ''
  const urlGraphId = searchParams.get('graph') || ''
  const urlConvoId = searchParams.get('conversation') || ''
  const urlTopic = searchParams.get('topic') || ''
  const sessionParam = searchParams.get('session') || activeSessionId

  const [workflow, setWorkflow] = React.useState<CreationWorkflow>(() =>
    urlSceneId
      ? 'lab_scene'
      : urlGraphId
        ? 'knowledge_graph'
        : urlConvoId
          ? 'conversation'
          : 'topic',
  )
  const [title, setTitle] = React.useState(urlTopic)
  const [topicPrompt, setTopicPrompt] = React.useState(urlTopic)
  const [question, setQuestion] = React.useState('')
  const [subjectId, setSubjectId] = React.useState('')
  const [documentId, setDocumentId] = React.useState('')
  const [conversationId, setConversationId] = React.useState(urlConvoId)
  const [sceneId, setSceneId] = React.useState(urlSceneId)
  const [graphId, setGraphId] = React.useState(urlGraphId)
  const [customOutlineText, setCustomOutlineText] = React.useState('')
  const [difficulty, setDifficulty] = React.useState<'foundation' | 'intermediate' | 'advanced'>(
    'intermediate',
  )
  const [language, setLanguage] = React.useState('en')
  const [duration, setDuration] = React.useState(6)
  const [aspectRatio, setAspectRatio] = React.useState<'16:9' | '9:16' | '1:1'>('16:9')
  const [narrationEnabled, setNarrationEnabled] = React.useState(true)
  const [submitting, setSubmitting] = React.useState(false)
  const [error, setError] = React.useState<string | null>(null)
  const [selectedLessonId, setSelectedLessonId] = React.useState<string | null>(
    searchParams.get('lesson'),
  )
  const [activeChapterIdx, setActiveChapterIdx] = React.useState(0)
  const [editableScenes, setEditableScenes] = React.useState<StoryboardScene[]>([])
  const [storyboardDirty, setStoryboardDirty] = React.useState(false)
  const [renderingAction, setRenderingAction] = React.useState(false)
  const [captionsOn, setCaptionsOn] = React.useState(true)

  const [videoBlobUrl, setVideoBlobUrl] = React.useState<string | null>(null)
  const [vttBlobUrl, setVttBlobUrl] = React.useState<string | null>(null)
  const [qaFrameUrls, setQaFrameUrls] = React.useState<string[]>([])

  const subjectsQuery = useQuery({
    queryKey: ['subjects'],
    queryFn: () => curriculumApi.listSubjects(),
  })

  const videoStatusQuery = useQuery({
    queryKey: ['video-status'],
    queryFn: () => lessonsApi.videoStatus(),
  })

  const docsQuery = useQuery({
    queryKey: ['documents'],
    queryFn: () => documentsApi.list(),
    enabled: Boolean(user),
  })

  const convosQuery = useQuery({
    queryKey: ['conversations'],
    queryFn: () => tutorApi.listConversations(),
    enabled: Boolean(user),
  })

  const labScenesQuery = useQuery({
    queryKey: ['video-lab-scenes'],
    queryFn: () => dynamicLabApi.list(),
    enabled: Boolean(user),
  })

  const graphsQuery = useQuery({
    queryKey: ['video-knowledge-graphs'],
    queryFn: () => dynamicKnowledgeApi.list(),
    enabled: Boolean(user),
  })

  const lessonsQuery = useQuery({
    queryKey: ['lessons'],
    queryFn: () => lessonsApi.list(),
    enabled: Boolean(user),
    refetchInterval: (query) => {
      const list = query.state.data?.data ?? []
      const anyActive = list.some((l) =>
        [
          'queued',
          'analysing',
          'planning',
          'storyboarding',
          'generating_assets',
          'generating_narration',
          'composing',
          'rendering',
          'quality_checking',
        ].includes(l.status),
      )
      return anyActive ? 1500 : false
    },
  })

  const lessons = lessonsQuery.data?.data ?? []
  const activeLesson =
    lessons.find((l) => l.id === selectedLessonId) || lessons[0] || undefined

  React.useEffect(() => {
    const sb = activeLesson?.storyboard_json as { scenes?: StoryboardScene[] } | undefined
    if (sb?.scenes && sb.scenes.length > 0) {
      setEditableScenes(sb.scenes)
      setStoryboardDirty(false)
    } else {
      setEditableScenes([])
    }
  }, [activeLesson?.id, activeLesson?.storyboard_json])

  // Load authenticated MP4 and WebVTT blob URLs when active lesson finishes rendering
  const activeId = activeLesson?.id
  const activeStatus = activeLesson?.status
  const activeAssets = activeLesson?.assets

  React.useEffect(() => {
    let cancelled = false
    let localVideoUrl: string | null = null
    let localVttUrl: string | null = null
    const localQaUrls: string[] = []

    async function loadMedia() {
      setVideoBlobUrl(null)
      setVttBlobUrl(null)
      setQaFrameUrls([])
      if (!activeId || activeStatus !== 'completed') return
      const hasVideo = activeAssets?.some((a) => a.asset_type === 'video_mp4')
      const hasVtt = activeAssets?.some((a) => a.asset_type === 'captions_vtt')
      const qaTypes = (activeAssets ?? [])
        .map((a) => a.asset_type)
        .filter((t) => t.startsWith('qa_frame_'))
        .sort()
      try {
        if (hasVideo) {
          localVideoUrl = await lessonsApi.fetchMediaBlobUrl(activeId, 'video_mp4')
          if (!cancelled) setVideoBlobUrl(localVideoUrl)
        }
        if (hasVtt) {
          localVttUrl = await lessonsApi.fetchMediaBlobUrl(activeId, 'captions_vtt')
          if (!cancelled) setVttBlobUrl(localVttUrl)
        }
        for (const qt of qaTypes.slice(0, 4)) {
          const u = await lessonsApi.fetchMediaBlobUrl(activeId, qt)
          localQaUrls.push(u)
        }
        if (!cancelled) setQaFrameUrls(localQaUrls)
      } catch {
        // Ignore transient cleanup race
      }
    }

    loadMedia()
    return () => {
      cancelled = true
      if (localVideoUrl) URL.revokeObjectURL(localVideoUrl)
      if (localVttUrl) URL.revokeObjectURL(localVttUrl)
      localQaUrls.forEach((u) => URL.revokeObjectURL(u))
    }
  }, [activeId, activeStatus, activeAssets])

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!user) return
    setSubmitting(true)
    setError(null)
    try {
      const customOutline = customOutlineText
        .split('\n')
        .map((s) => s.trim())
        .filter(Boolean)
      const res = await lessonsApi.create({
        title,
        topic_prompt: topicPrompt,
        learning_question: question || null,
        subject_id: subjectId || null,
        source_document_id: workflow === 'document' && documentId ? documentId : documentId || null,
        source_conversation_id:
          workflow === 'conversation' && conversationId ? conversationId : null,
        session_id: sessionParam || null,
        source_scene_id: workflow === 'lab_scene' && sceneId ? sceneId : null,
        source_asset_id: workflow === 'lab_scene' && urlAssetId ? urlAssetId : null,
        source_graph_id: workflow === 'knowledge_graph' && graphId ? graphId : null,
        custom_outline: customOutline,
        difficulty_level: difficulty,
        language,
        target_duration_minutes: duration,
        aspect_ratio: aspectRatio,
        narration_enabled: narrationEnabled,
      })
      setSelectedLessonId(res.data.lesson.id)
      setActiveChapterIdx(0)
      setTitle('')
      setTopicPrompt('')
      setQuestion('')
      await queryClient.invalidateQueries({ queryKey: ['lessons'] })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to generate lesson storyboard.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleSaveStoryboard = async () => {
    if (!activeLesson) return
    setError(null)
    try {
      await lessonsApi.updateStoryboard(activeLesson.id, { scenes: editableScenes })
      setStoryboardDirty(false)
      await queryClient.invalidateQueries({ queryKey: ['lessons'] })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save storyboard.')
    }
  }

  const handleStartRender = async () => {
    if (!activeLesson) return
    setRenderingAction(true)
    setError(null)
    try {
      if (storyboardDirty) {
        await lessonsApi.updateStoryboard(activeLesson.id, { scenes: editableScenes })
        setStoryboardDirty(false)
      }
      await lessonsApi.render(activeLesson.id, false)
      await queryClient.invalidateQueries({ queryKey: ['lessons'] })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to start render.')
    } finally {
      setRenderingAction(false)
    }
  }

  const handleCancelRender = async () => {
    if (!activeLesson) return
    await lessonsApi.cancelRender(activeLesson.id)
    await queryClient.invalidateQueries({ queryKey: ['lessons'] })
  }

  const moveScene = (index: number, delta: -1 | 1) => {
    const target = index + delta
    if (target < 0 || target >= editableScenes.length) return
    const next = [...editableScenes]
    const [removed] = next.splice(index, 1)
    next.splice(target, 0, removed)
    setEditableScenes(next)
    setStoryboardDirty(true)
  }

  const isActiveRendering = Boolean(
    activeLesson &&
      [
        'queued',
        'analysing',
        'planning',
        'storyboarding',
        'generating_assets',
        'generating_narration',
        'composing',
        'rendering',
        'quality_checking',
      ].includes(activeLesson.status),
  )

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-semibold">Video Lesson Studio</h1>
          <p className="text-sm text-[var(--lv-ink-muted)]">
            Generate grounded educational storyboards, edit scenes, synthesize Manim + motion
            animations, and export synchronized MP4 videos with captions.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Badge tone={videoStatusQuery.data?.data?.pipeline_ready ? 'cyan' : 'warning'}>
            <Sparkles className="w-3 h-3" />
            {videoStatusQuery.data?.data?.manim_available ? 'Manim CE + FFmpeg Ready' : 'FFmpeg Ready'}
          </Badge>
        </div>
      </div>

      {videoStatusQuery.data?.data && (
        <HonestStatusBanner
          title="Educational Video Synthesis Pipeline Active"
          description={
            videoStatusQuery.data.data.tts?.configured
              ? `Engines: ${videoStatusQuery.data.data.planned_engines.join(' · ')}`
              : `Visual & caption rendering ready (${videoStatusQuery.data.data.planned_engines.join(' · ')}). Narration unavailable if TTS offline.`
          }
          stageLabel={videoStatusQuery.data.data.remotion_mode || 'prompt_03_active'}
          action={
            !user ? (
              <LinkButton to="/auth" size="sm">
                Sign in to create & render
              </LinkButton>
            ) : undefined
          }
        />
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Creation Workflows Form */}
        <Surface className="lg:col-span-5 p-6 space-y-4 h-fit">
          <div className="space-y-2">
            <h2 className="font-display text-xl font-semibold">Create Educational Video</h2>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-1.5">
              {[
                { id: 'topic', label: 'Topic' },
                { id: 'document', label: 'Document RAG' },
                { id: 'conversation', label: 'Tutor Chat' },
                { id: 'lab_scene', label: 'From 3D Model' },
                { id: 'knowledge_graph', label: 'From Knowledge Map' },
                { id: 'custom', label: 'Custom Outline' },
              ].map((w) => (
                <button
                  key={w.id}
                  type="button"
                  onClick={() => setWorkflow(w.id as CreationWorkflow)}
                  className={`py-1.5 px-2 rounded-lg text-xs font-medium border cursor-pointer transition-colors ${
                    workflow === w.id
                      ? 'bg-[var(--lv-accent-soft)] text-[var(--lv-accent)] border-[var(--lv-accent)]/40'
                      : 'border-[var(--lv-border)] text-[var(--lv-ink-muted)]'
                  }`}
                >
                  {w.label}
                </button>
              ))}
            </div>
          </div>

          <form onSubmit={handleCreate} className="space-y-3.5">
            <div className="space-y-1">
              <label className="text-xs font-medium text-[var(--lv-ink-muted)]">Lesson title</label>
              <Input
                required
                minLength={2}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Eigenvalues as Geometric Transformations"
              />
            </div>

            <div className="space-y-1">
              <label className="text-xs font-medium text-[var(--lv-ink-muted)]">
                Topic & visual goals
              </label>
              <Textarea
                required
                rows={3}
                value={topicPrompt}
                onChange={(e) => setTopicPrompt(e.target.value)}
                placeholder="Explain invariant subspaces, determinant scaling, and eigenvectors visually..."
              />
            </div>

            <div className="space-y-1">
              <label className="text-xs font-medium text-[var(--lv-ink-muted)]">
                Guiding student question (optional)
              </label>
              <Input
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Why do some vectors only stretch under a linear map?"
              />
            </div>

            {workflow === 'lab_scene' && (
              <div className="space-y-1">
                <label className="text-xs font-medium text-[var(--lv-ink-muted)]">
                  Source Interactive 3D Lab Model
                </label>
                <select
                  value={sceneId}
                  onChange={(e) => setSceneId(e.target.value)}
                  disabled={!user}
                  className="w-full h-10 px-3 rounded-xl text-xs bg-[var(--lv-surface)] border border-[var(--lv-border-strong)]"
                >
                  <option value="">Select 3D Lab model...</option>
                  {(labScenesQuery.data?.data ?? []).map((sc) => (
                    <option key={sc.id} value={sc.id}>
                      {sc.title} ({sc.domain})
                    </option>
                  ))}
                </select>
              </div>
            )}

            {workflow === 'knowledge_graph' && (
              <div className="space-y-1">
                <label className="text-xs font-medium text-[var(--lv-ink-muted)]">
                  Source Dynamic Concept Map
                </label>
                <select
                  value={graphId}
                  onChange={(e) => setGraphId(e.target.value)}
                  disabled={!user}
                  className="w-full h-10 px-3 rounded-xl text-xs bg-[var(--lv-surface)] border border-[var(--lv-border-strong)]"
                >
                  <option value="">Select Knowledge Map...</option>
                  {(graphsQuery.data?.data ?? []).map((g) => (
                    <option key={g.id} value={g.id}>
                      {g.title}
                    </option>
                  ))}
                </select>
              </div>
            )}

            {workflow === 'custom' && (
              <div className="space-y-1">
                <label className="text-xs font-medium text-[var(--lv-ink-muted)]">
                  Custom Chapter / Scene Outline (one per line)
                </label>
                <Textarea
                  rows={3}
                  value={customOutlineText}
                  onChange={(e) => setCustomOutlineText(e.target.value)}
                  placeholder={'Scene 1: Visual intuition\nScene 2: Core governing law\nScene 3: Real-world failure mode'}
                />
              </div>
            )}

            {workflow === 'conversation' && (
              <div className="space-y-1">
                <label className="text-xs font-medium text-[var(--lv-ink-muted)]">
                  Source AI Tutor Conversation
                </label>
                <select
                  value={conversationId}
                  onChange={(e) => setConversationId(e.target.value)}
                  disabled={!user}
                  className="w-full h-10 px-3 rounded-xl text-xs bg-[var(--lv-surface)] border border-[var(--lv-border-strong)]"
                >
                  <option value="">Select tutor thread...</option>
                  {(convosQuery.data?.data ?? []).map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.title}
                    </option>
                  ))}
                </select>
              </div>
            )}

            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1">
                <label className="text-xs font-medium text-[var(--lv-ink-muted)]">Subject</label>
                <select
                  value={subjectId}
                  onChange={(e) => setSubjectId(e.target.value)}
                  className="w-full h-10 px-3 rounded-xl text-xs bg-[var(--lv-surface)] border border-[var(--lv-border-strong)]"
                >
                  <option value="">General</option>
                  {(subjectsQuery.data?.data ?? []).map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="space-y-1">
                <label className="text-xs font-medium text-[var(--lv-ink-muted)]">
                  Source document
                </label>
                <select
                  value={documentId}
                  onChange={(e) => setDocumentId(e.target.value)}
                  disabled={!user}
                  className="w-full h-10 px-3 rounded-xl text-xs bg-[var(--lv-surface)] border border-[var(--lv-border-strong)]"
                >
                  <option value="">None attached</option>
                  {(docsQuery.data?.data ?? []).map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.title}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-2.5">
              <div className="space-y-1">
                <label className="text-xs font-medium text-[var(--lv-ink-muted)]">Difficulty</label>
                <select
                  value={difficulty}
                  onChange={(e) =>
                    setDifficulty(e.target.value as 'foundation' | 'intermediate' | 'advanced')
                  }
                  className="w-full h-10 px-2 rounded-xl text-xs bg-[var(--lv-surface)] border border-[var(--lv-border-strong)]"
                >
                  <option value="foundation">Foundation</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="advanced">Advanced</option>
                </select>
              </div>
              <div className="space-y-1">
                <label className="text-xs font-medium text-[var(--lv-ink-muted)]">Aspect</label>
                <select
                  value={aspectRatio}
                  onChange={(e) => setAspectRatio(e.target.value as '16:9' | '9:16' | '1:1')}
                  className="w-full h-10 px-2 rounded-xl text-xs bg-[var(--lv-surface)] border border-[var(--lv-border-strong)]"
                >
                  <option value="16:9">16:9</option>
                  <option value="9:16">9:16</option>
                  <option value="1:1">1:1</option>
                </select>
              </div>
              <div className="space-y-1">
                <label className="text-xs font-medium text-[var(--lv-ink-muted)]">Duration</label>
                <Input
                  type="number"
                  min={2}
                  max={60}
                  value={duration}
                  onChange={(e) => setDuration(Number(e.target.value) || 6)}
                />
              </div>
            </div>

            <div className="flex items-center justify-between text-xs pt-1">
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={narrationEnabled}
                  onChange={(e) => setNarrationEnabled(e.target.checked)}
                />
                <span>Synthesize spoken narration when TTS available</span>
              </label>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="px-2 py-1 rounded-lg bg-[var(--lv-surface)] border border-[var(--lv-border)]"
              >
                <option value="en">EN</option>
                <option value="es">ES</option>
                <option value="fr">FR</option>
              </select>
            </div>

            {error && <p className="text-xs text-[var(--lv-danger)]">{error}</p>}

            <Button type="submit" className="w-full" disabled={!user || submitting}>
              <Film className="w-4 h-4" />
              {submitting ? 'Generating storyboard...' : 'Create Lesson Blueprint'}
            </Button>
          </form>
        </Surface>

        {/* Lesson Workspace: Player, Render Progress & Storyboard Editor */}
        <div className="lg:col-span-7 space-y-5">
          {lessons.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {lessons.map((l) => (
                <button
                  key={l.id}
                  type="button"
                  onClick={() => {
                    setSelectedLessonId(l.id)
                    setActiveChapterIdx(0)
                  }}
                  className={`px-3 py-1.5 rounded-xl text-xs font-medium border cursor-pointer transition-colors ${
                    activeLesson?.id === l.id
                      ? 'bg-[var(--lv-accent-soft)] text-[var(--lv-accent)] border-[var(--lv-accent)]/30'
                      : 'lv-surface text-[var(--lv-ink-muted)]'
                  }`}
                >
                  {l.title}
                </button>
              ))}
            </div>
          )}

          <Surface className="p-6 space-y-5">
            {/* Real Video Player or Render Progress Viewport */}
            {activeLesson && activeLesson.status === 'completed' && videoBlobUrl ? (
              <div className="space-y-3">
                <div className="rounded-2xl overflow-hidden bg-black border border-white/10">
                  <video
                    key={videoBlobUrl}
                    src={videoBlobUrl}
                    controls
                    playsInline
                    className="w-full aspect-video"
                  >
                    {captionsOn && vttBlobUrl && (
                      <track
                        kind="subtitles"
                        src={vttBlobUrl}
                        srcLang={activeLesson.language || 'en'}
                        label="Synchronized Captions"
                        default
                      />
                    )}
                  </video>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone="cyan">
                      Rendered MP4 · {(activeLesson.duration_seconds ?? 0).toFixed(1)}s
                    </Badge>
                    {activeLesson.metadata_json?.narration_available ? (
                      <Badge tone="accent">Audio + Ambient Muxed</Badge>
                    ) : (
                      <Badge tone="neutral">Visual + Captions (TTS Unconfigured)</Badge>
                    )}
                    {Boolean(activeLesson.metadata_json?.shared_scene_reused || activeLesson.source_scene_id) && (
                      <Badge tone="success">Shared 3D Lab Asset Reused</Badge>
                    )}
                    {Number(activeLesson.metadata_json?.webgl_3d_clips_used ?? 0) > 0 && (
                      <Badge tone="neutral">
                        WebGL 3D Clips: {Number(activeLesson.metadata_json?.webgl_3d_clips_used)}
                      </Badge>
                    )}
                    {Number(activeLesson.metadata_json?.manim_clips_used ?? 0) > 0 && (
                      <Badge tone="neutral">
                        Manim CE Clips: {Number(activeLesson.metadata_json?.manim_clips_used)}
                      </Badge>
                    )}
                    {Boolean(activeLesson.metadata_json?.qa_verified) && (
                      <Badge tone="success">Visual QA Passed</Badge>
                    )}
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => setCaptionsOn((v) => !v)}
                    >
                      <Subtitles className="w-3.5 h-3.5" />
                      {captionsOn ? 'Captions On' : 'Captions Off'}
                    </Button>
                    <Button
                      size="sm"
                      onClick={() =>
                        lessonsApi.downloadMedia(
                          activeLesson.id,
                          'video_mp4',
                          `${activeLesson.title.replace(/\s+/g, '-').toLowerCase()}.mp4`,
                        )
                      }
                    >
                      <Download className="w-3.5 h-3.5" />
                      Download MP4
                    </Button>
                    {vttBlobUrl && (
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() =>
                          lessonsApi.downloadMedia(
                            activeLesson.id,
                            'captions_vtt',
                            `${activeLesson.title.replace(/\s+/g, '-').toLowerCase()}.vtt`,
                          )
                        }
                      >
                        VTT
                      </Button>
                    )}
                  </div>
                </div>

                {qaFrameUrls.length > 0 && (
                  <div className="space-y-1.5 rounded-xl border border-[var(--lv-border)] bg-[var(--lv-surface-muted)] p-3">
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)]">
                      Automated Visual QC Frame Samples ({qaFrameUrls.length} frames verified)
                    </p>
                    <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                      {qaFrameUrls.map((url, idx) => (
                        <img
                          key={url}
                          src={url}
                          alt={`QA sample frame ${idx + 1}`}
                          className="aspect-video w-full rounded-lg border border-[var(--lv-border)] object-cover"
                        />
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="aspect-video rounded-2xl bg-[#0b1220] text-slate-100 p-6 flex flex-col items-center justify-center text-center border border-white/10 space-y-3">
                <div className="w-12 h-12 rounded-2xl bg-white/10 flex items-center justify-center">
                  <Film className="w-6 h-6 text-sky-400" />
                </div>
                <div className="space-y-1 max-w-md">
                  <p className="text-sm font-semibold">
                    {activeLesson ? activeLesson.title : 'Lesson Video Viewport'}
                  </p>
                  <p className="text-xs text-slate-300 leading-relaxed">
                    {activeLesson
                      ? activeLesson.error_message ||
                        'Edit storyboard scenes below or start rendering to produce a playable MP4 with synchronized captions.'
                      : 'Create a lesson storyboard on the left using a Topic, Library Document, or Tutor Conversation.'}
                  </p>
                </div>

                {activeLesson && (
                  <div className="w-full max-w-sm space-y-2">
                    <div className="flex items-center justify-between text-[11px] text-slate-300">
                      <span className="capitalize">Stage: {activeLesson.status.replace('_', ' ')}</span>
                      <span className="font-mono-code">{activeLesson.render_progress ?? 0}%</span>
                    </div>
                    <div className="h-1.5 w-full rounded-full bg-white/10 overflow-hidden">
                      <div
                        className="h-full bg-sky-400 transition-all"
                        style={{ width: `${activeLesson.render_progress ?? 20}%` }}
                      />
                    </div>
                    <div className="flex items-center justify-center gap-2 pt-2">
                      {!isActiveRendering ? (
                        <Button size="sm" onClick={handleStartRender} disabled={renderingAction}>
                          <Play className="w-3.5 h-3.5" />
                          Render MP4 Video
                        </Button>
                      ) : (
                        <Button size="sm" variant="secondary" onClick={handleCancelRender}>
                          <Square className="w-3.5 h-3.5" />
                          Cancel Render
                        </Button>
                      )}
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={async () => {
                          await lessonsApi.remove(activeLesson.id)
                          setSelectedLessonId(null)
                          await queryClient.invalidateQueries({ queryKey: ['lessons'] })
                        }}
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </Button>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Storyboard Scene Editor + Chapters + Transcript */}
            {activeLesson && (
              <div className="space-y-5">
                {editableScenes.length > 0 && (
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)]">
                        <Layers className="w-3.5 h-3.5" />
                        Interactive Storyboard ({editableScenes.length} Scenes)
                      </div>
                      <div className="flex items-center gap-2">
                        {storyboardDirty && (
                          <Button size="sm" variant="secondary" onClick={handleSaveStoryboard}>
                            <Save className="w-3.5 h-3.5" />
                            Save Storyboard
                          </Button>
                        )}
                        {activeLesson.status === 'completed' && (
                          <Button size="sm" variant="secondary" onClick={handleStartRender}>
                            <RefreshCw className="w-3.5 h-3.5" />
                            Re-render MP4
                          </Button>
                        )}
                      </div>
                    </div>

                    <div className="space-y-2.5">
                      {editableScenes.map((sc, idx) => (
                        <div
                          key={sc.scene_id}
                          className={`p-3.5 rounded-xl border space-y-2 ${
                            activeChapterIdx === idx
                              ? 'border-[var(--lv-accent)] bg-[var(--lv-accent-soft)]'
                              : 'border-[var(--lv-border)]'
                          }`}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <button
                              type="button"
                              className="text-xs font-semibold text-left cursor-pointer"
                              onClick={() => setActiveChapterIdx(idx)}
                            >
                              {idx + 1}. {sc.title}
                            </button>
                            <div className="flex flex-wrap items-center gap-1.5">
                              <Badge tone="neutral">{sc.visual_type.replace('_', ' ')}</Badge>
                              {sc.camera_shot && (
                                <Badge tone="accent">{sc.camera_shot.replace('_', ' ')}</Badge>
                              )}
                              {sc.cutaway && <Badge tone="cyan">Cutaway</Badge>}
                              {(sc.exploded_factor ?? 0) > 0.1 && (
                                <Badge tone="cyan">Exploded {sc.exploded_factor?.toFixed(1)}×</Badge>
                              )}
                              <Input
                                type="number"
                                min={3}
                                max={60}
                                value={sc.duration_seconds}
                                aria-label={`Duration scene ${idx + 1}`}
                                onChange={(e) => {
                                  const val = Math.max(3, Math.min(60, Number(e.target.value) || 4))
                                  setEditableScenes((prev) =>
                                    prev.map((item, j) =>
                                      j === idx ? { ...item, duration_seconds: val } : item,
                                    ),
                                  )
                                  setStoryboardDirty(true)
                                }}
                                className="w-14 h-7 text-xs px-1.5"
                              />
                              <button
                                type="button"
                                aria-label="Move scene up"
                                onClick={() => moveScene(idx, -1)}
                                className="p-1 rounded hover:bg-[var(--lv-surface-muted)] cursor-pointer"
                              >
                                <ArrowUp className="w-3.5 h-3.5" />
                              </button>
                              <button
                                type="button"
                                aria-label="Move scene down"
                                onClick={() => moveScene(idx, 1)}
                                className="p-1 rounded hover:bg-[var(--lv-surface-muted)] cursor-pointer"
                              >
                                <ArrowDown className="w-3.5 h-3.5" />
                              </button>
                            </div>
                          </div>

                          <Textarea
                            rows={2}
                            value={sc.narration}
                            aria-label={`Narration scene ${idx + 1}`}
                            onChange={(e) => {
                              const val = e.target.value
                              setEditableScenes((prev) =>
                                prev.map((item, j) =>
                                  j === idx ? { ...item, narration: val } : item,
                                ),
                              )
                              setStoryboardDirty(true)
                            }}
                          />
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2 border-t border-[var(--lv-border)]">
                  <div className="space-y-2">
                    <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)]">
                      <FileText className="w-3.5 h-3.5" />
                      Transcript & Narration
                    </div>
                    <div className="p-3.5 rounded-xl bg-[var(--lv-surface-muted)] text-xs text-[var(--lv-ink-muted)] leading-relaxed whitespace-pre-wrap max-h-40 overflow-y-auto">
                      {activeLesson.transcript}
                    </div>
                  </div>

                  <div className="space-y-2">
                    <p className="text-xs font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)]">
                      Related Questions
                    </p>
                    <div className="space-y-1.5">
                      {activeLesson.related_questions.map((q, i) => (
                        <Link
                          key={i}
                          to={`/tutor?prompt=${encodeURIComponent(q)}`}
                          className="block p-2.5 rounded-xl border border-[var(--lv-border)] hover:border-[var(--lv-accent)] text-xs text-[var(--lv-ink)] transition-colors"
                        >
                          {q}
                        </Link>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </Surface>
        </div>
      </div>
    </div>
  )
}
