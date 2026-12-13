"""Curriculum, tutor, document, lesson, practice, lab, library, and analytics schemas."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.auth import TUTOR_MODE_PATTERN


class SubjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    name: str
    description: str
    accent_color: str
    icon_name: str
    display_order: int


class CourseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    subject_id: uuid.UUID
    slug: str
    title: str
    description: str
    difficulty_level: str
    estimated_hours: int
    status: str


class TopicRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    subject_id: uuid.UUID
    course_id: uuid.UUID | None
    slug: str
    title: str
    summary: str
    difficulty_level: str
    estimated_minutes: int
    position_x: int
    position_y: int


class TopicPrerequisiteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    topic_id: uuid.UUID
    prerequisite_topic_id: uuid.UUID
    strength: str


class ConversationCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    subject_id: uuid.UUID | None = None
    session_id: uuid.UUID | None = None
    tutor_mode: str = Field(default="tutor_me", pattern=TUTOR_MODE_PATTERN)
    custom_instruction: str | None = Field(default=None, max_length=2000)


class ConversationUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    tutor_mode: str | None = Field(default=None, pattern=TUTOR_MODE_PATTERN)
    custom_instruction: str | None = Field(default=None, max_length=2000)


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=8000)
    tutor_mode: str | None = Field(default=None, pattern=TUTOR_MODE_PATTERN)
    custom_instruction: str | None = Field(default=None, max_length=2000)
    attachment_ids: list[uuid.UUID] = Field(default_factory=list)
    selected_document_ids: list[uuid.UUID] = Field(default_factory=list)
    provider: str | None = Field(default=None, max_length=64)
    model: str | None = Field(default=None, max_length=160)


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    conversation_id: uuid.UUID
    role: str
    content: str
    content_format: str
    status: str
    token_count: int
    attachments: list[Any]
    citations: list[Any]
    follow_up_prompts: list[Any]
    metadata_json: dict[str, Any]
    created_at: datetime


class ConversationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    subject_id: uuid.UUID | None
    title: str
    tutor_mode: str
    custom_instruction: str | None
    status: str
    created_at: datetime
    updated_at: datetime
    messages: list[MessageRead] = Field(default_factory=list)


class TutorEngineStatus(BaseModel):
    engine_ready: bool
    provider: str
    model: str
    provider_configured: bool
    missing_env_vars: list[str]
    planned_nodes: list[str]
    notice: str
    langfuse_enabled: bool = False
    rag_backend: str = "qdrant"


class TutorTurnResponse(BaseModel):
    user_message: MessageRead
    assistant_message: MessageRead
    system_notice: MessageRead
    engine_status: TutorEngineStatus


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    subject_id: uuid.UUID | None
    title: str
    original_filename: str
    mime_type: str
    file_size_bytes: int
    page_count: int | None
    processing_status: str
    extraction_summary: str | None
    error_message: str | None = None
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class DocumentQueryRequest(BaseModel):
    query: str = Field(min_length=2, max_length=1000)
    document_ids: list[uuid.UUID] = Field(default_factory=list)
    top_k: int = Field(default=6, ge=1, le=20)


class DocumentChunkHitRead(BaseModel):
    chunk_id: str
    document_id: str
    document_title: str
    page_number: int | None
    section_title: str | None
    content: str
    score: float


class LessonSceneRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    scene_index: int
    renderer_type: str
    narration_text: str
    visual_spec: dict[str, Any] = Field(default_factory=dict)
    duration_seconds: int
    render_status: str


class LessonAssetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    asset_type: str
    mime_type: str
    status: str
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class LessonChapterRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    chapter_index: int
    title: str
    summary: str
    start_second: int
    duration_seconds: int
    scenes: list[LessonSceneRead] = Field(default_factory=list)


class LessonCreate(BaseModel):
    title: str = Field(min_length=2, max_length=220)
    topic_prompt: str = Field(min_length=3, max_length=2000)
    learning_question: str | None = Field(default=None, max_length=1000)
    subject_id: uuid.UUID | None = None
    source_document_id: uuid.UUID | None = None
    source_conversation_id: uuid.UUID | None = None
    session_id: uuid.UUID | None = None
    source_scene_id: uuid.UUID | None = None
    source_asset_id: uuid.UUID | None = None
    source_graph_id: uuid.UUID | None = None
    custom_outline: list[str] = Field(default_factory=list)
    difficulty_level: str = Field(
        default="intermediate", pattern="^(foundation|intermediate|advanced)$"
    )
    language: str = Field(default="en", min_length=2, max_length=16)
    target_duration_minutes: int = Field(default=6, ge=2, le=60)
    aspect_ratio: str = Field(default="16:9", pattern="^(16:9|9:16|1:1)$")
    visual_style: str = Field(default="editorial_science", max_length=48)
    narration_enabled: bool = True
    narration_voice: str = Field(default="en-US-AriaNeural", max_length=64)
    auto_render: bool = False


class StoryboardUpdateRequest(BaseModel):
    scenes: list[dict[str, Any]] = Field(min_length=1, max_length=12)
    aspect_ratio: str | None = Field(default=None, pattern="^(16:9|9:16|1:1)$")
    narration_enabled: bool | None = None


class SceneRegenerateRequest(BaseModel):
    instruction: str | None = Field(default=None, max_length=500)


class LessonRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    subject_id: uuid.UUID | None
    source_document_id: uuid.UUID | None
    source_conversation_id: uuid.UUID | None = None
    session_id: uuid.UUID | None = None
    source_scene_id: uuid.UUID | None = None
    source_asset_id: uuid.UUID | None = None
    title: str
    topic_prompt: str
    learning_question: str | None
    difficulty_level: str
    language: str
    target_duration_minutes: int
    aspect_ratio: str = "16:9"
    visual_style: str = "editorial_science"
    narration_voice: str = "en-US-AriaNeural"
    narration_enabled: bool = True
    status: str
    render_progress: int = 0
    duration_seconds: float | None = None
    error_message: str | None = None
    storyboard_json: dict[str, Any] = Field(default_factory=dict)
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    transcript: str | None
    related_questions: list[Any]
    created_at: datetime
    chapters: list[LessonChapterRead] = Field(default_factory=list)
    assets: list[LessonAssetRead] = Field(default_factory=list)


class SimulationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    subject_id: uuid.UUID | None
    slug: str
    title: str
    domain: str
    description: str
    engine_type: str
    status: str
    parameters_schema: dict[str, Any]
    default_state: dict[str, Any]


class SimulationDetailRead(SimulationRead):
    equations: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    simplifications: list[str] = Field(default_factory=list)
    learning_objectives: list[str] = Field(default_factory=list)
    related_questions: list[str] = Field(default_factory=list)
    legend: list[dict[str, str]] = Field(default_factory=list)


class SimulationCalculateRequest(BaseModel):
    parameters: dict[str, float] = Field(default_factory=dict)


class SimulationSavedStateCreate(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    parameters: dict[str, float] = Field(default_factory=dict)
    notes: str | None = Field(default=None, max_length=1000)


class SimulationSavedStateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    simulation_id: uuid.UUID
    simulation_slug: str
    title: str
    parameters: dict[str, Any]
    computed_outputs: dict[str, Any]
    notes: str | None
    created_at: datetime


class Generative3DRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=500)
    provider: str = Field(default="trellis", pattern="^(trellis|hunyuan3d|blender|procedural)$")
    source_image_url: str | None = Field(default=None, max_length=500)


class ThreeDAssetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    subject_id: uuid.UUID | None
    slug: str
    title: str
    category: str
    format: str
    status: str
    metadata_json: dict[str, Any]


class QuestionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    quiz_id: uuid.UUID
    topic_id: uuid.UUID | None
    question_order: int
    question_type: str
    prompt: str
    options: list[Any]
    points: int


class QuestionReviewRead(QuestionRead):
    correct_answer: str
    explanation: str


class QuizRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    subject_id: uuid.UUID | None
    title: str
    description: str
    mode: str
    difficulty_level: str
    time_limit_minutes: int | None
    is_published: bool
    questions: list[QuestionRead] = Field(default_factory=list)


class SubmittedAnswerInput(BaseModel):
    question_id: uuid.UUID
    selected_answer: str


class QuizAttemptCreate(BaseModel):
    mode: str = Field(default="practice", pattern="^(practice|exam|flashcard)$")
    answers: list[SubmittedAnswerInput]


class SubmittedAnswerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    question_id: uuid.UUID
    selected_answer: str
    is_correct: bool
    points_awarded: int
    feedback: str | None


class QuizAttemptRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    quiz_id: uuid.UUID
    user_id: uuid.UUID
    mode: str
    status: str
    score_percent: float
    earned_points: int
    total_points: int
    started_at: datetime
    completed_at: datetime | None
    answers: list[SubmittedAnswerRead] = Field(default_factory=list)


class MasteryRecordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    topic_id: uuid.UUID
    mastery_score: float
    confidence_level: str
    attempts_count: int
    last_practiced_at: datetime | None


class CollectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    color_token: str = Field(default="cobalt", max_length=32)


class CollectionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    name: str
    description: str | None
    color_token: str
    created_at: datetime


class SavedItemCreate(BaseModel):
    item_type: str = Field(
        pattern="^(note|explanation|visualization|lesson|document|flashcard|session|conversation|assessment|knowledge_graph|scene_3d)$"
    )
    title: str = Field(min_length=1, max_length=220)
    topic_label: str | None = Field(default=None, max_length=180)
    summary: str | None = Field(default=None, max_length=1000)
    collection_id: uuid.UUID | None = None
    session_id: uuid.UUID | None = None
    reference_id: str | None = None
    reopen_route: str | None = Field(default=None, max_length=260)
    is_favorite: bool = False
    content_markdown: str | None = None
    tags: list[str] = Field(default_factory=list)


class SavedItemUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=220)
    topic_label: str | None = Field(default=None, max_length=180)
    summary: str | None = Field(default=None, max_length=1000)
    collection_id: uuid.UUID | None = None
    is_favorite: bool | None = None
    content_markdown: str | None = None
    tags: list[str] | None = None


class SavedItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    collection_id: uuid.UUID | None
    session_id: uuid.UUID | None = None
    item_type: str
    title: str
    topic_label: str | None = None
    summary: str | None
    reference_id: str | None
    reopen_route: str | None = None
    is_favorite: bool = False
    content_markdown: str | None
    tags: list[Any]
    created_at: datetime


class LearningEventCreate(BaseModel):
    event_type: str = Field(min_length=2, max_length=64)
    entity_type: str | None = None
    entity_id: str | None = None
    duration_seconds: int = Field(default=0, ge=0, le=86400)
    payload: dict[str, Any] = Field(default_factory=dict)


class BackgroundJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    task_name: str
    celery_task_id: str | None
    status: str
    progress_percent: int
    result_payload: dict[str, Any]
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class AnalyticsSummaryRead(BaseModel):
    conversations_count: int
    documents_count: int
    lessons_count: int
    quiz_attempts_count: int
    saved_items_count: int
    average_quiz_score: float | None
    study_minutes_total: int
    recent_events: list[dict[str, Any]]
