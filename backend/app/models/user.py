"""User, preference, subscription, and refresh token models."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, JSONType, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.assessment import MasteryRecord, QuizAttempt
    from app.models.document import Document
    from app.models.learning import Collection, LearningEvent, Recommendation, SavedItem
    from app.models.lesson import Lesson
    from app.models.tutor import Conversation


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="learner", nullable=False)
    avatar_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    bio: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    preference: Mapped[UserPreference | None] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    subscription: Mapped[Subscription | None] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    refresh_tokens: Mapped[list[RefreshToken]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    conversations: Mapped[list[Conversation]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    documents: Mapped[list[Document]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    lessons: Mapped[list[Lesson]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    quiz_attempts: Mapped[list[QuizAttempt]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    mastery_records: Mapped[list[MasteryRecord]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    learning_events: Mapped[list[LearningEvent]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    recommendations: Mapped[list[Recommendation]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    collections: Mapped[list[Collection]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    saved_items: Mapped[list[SavedItem]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    provider_credentials: Mapped[list[UserProviderCredential]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class UserPreference(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "user_preferences"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    theme: Mapped[str] = mapped_column(String(24), default="light", nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="en", nullable=False)
    default_tutor_mode: Mapped[str] = mapped_column(String(32), default="tutor_me", nullable=False)
    preferred_ai_provider: Mapped[str] = mapped_column(String(64), default="gemini", nullable=False)
    preferred_ai_model: Mapped[str] = mapped_column(
        String(120), default="gemini/gemini-3.5-flash-lite", nullable=False
    )
    reduced_motion: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    telemetry_opt_in: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    daily_goal_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    learning_level: Mapped[str] = mapped_column(
        String(32), default="intermediate", server_default="intermediate", nullable=False
    )
    explanation_style: Mapped[str] = mapped_column(
        String(48), default="balanced", server_default="balanced", nullable=False
    )
    learning_goals: Mapped[list[Any]] = mapped_column(
        JSONType, default=list, server_default="[]", nullable=False
    )
    subject_interests: Mapped[list[Any]] = mapped_column(
        JSONType, default=list, server_default="[]", nullable=False
    )
    content_preferences: Mapped[dict[str, Any]] = mapped_column(
        JSONType, default=dict, server_default="{}", nullable=False
    )
    custom_settings: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)

    user: Mapped[User] = relationship(back_populates="preference")


class Subscription(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "subscriptions"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    plan_tier: Mapped[str] = mapped_column(String(32), default="foundation", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    monthly_ai_credits: Mapped[int] = mapped_column(Integer, default=1000, nullable=False)
    credits_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    storage_quota_mb: Mapped[int] = mapped_column(Integer, default=2048, nullable=False)
    renews_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="subscription")


class RefreshToken(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "refresh_tokens"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    jti: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user: Mapped[User] = relationship(back_populates="refresh_tokens")


class UserProviderCredential(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Encrypted per-user LLM provider credentials (raw keys are never exposed)."""

    __tablename__ = "user_provider_credentials"
    __table_args__ = (UniqueConstraint("user_id", "provider", name="uq_user_provider_credential"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    encrypted_api_key: Mapped[str] = mapped_column(Text, nullable=False)
    key_hint: Mapped[str] = mapped_column(String(32), nullable=False)
    base_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    custom_model: Mapped[str | None] = mapped_column(String(160), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user: Mapped[User] = relationship(back_populates="provider_credentials")
