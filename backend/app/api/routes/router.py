"""Versioned API v1 router aggregation and health check."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.routes.auth import router as auth_router
from app.api.routes.curriculum import router as curriculum_router
from app.api.routes.documents import router as documents_router
from app.api.routes.experience import (
    dynamic_knowledge_router,
    dynamic_lab_router,
    dynamic_practice_router,
    experience_router,
    sandbox_router,
    sessions_router,
)
from app.api.routes.laboratory import assets_router, simulations_router, visualizations_router
from app.api.routes.lessons import lessons_router, video_router
from app.api.routes.library_analytics import analytics_router, library_router
from app.api.routes.practice import assessments_router, quizzes_router
from app.api.routes.tutor import conversations_router, tutor_router
from app.api.routes.users import router as users_router
from app.core.config import get_settings
from app.database.session import get_db
from app.schemas.common import ApiResponse

api_v1_router = APIRouter()


@api_v1_router.get("/health", tags=["System"], response_model=ApiResponse[dict[str, Any]])
def health_check(db: Session = Depends(get_db)) -> ApiResponse[dict[str, Any]]:
    settings = get_settings()
    db.execute(text("SELECT 1"))
    return ApiResponse(
        data={
            "status": "healthy",
            "service": settings.app_name,
            "version": settings.app_version,
            "environment": settings.app_env,
            "database_dialect": "sqlite" if settings.is_sqlite else "postgresql",
            "ai_provider_configured": settings.ai_provider_configured(),
            "timestamp": datetime.now(UTC).isoformat(),
        }
    )


api_v1_router.include_router(auth_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(curriculum_router)
api_v1_router.include_router(tutor_router)
api_v1_router.include_router(conversations_router)
api_v1_router.include_router(documents_router)
api_v1_router.include_router(lessons_router)
api_v1_router.include_router(video_router)
api_v1_router.include_router(visualizations_router)
api_v1_router.include_router(simulations_router)
api_v1_router.include_router(assets_router)
api_v1_router.include_router(quizzes_router)
api_v1_router.include_router(assessments_router)
api_v1_router.include_router(library_router)
api_v1_router.include_router(analytics_router)
api_v1_router.include_router(experience_router)
api_v1_router.include_router(sessions_router)
api_v1_router.include_router(dynamic_lab_router)
api_v1_router.include_router(dynamic_practice_router)
api_v1_router.include_router(sandbox_router)
api_v1_router.include_router(dynamic_knowledge_router)
