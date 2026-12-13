"""Authentication, user profile, preferences, provider credentials, and subscription schemas."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field

TUTOR_MODE_PATTERN = (
    "^(tutor_me|direct_answer|socratic|exam_prep|code_tutor|math_tutor|custom_instruction)$"
)


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class TokenPairResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in_seconds: int


class UserPreferenceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    theme: str
    language: str
    default_tutor_mode: str
    preferred_ai_provider: str
    preferred_ai_model: str
    reduced_motion: bool
    telemetry_opt_in: bool
    daily_goal_minutes: int
    learning_level: str = "intermediate"
    explanation_style: str = "balanced"
    learning_goals: list[Any] = Field(default_factory=list)
    subject_interests: list[Any] = Field(default_factory=list)
    content_preferences: dict[str, Any] = Field(default_factory=dict)
    custom_settings: dict[str, Any]


class UserPreferenceUpdate(BaseModel):
    theme: str | None = Field(default=None, pattern="^(light|dark|system)$")
    language: str | None = Field(default=None, min_length=2, max_length=16)
    default_tutor_mode: str | None = Field(default=None, pattern=TUTOR_MODE_PATTERN)
    preferred_ai_provider: str | None = Field(default=None, max_length=64)
    preferred_ai_model: str | None = Field(default=None, max_length=160)
    reduced_motion: bool | None = None
    telemetry_opt_in: bool | None = None
    daily_goal_minutes: int | None = Field(default=None, ge=5, le=480)
    learning_level: str | None = Field(
        default=None, pattern="^(beginner|foundation|intermediate|advanced)$"
    )
    explanation_style: str | None = Field(
        default=None, pattern="^(intuitive|balanced|rigorous|socratic|code_first|visual_first)$"
    )
    learning_goals: list[str] | None = None
    subject_interests: list[str] | None = None
    content_preferences: dict[str, Any] | None = None
    custom_settings: dict[str, Any] | None = None


class ProviderCredentialUpsert(BaseModel):
    provider: str = Field(
        pattern="^(openai|anthropic|gemini|deepseek|qwen|openai_compatible|ollama)$"
    )
    api_key: str | None = Field(default=None, max_length=512)
    base_url: str | None = Field(default=None, max_length=512)
    custom_model: str | None = Field(default=None, max_length=160)
    is_active: bool = True


class ModelDescriptorRead(BaseModel):
    provider: str
    model: str
    display_name: str
    supports_streaming: bool
    supports_tools: bool
    context_window: int


class ProviderStatusRead(BaseModel):
    id: str
    display_name: str
    configured: bool
    config_source: str
    key_hint: str | None = None
    base_url: str | None = None
    requires_api_key: bool
    models: list[ModelDescriptorRead] = Field(default_factory=list)


class SubscriptionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    plan_tier: str
    status: str
    monthly_ai_credits: int
    credits_used: int
    storage_quota_mb: int
    renews_at: datetime | None


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: str
    avatar_url: str | None
    bio: str | None
    is_active: bool
    is_verified: bool
    created_at: datetime
    preference: UserPreferenceRead | None = None
    subscription: SubscriptionRead | None = None


class UserProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    bio: str | None = Field(default=None, max_length=500)
    avatar_url: str | None = Field(default=None, max_length=512)


class AuthResponse(BaseModel):
    user: UserRead
    tokens: TokenPairResponse
