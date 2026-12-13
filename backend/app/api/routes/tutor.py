"""AI Tutor workspace, provider listing, SSE streaming, cancellation, and conversation routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.api.dependencies.auth import get_current_user, get_optional_user, rate_limit_guard
from app.database.session import get_db
from app.integrations.ai_provider import list_provider_statuses
from app.models.tutor import Conversation
from app.models.user import User
from app.schemas.auth import ModelDescriptorRead, ProviderStatusRead
from app.schemas.common import ApiResponse, PaginatedResponse, build_pagination
from app.schemas.learning import (
    ConversationCreate,
    ConversationRead,
    ConversationUpdate,
    MessageCreate,
    TutorEngineStatus,
    TutorTurnResponse,
)
from app.services.auth_service import load_user_provider_credentials
from app.services.learning_service import (
    create_conversation,
    get_user_conversation,
    update_conversation,
)
from app.services.tutor_service import (
    build_tutor_engine_status,
    cancel_active_generation,
    execute_tutor_turn,
    stream_tutor_turn_sse,
)

tutor_router = APIRouter(
    prefix="/tutor", tags=["AI Tutor"], dependencies=[Depends(rate_limit_guard)]
)
conversations_router = APIRouter(prefix="/conversations", tags=["Conversations"])


@tutor_router.get("/status", response_model=ApiResponse[TutorEngineStatus])
def tutor_status(
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> ApiResponse[TutorEngineStatus]:
    return ApiResponse(data=build_tutor_engine_status(db, current_user))


@tutor_router.get("/providers", response_model=ApiResponse[list[ProviderStatusRead]])
def tutor_providers(
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> ApiResponse[list[ProviderStatusRead]]:
    user_creds = (
        load_user_provider_credentials(db, current_user.id) if current_user is not None else None
    )
    statuses = list_provider_statuses(user_credentials=user_creds)
    payload = [
        ProviderStatusRead(
            id=p.id,
            display_name=p.display_name,
            configured=p.configured,
            config_source=p.config_source,
            key_hint=p.key_hint,
            base_url=p.base_url,
            requires_api_key=p.requires_api_key,
            models=[
                ModelDescriptorRead(
                    provider=m.provider,
                    model=m.model,
                    display_name=m.display_name,
                    supports_streaming=m.supports_streaming,
                    supports_tools=m.supports_tools,
                    context_window=m.context_window,
                )
                for m in p.models
            ],
        )
        for p in statuses
    ]
    return ApiResponse(data=payload)


@tutor_router.post(
    "/conversations/{conversation_id}/messages",
    response_model=ApiResponse[TutorTurnResponse],
    status_code=status.HTTP_201_CREATED,
)
async def send_tutor_message(
    conversation_id: uuid.UUID,
    payload: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[TutorTurnResponse]:
    result = await execute_tutor_turn(db, current_user, conversation_id, payload)
    return ApiResponse(data=result)


@tutor_router.post("/conversations/{conversation_id}/stream")
async def stream_tutor_post(
    conversation_id: uuid.UUID,
    payload: MessageCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """True incremental SSE streaming endpoint executing the LangGraph + LiteLLM tutor."""
    return StreamingResponse(
        stream_tutor_turn_sse(
            request=request,
            db=db,
            user=current_user,
            conversation_id=conversation_id,
            payload=payload,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@tutor_router.post(
    "/conversations/{conversation_id}/cancel",
    response_model=ApiResponse[dict[str, bool]],
)
def cancel_tutor_stream(
    conversation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, bool]]:
    get_user_conversation(db, current_user, conversation_id)
    cancelled = cancel_active_generation(conversation_id)
    return ApiResponse(data={"cancelled": cancelled})


@conversations_router.get("", response_model=PaginatedResponse[ConversationRead])
def list_conversations(
    q: str | None = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ConversationRead]:
    stmt = select(Conversation).where(Conversation.user_id == current_user.id)
    count_stmt = select(func.count(Conversation.id)).where(Conversation.user_id == current_user.id)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(Conversation.title.ilike(pattern))
        count_stmt = count_stmt.where(Conversation.title.ilike(pattern))

    total = int(db.scalar(count_stmt) or 0)
    rows = db.scalars(
        stmt.options(selectinload(Conversation.messages))
        .order_by(Conversation.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return PaginatedResponse(
        data=[ConversationRead.model_validate(r) for r in rows],
        pagination=build_pagination(page, page_size, total),
    )


@conversations_router.post(
    "", response_model=ApiResponse[ConversationRead], status_code=status.HTTP_201_CREATED
)
def new_conversation(
    payload: ConversationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[ConversationRead]:
    convo = create_conversation(db, current_user, payload)
    return ApiResponse(data=ConversationRead.model_validate(convo), message="Conversation created.")


@conversations_router.get("/{conversation_id}", response_model=ApiResponse[ConversationRead])
def get_conversation(
    conversation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[ConversationRead]:
    convo = get_user_conversation(db, current_user, conversation_id)
    return ApiResponse(data=ConversationRead.model_validate(convo))


@conversations_router.patch("/{conversation_id}", response_model=ApiResponse[ConversationRead])
def patch_conversation(
    conversation_id: uuid.UUID,
    payload: ConversationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[ConversationRead]:
    convo = update_conversation(db, current_user, conversation_id, payload)
    return ApiResponse(data=ConversationRead.model_validate(convo), message="Conversation updated.")


@conversations_router.delete("/{conversation_id}", response_model=ApiResponse[dict[str, bool]])
def delete_conversation(
    conversation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, bool]]:
    convo = get_user_conversation(db, current_user, conversation_id)
    db.delete(convo)
    db.commit()
    return ApiResponse(data={"deleted": True}, message="Conversation deleted.")
