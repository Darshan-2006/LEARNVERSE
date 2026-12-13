# LEARNVERSE — Development Guide

## Prerequisites

- **Python** 3.12+
- **Node.js** 20+ (tested on Node 26 / npm 11)
- **PostgreSQL 16 & Redis 7** (recommended for production via `docker-compose.yml`; SQLite fallback is enabled automatically when `DATABASE_URL` is omitted or uses `sqlite:///`)

## 1. Backend Setup

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Install runtime & dev dependencies:
pip install -r requirements.txt
# Run database migrations:
alembic upgrade head
# Start API server:
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

## 3. Unified Root Command

Once both environments are installed:

```bash
npm run dev
```

This runs `alembic upgrade head` and starts both FastAPI (`127.0.0.1:8000`) and Vite (`127.0.0.1:5173`).

## 4. Docker Compose (PostgreSQL + Redis + Celery + API + Frontend)

```bash
docker compose up --build
```

## 5. Verification & Testing

### Backend
```bash
cd backend
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pytest
```

### Frontend
```bash
cd frontend
npm run typecheck
npm run lint
npm run test
npm run build
```
