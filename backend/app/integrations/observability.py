"""LLM & RAG observability integration (Langfuse optional + safe in-memory metrics)."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from app.core.config import get_settings

logger = logging.getLogger("learnverse.observability")


@dataclass(slots=True)
class TutorTraceMetrics:
    provider: str = ""
    model: str = ""
    tutor_mode: str = ""
    latency_ms: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    retrieval_latency_ms: float = 0.0
    retrieved_chunks_count: int = 0
    reranking_latency_ms: float = 0.0
    stream_completed: bool = False
    error: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "model": self.model,
            "tutor_mode": self.tutor_mode,
            "latency_ms": round(self.latency_ms, 2),
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "retrieval_latency_ms": round(self.retrieval_latency_ms, 2),
            "retrieved_chunks_count": self.retrieved_chunks_count,
            "reranking_latency_ms": round(self.reranking_latency_ms, 2),
            "stream_completed": self.stream_completed,
            "error": self.error,
        }


class ObservabilityRecorder:
    """Records AI & RAG telemetry without logging secrets or private document contents."""

    def __init__(self) -> None:
        self._client: Any | None = None
        settings = get_settings()
        if settings.langfuse_configured():
            try:
                from langfuse import Langfuse

                self._client = Langfuse(
                    public_key=settings.langfuse_public_key,
                    secret_key=settings.langfuse_secret_key,
                    host=settings.langfuse_host,
                )
            except Exception as exc:  # pragma: no cover - optional external SDK failure
                logger.warning("Langfuse initialization skipped: %s", exc)
                self._client = None

    def is_enabled(self) -> bool:
        return self._client is not None

    def record_tutor_turn(
        self,
        *,
        user_id: str,
        conversation_id: str,
        metrics: TutorTraceMetrics,
    ) -> None:
        logger.info(
            "tutor_trace user=%s convo=%s provider=%s model=%s mode=%s latency_ms=%.1f "
            "tokens=%d+%d retrieval_ms=%.1f chunks=%d rerank_ms=%.1f completed=%s error=%s",
            user_id,
            conversation_id,
            metrics.provider,
            metrics.model,
            metrics.tutor_mode,
            metrics.latency_ms,
            metrics.prompt_tokens,
            metrics.completion_tokens,
            metrics.retrieval_latency_ms,
            metrics.retrieved_chunks_count,
            metrics.reranking_latency_ms,
            metrics.stream_completed,
            metrics.error or "none",
        )
        if self._client is not None:
            try:
                trace = self._client.trace(
                    name="learnverse_tutor_turn",
                    user_id=user_id,
                    session_id=conversation_id,
                    metadata=metrics.to_dict(),
                )
                trace.generation(
                    name="tutor_completion",
                    model=metrics.model,
                    usage={
                        "input": metrics.prompt_tokens,
                        "output": metrics.completion_tokens,
                    },
                    metadata={"provider": metrics.provider, "error": metrics.error},
                )
            except Exception as exc:  # pragma: no cover
                logger.debug("Langfuse trace emission ignored: %s", exc)


_recorder: ObservabilityRecorder | None = None


def get_observability() -> ObservabilityRecorder:
    global _recorder
    if _recorder is None:
        _recorder = ObservabilityRecorder()
    return _recorder
