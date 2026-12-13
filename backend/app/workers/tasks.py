"""Celery task definitions wired to Prompt 02 indexing and future pipelines."""

from __future__ import annotations

import uuid
from typing import Any

from app.database.session import SessionLocal
from app.integrations.media_pipeline import Generative3DAdapter
from app.models.learning import BackgroundJob
from app.services.rag_service import index_document_sync
from app.services.video_pipeline_service import execute_video_render_pipeline
from app.workers.celery_app import celery_app

REGISTERED_JOB_TYPES = (
    "document_extraction",
    "document_ocr",
    "embedding_generation",
    "video_rendering",
    "three_d_model_generation",
    "audio_generation",
    "quiz_generation",
    "assessment_evaluation",
)


def _update_job_status(
    job_id: str,
    *,
    status: str,
    progress_percent: int,
    result_payload: dict[str, Any] | None = None,
    error_message: str | None = None,
) -> None:
    try:
        parsed_id = uuid.UUID(job_id)
    except ValueError:
        return

    with SessionLocal() as db:
        job = db.get(BackgroundJob, parsed_id)
        if not job:
            return
        job.status = status
        job.progress_percent = progress_percent
        if result_payload is not None:
            job.result_payload = result_payload
        if error_message is not None:
            job.error_message = error_message
        db.commit()


def _execute_foundation_task(
    task_name: str, job_id: str, payload: dict[str, Any]
) -> dict[str, Any]:
    result = {
        "task_name": task_name,
        "pipeline_stage": "foundation_contract",
        "implemented": False,
        "message": (
            f"Task '{task_name}' interface registered; worker execution lands in Prompt 03/04."
        ),
        "input_summary": list(payload.keys()),
    }
    _update_job_status(
        job_id,
        status="awaiting_pipeline",
        progress_percent=0,
        result_payload=result,
    )
    return result


@celery_app.task(name="learnverse.document_extraction")
def run_document_extraction(job_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Execute full document extraction, OCR, chunking, embedding, and Qdrant indexing."""
    raw_doc_id = str(payload.get("document_id", ""))
    try:
        doc_uuid = uuid.UUID(raw_doc_id)
    except ValueError:
        _update_job_status(
            job_id,
            status="failed",
            progress_percent=0,
            error_message="Invalid document_id in job payload.",
        )
        return {"status": "failed", "error": "invalid_document_id"}

    _update_job_status(job_id, status="running", progress_percent=25)
    with SessionLocal() as db:
        doc = index_document_sync(db, doc_uuid)
        if doc.processing_status == "indexed":
            result = {
                "document_id": str(doc.id),
                "processing_status": doc.processing_status,
                "page_count": doc.page_count,
                "summary": doc.extraction_summary,
                "metadata": doc.metadata_json,
            }
            _update_job_status(
                job_id,
                status="completed",
                progress_percent=100,
                result_payload=result,
            )
            return result

        _update_job_status(
            job_id,
            status="failed",
            progress_percent=100,
            result_payload={"document_id": str(doc.id), "status": doc.processing_status},
            error_message=doc.error_message,
        )
        return {"status": "failed", "error": doc.error_message}


@celery_app.task(name="learnverse.document_ocr")
def run_document_ocr(job_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    return run_document_extraction(job_id, payload)


@celery_app.task(name="learnverse.embedding_generation")
def run_embedding_generation(job_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    return run_document_extraction(job_id, payload)


@celery_app.task(name="learnverse.video_rendering")
def run_video_rendering(job_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Execute full Video Studio rendering pipeline (assets, narration, Manim, FFmpeg)."""
    raw_lesson_id = str(payload.get("lesson_id", ""))
    try:
        lesson_uuid = uuid.UUID(raw_lesson_id)
        job_uuid = uuid.UUID(job_id)
    except ValueError:
        _update_job_status(
            job_id,
            status="failed",
            progress_percent=0,
            error_message="Invalid lesson_id or job_id in render payload.",
        )
        return {"status": "failed", "error": "invalid_ids"}

    with SessionLocal() as db:
        lesson = execute_video_render_pipeline(db, lesson_uuid, job_uuid)
        return {
            "lesson_id": str(lesson.id),
            "status": lesson.status,
            "progress": lesson.render_progress,
            "duration_seconds": lesson.duration_seconds,
            "error_message": lesson.error_message,
        }


@celery_app.task(name="learnverse.three_d_model_generation")
def run_three_d_model_generation(job_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Check external GPU 3D generator / Blender availability cleanly without hanging."""
    caps = Generative3DAdapter().capabilities()
    if not caps["external_worker_configured"] and not caps["blender_cli_available"]:
        result = {
            "status": "unavailable_without_gpu_worker",
            "capabilities": caps,
            "message": (
                "External GPU 3D worker (TRELLIS) and Blender CLI are not configured; "
                "procedural Three.js engine remains active."
            ),
        }
        _update_job_status(
            job_id,
            status="unavailable_without_gpu_worker",
            progress_percent=0,
            result_payload=result,
        )
        return result
    return _execute_foundation_task("three_d_model_generation", job_id, payload)


@celery_app.task(name="learnverse.audio_generation")
def run_audio_generation(job_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    return _execute_foundation_task("audio_generation", job_id, payload)


@celery_app.task(name="learnverse.quiz_generation")
def run_quiz_generation(job_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    return _execute_foundation_task("quiz_generation", job_id, payload)


@celery_app.task(name="learnverse.assessment_evaluation")
def run_assessment_evaluation(job_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    return _execute_foundation_task("assessment_evaluation", job_id, payload)
