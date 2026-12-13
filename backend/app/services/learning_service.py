"""Core learning workspace services keeping business logic out of route handlers."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.agents.orchestrator import TutorOrchestrationContract
from app.core.config import get_settings
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.core.security import sanitize_user_text
from app.integrations.ai_provider import resolve_provider_config
from app.integrations.storage import get_object_storage
from app.models.assessment import (
    MasteryRecord,
    Question,
    Quiz,
    QuizAttempt,
    SubmittedAnswer,
)
from app.models.document import Document
from app.models.learning import BackgroundJob, Collection, LearningEvent, SavedItem
from app.models.lesson import Lesson
from app.models.tutor import Conversation
from app.models.user import User
from app.schemas.learning import (
    AnalyticsSummaryRead,
    CollectionCreate,
    ConversationCreate,
    ConversationUpdate,
    LearningEventCreate,
    LessonCreate,
    QuizAttemptCreate,
    SavedItemCreate,
    TutorEngineStatus,
)
from app.services.rag_service import index_document_sync
from app.workers.tasks import run_document_extraction


def get_tutor_engine_status() -> TutorEngineStatus:
    settings = get_settings()
    resolved = resolve_provider_config(
        provider=settings.default_llm_provider, model=settings.default_llm_model
    )
    contract = TutorOrchestrationContract.foundation_status(resolved.configured)
    notice = (
        f"LangGraph Tutor ready on {resolved.provider} ({resolved.model})."
        if resolved.configured
        else "No default provider credential configured yet."
    )
    return TutorEngineStatus(
        engine_ready=contract.engine_ready,
        provider=resolved.provider,
        model=resolved.model,
        provider_configured=resolved.configured,
        missing_env_vars=[] if resolved.configured else [resolved.provider.upper()],
        planned_nodes=contract.planned_nodes,
        notice=notice,
    )


def create_conversation(db: Session, user: User, payload: ConversationCreate) -> Conversation:
    convo = Conversation(
        user_id=user.id,
        subject_id=payload.subject_id,
        session_id=payload.session_id,
        title=sanitize_user_text(payload.title),
        tutor_mode=payload.tutor_mode,
        custom_instruction=(
            sanitize_user_text(payload.custom_instruction) if payload.custom_instruction else None
        ),
    )
    db.add(convo)
    db.commit()
    db.refresh(convo)
    return convo


def update_conversation(
    db: Session, user: User, conversation_id: uuid.UUID, payload: ConversationUpdate
) -> Conversation:
    convo = get_user_conversation(db, user, conversation_id)
    if payload.title is not None:
        convo.title = sanitize_user_text(payload.title)
    if payload.tutor_mode is not None:
        convo.tutor_mode = payload.tutor_mode
    if payload.custom_instruction is not None:
        convo.custom_instruction = sanitize_user_text(payload.custom_instruction)
    db.commit()
    db.refresh(convo)
    return convo


def get_user_conversation(db: Session, user: User, conversation_id: uuid.UUID) -> Conversation:
    convo = db.scalar(
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(Conversation.id == conversation_id)
    )
    if not convo:
        raise NotFoundError("Conversation not found.")
    if convo.user_id != user.id:
        raise ForbiddenError("You do not have access to this conversation.")
    return convo


async def store_uploaded_document(
    db: Session,
    user: User,
    file: UploadFile,
    *,
    title: str | None = None,
    subject_id: uuid.UUID | None = None,
) -> tuple[Document, BackgroundJob]:
    settings = get_settings()
    filename = Path(file.filename or "document.bin").name
    ext = Path(filename).suffix.lower()
    if ext not in settings.allowed_upload_extensions:
        allowed = ", ".join(settings.allowed_upload_extensions)
        raise ValidationError(f"Unsupported file extension '{ext}'. Allowed: {allowed}")

    content = await file.read()
    if not content:
        raise ValidationError("Uploaded file is empty.")
    if len(content) > settings.max_upload_bytes:
        raise ValidationError(
            f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB."
        )

    storage = get_object_storage()
    storage_key, checksum = storage.put_bytes(
        key_prefix=f"users/{user.id}/documents",
        filename=filename,
        content=content,
    )

    document = Document(
        user_id=user.id,
        subject_id=subject_id,
        title=sanitize_user_text(title or Path(filename).stem),
        original_filename=filename,
        mime_type=file.content_type or "application/octet-stream",
        file_size_bytes=len(content),
        storage_key=storage_key,
        checksum_sha256=checksum,
        processing_status="queued",
        extraction_summary="Queued for text/OCR extraction and Qdrant vector indexing.",
    )
    db.add(document)
    db.flush()

    job = BackgroundJob(
        user_id=user.id,
        task_name="document_extraction",
        status="queued",
        progress_percent=0,
        input_payload={"document_id": str(document.id), "filename": filename},
    )
    db.add(job)
    db.add(
        LearningEvent(
            user_id=user.id,
            event_type="document_uploaded",
            entity_type="document",
            entity_id=str(document.id),
            duration_seconds=30,
            payload={"mime_type": document.mime_type, "size": len(content)},
        )
    )
    db.commit()
    db.refresh(document)
    db.refresh(job)

    if settings.celery_task_always_eager:
        document = index_document_sync(db, document.id)
        job.status = "completed" if document.processing_status == "indexed" else "failed"
        job.progress_percent = 100
        job.error_message = document.error_message
        job.result_payload = {
            "document_id": str(document.id),
            "processing_status": document.processing_status,
            "summary": document.extraction_summary,
        }
        db.commit()
        db.refresh(job)
    else:
        async_res = run_document_extraction.delay(
            str(job.id), {"document_id": str(document.id), "storage_key": storage_key}
        )
        job.celery_task_id = getattr(async_res, "id", None)
        db.commit()
        db.refresh(job)
    return document, job


def reprocess_user_document(
    db: Session, user: User, document_id: uuid.UUID
) -> tuple[Document, BackgroundJob]:
    doc = db.get(Document, document_id)
    if not doc:
        raise NotFoundError("Document not found.")
    if doc.user_id != user.id:
        raise ForbiddenError("You do not have access to this document.")

    settings = get_settings()
    job = BackgroundJob(
        user_id=user.id,
        task_name="document_extraction",
        status="queued",
        progress_percent=0,
        input_payload={"document_id": str(doc.id), "reprocess": True},
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    if settings.celery_task_always_eager:
        doc = index_document_sync(db, doc.id)
        job.status = "completed" if doc.processing_status == "indexed" else "failed"
        job.progress_percent = 100
        job.error_message = doc.error_message
        job.result_payload = {
            "document_id": str(doc.id),
            "processing_status": doc.processing_status,
        }
        db.commit()
        db.refresh(job)
    else:
        async_res = run_document_extraction.delay(
            str(job.id), {"document_id": str(doc.id), "storage_key": doc.storage_key}
        )
        job.celery_task_id = getattr(async_res, "id", None)
        db.commit()
        db.refresh(job)
    return doc, job


def create_lesson_blueprint(
    db: Session, user: User, payload: LessonCreate
) -> tuple[Lesson, BackgroundJob]:
    from app.services.video_pipeline_service import create_structured_video_lesson

    return create_structured_video_lesson(
        db,
        user,
        title=payload.title,
        topic_prompt=payload.topic_prompt,
        learning_question=payload.learning_question,
        subject_id=payload.subject_id,
        source_document_id=payload.source_document_id,
        source_conversation_id=payload.source_conversation_id,
        session_id=payload.session_id,
        source_scene_id=payload.source_scene_id,
        source_asset_id=payload.source_asset_id,
        source_graph_id=payload.source_graph_id,
        custom_outline=payload.custom_outline,
        difficulty_level=payload.difficulty_level,
        language=payload.language,
        target_duration_minutes=payload.target_duration_minutes,
        aspect_ratio=payload.aspect_ratio,
        visual_style=payload.visual_style,
        narration_enabled=payload.narration_enabled,
        narration_voice=payload.narration_voice,
    )


def submit_quiz_attempt(
    db: Session, user: User, quiz_id: uuid.UUID, payload: QuizAttemptCreate
) -> QuizAttempt:
    quiz = db.scalar(select(Quiz).options(selectinload(Quiz.questions)).where(Quiz.id == quiz_id))
    if not quiz:
        raise NotFoundError("Quiz not found.")

    questions_by_id: dict[uuid.UUID, Question] = {q.id: q for q in quiz.questions}
    total_points = sum(q.points for q in quiz.questions)
    earned_points = 0
    now = datetime.now(UTC)

    attempt = QuizAttempt(
        quiz_id=quiz.id,
        user_id=user.id,
        mode=payload.mode,
        status="completed",
        score_percent=0.0,
        earned_points=0,
        total_points=total_points,
        started_at=now,
        completed_at=now,
    )
    db.add(attempt)
    db.flush()

    topic_outcomes: dict[uuid.UUID, list[bool]] = {}
    for ans in payload.answers:
        question = questions_by_id.get(ans.question_id)
        if not question:
            continue
        is_correct = ans.selected_answer.strip().lower() == question.correct_answer.strip().lower()
        points = question.points if is_correct else 0
        earned_points += points
        db.add(
            SubmittedAnswer(
                attempt_id=attempt.id,
                question_id=question.id,
                selected_answer=sanitize_user_text(ans.selected_answer),
                is_correct=is_correct,
                points_awarded=points,
                feedback=question.explanation,
            )
        )
        if question.topic_id:
            topic_outcomes.setdefault(question.topic_id, []).append(is_correct)

    attempt.earned_points = earned_points
    attempt.score_percent = (
        round((earned_points / total_points) * 100.0, 2) if total_points else 0.0
    )

    for topic_id, outcomes in topic_outcomes.items():
        ratio = sum(1 for ok in outcomes if ok) / len(outcomes)
        record = db.scalar(
            select(MasteryRecord).where(
                MasteryRecord.user_id == user.id,
                MasteryRecord.topic_id == topic_id,
            )
        )
        if not record:
            record = MasteryRecord(
                user_id=user.id,
                topic_id=topic_id,
                mastery_score=round(ratio * 100.0, 1),
                confidence_level=_mastery_label(ratio * 100.0),
                attempts_count=1,
                last_practiced_at=now,
            )
            db.add(record)
        else:
            blended = round((record.mastery_score * 0.5) + (ratio * 100.0 * 0.5), 1)
            record.mastery_score = blended
            record.confidence_level = _mastery_label(blended)
            record.attempts_count += 1
            record.last_practiced_at = now

    db.add(
        LearningEvent(
            user_id=user.id,
            event_type="quiz_completed",
            entity_type="quiz",
            entity_id=str(quiz.id),
            duration_seconds=180,
            payload={"score_percent": attempt.score_percent, "mode": payload.mode},
        )
    )
    db.commit()

    loaded = db.scalar(
        select(QuizAttempt)
        .options(selectinload(QuizAttempt.answers))
        .where(QuizAttempt.id == attempt.id)
    )
    assert loaded is not None
    return loaded


def _mastery_label(score: float) -> str:
    if score >= 85.0:
        return "mastered"
    if score >= 60.0:
        return "developing"
    return "novice"


def create_collection(db: Session, user: User, payload: CollectionCreate) -> Collection:
    collection = Collection(
        user_id=user.id,
        name=sanitize_user_text(payload.name),
        description=sanitize_user_text(payload.description) if payload.description else None,
        color_token=payload.color_token,
    )
    db.add(collection)
    db.commit()
    db.refresh(collection)
    return collection


def create_saved_item(db: Session, user: User, payload: SavedItemCreate) -> SavedItem:
    item = SavedItem(
        user_id=user.id,
        collection_id=payload.collection_id,
        session_id=payload.session_id,
        item_type=payload.item_type,
        title=sanitize_user_text(payload.title),
        topic_label=sanitize_user_text(payload.topic_label) if payload.topic_label else None,
        summary=sanitize_user_text(payload.summary) if payload.summary else None,
        reference_id=payload.reference_id,
        reopen_route=payload.reopen_route,
        is_favorite=payload.is_favorite,
        content_markdown=payload.content_markdown,
        tags=[sanitize_user_text(tag) for tag in payload.tags],
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def record_learning_event(db: Session, user: User, payload: LearningEventCreate) -> LearningEvent:
    event = LearningEvent(
        user_id=user.id,
        event_type=sanitize_user_text(payload.event_type),
        entity_type=payload.entity_type,
        entity_id=payload.entity_id,
        duration_seconds=payload.duration_seconds,
        payload=payload.payload,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def get_user_analytics_summary(db: Session, user: User) -> AnalyticsSummaryRead:
    conversations_count = (
        db.scalar(select(func.count(Conversation.id)).where(Conversation.user_id == user.id)) or 0
    )
    documents_count = (
        db.scalar(select(func.count(Document.id)).where(Document.user_id == user.id)) or 0
    )
    lessons_count = db.scalar(select(func.count(Lesson.id)).where(Lesson.user_id == user.id)) or 0
    attempts_count = (
        db.scalar(select(func.count(QuizAttempt.id)).where(QuizAttempt.user_id == user.id)) or 0
    )
    saved_items_count = (
        db.scalar(select(func.count(SavedItem.id)).where(SavedItem.user_id == user.id)) or 0
    )
    avg_score = db.scalar(
        select(func.avg(QuizAttempt.score_percent)).where(QuizAttempt.user_id == user.id)
    )
    total_seconds = (
        db.scalar(
            select(func.coalesce(func.sum(LearningEvent.duration_seconds), 0)).where(
                LearningEvent.user_id == user.id
            )
        )
        or 0
    )

    recent_rows = db.scalars(
        select(LearningEvent)
        .where(LearningEvent.user_id == user.id)
        .order_by(LearningEvent.created_at.desc())
        .limit(8)
    ).all()

    return AnalyticsSummaryRead(
        conversations_count=int(conversations_count),
        documents_count=int(documents_count),
        lessons_count=int(lessons_count),
        quiz_attempts_count=int(attempts_count),
        saved_items_count=int(saved_items_count),
        average_quiz_score=round(float(avg_score), 1) if avg_score is not None else None,
        study_minutes_total=round(int(total_seconds) / 60),
        recent_events=[
            {
                "id": str(ev.id),
                "event_type": ev.event_type,
                "entity_type": ev.entity_type,
                "duration_seconds": ev.duration_seconds,
                "created_at": ev.created_at.isoformat(),
            }
            for ev in recent_rows
        ],
    )
