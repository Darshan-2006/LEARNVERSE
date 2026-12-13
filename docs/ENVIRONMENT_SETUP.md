# LEARNVERSE — Environment & Services Setup Guide

## 1. Local Quick Start (Zero External Services Required)

LEARNVERSE runs locally out of the box using SQLite (`learnverse.db`), eager Celery indexing, and embedded disk Qdrant (`./storage/qdrant`):

```powershell
cd $env:USERPROFILE\Desktop\LEARNVERSE
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
cd ..
npm run dev
```

- Frontend: `http://127.0.0.1:5173`
- Backend Health: `http://127.0.0.1:8000/api/v1/health`
- OpenAPI Docs: `http://127.0.0.1:8000/docs`

## 2. Database Migrations

```powershell
cd $env:USERPROFILE\Desktop\LEARNVERSE\backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
```

## 3. Configuring Optional Services

### Qdrant Vector Server (Optional in Local Dev)
- Leave `QDRANT_URL` unset to use embedded disk Qdrant at `./storage/qdrant`.
- For production or multi-worker deployments, run Qdrant (`docker run -p 6333:6333 qdrant/qdrant`) and set `QDRANT_URL=http://localhost:6333` (and `QDRANT_API_KEY` if secured).

### Embeddings Download Control (`EMBEDDING_ALLOW_DOWNLOAD`)
- Defaults to `false` so local document uploads use cached FastEmbed ONNX weights if present and otherwise immediately fall back to deterministic local hash embeddings without hanging on offline/restricted HuggingFace network calls.
- Set `EMBEDDING_ALLOW_DOWNLOAD=true` if you want FastEmbed to download `BAAI/bge-small-en-v1.5` on first startup.

### Langfuse Observability (Optional)
- Set `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, and `LANGFUSE_HOST` in `backend/.env`.
- When unset, LEARNVERSE logs structured anonymized trace metrics locally without failing.

### Encryption & Auth Keys (Required for Production)
- Generate strong random keys for `SECRET_KEY` and `CREDENTIAL_ENCRYPTION_KEY`:
  ```powershell
  python -c "import secrets; print(secrets.token_urlsafe(48))"
  ```

## 4. Which Features Require Credentials vs. Work Locally

- **Works fully offline / without API keys**: Auth, Curriculum & Knowledge Graph, 3D Interactive Laboratory, Practice Quizzes & Flashcards, My Library (Tiptap notes, collections), Document parsing/OCR/chunking, SymPy symbolic verification, and Theme/Profile settings.
- **Requires an LLM provider key or local Ollama endpoint**: Live AI Tutor completion & SSE streaming responses.
- **Optional external services**: Remote Qdrant server, PostgreSQL + Redis (for multi-worker Celery), Langfuse cloud/self-hosted tracing.
