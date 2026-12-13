"""Pydantic schemas for the DynamicLearningExperienceEngine and cross-module AI workflows."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class LearningSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    title: str
    root_prompt: str
    topic: str
    subject_area: str
    intent_type: str
    learner_level: str
    explanation_style: str
    objectives_json: list[Any] = Field(default_factory=list)
    key_concepts_json: list[Any] = Field(default_factory=list)
    shared_context_json: dict[str, Any] = Field(default_factory=dict)
    active_conversation_id: uuid.UUID | None = None
    active_scene_id: uuid.UUID | None = None
    active_lesson_id: uuid.UUID | None = None
    active_quiz_id: uuid.UUID | None = None
    active_graph_id: uuid.UUID | None = None
    status: str
    created_at: datetime
    updated_at: datetime


class LearningSessionUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=220)
    learner_level: str | None = Field(
        default=None, pattern="^(beginner|foundation|intermediate|advanced)$"
    )
    explanation_style: str | None = Field(
        default=None, pattern="^(intuitive|balanced|rigorous|socratic|code_first|visual_first)$"
    )
    status: str | None = Field(default=None, pattern="^(active|completed|archived)$")
    shared_context_patch: dict[str, Any] | None = None


class IntentAnalysisResult(BaseModel):
    topic: str = Field(min_length=2, max_length=180)
    subject_area: str = Field(default="General", max_length=120)
    intent_type: Literal[
        "learn_topic",
        "build_3d_model",
        "interactive_simulation",
        "video_lesson",
        "coding_practice",
        "assessment",
        "knowledge_map",
        "document_study",
    ] = "learn_topic"
    target_modules: list[str] = Field(default_factory=list)
    recommended_tutor_mode: str = "tutor_me"
    needs_3d_lab: bool = False
    needs_simulation: bool = False
    needs_code_sandbox: bool = False
    needs_math_visual: bool = False
    needs_knowledge_graph: bool = True
    needs_practice: bool = True
    learning_objectives: list[str] = Field(default_factory=list)
    key_concepts: list[str] = Field(default_factory=list)


class DynamicExperienceLaunchRequest(BaseModel):
    prompt: str = Field(min_length=2, max_length=4000)
    preferred_modules: list[str] = Field(default_factory=list)
    session_id: uuid.UUID | None = None
    document_ids: list[uuid.UUID] = Field(default_factory=list)
    level_override: str | None = Field(
        default=None, pattern="^(beginner|foundation|intermediate|advanced)$"
    )
    provider: str | None = Field(default=None, max_length=64)
    model: str | None = Field(default=None, max_length=160)
    generate_practice: bool = True
    generate_lab: bool | None = None
    generate_knowledge_graph: bool = True
    generate_video_storyboard: bool = False


class DynamicExperienceLaunchResponse(BaseModel):
    session: LearningSessionRead
    intent: IntentAnalysisResult
    provider_configured: bool
    provider_used: str | None = None
    model_used: str | None = None
    generation_notice: str | None = None
    recommended_route: str
    conversation_id: uuid.UUID | None = None
    scene_id: uuid.UUID | None = None
    quiz_id: uuid.UUID | None = None
    knowledge_graph_id: uuid.UUID | None = None
    lesson_id: uuid.UUID | None = None
    tutor_summary: str | None = None
    runnable_code_example: str | None = None
    saved_item_ids: list[uuid.UUID] = Field(default_factory=list)


# -------- Dynamic 3D Procedural Scene & Simulation Specs --------


class SceneComponentSpec(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=120)
    parent_id: str | None = Field(default=None, max_length=64)
    subassembly: str | None = Field(default=None, max_length=80)
    assembly_order: int = Field(default=1, ge=1, le=24)
    role: str = Field(default="component", max_length=120)
    shape: Literal[
        "lathe_profile",
        "cutaway_shell",
        "radial_blades",
        "gear_wheel",
        "bearing_ring",
        "swept_tube",
        "organic_chamber",
        "helix_strand",
        "accretion_disk",
        "gravitational_lens",
        "polar_jet",
        "airflow_streamlines",
        "parametric_surface",
        "sphere",
        "cylinder",
        "torus",
        "cone",
        "box",
        "curve_tube",
        "parametric_wave",
        "particle_ring",
        "orbital_ring",
        "bar_array",
        "cone_frustum",
    ] = "lathe_profile"
    position: list[float] = Field(
        default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3
    )
    rotation: list[float] = Field(
        default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3
    )
    scale: list[float] = Field(default_factory=lambda: [1.0, 1.0, 1.0], min_length=3, max_length=3)
    separation_direction: list[float] = Field(
        default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3
    )
    separation_distance: float = Field(default=0.0, ge=0.0, le=12.0)
    exploded_offset: list[float] = Field(
        default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3
    )
    geometry_params: dict[str, Any] = Field(default_factory=dict)
    color: str = Field(default="#94A3B8", max_length=32)
    emissive: str | None = Field(default=None, max_length=32)
    emissive_intensity: float = Field(default=0.08, ge=0.0, le=3.0)
    opacity: float = Field(default=1.0, ge=0.05, le=1.0)
    metalness: float = Field(default=0.45, ge=0.0, le=1.0)
    roughness: float = Field(default=0.35, ge=0.0, le=1.0)
    clearcoat: float = Field(default=0.1, ge=0.0, le=1.0)
    cutaway_capable: bool = False
    hide_on_cutaway: bool = False
    wireframe: bool = False
    animation: dict[str, Any] = Field(default_factory=dict)
    description: str = ""
    key_equation: str | None = None


class DynamicSceneSpec(BaseModel):
    visual_archetype: str = Field(default="engineering_assembly", max_length=80)
    quality_tier: Literal[
        "parametric_visualization",
        "procedural_detailed_model",
        "ai_generated_mesh",
        "high_quality_production_asset",
    ] = "procedural_detailed_model"
    background_hex: str = Field(default="#0B111E", max_length=24)
    camera_position: list[float] = Field(
        default_factory=lambda: [7.5, 4.2, 8.2], min_length=3, max_length=3
    )
    ambient_light_intensity: float = Field(default=0.65, ge=0.1, le=2.5)
    subassemblies: list[str | dict[str, Any]] = Field(default_factory=list)
    components: list[SceneComponentSpec] = Field(default_factory=list, max_length=48)
    axes_labels: list[str] = Field(default_factory=list)
    supports_exploded_view: bool = True
    supports_cutaway: bool = True
    mesh_stats: dict[str, Any] = Field(default_factory=dict)
    fidelity_disclaimer: str = (
        "Interactive multi-mesh procedural 3D model exported to glTF 2.0 (.glb) with physically "
        "based materials for educational exploration."
    )


class SimulationParameterSpec(BaseModel):
    key: str = Field(min_length=1, max_length=48)
    label: str = Field(min_length=1, max_length=100)
    unit: str = Field(default="", max_length=24)
    min_value: float
    max_value: float
    step: float = Field(gt=0.0)
    default_value: float
    description: str = ""


class SimulationOutputFormulaSpec(BaseModel):
    key: str = Field(min_length=1, max_length=48)
    label: str = Field(min_length=1, max_length=100)
    unit: str = Field(default="", max_length=24)
    expression: str = Field(min_length=1, max_length=300)
    description: str = ""


class DynamicSimulationSpec(BaseModel):
    parameters: list[SimulationParameterSpec] = Field(default_factory=list, max_length=10)
    outputs: list[SimulationOutputFormulaSpec] = Field(default_factory=list, max_length=10)
    equations: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    chart_mode: Literal["line", "spectrum", "none"] = "none"
    chart_expression: str | None = Field(default=None, max_length=300)
    chart_x_label: str = "x"
    chart_y_label: str = "y"


class DynamicLabGenerateRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=2000)
    session_id: uuid.UUID | None = None
    learner_level: str | None = Field(
        default=None, pattern="^(beginner|foundation|intermediate|advanced)$"
    )
    provider: str | None = Field(default=None, max_length=64)
    model: str | None = Field(default=None, max_length=160)


class DynamicLabEvaluateRequest(BaseModel):
    parameters: dict[str, float] = Field(default_factory=dict)


class DynamicLabEvaluateResponse(BaseModel):
    parameters: dict[str, float]
    computed_outputs: dict[str, Any]
    chart_series: list[dict[str, float]] = Field(default_factory=list)
    interpretation: str = ""


class DynamicLabStateUpdate(BaseModel):
    parameters: dict[str, float] | None = None
    exploded_factor: float | None = Field(default=None, ge=0.0, le=2.0)
    cutaway_enabled: bool | None = None
    assembly_stage: int | None = Field(default=None, ge=0, le=24)
    selected_component_id: str | None = Field(default=None, max_length=64)


class DynamicLabExperienceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    session_id: uuid.UUID | None = None
    asset_id: uuid.UUID | None = None
    glb_storage_key: str | None = None
    title: str
    prompt: str
    topic: str
    domain: str
    learner_level: str
    generation_mode: str
    quality_tier: str = "procedural_detailed_model"
    scene_spec_json: dict[str, Any]
    simulation_spec_json: dict[str, Any]
    explanations_json: dict[str, Any]
    saved_params_json: dict[str, Any]
    created_at: datetime
    updated_at: datetime


# -------- Dynamic Assessment & Code Sandbox --------


class DynamicAssessmentGenerateRequest(BaseModel):
    topic_prompt: str = Field(min_length=2, max_length=2000)
    session_id: uuid.UUID | None = None
    difficulty: str = Field(
        default="adaptive", pattern="^(adaptive|beginner|foundation|intermediate|advanced)$"
    )
    question_count: int = Field(default=4, ge=1, le=10)
    question_formats: list[
        Literal[
            "multiple_choice",
            "short_answer",
            "long_answer",
            "numerical",
            "coding",
            "debugging",
            "case_study",
        ]
    ] = Field(default_factory=list)
    weak_concepts: list[str] = Field(default_factory=list)
    provider: str | None = Field(default=None, max_length=64)
    model: str | None = Field(default=None, max_length=160)


class DynamicQuestionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    quiz_id: uuid.UUID
    question_order: int
    question_type: str
    prompt: str
    options: list[Any] = Field(default_factory=list)
    starter_code: str | None = None
    concept_tag: str | None = None
    difficulty: str = "intermediate"
    points: int = 1


class DynamicQuizRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID | None = None
    session_id: uuid.UUID | None = None
    title: str
    topic_label: str | None = None
    description: str
    mode: str
    difficulty_level: str
    is_dynamic: bool = True
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    questions: list[DynamicQuestionRead] = Field(default_factory=list)
    created_at: datetime


class DynamicAnswerInput(BaseModel):
    question_id: uuid.UUID
    selected_answer: str = Field(max_length=12000)


class DynamicQuizSubmitRequest(BaseModel):
    answers: list[DynamicAnswerInput] = Field(min_length=1)
    mode: str = Field(default="practice", pattern="^(practice|exam|flashcard)$")
    provider: str | None = Field(default=None, max_length=64)
    model: str | None = Field(default=None, max_length=160)


class DynamicAnswerFeedbackRead(BaseModel):
    question_id: uuid.UUID
    question_type: str
    concept_tag: str | None = None
    selected_answer: str
    correct_answer: str
    is_correct: bool
    points_awarded: int
    max_points: int
    feedback: str
    explanation: str


class DynamicQuizSubmitResponse(BaseModel):
    attempt_id: uuid.UUID
    quiz_id: uuid.UUID
    score_percent: float
    earned_points: int
    total_points: int
    weak_concepts: list[str] = Field(default_factory=list)
    strong_concepts: list[str] = Field(default_factory=list)
    feedback_summary: str
    next_recommendation: str
    answers: list[DynamicAnswerFeedbackRead] = Field(default_factory=list)


class DynamicHintResponse(BaseModel):
    question_id: uuid.UUID
    hint: str
    key_concepts: list[str] = Field(default_factory=list)


class DynamicFollowUpRequest(BaseModel):
    attempt_id: uuid.UUID | None = None
    focus_concepts: list[str] = Field(default_factory=list)
    question_count: int = Field(default=3, ge=1, le=8)
    provider: str | None = Field(default=None, max_length=64)
    model: str | None = Field(default=None, max_length=160)


class PythonSandboxRequest(BaseModel):
    code: str = Field(min_length=1, max_length=12000)
    stdin: str = Field(default="", max_length=2000)


class PythonSandboxResponse(BaseModel):
    executed: bool
    exit_code: int | None = None
    stdout: str = ""
    stderr: str = ""
    blocked_reason: str | None = None
    timed_out: bool = False
    execution_ms: int = 0


# -------- Dynamic Knowledge Space --------


class DynamicKnowledgeNodeSpec(BaseModel):
    id: str = Field(
        default_factory=lambda: f"node_{uuid.uuid4().hex[:6]}", min_length=1, max_length=64
    )
    label: str = Field(min_length=1, max_length=140)
    category: str = Field(default="concept", max_length=48)
    summary: str = Field(default="Core sub-concept in this topic.", min_length=1, max_length=1200)
    equations: list[str] = Field(default_factory=list)
    examples: list[str] = Field(default_factory=list)
    prerequisites: list[str] = Field(default_factory=list)
    follow_ups: list[str] = Field(default_factory=list)
    x: float = 0.0
    y: float = 0.0
    depth: int = 0
    expanded: bool = False


class DynamicKnowledgeEdgeSpec(BaseModel):
    id: str = Field(
        default_factory=lambda: f"edge_{uuid.uuid4().hex[:6]}", min_length=1, max_length=80
    )
    source: str = Field(min_length=1, max_length=64)
    target: str = Field(min_length=1, max_length=64)
    relationship: str = Field(default="relates_to", max_length=64)

    @model_validator(mode="before")
    @classmethod
    def _normalize_relation_alias(cls, data: Any) -> Any:
        if isinstance(data, dict) and "relationship" not in data and "relation" in data:
            return {**data, "relationship": data["relation"]}
        return data


class DynamicKnowledgeGenerateRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=200)
    session_id: uuid.UUID | None = None
    learner_level: str | None = Field(
        default=None, pattern="^(beginner|foundation|intermediate|advanced)$"
    )
    provider: str | None = Field(default=None, max_length=64)
    model: str | None = Field(default=None, max_length=160)


class DynamicKnowledgeExpandRequest(BaseModel):
    node_id: str = Field(min_length=1, max_length=64)
    provider: str | None = Field(default=None, max_length=64)
    model: str | None = Field(default=None, max_length=160)


class DynamicKnowledgeGraphRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    session_id: uuid.UUID | None = None
    topic: str
    title: str
    summary: str
    learner_level: str
    nodes_json: list[Any] = Field(default_factory=list)
    edges_json: list[Any] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
