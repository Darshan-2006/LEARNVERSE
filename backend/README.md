# LEARNVERSE Backend

FastAPI + SQLAlchemy 2.0 + Alembic + Celery foundation for the LEARNVERSE AI Education OS.

## Commands

```powershell
.\.venv\Scripts\Activate.ps1
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Verification

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pytest
```
