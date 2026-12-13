"""Lesson, chapter, scene, and lesson media asset models."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, JSONType, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.curriculum import Subject
    from app.models.user import User


class Lesson(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "lessons"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    subject_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("subjects.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_document_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("documents.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_conversation_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("conversations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True, index=True
    )
    source_scene_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True, index=True
    )
    source_asset_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    topic_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    learning_question: Mapped[str | None] = mapped_column(Text, nullable=True)
    difficulty_level: Mapped[str] = mapped_column(
        String(32), default="intermediate", nullable=False
    )
    language: Mapped[str] = mapped_column(String(16), default="en", nullable=False)
    target_duration_minutes: Mapped[int] = mapped_column(Integer, default=8, nullable=False)
    aspect_ratio: Mapped[str] = mapped_column(String(16), default="16:9", nullable=False)
    visual_style: Mapped[str] = mapped_column(
        String(48), default="editorial_science", nullable=False
    )
    narration_voice: Mapped[str] = mapped_column(
        String(64), default="en-US-AriaNeural", nullable=False
    )
    narration_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="planned", nullable=False)
    render_progress: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    storyboard_json: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    transcript: Mapped[str | None] = mapped_column(Text, nullable=True)
    related_questions: Mapped[list[Any]] = mapped_column(JSONType, default=list, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)

    user: Mapped[User] = relationship(back_populates="lessons")
    subject: Mapped[Subject | None] = relationship(back_populates="lessons")
    chapters: Mapped[list[LessonChapter]] = relationship(
        back_populates="lesson",
        cascade="all, delete-orphan",
        order_by="LessonChapter.chapter_index",
    )
    assets: Mapped[list[LessonAsset]] = relationship(
        back_populates="lesson",
        cascade="all, delete-orphan",
    )


class LessonChapter(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "lesson_chapters"

    lesson_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("lessons.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    chapter_index: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    start_second: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=60, nullable=False)

    lesson: Mapped[Lesson] = relationship(back_populates="chapters")
    scenes: Mapped[list[LessonScene]] = relationship(
        back_populates="chapter",
        cascade="all, delete-orphan",
        order_by="LessonScene.scene_index",
    )


class LessonScene(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "lesson_scenes"

    chapter_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("lesson_chapters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    scene_index: Mapped[int] = mapped_column(Integer, nullable=False)
    renderer_type: Mapped[str] = mapped_column(String(32), default="manim", nullable=False)
    narration_text: Mapped[str] = mapped_column(Text, nullable=False)
    visual_spec: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    render_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)

    chapter: Mapped[LessonChapter] = relationship(back_populates="scenes")


class LessonAsset(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "lesson_assets"

    lesson_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("lessons.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    asset_type: Mapped[str] = mapped_column(String(48), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)

    lesson: Mapped[Lesson] = relationship(back_populates="assets")
