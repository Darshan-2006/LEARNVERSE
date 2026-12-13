"""Lesson storyboard, Video Studio pipeline, media delivery, and status routes (Prompt 03)."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.api.dependencies.auth import get_current_user
from app.core.exceptions import ForbiddenError, NotFoundError
from app.database.session import SessionLocal, get_db
from app.integrations.media_pipeline import get_visual_engine_capabilities
from app.integrations.storage import get_object_storage
from app.models.learning import BackgroundJob
from app.models.lesson import Lesson, LessonAsset, LessonChapter
from app.models.user import User
from app.schemas.common import ApiResponse, PaginatedResponse, build_pagination
from app.schemas.learning import (
    BackgroundJobRead,
    LessonCreate,
    LessonRead,
    SceneRegenerateRequest,
    StoryboardUpdateRequest,
)
from app.services.learning_service import create_lesson_blueprint
from app.services.video_pipeline_service import (
    execute_video_render_pipeline,
    regenerate_single_scene,
    request_lesson_render_cancel,
    update_lesson_storyboard,
)

lessons_router = APIRouter(prefix="/lessons", tags=["Lessons"])
video_router = APIRouter(prefix="/video", tags=["Video Studio"])


def _run_render_in_background(lesson_id: uuid.UUID, job_id: uuid.UUID) -> None:
    with SessionLocal() as bg_db:
        execute_video_render_pipeline(bg_db, lesson_id, job_id)


def _load_owned_lesson(db: Session, user: User, lesson_id: uuid.UUID) -> Lesson:
    lesson = db.scalar(
        select(Lesson)
        .options(
            selectinload(Lesson.chapters).selectinload(LessonChapter.scenes),
            selectinload(Lesson.assets),
        )
        .where(Lesson.id == lesson_id)
    )
    if not lesson:
        raise NotFoundError("Lesson not found.")
    if lesson.user_id != user.id:
        raise ForbiddenError("You do not have access to this lesson.")
    return lesson


@lessons_router.get("", response_model=PaginatedResponse[LessonRead])
def list_lessons(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[LessonRead]:
    total = int(
        db.scalar(select(func.count(Lesson.id)).where(Lesson.user_id == current_user.id)) or 0
    )
    rows = db.scalars(
        select(Lesson)
        .options(
            selectinload(Lesson.chapters).selectinload(LessonChapter.scenes),
            selectinload(Lesson.assets),
        )
        .where(Lesson.user_id == current_user.id)
        .order_by(Lesson.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return PaginatedResponse(
        data=[LessonRead.model_validate(r) for r in rows],
        pagination=build_pagination(page, page_size, total),
    )


@lessons_router.post(
    "", response_model=ApiResponse[dict[str, Any]], status_code=status.HTTP_201_CREATED
)
def create_lesson(
    payload: LessonCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, Any]]:
    lesson, job = create_lesson_blueprint(db, current_user, payload)
    if payload.auto_render:
        lesson.status = "queued"
        lesson.render_progress = 10
        db.commit()
        background_tasks.add_task(_run_render_in_background, lesson.id, job.id)

    return ApiResponse(
        data={
            "lesson": LessonRead.model_validate(lesson).model_dump(mode="json"),
            "job": BackgroundJobRead.model_validate(job).model_dump(mode="json"),
        },
        message="Structured lesson storyboard generated.",
    )


@lessons_router.get("/{lesson_id}", response_model=ApiResponse[LessonRead])
def get_lesson(
    lesson_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[LessonRead]:
    lesson = _load_owned_lesson(db, current_user, lesson_id)
    return ApiResponse(data=LessonRead.model_validate(lesson))


@lessons_router.put("/{lesson_id}/storyboard", response_model=ApiResponse[LessonRead])
def edit_lesson_storyboard(
    lesson_id: uuid.UUID,
    payload: StoryboardUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[LessonRead]:
    lesson = update_lesson_storyboard(
        db,
        current_user,
        lesson_id,
        scenes_payload=payload.scenes,
        aspect_ratio=payload.aspect_ratio,
        narration_enabled=payload.narration_enabled,
    )
    return ApiResponse(data=LessonRead.model_validate(lesson), message="Storyboard saved.")


@lessons_router.post(
    "/{lesson_id}/scenes/{scene_id}/regenerate", response_model=ApiResponse[LessonRead]
)
def regenerate_scene(
    lesson_id: uuid.UUID,
    scene_id: str,
    payload: SceneRegenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[LessonRead]:
    lesson = regenerate_single_scene(db, current_user, lesson_id, scene_id, payload.instruction)
    return ApiResponse(data=LessonRead.model_validate(lesson), message="Scene regenerated.")


@lessons_router.post("/{lesson_id}/render", response_model=ApiResponse[dict[str, Any]])
def start_lesson_render(
    lesson_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    sync: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, Any]]:
    lesson = _load_owned_lesson(db, current_user, lesson_id)
    job = BackgroundJob(
        user_id=current_user.id,
        task_name="video_rendering",
        status="queued",
        progress_percent=10,
        input_payload={"lesson_id": str(lesson.id), "aspect_ratio": lesson.aspect_ratio},
    )
    lesson.status = "queued"
    lesson.render_progress = 10
    lesson.error_message = None
    db.add(job)
    db.commit()
    db.refresh(job)

    if sync:
        lesson = execute_video_render_pipeline(db, lesson.id, job.id)
        db.refresh(job)
    else:
        background_tasks.add_task(_run_render_in_background, lesson.id, job.id)

    return ApiResponse(
        data={
            "lesson": LessonRead.model_validate(lesson).model_dump(mode="json"),
            "job": BackgroundJobRead.model_validate(job).model_dump(mode="json"),
        },
        message="Video rendering finished." if sync else "Video rendering started.",
    )


@lessons_router.post("/{lesson_id}/cancel", response_model=ApiResponse[dict[str, Any]])
def cancel_lesson_render(
    lesson_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, Any]]:
    lesson = _load_owned_lesson(db, current_user, lesson_id)
    signalled = request_lesson_render_cancel(lesson.id)
    if not signalled and lesson.status in {
        "queued",
        "analysing",
        "planning",
        "storyboarding",
        "generating_assets",
        "generating_narration",
        "composing",
        "rendering",
    }:
        lesson.status = "cancelled"
        lesson.error_message = "Render cancelled by user."
        db.commit()
    return ApiResponse(data={"cancelled": True, "signalled": signalled})


@lessons_router.get("/{lesson_id}/status", response_model=ApiResponse[dict[str, Any]])
def get_lesson_render_status(
    lesson_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, Any]]:
    lesson = _load_owned_lesson(db, current_user, lesson_id)
    return ApiResponse(
        data={
            "id": str(lesson.id),
            "status": lesson.status,
            "render_progress": lesson.render_progress,
            "duration_seconds": lesson.duration_seconds,
            "error_message": lesson.error_message,
            "metadata_json": lesson.metadata_json,
            "assets": [
                {
                    "id": str(a.id),
                    "asset_type": a.asset_type,
                    "mime_type": a.mime_type,
                    "status": a.status,
                    "metadata_json": a.metadata_json,
                }
                for a in lesson.assets
            ],
        }
    )


@lessons_router.get("/{lesson_id}/media/{asset_type}")
def download_or_stream_lesson_media(
    lesson_id: uuid.UUID,
    asset_type: str,
    download: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    lesson = _load_owned_lesson(db, current_user, lesson_id)
    asset = db.scalar(
        select(LessonAsset).where(
            LessonAsset.lesson_id == lesson.id,
            LessonAsset.asset_type == asset_type,
        )
    )
    if not asset:
        raise NotFoundError(f"Asset '{asset_type}' not found for this lesson.")

    storage = get_object_storage()
    local_path = storage.resolve_local_path(asset.storage_key)
    if not local_path:
        raise NotFoundError("Rendered asset file missing from storage.")

    content = local_path.read_bytes()
    ext = (
        "png"
        if asset_type.startswith("qa_frame_")
        else {
            "video_mp4": "mp4",
            "audio_mp3": "mp3",
            "captions_vtt": "vtt",
            "captions_srt": "srt",
        }.get(asset_type, "bin")
    )
    disposition = "attachment" if download else "inline"
    return Response(
        content=content,
        media_type=asset.mime_type,
        headers={
            "Content-Disposition": f'{disposition}; filename="learnverse-{lesson.id}.{ext}"',
            "Cache-Control": "private, max-age=300",
        },
    )


@lessons_router.delete("/{lesson_id}", response_model=ApiResponse[dict[str, bool]])
def delete_lesson(
    lesson_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, bool]]:
    lesson = _load_owned_lesson(db, current_user, lesson_id)
    storage = get_object_storage()
    for asset in list(lesson.assets):
        try:
            storage.delete(asset.storage_key)
        except Exception:
            pass
    db.delete(lesson)
    db.commit()
    return ApiResponse(data={"deleted": True}, message="Lesson removed.")


@video_router.get("/status", response_model=ApiResponse[dict[str, Any]])
def video_pipeline_status() -> ApiResponse[dict[str, Any]]:
    return ApiResponse(data=get_visual_engine_capabilities())
