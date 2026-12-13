import { apiRequest } from '@/services/apiClient'
import { useAppStore } from '@/stores/appStore'
import type {
  AnalyticsSummary,
  ApiResponse,
  AuthPayload,
  CollectionItem,
  Conversation,
  DocumentItem,
  DocumentQueryHit,
  DynamicExperienceLaunchResult,
  DynamicKnowledgeGraph,
  DynamicLabEvaluateResult,
  DynamicLabExperience,
  DynamicQuizItem,
  DynamicQuizSubmitResult,
  KnowledgeGraphData,
  LearningSession,
  LessonItem,
  PaginatedResponse,
  ProviderStatus,
  PythonSandboxResult,
  QuizAttempt,
  QuizItem,
  SavedLibraryItem,
  SimulationItem,
  SimulationSavedState,
  StoryboardScene,
  Subject,
  TopicNode,
  TutorCitation,
  TutorEngineStatus,
  TutorMessage,
  TutorMode,
  User,
  UserPreference,
  Course,
} from '@/types/api'

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1'

export const authApi = {
  register: (payload: { email: string; full_name: string; password: string }) =>
    apiRequest<ApiResponse<AuthPayload>>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  login: (payload: { email: string; password: string }) =>
    apiRequest<ApiResponse<AuthPayload>>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  logout: (refresh_token: string) =>
    apiRequest<ApiResponse<{ logged_out: boolean }>>('/auth/logout', {
      method: 'POST',
      body: JSON.stringify({ refresh_token }),
    }),
  me: () => apiRequest<ApiResponse<User>>('/auth/me'),
}

export const usersApi = {
  updateProfile: (payload: { full_name?: string; bio?: string; avatar_url?: string }) =>
    apiRequest<ApiResponse<User>>('/users/me', {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  updatePreferences: (payload: Partial<UserPreference>) =>
    apiRequest<ApiResponse<UserPreference>>('/users/me/preferences', {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  listProviders: () => apiRequest<ApiResponse<ProviderStatus[]>>('/users/me/providers'),
  saveProviderCredential: (payload: {
    provider: string
    api_key?: string
    base_url?: string
    custom_model?: string
    is_active?: boolean
  }) =>
    apiRequest<ApiResponse<Record<string, unknown>>>('/users/me/providers', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  deleteProviderCredential: (provider: string) =>
    apiRequest<ApiResponse<{ deleted: boolean }>>(`/users/me/providers/${provider}`, {
      method: 'DELETE',
    }),
}

export const curriculumApi = {
  listSubjects: () => apiRequest<PaginatedResponse<Subject>>('/subjects?page_size=50'),
  listCourses: (subjectId?: string) =>
    apiRequest<PaginatedResponse<Course>>(
      `/courses?page_size=50${subjectId ? `&subject_id=${subjectId}` : ''}`,
    ),
  listTopics: (subjectId?: string) =>
    apiRequest<PaginatedResponse<TopicNode>>(
      `/topics?page_size=50${subjectId ? `&subject_id=${subjectId}` : ''}`,
    ),
  getKnowledgeGraph: (subjectId?: string) =>
    apiRequest<ApiResponse<KnowledgeGraphData>>(
      `/knowledge/graph${subjectId ? `?subject_id=${subjectId}` : ''}`,
    ),
}

export interface StreamCallbacks {
  onStatus?: (data: {
    conversation_id: string
    intent?: string
    graph_path?: string[]
    retrieved_chunks?: number
    sympy_used?: boolean
    provider?: string
    model?: string
    configured?: boolean
  }) => void
  onToken?: (delta: string) => void
  onError?: (err: { code?: string; message: string }) => void
  onDone?: (data: {
    status: string
    message_id?: string
    citations?: TutorCitation[]
    metrics?: Record<string, unknown>
  }) => void
}

export const tutorApi = {
  getStatus: () => apiRequest<ApiResponse<TutorEngineStatus>>('/tutor/status'),
  listProviders: () => apiRequest<ApiResponse<ProviderStatus[]>>('/tutor/providers'),
  listConversations: (q?: string) =>
    apiRequest<PaginatedResponse<Conversation>>(
      `/conversations?page_size=50${q ? `&q=${encodeURIComponent(q)}` : ''}`,
    ),
  createConversation: (payload: {
    title: string
    subject_id?: string | null
    session_id?: string | null
    tutor_mode: TutorMode
    custom_instruction?: string | null
  }) =>
    apiRequest<ApiResponse<Conversation>>('/conversations', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateConversation: (
    id: string,
    payload: { title?: string; tutor_mode?: TutorMode; custom_instruction?: string | null },
  ) =>
    apiRequest<ApiResponse<Conversation>>(`/conversations/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  getConversation: (id: string) => apiRequest<ApiResponse<Conversation>>(`/conversations/${id}`),
  deleteConversation: (id: string) =>
    apiRequest<ApiResponse<{ deleted: boolean }>>(`/conversations/${id}`, { method: 'DELETE' }),
  sendMessage: (
    conversationId: string,
    payload: {
      content: string
      tutor_mode?: TutorMode
      custom_instruction?: string | null
      attachment_ids?: string[]
      selected_document_ids?: string[]
      provider?: string
      model?: string
    },
  ) =>
    apiRequest<
      ApiResponse<{
        user_message: TutorMessage
        assistant_message: TutorMessage
        system_notice: TutorMessage
        engine_status: TutorEngineStatus
      }>
    >(`/tutor/conversations/${conversationId}/messages`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  cancelStream: (conversationId: string) =>
    apiRequest<ApiResponse<{ cancelled: boolean }>>(
      `/tutor/conversations/${conversationId}/cancel`,
      { method: 'POST' },
    ),
  streamMessage: async (
    conversationId: string,
    payload: {
      content: string
      tutor_mode?: TutorMode
      custom_instruction?: string | null
      attachment_ids?: string[]
      selected_document_ids?: string[]
      provider?: string
      model?: string
    },
    callbacks: StreamCallbacks,
    signal?: AbortSignal,
  ) => {
    const { accessToken } = useAppStore.getState()
    const res = await fetch(`${API_BASE}/tutor/conversations/${conversationId}/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
      },
      body: JSON.stringify(payload),
      signal,
    })

    if (!res.ok || !res.body) {
      const errJson = await res.json().catch(() => null)
      throw new Error(errJson?.error?.message || `Streaming request failed (${res.status})`)
    }

    const reader = res.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    const dispatchBlock = (block: string) => {
      let eventName = 'message'
      const dataLines: string[] = []
      for (const rawLine of block.split(/\r?\n/)) {
        if (rawLine.startsWith('event:')) {
          eventName = rawLine.slice(6).trim()
        } else if (rawLine.startsWith('data:')) {
          dataLines.push(rawLine.slice(5).trim())
        }
      }
      if (dataLines.length === 0) return
      const dataRaw = dataLines.join('\n')
      try {
        const parsed = JSON.parse(dataRaw)
        if (eventName === 'status') callbacks.onStatus?.(parsed)
        else if (eventName === 'token') callbacks.onToken?.(parsed.delta || '')
        else if (eventName === 'error') callbacks.onError?.(parsed)
        else if (eventName === 'done') callbacks.onDone?.(parsed)
      } catch {
        // Ignore malformed SSE fragment
      }
    }

    while (true) {
      const { value, done } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const parts = buffer.split(/\r?\n\r?\n/)
      buffer = parts.pop() || ''
      for (const block of parts) {
        if (block.trim()) dispatchBlock(block)
      }
    }
    if (buffer.trim()) {
      dispatchBlock(buffer)
    }
  },
}

export const documentsApi = {
  list: (subjectId?: string) =>
    apiRequest<PaginatedResponse<DocumentItem>>(
      `/documents?page_size=50${subjectId ? `&subject_id=${subjectId}` : ''}`,
    ),
  upload: (file: File, title?: string, subjectId?: string) => {
    const form = new FormData()
    form.append('file', file)
    if (title) form.append('title', title)
    if (subjectId) form.append('subject_id', subjectId)
    return apiRequest<ApiResponse<{ document: DocumentItem; job: Record<string, unknown> }>>(
      '/documents/upload',
      { method: 'POST', body: form },
    )
  },
  reprocess: (id: string) =>
    apiRequest<ApiResponse<{ document: DocumentItem; job: Record<string, unknown> }>>(
      `/documents/${id}/reprocess`,
      { method: 'POST' },
    ),
  query: (payload: { query: string; document_ids?: string[]; top_k?: number }) =>
    apiRequest<ApiResponse<DocumentQueryHit[]>>('/documents/query', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  remove: (id: string) =>
    apiRequest<ApiResponse<{ deleted: boolean }>>(`/documents/${id}`, { method: 'DELETE' }),
}

export const lessonsApi = {
  list: () => apiRequest<PaginatedResponse<LessonItem>>('/lessons?page_size=50'),
  get: (id: string) => apiRequest<ApiResponse<LessonItem>>(`/lessons/${id}`),
  create: (payload: {
    title: string
    topic_prompt: string
    learning_question?: string | null
    subject_id?: string | null
    source_document_id?: string | null
    source_conversation_id?: string | null
    session_id?: string | null
    source_scene_id?: string | null
    source_asset_id?: string | null
    source_graph_id?: string | null
    custom_outline?: string[]
    difficulty_level: 'foundation' | 'intermediate' | 'advanced'
    language: string
    target_duration_minutes: number
    aspect_ratio?: '16:9' | '9:16' | '1:1'
    visual_style?: string
    narration_enabled?: boolean
    narration_voice?: string
    auto_render?: boolean
  }) =>
    apiRequest<ApiResponse<{ lesson: LessonItem; job: Record<string, unknown> }>>('/lessons', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateStoryboard: (
    id: string,
    payload: {
      scenes: StoryboardScene[]
      aspect_ratio?: '16:9' | '9:16' | '1:1'
      narration_enabled?: boolean
    },
  ) =>
    apiRequest<ApiResponse<LessonItem>>(`/lessons/${id}/storyboard`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  regenerateScene: (id: string, sceneId: string, instruction?: string) =>
    apiRequest<ApiResponse<LessonItem>>(`/lessons/${id}/scenes/${sceneId}/regenerate`, {
      method: 'POST',
      body: JSON.stringify({ instruction: instruction || null }),
    }),
  render: (id: string, sync = false) =>
    apiRequest<ApiResponse<{ lesson: LessonItem; job: Record<string, unknown> }>>(
      `/lessons/${id}/render${sync ? '?sync=true' : ''}`,
      { method: 'POST' },
    ),
  cancelRender: (id: string) =>
    apiRequest<ApiResponse<{ cancelled: boolean }>>(`/lessons/${id}/cancel`, {
      method: 'POST',
    }),
  getStatus: (id: string) =>
    apiRequest<
      ApiResponse<{
        id: string
        status: string
        render_progress: number
        duration_seconds: number | null
        error_message: string | null
        metadata_json: Record<string, unknown>
        assets: Array<{ id: string; asset_type: string; mime_type: string; status: string }>
      }>
    >(`/lessons/${id}/status`),
  fetchMediaBlobUrl: async (id: string, assetType: string): Promise<string> => {
    const { accessToken } = useAppStore.getState()
    const res = await fetch(`${API_BASE}/lessons/${id}/media/${assetType}`, {
      headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : {},
    })
    if (!res.ok) {
      throw new Error(`Unable to fetch ${assetType} (${res.status})`)
    }
    const blob = await res.blob()
    return URL.createObjectURL(blob)
  },
  downloadMedia: async (id: string, assetType: string, filename: string) => {
    const { accessToken } = useAppStore.getState()
    const res = await fetch(`${API_BASE}/lessons/${id}/media/${assetType}?download=true`, {
      headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : {},
    })
    if (!res.ok) throw new Error(`Download failed (${res.status})`)
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    document.body.appendChild(a)
    a.click()
    a.remove()
    setTimeout(() => URL.revokeObjectURL(url), 5000)
  },
  remove: (id: string) =>
    apiRequest<ApiResponse<{ deleted: boolean }>>(`/lessons/${id}`, { method: 'DELETE' }),
  videoStatus: () =>
    apiRequest<
      ApiResponse<{
        pipeline_ready: boolean
        stage: string
        ffmpeg_available?: boolean
        manim_available?: boolean
        remotion_mode?: string
        tts?: { configured: boolean; provider: string; reason?: string | null }
        planned_engines: string[]
        message?: string
      }>
    >('/video/status'),
}

export const laboratoryApi = {
  listSimulations: () => apiRequest<PaginatedResponse<SimulationItem>>('/simulations?page_size=50'),
  calculate: (slug: string, parameters: Record<string, number>) =>
    apiRequest<
      ApiResponse<{
        params: Record<string, number>
        outputs: Array<{ label: string; value: string; numeric: number }>
        summary: string
      }>
    >(`/simulations/${slug}/calculate`, {
      method: 'POST',
      body: JSON.stringify({ parameters }),
    }),
  listStates: (slug: string) =>
    apiRequest<ApiResponse<SimulationSavedState[]>>(`/simulations/${slug}/states`),
  saveState: (
    slug: string,
    payload: { title: string; parameters: Record<string, number>; notes?: string },
  ) =>
    apiRequest<ApiResponse<SimulationSavedState>>(`/simulations/${slug}/states`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  deleteState: (stateId: string) =>
    apiRequest<ApiResponse<{ deleted: boolean }>>(`/simulations/states/${stateId}`, {
      method: 'DELETE',
    }),
  getStatus: () =>
    apiRequest<
      ApiResponse<{
        threejs_interactive_ready: boolean
        procedural_simulations_count: number
        ai_generated_3d_pipeline_ready: boolean
        planned_engines: string[]
        generative_3d?: Record<string, unknown>
      }>
    >('/visualizations/status'),
}

export const practiceApi = {
  listQuizzes: () => apiRequest<PaginatedResponse<QuizItem>>('/quizzes?page_size=50'),
  submitAttempt: (
    quizId: string,
    payload: {
      mode: 'practice' | 'exam' | 'flashcard'
      answers: Array<{ question_id: string; selected_answer: string }>
    },
  ) =>
    apiRequest<ApiResponse<QuizAttempt>>(`/quizzes/${quizId}/attempts`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  listAttempts: () =>
    apiRequest<PaginatedResponse<QuizAttempt>>('/assessments/attempts?page_size=50'),
  reviewAttempt: (attemptId: string) =>
    apiRequest<ApiResponse<{ attempt: QuizAttempt; questions: Array<Record<string, unknown>> }>>(
      `/assessments/attempts/${attemptId}`,
    ),
}

export const libraryApi = {
  listCollections: () => apiRequest<ApiResponse<CollectionItem[]>>('/library/collections'),
  createCollection: (payload: { name: string; description?: string; color_token?: string }) =>
    apiRequest<ApiResponse<CollectionItem>>('/library/collections', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  listItems: (params?: {
    item_type?: string
    topic?: string
    favorites_only?: boolean
    q?: string
  }) => {
    const sp = new URLSearchParams({ page_size: '50' })
    if (params?.item_type) sp.set('item_type', params.item_type)
    if (params?.topic) sp.set('topic', params.topic)
    if (params?.favorites_only) sp.set('favorites_only', 'true')
    if (params?.q) sp.set('q', params.q)
    return apiRequest<PaginatedResponse<SavedLibraryItem>>(`/library/items?${sp.toString()}`)
  },
  createItem: (payload: {
    item_type:
      | 'note'
      | 'explanation'
      | 'visualization'
      | 'lesson'
      | 'document'
      | 'flashcard'
      | 'session'
      | 'conversation'
      | 'assessment'
      | 'knowledge_graph'
      | 'scene_3d'
    title: string
    topic_label?: string
    summary?: string
    collection_id?: string | null
    session_id?: string | null
    reference_id?: string
    reopen_route?: string
    is_favorite?: boolean
    content_markdown?: string
    tags?: string[]
  }) =>
    apiRequest<ApiResponse<SavedLibraryItem>>('/library/items', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateItem: (
    id: string,
    payload: {
      title?: string
      topic_label?: string
      summary?: string
      collection_id?: string | null
      is_favorite?: boolean
      content_markdown?: string
      tags?: string[]
    },
  ) =>
    apiRequest<ApiResponse<SavedLibraryItem>>(`/library/items/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  deleteItem: (id: string) =>
    apiRequest<ApiResponse<{ deleted: boolean }>>(`/library/items/${id}`, { method: 'DELETE' }),
}

export const analyticsApi = {
  getSummary: () => apiRequest<ApiResponse<AnalyticsSummary>>('/analytics/summary'),
  trackEvent: (payload: {
    event_type: string
    entity_type?: string
    entity_id?: string
    duration_seconds?: number
    payload?: Record<string, unknown>
  }) =>
    apiRequest<ApiResponse<{ event_id: string }>>('/analytics/events', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
}

export const experienceApi = {
  launch: (payload: {
    prompt: string
    preferred_modules?: string[]
    session_id?: string | null
    document_ids?: string[]
    level_override?: string
    generate_practice?: boolean
    generate_lab?: boolean
    generate_knowledge_graph?: boolean
    generate_video_storyboard?: boolean
  }) =>
    apiRequest<ApiResponse<DynamicExperienceLaunchResult>>('/experience/launch', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
}

export const sessionsApi = {
  list: () => apiRequest<ApiResponse<LearningSession[]>>('/sessions?limit=30'),
  get: (id: string) => apiRequest<ApiResponse<LearningSession>>(`/sessions/${id}`),
  update: (
    id: string,
    payload: {
      title?: string
      learner_level?: string
      explanation_style?: string
      status?: string
      shared_context_patch?: Record<string, unknown>
    },
  ) =>
    apiRequest<ApiResponse<LearningSession>>(`/sessions/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  remove: (id: string) => apiRequest<void>(`/sessions/${id}`, { method: 'DELETE' }),
}

export const dynamicLabApi = {
  list: () => apiRequest<ApiResponse<DynamicLabExperience[]>>('/lab/dynamic?limit=30'),
  generate: (payload: { prompt: string; session_id?: string | null; learner_level?: string }) =>
    apiRequest<ApiResponse<DynamicLabExperience>>('/lab/dynamic/generate', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  get: (id: string) => apiRequest<ApiResponse<DynamicLabExperience>>(`/lab/dynamic/${id}`),
  evaluate: (id: string, parameters: Record<string, number>) =>
    apiRequest<ApiResponse<DynamicLabEvaluateResult>>(`/lab/dynamic/${id}/evaluate`, {
      method: 'POST',
      body: JSON.stringify({ parameters }),
    }),
  saveState: (
    id: string,
    payload: {
      parameters?: Record<string, number>
      exploded_factor?: number
      cutaway_enabled?: boolean
      assembly_stage?: number | null
      selected_component_id?: string | null
    },
  ) =>
    apiRequest<ApiResponse<DynamicLabExperience>>(`/lab/dynamic/${id}/state`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  downloadGlb: async (id: string, filename: string) => {
    const { accessToken } = useAppStore.getState()
    const res = await fetch(`${API_BASE}/lab/dynamic/${id}/glb`, {
      headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : {},
    })
    if (!res.ok) throw new Error(`GLB download failed (${res.status})`)
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename.endsWith('.glb') ? filename : `${filename}.glb`
    document.body.appendChild(a)
    a.click()
    a.remove()
    setTimeout(() => URL.revokeObjectURL(url), 5000)
  },
  remove: (id: string) => apiRequest<void>(`/lab/dynamic/${id}`, { method: 'DELETE' }),
}

export const dynamicPracticeApi = {
  list: () => apiRequest<ApiResponse<DynamicQuizItem[]>>('/practice/dynamic?limit=30'),
  generate: (payload: {
    topic_prompt: string
    session_id?: string | null
    difficulty?: string
    question_count?: number
    question_formats?: string[]
    weak_concepts?: string[]
  }) =>
    apiRequest<ApiResponse<DynamicQuizItem>>('/practice/dynamic/generate', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  get: (id: string) => apiRequest<ApiResponse<DynamicQuizItem>>(`/practice/dynamic/${id}`),
  getHint: (quizId: string, questionId: string) =>
    apiRequest<ApiResponse<{ question_id: string; hint: string; key_concepts: string[] }>>(
      `/practice/dynamic/${quizId}/questions/${questionId}/hint`,
      { method: 'POST' },
    ),
  submit: (
    quizId: string,
    payload: {
      answers: Array<{ question_id: string; selected_answer: string }>
      mode?: 'practice' | 'exam' | 'flashcard'
    },
  ) =>
    apiRequest<ApiResponse<DynamicQuizSubmitResult>>(`/practice/dynamic/${quizId}/submit`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  followUp: (
    quizId: string,
    payload: { focus_concepts?: string[]; question_count?: number },
  ) =>
    apiRequest<ApiResponse<DynamicQuizItem>>(`/practice/dynamic/${quizId}/follow-up`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
}

export const sandboxApi = {
  runPython: (code: string, stdin = '') =>
    apiRequest<ApiResponse<PythonSandboxResult>>('/sandbox/python', {
      method: 'POST',
      body: JSON.stringify({ code, stdin }),
    }),
}

export const dynamicKnowledgeApi = {
  list: () => apiRequest<ApiResponse<DynamicKnowledgeGraph[]>>('/knowledge/dynamic?limit=30'),
  generate: (payload: { topic: string; session_id?: string | null; learner_level?: string }) =>
    apiRequest<ApiResponse<DynamicKnowledgeGraph>>('/knowledge/dynamic/generate', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  get: (id: string) => apiRequest<ApiResponse<DynamicKnowledgeGraph>>(`/knowledge/dynamic/${id}`),
  expand: (id: string, nodeId: string) =>
    apiRequest<ApiResponse<DynamicKnowledgeGraph>>(`/knowledge/dynamic/${id}/expand`, {
      method: 'POST',
      body: JSON.stringify({ node_id: nodeId }),
    }),
  remove: (id: string) => apiRequest<void>(`/knowledge/dynamic/${id}`, { method: 'DELETE' }),
}
