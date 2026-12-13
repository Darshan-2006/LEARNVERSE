export type TutorMode =
  | 'tutor_me'
  | 'direct_answer'
  | 'socratic'
  | 'exam_prep'
  | 'code_tutor'
  | 'math_tutor'
  | 'custom_instruction'

export interface ApiResponse<T> {
  success: boolean
  data: T
  message?: string | null
}

export interface PaginationMeta {
  page: number
  page_size: number
  total: number
  total_pages: number
}

export interface PaginatedResponse<T> {
  success: boolean;
  data: T[];
  pagination: PaginationMeta;
}

export interface UserPreference {
  id: string
  theme: 'light' | 'dark' | 'system'
  language: string
  default_tutor_mode: TutorMode
  preferred_ai_provider: string
  preferred_ai_model: string
  reduced_motion: boolean
  telemetry_opt_in: boolean
  daily_goal_minutes: number
  learning_level?: 'beginner' | 'foundation' | 'intermediate' | 'advanced' | string
  explanation_style?:
    | 'intuitive'
    | 'balanced'
    | 'rigorous'
    | 'socratic'
    | 'code_first'
    | 'visual_first'
    | string
  learning_goals?: string[]
  subject_interests?: string[]
  content_preferences?: Record<string, unknown>
  custom_settings: Record<string, unknown>
}

export interface ModelDescriptor {
  provider: string
  model: string
  display_name: string
  supports_streaming: boolean
  supports_tools: boolean
  context_window: number
}

export interface ProviderStatus {
  id: string
  display_name: string
  configured: boolean
  config_source: 'environment' | 'user' | 'unconfigured' | string
  key_hint: string | null
  base_url: string | null
  requires_api_key: boolean
  models: ModelDescriptor[]
}

export interface Subscription {
  id: string
  plan_tier: string
  status: string
  monthly_ai_credits: number
  credits_used: number
  storage_quota_mb: number
  renews_at: string | null
}

export interface User {
  id: string
  email: string
  full_name: string
  role: string
  avatar_url: string | null
  bio: string | null
  is_active: boolean
  is_verified: boolean
  created_at: string
  preference: UserPreference | null
  subscription: Subscription | null
}

export interface TokenPair {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in_seconds: number
}

export interface AuthPayload {
  user: User
  tokens: TokenPair
}

export interface Subject {
  id: string
  slug: string
  name: string
  description: string
  accent_color: string
  icon_name: string
  display_order: number
}

export interface Course {
  id: string
  subject_id: string
  slug: string
  title: string
  description: string
  difficulty_level: string
  estimated_hours: number
  status: string
}

export interface TopicNode {
  id: string
  subject_id: string
  course_id: string | null
  slug: string
  title: string
  summary: string
  difficulty_level: string
  estimated_minutes: number
  position_x: number
  position_y: number
  mastery_score: number
  confidence_level: string
}

export interface TopicEdge {
  id: string
  topic_id: string
  prerequisite_topic_id: string
  strength: string
}

export interface KnowledgeGraphData {
  nodes: TopicNode[]
  edges: TopicEdge[]
  adaptive_engine_status: string
}

export interface TutorCitation {
  source_index: number
  document_id: string
  document_title: string
  page_number: number | null
  section_title: string | null
  excerpt: string
  score: number
  verified: boolean
}

export interface TutorMessage {
  id: string
  conversation_id: string
  role: 'user' | 'assistant' | 'system'
  content: string
  content_format: string
  status: string
  token_count: number
  attachments: Array<{ document_id?: string; title?: string; mime_type?: string }>
  citations: TutorCitation[]
  follow_up_prompts: string[]
  metadata_json: Record<string, unknown>
  created_at: string
}

export interface Conversation {
  id: string
  user_id: string
  subject_id: string | null
  title: string
  tutor_mode: TutorMode
  custom_instruction: string | null
  status: string
  created_at: string
  updated_at: string
  messages: TutorMessage[]
}

export interface TutorEngineStatus {
  engine_ready: boolean
  provider: string
  model: string
  provider_configured: boolean
  missing_env_vars: string[]
  planned_nodes: string[]
  notice: string
  langfuse_enabled?: boolean
  rag_backend?: string
}

export interface DocumentItem {
  id: string
  user_id: string
  subject_id: string | null
  title: string
  original_filename: string
  mime_type: string
  file_size_bytes: number
  page_count: number | null
  processing_status: string
  extraction_summary: string | null
  error_message?: string | null
  metadata_json?: Record<string, unknown>
  created_at: string
}

export interface DocumentQueryHit {
  chunk_id: string
  document_id: string
  document_title: string
  page_number: number | null
  section_title: string | null
  content: string
  score: number
}

export interface LessonSceneItem {
  id: string
  scene_index: number
  renderer_type: string
  narration_text: string
  visual_spec: Record<string, unknown>
  duration_seconds: number
  render_status: string
}

export interface LessonAssetItem {
  id: string
  asset_type: string
  mime_type: string
  status: string
  metadata_json: Record<string, unknown>
  created_at: string
}

export interface LessonChapter {
  id: string
  chapter_index: number
  title: string
  summary: string
  start_second: number
  duration_seconds: number
  scenes?: LessonSceneItem[]
}

export interface StoryboardScene {
  scene_id: string
  title: string
  narration: string
  on_screen_text: string
  visual_description: string
  visual_type:
    | 'remotion_title'
    | 'manim_equation'
    | 'manim_graph'
    | 'diagram_flow'
    | 'three_d_concept'
    | 'recap_cards'
  animation_instructions: string
  duration_seconds: number
  required_assets: string[]
  formulas: string[]
  source_references: Array<Record<string, unknown>>
  transition: 'fade' | 'slide' | 'cut' | 'dissolve'
  camera_shot?: string
  animation_mode?: string
  focus_component_id?: string | null
  cutaway?: boolean
  exploded_factor?: number
  visual_treatment?: string
}

export interface StoryboardSpec {
  title: string
  subject_area: string
  learning_objectives: string[]
  prerequisites: string[]
  key_formulas: string[]
  recap: string
  source_citations: Array<{
    document_id?: string
    document_title?: string
    page_number?: number
    excerpt?: string
  }>
  scenes: StoryboardScene[]
}

export interface LessonItem {
  id: string
  user_id: string
  subject_id: string | null
  source_document_id: string | null
  source_conversation_id?: string | null
  source_scene_id?: string | null
  source_asset_id?: string | null
  title: string
  topic_prompt: string
  learning_question: string | null
  difficulty_level: string
  language: string
  target_duration_minutes: number
  aspect_ratio?: string
  visual_style?: string
  narration_voice?: string
  narration_enabled?: boolean
  status: string
  render_progress?: number
  duration_seconds?: number | null
  error_message?: string | null
  storyboard_json?: StoryboardSpec | Record<string, unknown>
  metadata_json?: Record<string, unknown>
  transcript: string | null
  related_questions: string[]
  created_at: string
  chapters: LessonChapter[]
  assets?: LessonAssetItem[]
}

export interface SimulationSavedState {
  id: string
  user_id: string
  simulation_id: string
  simulation_slug: string
  title: string
  parameters: Record<string, number>
  computed_outputs: {
    outputs: Array<{ label: string; value: string; numeric: number }>
    summary: string
  }
  notes: string | null
  created_at: string
}

export interface SimulationItem {
  id: string
  subject_id: string | null
  slug: string
  title: string
  domain: string
  description: string
  engine_type: string
  status: string
  parameters_schema: Record<string, { min: number; max: number; default: number }>
  default_state: Record<string, unknown>
}

export interface QuestionItem {
  id: string
  quiz_id: string
  topic_id: string | null
  question_order: number
  question_type: string
  prompt: string
  options: string[]
  points: number
}

export interface QuizItem {
  id: string
  subject_id: string | null
  title: string
  description: string
  mode: string
  difficulty_level: string
  time_limit_minutes: number | null
  is_published: boolean
  questions: QuestionItem[]
}

export interface SubmittedAnswer {
  id: string
  question_id: string
  selected_answer: string
  is_correct: boolean
  points_awarded: number
  feedback: string | null
}

export interface QuizAttempt {
  id: string
  quiz_id: string
  user_id: string
  mode: string
  status: string
  score_percent: number
  earned_points: number
  total_points: number
  started_at: string
  completed_at: string | null
  answers: SubmittedAnswer[]
}

export interface CollectionItem {
  id: string
  user_id: string
  name: string
  description: string | null
  color_token: string
  created_at: string
}

export interface SavedLibraryItem {
  id: string
  user_id: string
  collection_id: string | null
  session_id?: string | null
  item_type: string
  title: string
  topic_label?: string | null
  summary: string | null
  reference_id: string | null
  reopen_route?: string | null
  is_favorite?: boolean
  content_markdown: string | null
  tags: string[]
  created_at: string
}

export interface AnalyticsSummary {
  conversations_count: number
  documents_count: number
  lessons_count: number
  quiz_attempts_count: number
  saved_items_count: number
  average_quiz_score: number | null
  study_minutes_total: number
  recent_events: Array<{
    id: string
    event_type: string
    entity_type: string | null
    duration_seconds: number
    created_at: string
  }>
}

// -------- Dynamic AI-Native Ecosystem Types --------

export interface LearningSession {
  id: string
  user_id: string
  title: string
  root_prompt: string
  topic: string
  subject_area: string
  intent_type: string
  learner_level: string
  explanation_style: string
  objectives_json: string[]
  key_concepts_json: string[]
  shared_context_json: Record<string, unknown>
  active_conversation_id: string | null
  active_scene_id: string | null
  active_lesson_id: string | null
  active_quiz_id: string | null
  active_graph_id: string | null
  status: string
  created_at: string
  updated_at: string
}

export interface DynamicExperienceLaunchResult {
  session: LearningSession
  intent: {
    topic: string
    subject_area: string
    intent_type: string
    target_modules: string[]
    recommended_tutor_mode: string
    needs_3d_lab: boolean
    needs_simulation: boolean
    needs_code_sandbox: boolean
    needs_math_visual: boolean
    needs_knowledge_graph: boolean
    needs_practice: boolean
    learning_objectives: string[]
    key_concepts: string[]
  }
  provider_configured: boolean
  provider_used?: string | null
  model_used?: string | null
  generation_notice?: string | null
  recommended_route: string
  conversation_id?: string | null
  scene_id?: string | null
  quiz_id?: string | null
  knowledge_graph_id?: string | null
  lesson_id?: string | null
  tutor_summary?: string | null
  runnable_code_example?: string | null
  saved_item_ids: string[]
}

export interface SceneComponentSpec {
  id: string
  name: string
  role: string
  shape:
    | 'sphere'
    | 'cylinder'
    | 'torus'
    | 'cone'
    | 'box'
    | 'curve_tube'
    | 'parametric_wave'
    | 'particle_ring'
    | 'orbital_ring'
    | 'bar_array'
    | 'cone_frustum'
    | 'lathe_profile'
    | 'cutaway_shell'
    | 'radial_blades'
    | 'gear_wheel'
    | 'bearing_ring'
    | 'swept_tube'
    | 'organic_chamber'
    | 'helix_strand'
    | 'accretion_disk'
    | 'gravitational_lens'
    | 'polar_jet'
    | 'airflow_streamlines'
    | 'parametric_surface'
  parent_id?: string | null
  subassembly?: string | null
  assembly_order?: number
  position: [number, number, number]
  rotation: [number, number, number]
  scale: [number, number, number]
  exploded_offset: [number, number, number]
  separation_direction?: [number, number, number]
  separation_distance?: number
  geometry_params: Record<string, unknown>
  color: string
  emissive?: string | null
  emissive_intensity: number
  opacity: number
  metalness: number
  roughness: number
  clearcoat?: number
  cutaway_capable?: boolean
  hide_on_cutaway?: boolean
  wireframe: boolean
  animation: Record<string, unknown>
  description: string
  key_equation?: string | null
}

export interface DynamicSceneSpec {
  visual_archetype: string
  quality_tier?: string
  background_hex: string
  camera_position: [number, number, number]
  ambient_light_intensity: number
  subassemblies?: string[]
  components: SceneComponentSpec[]
  axes_labels: string[]
  supports_exploded_view: boolean
  supports_cutaway?: boolean
  mesh_stats?: Record<string, unknown>
  fidelity_disclaimer: string
}

export interface SimulationParameterSpec {
  key: string
  label: string
  unit: string
  min_value: number
  max_value: number
  step: number
  default_value: number
  description: string
}

export interface DynamicSimulationSpec {
  parameters: SimulationParameterSpec[]
  outputs: Array<{
    key: string
    label: string
    unit: string
    expression: string
    description: string
  }>
  equations: string[]
  assumptions: string[]
  chart_mode: 'line' | 'spectrum' | 'none'
  chart_expression?: string | null
  chart_x_label: string
  chart_y_label: string
}

export interface DynamicLabExperience {
  id: string
  user_id: string
  session_id: string | null
  title: string
  prompt: string
  topic: string
  domain: string
  learner_level: string
  generation_mode: string
  quality_tier?: string
  asset_id?: string | null
  glb_storage_key?: string | null
  scene_spec_json: DynamicSceneSpec
  simulation_spec_json: DynamicSimulationSpec
  explanations_json: {
    overview?: string
    intuition?: string
    real_world_applications?: string[]
    interactive_tips?: string[]
    provider_used?: string | null
    model_used?: string | null
  }
  saved_params_json: {
    parameters?: Record<string, number>
    exploded_factor?: number
    cutaway_enabled?: boolean
    assembly_stage?: number | null
    selected_component_id?: string | null
  }
  created_at: string
  updated_at: string
}

export interface DynamicLabEvaluateResult {
  parameters: Record<string, number>
  computed_outputs: Record<
    string,
    { label: string; unit: string; value: number | null; expression: string }
  >
  chart_series: Array<{ x: number; y: number }>
  interpretation: string
}

export interface DynamicQuestionItem {
  id: string
  quiz_id: string
  question_order: number
  question_type:
    | 'multiple_choice'
    | 'short_answer'
    | 'long_answer'
    | 'numerical'
    | 'coding'
    | 'debugging'
    | 'case_study'
    | string
  prompt: string
  options: string[]
  starter_code?: string | null
  concept_tag?: string | null
  difficulty: string
  points: number
}

export interface DynamicQuizItem {
  id: string
  user_id: string | null
  session_id: string | null
  title: string
  topic_label?: string | null
  description: string
  mode: string
  difficulty_level: string
  is_dynamic: boolean
  metadata_json: Record<string, unknown>
  questions: DynamicQuestionItem[]
  created_at: string
}

export interface DynamicQuizSubmitResult {
  attempt_id: string
  quiz_id: string
  score_percent: number
  earned_points: number
  total_points: number
  weak_concepts: string[]
  strong_concepts: string[]
  feedback_summary: string
  next_recommendation: string
  answers: Array<{
    question_id: string
    question_type: string
    concept_tag?: string | null
    selected_answer: string
    correct_answer: string
    is_correct: boolean
    points_awarded: number
    max_points: number
    feedback: string
    explanation: string
  }>
}

export interface PythonSandboxResult {
  executed: boolean
  exit_code: number | null
  stdout: string
  stderr: string
  blocked_reason: string | null
  timed_out: boolean
  execution_ms: number
}

export interface DynamicKnowledgeNode {
  id: string
  label: string
  category: string
  summary: string
  equations: string[]
  examples: string[]
  prerequisites: string[]
  follow_ups: string[]
  x: number
  y: number
  depth: number
  expanded: boolean
}

export interface DynamicKnowledgeEdge {
  id: string
  source: string
  target: string
  relationship: string
}

export interface DynamicKnowledgeGraph {
  id: string
  user_id: string
  session_id: string | null
  topic: string
  title: string
  summary: string
  learner_level: string
  nodes_json: DynamicKnowledgeNode[]
  edges_json: DynamicKnowledgeEdge[]
  created_at: string
  updated_at: string
}
