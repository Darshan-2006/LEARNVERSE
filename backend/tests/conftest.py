"""Pytest fixtures for LEARNVERSE backend API and database tests."""

from __future__ import annotations

import os
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

os.environ["APP_ENV"] = "test"
os.environ["CELERY_TASK_ALWAYS_EAGER"] = "true"

import app.integrations.document_pipeline as doc_pipe  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.seed import seed_academic_catalog  # noqa: E402
from app.database.session import get_db  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture(scope="function")
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    db_file = tmp_path / "learnverse_test.db"
    storage_dir = tmp_path / "storage"
    qdrant_dir = tmp_path / "qdrant"

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file.as_posix()}")
    monkeypatch.setenv("LOCAL_STORAGE_PATH", str(storage_dir))
    monkeypatch.setenv("QDRANT_LOCAL_PATH", str(qdrant_dir))
    monkeypatch.setenv("EMBEDDING_OFFLINE_FALLBACK", "true")
    for key_var in (
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "DEEPSEEK_API_KEY",
        "DASHSCOPE_API_KEY",
        "QWEN_API_KEY",
        "QDRANT_URL",
        "LANGFUSE_PUBLIC_KEY",
        "LANGFUSE_SECRET_KEY",
    ):
        monkeypatch.delenv(key_var, raising=False)

    get_settings.cache_clear()
    doc_pipe._vector_store = None

    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(
        bind=engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    Base.metadata.create_all(bind=engine)
    with TestingSessionLocal() as db:
        seed_academic_catalog(db)

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    if doc_pipe._vector_store is not None and doc_pipe._vector_store._client is not None:
        try:
            doc_pipe._vector_store._client.close()
        except Exception:
            pass
        doc_pipe._vector_store = None

    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    get_settings.cache_clear()
