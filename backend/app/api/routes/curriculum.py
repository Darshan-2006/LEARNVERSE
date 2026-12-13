"""Curriculum routes: subjects, courses, topics, and knowledge graph."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_optional_user
from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.models.assessment import MasteryRecord
from app.models.curriculum import Course, Subject, Topic, TopicPrerequisite
from app.models.user import User
from app.schemas.common import ApiResponse, PaginatedResponse, build_pagination
from app.schemas.learning import CourseRead, SubjectRead, TopicPrerequisiteRead, TopicRead

router = APIRouter(tags=["Curriculum & Knowledge"])


@router.get("/subjects", response_model=PaginatedResponse[SubjectRead])
def list_subjects(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[SubjectRead]:
    total = int(db.scalar(select(func.count(Subject.id))) or 0)
    rows = db.scalars(
        select(Subject)
        .order_by(Subject.display_order)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return PaginatedResponse(
        data=[SubjectRead.model_validate(r) for r in rows],
        pagination=build_pagination(page, page_size, total),
    )


@router.get("/subjects/{slug}", response_model=ApiResponse[SubjectRead])
def get_subject(slug: str, db: Session = Depends(get_db)) -> ApiResponse[SubjectRead]:
    subject = db.scalar(select(Subject).where(Subject.slug == slug))
    if not subject:
        raise NotFoundError("Subject not found.")
    return ApiResponse(data=SubjectRead.model_validate(subject))


@router.get("/courses", response_model=PaginatedResponse[CourseRead])
def list_courses(
    subject_id: uuid.UUID | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[CourseRead]:
    stmt = select(Course)
    count_stmt = select(func.count(Course.id))
    if subject_id:
        stmt = stmt.where(Course.subject_id == subject_id)
        count_stmt = count_stmt.where(Course.subject_id == subject_id)
    total = int(db.scalar(count_stmt) or 0)
    rows = db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    return PaginatedResponse(
        data=[CourseRead.model_validate(r) for r in rows],
        pagination=build_pagination(page, page_size, total),
    )


@router.get("/topics", response_model=PaginatedResponse[TopicRead])
def list_topics(
    subject_id: uuid.UUID | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[TopicRead]:
    stmt = select(Topic)
    count_stmt = select(func.count(Topic.id))
    if subject_id:
        stmt = stmt.where(Topic.subject_id == subject_id)
        count_stmt = count_stmt.where(Topic.subject_id == subject_id)
    total = int(db.scalar(count_stmt) or 0)
    rows = db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    return PaginatedResponse(
        data=[TopicRead.model_validate(r) for r in rows],
        pagination=build_pagination(page, page_size, total),
    )


@router.get("/topics/{slug}", response_model=ApiResponse[TopicRead])
def get_topic(slug: str, db: Session = Depends(get_db)) -> ApiResponse[TopicRead]:
    topic = db.scalar(select(Topic).where(Topic.slug == slug))
    if not topic:
        raise NotFoundError("Topic not found.")
    return ApiResponse(data=TopicRead.model_validate(topic))


@router.get("/knowledge/graph", response_model=ApiResponse[dict[str, Any]])
def get_knowledge_graph(
    subject_id: uuid.UUID | None = None,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, Any]]:
    topic_stmt = select(Topic)
    if subject_id:
        topic_stmt = topic_stmt.where(Topic.subject_id == subject_id)
    topics = db.scalars(topic_stmt).all()
    topic_ids = {t.id for t in topics}

    edges = db.scalars(select(TopicPrerequisite)).all()
    filtered_edges = [
        TopicPrerequisiteRead.model_validate(e).model_dump(mode="json")
        for e in edges
        if e.topic_id in topic_ids and e.prerequisite_topic_id in topic_ids
    ]

    mastery_by_topic: dict[uuid.UUID, MasteryRecord] = {}
    if current_user:
        records = db.scalars(
            select(MasteryRecord).where(MasteryRecord.user_id == current_user.id)
        ).all()
        mastery_by_topic = {r.topic_id: r for r in records}

    nodes = []
    for t in topics:
        m = mastery_by_topic.get(t.id)
        nodes.append(
            {
                **TopicRead.model_validate(t).model_dump(mode="json"),
                "mastery_score": m.mastery_score if m else 0.0,
                "confidence_level": m.confidence_level if m else "unassessed",
            }
        )

    return ApiResponse(
        data={
            "nodes": nodes,
            "edges": filtered_edges,
            "adaptive_engine_status": "foundation_graph_active",
        }
    )
