"""Multi-provider LLM engine powered by LiteLLM with streaming, fallbacks, and safe errors."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any

from app.core.config import get_settings
from app.core.exceptions import IntegrationNotConfiguredError
from app.core.security import redact_secrets_from_text

logger = logging.getLogger("learnverse.llm")


@dataclass(frozen=True, slots=True)
class ModelDescriptor:
    provider: str
    model: str
    display_name: str
    supports_streaming: bool = True
    supports_tools: bool = True
    context_window: int = 128_000


@dataclass(slots=True)
class ProviderStatusInfo:
    id: str
    display_name: str
    configured: bool
    config_source: str  # "environment" | "user" | "unconfigured"
    key_hint: str | None = None
    base_url: str | None = None
    requires_api_key: bool = True
    models: list[ModelDescriptor] = field(default_factory=list)


@dataclass(slots=True)
class ResolvedProviderConfig:
    provider: str
    model: str
    api_key: str | None
    api_base: str | None
    configured: bool
    config_source: str


@dataclass(slots=True)
class LLMStreamChunk:
    delta: str = ""
    done: bool = False
    prompt_tokens: int = 0
    completion_tokens: int = 0
    resolved_model: str = ""


PROVIDER_CATALOG: dict[str, tuple[str, bool, list[ModelDescriptor]]] = {
    "gemini": (
        "Google Gemini",
        True,
        [
            ModelDescriptor(
                "gemini",
                "gemini/gemini-3.5-flash-lite",
                "Gemini 3.5 Flash Lite",
                True,
                True,
                1_000_000,
            ),
            ModelDescriptor(
                "gemini", "gemini/gemini-2.5-pro", "Gemini 2.5 Pro", True, True, 1_000_000
            ),
        ],
    ),
    "openai": (
        "OpenAI",
        True,
        [
            ModelDescriptor("openai", "gpt-4o-mini", "GPT-4o mini", True, True, 128_000),
            ModelDescriptor("openai", "gpt-4o", "GPT-4o", True, True, 128_000),
        ],
    ),
    "anthropic": (
        "Anthropic Claude",
        True,
        [
            ModelDescriptor(
                "anthropic", "claude-3-5-sonnet-latest", "Claude 3.5 Sonnet", True, True, 200_000
            ),
            ModelDescriptor(
                "anthropic", "claude-3-5-haiku-latest", "Claude 3.5 Haiku", True, True, 200_000
            ),
        ],
    ),
    "deepseek": (
        "DeepSeek",
        True,
        [
            ModelDescriptor(
                "deepseek", "deepseek/deepseek-chat", "DeepSeek Chat", True, True, 64_000
            ),
            ModelDescriptor(
                "deepseek", "deepseek/deepseek-reasoner", "DeepSeek Reasoner", True, False, 64_000
            ),
        ],
    ),
    "qwen": (
        "Qwen (DashScope)",
        True,
        [
            ModelDescriptor("qwen", "openai/qwen-plus", "Qwen Plus", True, True, 131_072),
            ModelDescriptor("qwen", "openai/qwen-max", "Qwen Max", True, True, 32_768),
        ],
    ),
    "openai_compatible": (
        "OpenAI-Compatible Endpoint",
        True,
        [
            ModelDescriptor(
                "openai_compatible",
                "openai/custom-model",
                "Custom OpenAI-Compatible Model",
                True,
                True,
                128_000,
            ),
        ],
    ),
    "ollama": (
        "Ollama (Local)",
        False,
        [
            ModelDescriptor("ollama", "ollama/llama3.2", "Llama 3.2 (Local)", True, True, 128_000),
            ModelDescriptor(
                "ollama", "ollama/qwen2.5:7b", "Qwen 2.5 7B (Local)", True, True, 32_768
            ),
        ],
    ),
}


def resolve_provider_config(
    *,
    provider: str,
    model: str | None = None,
    user_credentials: dict[str, dict[str, Any]] | None = None,
) -> ResolvedProviderConfig:
    """Resolve effective credentials (user-encrypted credential overrides env if present)."""
    settings = get_settings()
    norm_provider = provider.strip().lower()
    legacy_provider_fallback = norm_provider not in PROVIDER_CATALOG
    if legacy_provider_fallback:
        norm_provider = settings.default_llm_provider

    catalog_models = PROVIDER_CATALOG[norm_provider][2]
    if legacy_provider_fallback and model in (None, "", "gpt-4o-mini"):
        model = None
    elif norm_provider in {"gemini", "anthropic", "deepseek", "ollama"} and model == "gpt-4o-mini":
        model = None

    resolved_model = model or (
        catalog_models[0].model if catalog_models else settings.default_llm_model
    )

    user_entry = (user_credentials or {}).get(norm_provider)
    if user_entry and user_entry.get("is_active") and user_entry.get("api_key"):
        custom_model = user_entry.get("custom_model")
        return ResolvedProviderConfig(
            provider=norm_provider,
            model=model or custom_model or resolved_model,
            api_key=str(user_entry["api_key"]),
            api_base=user_entry.get("base_url") or _default_api_base(norm_provider),
            configured=True,
            config_source="user",
        )

    env_key: str | None = None
    env_base: str | None = _default_api_base(norm_provider)
    if norm_provider == "openai":
        env_key = settings.openai_api_key
    elif norm_provider == "anthropic":
        env_key = settings.anthropic_api_key
    elif norm_provider == "gemini":
        env_key = settings.effective_gemini_key()
    elif norm_provider == "deepseek":
        env_key = settings.deepseek_api_key
    elif norm_provider == "qwen":
        env_key = settings.effective_qwen_key()
    elif norm_provider == "openai_compatible":
        env_key = settings.openai_compatible_api_key
        env_base = settings.openai_compatible_base_url
        if not model and settings.openai_compatible_model:
            resolved_model = settings.openai_compatible_model
    elif norm_provider == "ollama":
        env_base = settings.ollama_base_url
        if env_base:
            return ResolvedProviderConfig(
                provider=norm_provider,
                model=resolved_model,
                api_key=None,
                api_base=env_base,
                configured=True,
                config_source="environment",
            )

    if norm_provider == "openai_compatible":
        is_configured = bool(env_key and env_base)
    elif norm_provider == "ollama":
        is_configured = bool(env_base)
    else:
        is_configured = bool(env_key)

    return ResolvedProviderConfig(
        provider=norm_provider,
        model=resolved_model,
        api_key=env_key,
        api_base=env_base,
        configured=is_configured,
        config_source="environment" if is_configured else "unconfigured",
    )


def _default_api_base(provider: str) -> str | None:
    if provider == "qwen":
        return "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
    return None


def list_provider_statuses(
    user_credentials: dict[str, dict[str, Any]] | None = None,
) -> list[ProviderStatusInfo]:
    """Return non-sensitive status and model capabilities for all supported providers."""
    results: list[ProviderStatusInfo] = []
    for pid, (display_name, requires_key, models) in PROVIDER_CATALOG.items():
        resolved = resolve_provider_config(provider=pid, user_credentials=user_credentials)
        user_entry = (user_credentials or {}).get(pid)
        results.append(
            ProviderStatusInfo(
                id=pid,
                display_name=display_name,
                configured=resolved.configured,
                config_source=resolved.config_source,
                key_hint=user_entry.get("key_hint") if user_entry else None,
                base_url=resolved.api_base,
                requires_api_key=requires_key,
                models=models,
            )
        )
    return results


def _normalize_litellm_model(provider: str, model: str) -> str:
    if provider == "openai_compatible" and not model.startswith("openai/"):
        return f"openai/{model}"
    if provider == "qwen" and not model.startswith("openai/"):
        return f"openai/{model}"
    if provider == "gemini" and not model.startswith("gemini/"):
        return f"gemini/{model}"
    if provider == "deepseek" and not model.startswith("deepseek/"):
        return f"deepseek/{model}"
    if provider == "ollama" and not model.startswith("ollama/"):
        return f"ollama/{model}"
    return model


class LiteLLMProviderAdapter:
    """Unified multi-provider completion & streaming engine using LiteLLM."""

    async def stream_chat(
        self,
        *,
        messages: list[dict[str, str]],
        provider: str,
        model: str | None = None,
        user_credentials: dict[str, dict[str, Any]] | None = None,
        temperature: float = 0.3,
    ) -> AsyncIterator[LLMStreamChunk]:
        settings = get_settings()
        cfg = resolve_provider_config(
            provider=provider, model=model, user_credentials=user_credentials
        )
        if not cfg.configured:
            raise IntegrationNotConfiguredError(
                f"Provider '{cfg.provider}' is not configured. "
                "Add an API key or select a configured provider."
            )

        import asyncio

        import litellm

        litellm.suppress_debug_info = True
        litellm.drop_params = True
        litellm_model = _normalize_litellm_model(cfg.provider, cfg.model)
        candidates = [litellm_model, *settings.llm_fallback_models]
        last_error: Exception | None = None

        for candidate_model in candidates:
            for backoff_attempt in range(3):
                try:
                    kwargs: dict[str, Any] = {
                        "model": candidate_model,
                        "messages": messages,
                        "stream": True,
                        "timeout": settings.llm_request_timeout_seconds,
                        "num_retries": settings.llm_max_retries,
                        "temperature": temperature,
                        "stream_options": {"include_usage": True},
                    }
                    if cfg.api_key and candidate_model == litellm_model:
                        kwargs["api_key"] = cfg.api_key
                    if cfg.api_base and candidate_model == litellm_model:
                        kwargs["api_base"] = cfg.api_base

                    response = await litellm.acompletion(**kwargs)
                    prompt_tokens = 0
                    completion_tokens = 0
                    async for chunk in response:
                        choices = getattr(chunk, "choices", None) or []
                        delta_text = ""
                        if choices:
                            delta_obj = getattr(choices[0], "delta", None)
                            if delta_obj is not None:
                                delta_text = getattr(delta_obj, "content", None) or ""
                        usage = getattr(chunk, "usage", None)
                        if usage is not None:
                            prompt_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
                            completion_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
                        if delta_text:
                            yield LLMStreamChunk(
                                delta=delta_text,
                                done=False,
                                resolved_model=candidate_model,
                            )
                    yield LLMStreamChunk(
                        delta="",
                        done=True,
                        prompt_tokens=prompt_tokens,
                        completion_tokens=completion_tokens,
                        resolved_model=candidate_model,
                    )
                    return
                except Exception as exc:
                    last_error = exc
                    safe_err = redact_secrets_from_text(str(exc))
                    is_transient = (
                        "503" in safe_err
                        or "UNAVAILABLE" in safe_err
                        or "429" in safe_err
                        or "high demand" in safe_err.lower()
                    )
                    if is_transient and backoff_attempt < 2 and "test" not in settings.app_env:
                        await asyncio.sleep(1.5 * (backoff_attempt + 1))
                        continue
                    logger.warning("LLM call failed on model=%s: %s", candidate_model, safe_err)
                    break

        safe_msg = redact_secrets_from_text(str(last_error or "Unknown provider error"))
        raise RuntimeError(f"All configured model candidates failed: {safe_msg}")

    async def complete_chat(
        self,
        *,
        messages: list[dict[str, str]],
        provider: str,
        model: str | None = None,
        user_credentials: dict[str, dict[str, Any]] | None = None,
        temperature: float = 0.3,
    ) -> tuple[str, int, int, str]:
        parts: list[str] = []
        prompt_tokens = 0
        completion_tokens = 0
        resolved_model = model or ""
        async for chunk in self.stream_chat(
            messages=messages,
            provider=provider,
            model=model,
            user_credentials=user_credentials,
            temperature=temperature,
        ):
            if chunk.delta:
                parts.append(chunk.delta)
            if chunk.done:
                prompt_tokens = chunk.prompt_tokens
                completion_tokens = chunk.completion_tokens
                resolved_model = chunk.resolved_model
        return "".join(parts), prompt_tokens, completion_tokens, resolved_model
