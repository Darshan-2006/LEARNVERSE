"""Dynamic user-driven learning session, 3D scene/simulation, and knowledge graph models."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, JSONType, TimestampMixin, UUIDPrimaryKeyMixin


class LearningSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Shared cross-module learning context created from any user learning request."""

    __tablename__ = "learning_sessions"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    root_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    topic: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    subject_area: Mapped[str] = mapped_column(String(120), default="General", nullable=False)
    intent_type: Mapped[str] = mapped_column(String(48), default="learn_topic", nullable=False)
    learner_level: Mapped[str] = mapped_column(String(32), default="intermediate", nullable=False)
    explanation_style: Mapped[str] = mapped_column(String(48), default="balanced", nullable=False)
    objectives_json: Mapped[list[Any]] = mapped_column(JSONType, default=list, nullable=False)
    key_concepts_json: Mapped[list[Any]] = mapped_column(JSONType, default=list, nullable=False)
    shared_context_json: Mapped[dict[str, Any]] = mapped_column(
        JSONType, default=dict, nullable=False
    )
    active_conversation_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    active_scene_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    active_lesson_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    active_quiz_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    active_graph_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)


class DynamicLabExperience(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Dynamically generated 3D scene + parametric scientific/math simulation."""

    __tablename__ = "dynamic_lab_experiences"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("learning_sessions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    topic: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    domain: Mapped[str] = mapped_column(String(64), default="science", nullable=False)
    learner_level: Mapped[str] = mapped_column(String(32), default="intermediate", nullable=False)
    generation_mode: Mapped[str] = mapped_column(
        String(48), default="ai_procedural_spec", nullable=False
    )
    quality_tier: Mapped[str] = mapped_column(
        String(48),
        default="procedural_detailed_model",
        server_default="procedural_detailed_model",
        nullable=False,
    )
    asset_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True, index=True
    )
    glb_storage_key: Mapped[str | None] = mapped_column(String(512), nullable=True)
    scene_spec_json: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    simulation_spec_json: Mapped[dict[str, Any]] = mapped_column(
        JSONType, default=dict, nullable=False
    )
    explanations_json: Mapped[dict[str, Any]] = mapped_column(
        JSONType, default=dict, nullable=False
    )
    saved_params_json: Mapped[dict[str, Any]] = mapped_column(
        JSONType, default=dict, nullable=False
    )


class DynamicKnowledgeGraph(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """User-generated interactive concept graph for any requested topic."""

    __tablename__ = "dynamic_knowledge_graphs"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("learning_sessions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    topic: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    learner_level: Mapped[str] = mapped_column(String(32), default="intermediate", nullable=False)
    nodes_json: Mapped[list[Any]] = mapped_column(JSONType, default=list, nullable=False)
    edges_json: Mapped[list[Any]] = mapped_column(JSONType, default=list, nullable=False)
