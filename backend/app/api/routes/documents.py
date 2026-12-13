"""Document upload, status, reprocessing, hybrid RAG query, and deletion routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.exceptions import ForbiddenError, NotFoundError
from app.database.session import get_db
from app.integrations.document_pipeline import get_vector_store
from app.integrations.storage import get_object_storage
from app.models.document import Document
from app.models.user import User
from app.schemas.common import ApiResponse, PaginatedResponse, build_pagination
from app.schemas.learning import (
    BackgroundJobRead,
    DocumentChunkHitRead,
    DocumentQueryRequest,
    DocumentRead,
)
from app.services.learning_service import reprocess_user_document, store_uploaded_document
from app.services.rag_service import retrieve_user_context

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.get("", response_model=PaginatedResponse[DocumentRead])
def list_documents(
    subject_id: uuid.UUID | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[DocumentRead]:
    stmt = select(Document).where(Document.user_id == current_user.id)
    count_stmt = select(func.count(Document.id)).where(Document.user_id == current_user.id)
    if subject_id:
        stmt = stmt.where(Document.subject_id == subject_id)
        count_stmt = count_stmt.where(Document.subject_id == subject_id)

    total = int(db.scalar(count_stmt) or 0)
    rows = db.scalars(
        stmt.order_by(Document.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return PaginatedResponse(
        data=[DocumentRead.model_validate(r) for r in rows],
        pagination=build_pagination(page, page_size, total),
    )


@router.post(
    "/upload", response_model=ApiResponse[dict[str, object]], status_code=status.HTTP_201_CREATED
)
async def upload_document(
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    subject_id: uuid.UUID | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, object]]:
    document, job = await store_uploaded_document(
        db, current_user, file, title=title, subject_id=subject_id
    )
    return ApiResponse(
        data={
            "document": DocumentRead.model_validate(document).model_dump(mode="json"),
            "job": BackgroundJobRead.model_validate(job).model_dump(mode="json"),
        },
        message="Document uploaded and processed.",
    )


@router.post("/query", response_model=ApiResponse[list[DocumentChunkHitRead]])
def query_documents(
    payload: DocumentQueryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[list[DocumentChunkHitRead]]:
    res = retrieve_user_context(
        db,
        user_id=current_user.id,
        query=payload.query,
        document_ids=payload.document_ids or None,
        top_k=payload.top_k,
    )
    hits = [
        DocumentChunkHitRead(
            chunk_id=c.chunk_id,
            document_id=c.document_id,
            document_title=c.document_title,
            page_number=c.page_number,
            section_title=c.section_title,
            content=c.content,
            score=c.final_score,
        )
        for c in res.chunks
    ]
    return ApiResponse(data=hits)


@router.get("/{document_id}", response_model=ApiResponse[DocumentRead])
def get_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[DocumentRead]:
    doc = db.get(Document, document_id)
    if not doc:
        raise NotFoundError("Document not found.")
    if doc.user_id != current_user.id:
        raise ForbiddenError("You do not have access to this document.")
    return ApiResponse(data=DocumentRead.model_validate(doc))


@router.get("/{document_id}/status", response_model=ApiResponse[dict[str, object]])
def get_document_status(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, object]]:
    doc = db.get(Document, document_id)
    if not doc:
        raise NotFoundError("Document not found.")
    if doc.user_id != current_user.id:
        raise ForbiddenError("You do not have access to this document.")
    return ApiResponse(
        data={
            "id": str(doc.id),
            "processing_status": doc.processing_status,
            "page_count": doc.page_count,
            "extraction_summary": doc.extraction_summary,
            "error_message": doc.error_message,
            "metadata_json": doc.metadata_json,
        }
    )


@router.post("/{document_id}/reprocess", response_model=ApiResponse[dict[str, object]])
def reprocess_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, object]]:
    doc, job = reprocess_user_document(db, current_user, document_id)
    return ApiResponse(
        data={
            "document": DocumentRead.model_validate(doc).model_dump(mode="json"),
            "job": BackgroundJobRead.model_validate(job).model_dump(mode="json"),
        },
        message="Document reprocessed.",
    )


@router.delete("/{document_id}", response_model=ApiResponse[dict[str, bool]])
def delete_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, bool]]:
    doc = db.get(Document, document_id)
    if not doc:
        raise NotFoundError("Document not found.")
    if doc.user_id != current_user.id:
        raise ForbiddenError("You do not have access to this document.")
    try:
        get_vector_store().delete_document_chunks(
            user_id=str(current_user.id), document_id=str(doc.id)
        )
    except Exception:
        pass
    get_object_storage().delete(doc.storage_key)
    db.delete(doc)
    db.commit()
    return ApiResponse(data={"deleted": True}, message="Document removed.")
