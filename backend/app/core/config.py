"""Application configuration loaded from environment variables."""

from __future__ import annotations

import secrets
from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central typed settings for the LEARNVERSE backend."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_name: str = "LEARNVERSE"
    app_version: str = "0.2.0"
    app_env: str = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"

    # Security & JWT
    secret_key: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    credential_encryption_key: str | None = None
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # CORS
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
            "http://127.0.0.1:4173",
        ]
    )

    # Database (PostgreSQL in production; SQLite fallback for local dev)
    database_url: str = "sqlite:///./learnverse.db"

    # Redis & Celery
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"
    celery_task_always_eager: bool = True

    # Storage abstraction
    storage_backend: str = "local"
    local_storage_path: Path = Path("./storage")
    s3_endpoint_url: str | None = None
    s3_bucket_name: str = "learnverse-media"
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None
    s3_region: str = "us-east-1"

    # Upload limits & sanitization
    max_upload_size_mb: int = 50
    allowed_upload_extensions: list[str] = Field(
        default_factory=lambda: [
            ".pdf",
            ".docx",
            ".pptx",
            ".txt",
            ".md",
            ".csv",
            ".png",
            ".jpg",
            ".jpeg",
            ".webp",
        ]
    )

    # Rate limiting integration point
    rate_limit_requests_per_minute: int = 120

    # Multi-Provider LLM Engine (Prompt 02)
    default_llm_provider: str = "gemini"
    default_llm_model: str = "gemini/gemini-3.5-flash-lite"
    llm_fallback_models: list[str] = Field(default_factory=list)
    llm_request_timeout_seconds: float = 45.0
    llm_max_retries: int = 2
    max_conversation_context_messages: int = 10

    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    gemini_api_key: str | None = None
    google_api_key: str | None = None
    deepseek_api_key: str | None = None
    dashscope_api_key: str | None = None
    qwen_api_key: str | None = None
    openai_compatible_base_url: str | None = None
    openai_compatible_api_key: str | None = None
    openai_compatible_model: str | None = None
    ollama_base_url: str | None = None

    # Observability (Langfuse / LangSmith)
    langfuse_public_key: str | None = None
    langfuse_secret_key: str | None = None
    langfuse_host: str = "https://cloud.langfuse.com"
    langsmith_api_key: str | None = None
    langsmith_project: str = "learnverse"

    # Document & Vector RAG Foundation (Prompt 02)
    qdrant_url: str | None = None
    qdrant_api_key: str | None = None
    qdrant_local_path: Path = Path("./storage/qdrant")
    qdrant_collection_name: str = "learnverse_chunks"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_allow_download: bool = False
    embedding_offline_fallback: bool = False
    reranker_enabled: bool = True
    rag_top_k: int = 6
    rag_max_context_chars: int = 7500

    # Media Pipeline & Visual Generation (Prompt 03)
    ffmpeg_bin: str = "ffmpeg"
    manim_bin: str = "manim"
    blender_bin: str = "blender"
    remotion_license_eligible: bool = False
    remotion_bin: str = "npx"
    tts_provider: str = "edge"
    tts_voice: str = "en-US-AriaNeural"
    piper_bin: str = "piper"
    kokoro_endpoint_url: str | None = None
    generative_3d_provider: str = "none"
    generative_3d_endpoint_url: str | None = None
    tripo_api_key: str | None = None
    meshy_api_key: str | None = None
    max_concurrent_renders: int = 2
    render_timeout_seconds: int = 180

    @field_validator("cors_origins", "llm_fallback_models", mode="before")
    @classmethod
    def parse_str_list(cls, value: object) -> list[str]:
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return []
            if raw.startswith("["):
                import json

                return [str(item) for item in json.loads(raw)]
            return [item.strip() for item in raw.split(",") if item.strip()]
        if isinstance(value, list):
            return [str(item) for item in value]
        return []

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    def effective_gemini_key(self) -> str | None:
        return self.gemini_api_key or self.google_api_key

    def effective_qwen_key(self) -> str | None:
        return self.dashscope_api_key or self.qwen_api_key

    def ai_provider_configured(self) -> bool:
        return bool(
            self.openai_api_key
            or self.anthropic_api_key
            or self.effective_gemini_key()
            or self.deepseek_api_key
            or self.effective_qwen_key()
            or (self.openai_compatible_base_url and self.openai_compatible_api_key)
            or self.ollama_base_url
        )

    def langfuse_configured(self) -> bool:
        return bool(self.langfuse_public_key and self.langfuse_secret_key)


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
