"""Personal learning library, collections, analytics, and background job routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.security import sanitize_user_text
from app.database.session import get_db
from app.models.learning import BackgroundJob, Collection, SavedItem
from app.models.user import User
from app.schemas.common import ApiResponse, PaginatedResponse, build_pagination
from app.schemas.learning import (
    AnalyticsSummaryRead,
    BackgroundJobRead,
    CollectionCreate,
    CollectionRead,
    LearningEventCreate,
    SavedItemCreate,
    SavedItemRead,
    SavedItemUpdate,
)
from app.services.learning_service import (
    create_collection,
    create_saved_item,
    get_user_analytics_summary,
    record_learning_event,
)

library_router = APIRouter(prefix="/library", tags=["Learning Library"])
analytics_router = APIRouter(prefix="/analytics", tags=["Analytics & Jobs"])


@library_router.get("/collections", response_model=ApiResponse[list[CollectionRead]])
def list_collections(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[list[CollectionRead]]:
    rows = db.scalars(
        select(Collection)
        .where(Collection.user_id == current_user.id)
        .order_by(Collection.created_at.desc())
    ).all()
    return ApiResponse(data=[CollectionRead.model_validate(r) for r in rows])


@library_router.post(
    "/collections",
    response_model=ApiResponse[CollectionRead],
    status_code=status.HTTP_201_CREATED,
)
def new_collection(
    payload: CollectionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[CollectionRead]:
    col = create_collection(db, current_user, payload)
    return ApiResponse(data=CollectionRead.model_validate(col), message="Collection created.")


@library_router.get("/items", response_model=PaginatedResponse[SavedItemRead])
def list_saved_items(
    item_type: str | None = None,
    topic: str | None = None,
    favorites_only: bool = False,
    q: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=40, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[SavedItemRead]:
    stmt = select(SavedItem).where(SavedItem.user_id == current_user.id)
    count_stmt = select(func.count(SavedItem.id)).where(SavedItem.user_id == current_user.id)

    if item_type:
        stmt = stmt.where(SavedItem.item_type == item_type)
        count_stmt = count_stmt.where(SavedItem.item_type == item_type)
    if topic:
        tpat = f"%{topic.strip()}%"
        stmt = stmt.where(SavedItem.topic_label.ilike(tpat))
        count_stmt = count_stmt.where(SavedItem.topic_label.ilike(tpat))
    if favorites_only:
        stmt = stmt.where(SavedItem.is_favorite.is_(True))
        count_stmt = count_stmt.where(SavedItem.is_favorite.is_(True))
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(SavedItem.title.ilike(pattern))
        count_stmt = count_stmt.where(SavedItem.title.ilike(pattern))

    total = int(db.scalar(count_stmt) or 0)
    rows = db.scalars(
        stmt.order_by(SavedItem.is_favorite.desc(), SavedItem.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return PaginatedResponse(
        data=[SavedItemRead.model_validate(r) for r in rows],
        pagination=build_pagination(page, page_size, total),
    )


@library_router.post(
    "/items",
    response_model=ApiResponse[SavedItemRead],
    status_code=status.HTTP_201_CREATED,
)
def save_item(
    payload: SavedItemCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[SavedItemRead]:
    item = create_saved_item(db, current_user, payload)
    return ApiResponse(data=SavedItemRead.model_validate(item), message="Saved to library.")


@library_router.patch("/items/{item_id}", response_model=ApiResponse[SavedItemRead])
def update_saved_item(
    item_id: uuid.UUID,
    payload: SavedItemUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[SavedItemRead]:
    item = db.get(SavedItem, item_id)
    if not item:
        raise NotFoundError("Saved item not found.")
    if item.user_id != current_user.id:
        raise ForbiddenError("You do not have access to this item.")
    if payload.title is not None:
        item.title = sanitize_user_text(payload.title)[:210]
    if payload.topic_label is not None:
        item.topic_label = sanitize_user_text(payload.topic_label)[:175]
    if payload.summary is not None:
        item.summary = sanitize_user_text(payload.summary)[:950]
    if payload.collection_id is not None:
        item.collection_id = payload.collection_id
    if payload.is_favorite is not None:
        item.is_favorite = payload.is_favorite
    if payload.content_markdown is not None:
        item.content_markdown = sanitize_user_text(payload.content_markdown)
    if payload.tags is not None:
        item.tags = payload.tags
    db.commit()
    db.refresh(item)
    return ApiResponse(data=SavedItemRead.model_validate(item), message="Library item updated.")


@library_router.delete("/items/{item_id}", response_model=ApiResponse[dict[str, bool]])
def delete_saved_item(
    item_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, bool]]:
    item = db.get(SavedItem, item_id)
    if not item:
        raise NotFoundError("Saved item not found.")
    if item.user_id != current_user.id:
        raise ForbiddenError("You do not have access to this item.")
    db.delete(item)
    db.commit()
    return ApiResponse(data={"deleted": True}, message="Item removed from library.")


@analytics_router.get("/summary", response_model=ApiResponse[AnalyticsSummaryRead])
def analytics_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[AnalyticsSummaryRead]:
    summary = get_user_analytics_summary(db, current_user)
    return ApiResponse(data=summary)


@analytics_router.post(
    "/events", response_model=ApiResponse[dict[str, str]], status_code=status.HTTP_201_CREATED
)
def track_learning_event(
    payload: LearningEventCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, str]]:
    ev = record_learning_event(db, current_user, payload)
    return ApiResponse(data={"event_id": str(ev.id)})


@analytics_router.get("/jobs", response_model=ApiResponse[list[BackgroundJobRead]])
def list_background_jobs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[list[BackgroundJobRead]]:
    rows = db.scalars(
        select(BackgroundJob)
        .where(BackgroundJob.user_id == current_user.id)
        .order_by(BackgroundJob.created_at.desc())
        .limit(25)
    ).all()
    return ApiResponse(data=[BackgroundJobRead.model_validate(r) for r in rows])
