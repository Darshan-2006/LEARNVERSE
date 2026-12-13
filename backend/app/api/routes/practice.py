"""Practice, quizzes, attempts, mistake review, and topic mastery routes."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.api.dependencies.auth import get_current_user
from app.core.exceptions import ForbiddenError, NotFoundError
from app.database.session import get_db
from app.models.assessment import MasteryRecord, Question, Quiz, QuizAttempt
from app.models.user import User
from app.schemas.common import ApiResponse, PaginatedResponse, build_pagination
from app.schemas.learning import (
    MasteryRecordRead,
    QuestionReviewRead,
    QuizAttemptCreate,
    QuizAttemptRead,
    QuizRead,
)
from app.services.learning_service import submit_quiz_attempt

quizzes_router = APIRouter(prefix="/quizzes", tags=["Quizzes"])
assessments_router = APIRouter(prefix="/assessments", tags=["Assessments"])


@quizzes_router.get("", response_model=PaginatedResponse[QuizRead])
def list_quizzes(
    subject_id: uuid.UUID | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[QuizRead]:
    stmt = select(Quiz).options(selectinload(Quiz.questions)).where(Quiz.is_published.is_(True))
    count_stmt = select(func.count(Quiz.id)).where(Quiz.is_published.is_(True))
    if subject_id:
        stmt = stmt.where(Quiz.subject_id == subject_id)
        count_stmt = count_stmt.where(Quiz.subject_id == subject_id)
    total = int(db.scalar(count_stmt) or 0)
    rows = db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    return PaginatedResponse(
        data=[QuizRead.model_validate(r) for r in rows],
        pagination=build_pagination(page, page_size, total),
    )


@quizzes_router.get("/{quiz_id}", response_model=ApiResponse[QuizRead])
def get_quiz(quiz_id: uuid.UUID, db: Session = Depends(get_db)) -> ApiResponse[QuizRead]:
    quiz = db.scalar(select(Quiz).options(selectinload(Quiz.questions)).where(Quiz.id == quiz_id))
    if not quiz:
        raise NotFoundError("Quiz not found.")
    return ApiResponse(data=QuizRead.model_validate(quiz))


@quizzes_router.post(
    "/{quiz_id}/attempts",
    response_model=ApiResponse[QuizAttemptRead],
    status_code=status.HTTP_201_CREATED,
)
def submit_attempt(
    quiz_id: uuid.UUID,
    payload: QuizAttemptCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[QuizAttemptRead]:
    attempt = submit_quiz_attempt(db, current_user, quiz_id, payload)
    return ApiResponse(data=QuizAttemptRead.model_validate(attempt), message="Attempt graded.")


@assessments_router.get("/attempts", response_model=PaginatedResponse[QuizAttemptRead])
def list_attempts(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[QuizAttemptRead]:
    total = int(
        db.scalar(select(func.count(QuizAttempt.id)).where(QuizAttempt.user_id == current_user.id))
        or 0
    )
    rows = db.scalars(
        select(QuizAttempt)
        .options(selectinload(QuizAttempt.answers))
        .where(QuizAttempt.user_id == current_user.id)
        .order_by(QuizAttempt.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return PaginatedResponse(
        data=[QuizAttemptRead.model_validate(r) for r in rows],
        pagination=build_pagination(page, page_size, total),
    )


@assessments_router.get("/attempts/{attempt_id}", response_model=ApiResponse[dict[str, Any]])
def review_attempt(
    attempt_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, Any]]:
    attempt = db.scalar(
        select(QuizAttempt)
        .options(selectinload(QuizAttempt.answers))
        .where(QuizAttempt.id == attempt_id)
    )
    if not attempt:
        raise NotFoundError("Quiz attempt not found.")
    if attempt.user_id != current_user.id:
        raise ForbiddenError("You do not have access to this attempt.")

    questions = db.scalars(select(Question).where(Question.quiz_id == attempt.quiz_id)).all()
    return ApiResponse(
        data={
            "attempt": QuizAttemptRead.model_validate(attempt).model_dump(mode="json"),
            "questions": [
                QuestionReviewRead.model_validate(q).model_dump(mode="json") for q in questions
            ],
        }
    )


@assessments_router.get("/mastery", response_model=ApiResponse[list[MasteryRecordRead]])
def list_mastery(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[list[MasteryRecordRead]]:
    rows = db.scalars(select(MasteryRecord).where(MasteryRecord.user_id == current_user.id)).all()
    return ApiResponse(data=[MasteryRecordRead.model_validate(r) for r in rows])
