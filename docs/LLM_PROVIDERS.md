# LEARNVERSE — Multi-Provider LLM Engine

Implemented in `backend/app/integrations/ai_provider.py` (`LiteLLMProviderAdapter`, `resolve_provider_config`, `list_provider_statuses`).

## Supported Providers

| Provider ID | Display Name | Credential Source | Example Models |
| :--- | :--- | :--- | :--- |
| `gemini` | Google Gemini | `GEMINI_API_KEY` / `GOOGLE_API_KEY` or user key | `gemini/gemini-3.5-flash-lite`, `gemini/gemini-2.5-pro` |
| `openai` | OpenAI | `OPENAI_API_KEY` or user key | `gpt-4o-mini`, `gpt-4o` |
| `anthropic` | Anthropic Claude | `ANTHROPIC_API_KEY` or user key | `claude-3-5-sonnet-latest`, `claude-3-5-haiku-latest` |
| `deepseek` | DeepSeek | `DEEPSEEK_API_KEY` or user key | `deepseek/deepseek-chat`, `deepseek/deepseek-reasoner` |
| `qwen` | Qwen (DashScope) | `DASHSCOPE_API_KEY` / `QWEN_API_KEY` or user key | `openai/qwen-plus`, `openai/qwen-max` |
| `openai_compatible` | OpenAI-Compatible | `OPENAI_COMPATIBLE_API_KEY` + `OPENAI_COMPATIBLE_BASE_URL` or user config | `openai/custom-model` |
| `ollama` | Ollama (Local) | `OLLAMA_BASE_URL` or user base URL | `ollama/llama3.2`, `ollama/qwen2.5:7b` |

## Credential Security & Encryption

- Server-wide API keys are read from environment variables / `backend/.env`.
- Per-user API keys saved via **Settings -> Provider Credentials** (`PUT /api/v1/users/me/providers`) are encrypted at rest in `user_provider_credentials` using **Fernet** (`CREDENTIAL_ENCRYPTION_KEY` or derived from `SECRET_KEY`).
- Raw keys are **never** returned in API responses (only non-reversible `key_hint`, e.g., `AIza…9xQp`) and are scrubbed from error/log strings via `redact_secrets_from_text`.
- When a selected provider has no credentials configured, `/api/v1/tutor/*` reports `setup_required` instead of fabricating responses.
