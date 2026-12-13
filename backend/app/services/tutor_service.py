"""LangGraph + LiteLLM AI Tutor execution and real SSE streaming service."""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from collections.abc import AsyncIterator
from typing import Any

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.orchestrator import TutorOrchestrationContract, build_tutor_graph
from app.core.config import get_settings
from app.core.exceptions import IntegrationNotConfiguredError
from app.core.security import redact_secrets_from_text, sanitize_user_text
from app.integrations.ai_provider import (
    LiteLLMProviderAdapter,
    list_provider_statuses,
    resolve_provider_config,
)
from app.integrations.observability import TutorTraceMetrics, get_observability
from app.models.curriculum import Subject
from app.models.document import Document
from app.models.learning import LearningEvent
from app.models.tutor import Conversation, Message
from app.models.user import User
from app.schemas.learning import MessageCreate, TutorEngineStatus, TutorTurnResponse
from app.services.auth_service import load_user_provider_credentials
from app.services.learning_service import get_user_conversation
from app.services.rag_service import RetrievedChunk, validate_and_build_citations

# Track active generation cancellation flags keyed by conversation_id string
_active_cancellations: dict[str, asyncio.Event] = {}


def cancel_active_generation(conversation_id: uuid.UUID) -> bool:
    ev = _active_cancellations.get(str(conversation_id))
    if ev is not None:
        ev.set()
        return True
    return False


def build_tutor_engine_status(
    db: Session | None = None, user: User | None = None
) -> TutorEngineStatus:
    settings = get_settings()
    user_creds = (
        load_user_provider_credentials(db, user.id)
        if (db is not None and user is not None)
        else None
    )
    pref_provider = (
        user.preference.preferred_ai_provider
        if (user is not None and user.preference is not None)
        else settings.default_llm_provider
    )
    pref_model = (
        user.preference.preferred_ai_model
        if (user is not None and user.preference is not None)
        else settings.default_llm_model
    )
    resolved = resolve_provider_config(
        provider=pref_provider, model=pref_model, user_credentials=user_creds
    )
    statuses = list_provider_statuses(user_credentials=user_creds)
    any_configured = any(p.configured for p in statuses)
    contract = TutorOrchestrationContract.foundation_status(resolved.configured or any_configured)
    missing = [p.id.upper() for p in statuses if not p.configured and p.requires_api_key]

    if resolved.configured:
        notice = (
            f"LangGraph Tutor ready on {resolved.provider} ({resolved.model}) "
            "with Hybrid RAG & SymPy math verification."
        )
    else:
        notice = (
            f"Selected provider '{resolved.provider}' is not configured. "
            "Add an API key in Settings or backend/.env, or choose an active provider."
        )

    return TutorEngineStatus(
        engine_ready=resolved.configured,
        provider=resolved.provider,
        model=resolved.model,
        provider_configured=resolved.configured,
        missing_env_vars=missing if not resolved.configured else [],
        planned_nodes=contract.planned_nodes,
        notice=notice,
        langfuse_enabled=get_observability().is_enabled(),
        rag_backend="qdrant",
    )


def _prepare_turn_context(
    db: Session,
    user: User,
    conversation_id: uuid.UUID,
    payload: MessageCreate,
) -> tuple[Conversation, Message, dict[str, Any], dict[str, dict[str, Any]], str, str]:
    convo = get_user_conversation(db, user, conversation_id)
    if payload.tutor_mode:
        convo.tutor_mode = payload.tutor_mode
    if payload.custom_instruction is not None:
        convo.custom_instruction = sanitize_user_text(payload.custom_instruction)

    user_creds = load_user_provider_credentials(db, user.id)
    settings = get_settings()
    provider = (
        payload.provider
        or (user.preference.preferred_ai_provider if user.preference else None)
        or settings.default_llm_provider
    )
    model = (
        payload.model
        or (user.preference.preferred_ai_model if user.preference else None)
        or settings.default_llm_model
    )

    attachment_doc_ids = list({*payload.attachment_ids, *payload.selected_document_ids})
    attachment_refs: list[dict[str, str]] = []
    verified_doc_ids: list[str] = []
    if attachment_doc_ids:
        docs = db.scalars(
            select(Document).where(
                Document.id.in_(attachment_doc_ids),
                Document.user_id == user.id,
            )
        ).all()
        attachment_refs = [
            {"document_id": str(doc.id), "title": doc.title, "mime_type": doc.mime_type}
            for doc in docs
        ]
        verified_doc_ids = [str(doc.id) for doc in docs]

    # Collect bounded recent conversation turns BEFORE adding new user message
    recent_history: list[dict[str, str]] = []
    for msg in convo.messages[-settings.max_conversation_context_messages :]:
        if msg.role in {"user", "assistant"} and msg.status in {"completed", "partial"}:
            recent_history.append({"role": msg.role, "content": msg.content})

    user_msg = Message(
        conversation_id=convo.id,
        role="user",
        content=sanitize_user_text(payload.content),
        content_format="markdown",
        status="completed",
        attachments=attachment_refs,
    )
    db.add(user_msg)
    db.flush()

    subject_name = None
    if convo.subject_id:
        subj = db.get(Subject, convo.subject_id)
        if subj:
            subject_name = subj.name

    from app.models.dynamic_learning import LearningSession
    from app.services.personalization_service import PersonalizationService

    profile_guidance = PersonalizationService.format_prompt_guidance(
        PersonalizationService.get_profile_dict(user)
    )
    session_notes = ""
    if convo.session_id is not None:
        sess = db.get(LearningSession, convo.session_id)
        if sess is not None and sess.user_id == user.id:
            if not subject_name:
                subject_name = sess.topic
            weak = (sess.shared_context_json or {}).get("weak_concepts") or []
            session_notes = (
                f"Active Session Topic: {sess.topic} ({sess.subject_area}). "
                f"Objectives: {sess.objectives_json[:4]}. "
                + (f"Recent weak concepts needing reinforcement: {weak}." if weak else "")
            )
    combined_custom_instruction = "\n".join(
        p for p in [convo.custom_instruction, profile_guidance, session_notes] if p
    )

    graph = build_tutor_graph(db)
    graph_state: dict[str, Any] = graph.invoke(
        {
            "user_id": str(user.id),
            "conversation_id": str(convo.id),
            "user_message": user_msg.content,
            "tutor_mode": convo.tutor_mode,
            "subject_name": subject_name,
            "custom_instruction": combined_custom_instruction,
            "history_messages": recent_history,
            "selected_document_ids": verified_doc_ids,
        }
    )

    db.commit()
    db.refresh(user_msg)
    return convo, user_msg, graph_state, user_creds, provider, model


async def execute_tutor_turn(
    db: Session,
    user: User,
    conversation_id: uuid.UUID,
    payload: MessageCreate,
) -> TutorTurnResponse:
    """Non-streaming LangGraph + LiteLLM tutor turn (used by POST /messages)."""
    t0 = time.perf_counter()
    convo, user_msg, graph_state, user_creds, provider, model = _prepare_turn_context(
        db, user, conversation_id, payload
    )
    resolved = resolve_provider_config(provider=provider, model=model, user_credentials=user_creds)
    chunks: list[RetrievedChunk] = graph_state.get("retrieved_chunks") or []
    metrics = TutorTraceMetrics(
        provider=resolved.provider,
        model=resolved.model,
        tutor_mode=convo.tutor_mode,
        retrieval_latency_ms=float(graph_state.get("retrieval_latency_ms") or 0.0),
        retrieved_chunks_count=len(chunks),
        reranking_latency_ms=float(graph_state.get("reranking_latency_ms") or 0.0),
    )

    if not resolved.configured:
        notice_text = (
            f"Prompt saved under **{convo.tutor_mode.replace('_', ' ').title()}** mode, "
            f"but provider **{resolved.provider}** has no API key or base URL configured.\n\n"
            "Configure an API key in **Settings -> AI Providers** or `backend/.env`."
        )
        assistant_msg = Message(
            conversation_id=convo.id,
            role="system",
            content=notice_text,
            content_format="markdown",
            status="setup_required",
            citations=validate_and_build_citations("", chunks),
            metadata_json={
                "engine_ready": False,
                "provider": resolved.provider,
                "model": resolved.model,
                "provider_configured": False,
                "intent": graph_state.get("intent"),
                "graph_path": graph_state.get("planned_path", []),
            },
        )
        db.add(assistant_msg)
        db.commit()
        db.refresh(assistant_msg)
        return TutorTurnResponse(
            user_message=user_msg,  # type: ignore[arg-type]
            assistant_message=assistant_msg,  # type: ignore[arg-type]
            system_notice=assistant_msg,  # type: ignore[arg-type]
            engine_status=build_tutor_engine_status(db, user),
        )

    adapter = LiteLLMProviderAdapter()
    try:
        answer_text, p_tok, c_tok, used_model = await adapter.complete_chat(
            messages=graph_state["llm_messages"],
            provider=resolved.provider,
            model=resolved.model,
            user_credentials=user_creds,
        )
        citations = validate_and_build_citations(answer_text, chunks)
        metrics.prompt_tokens = p_tok
        metrics.completion_tokens = c_tok
        metrics.latency_ms = (time.perf_counter() - t0) * 1000.0
        metrics.stream_completed = True

        assistant_msg = Message(
            conversation_id=convo.id,
            role="assistant",
            content=answer_text,
            content_format="markdown",
            status="completed",
            token_count=p_tok + c_tok,
            citations=citations,
            metadata_json={
                "provider": resolved.provider,
                "model": used_model or resolved.model,
                "intent": graph_state.get("intent"),
                "graph_path": graph_state.get("planned_path", []),
                "sympy_used": bool(graph_state.get("math_result")),
                "metrics": metrics.to_dict(),
            },
        )
        if user.subscription:
            user.subscription.credits_used += 1
        db.add(assistant_msg)
        db.add(
            LearningEvent(
                user_id=user.id,
                event_type="tutor_turn_completed",
                entity_type="conversation",
                entity_id=str(convo.id),
                duration_seconds=60,
                payload={"tutor_mode": convo.tutor_mode, "provider": resolved.provider},
            )
        )
        db.commit()
        db.refresh(assistant_msg)
        get_observability().record_tutor_turn(
            user_id=str(user.id), conversation_id=str(convo.id), metrics=metrics
        )
    except Exception as exc:
        safe_err = redact_secrets_from_text(str(exc))
        metrics.latency_ms = (time.perf_counter() - t0) * 1000.0
        metrics.error = safe_err[:250]
        get_observability().record_tutor_turn(
            user_id=str(user.id), conversation_id=str(convo.id), metrics=metrics
        )
        assistant_msg = Message(
            conversation_id=convo.id,
            role="system",
            content=f"Provider request could not complete: {safe_err}",
            content_format="markdown",
            status="error",
            metadata_json={"provider": resolved.provider, "model": resolved.model},
        )
        db.add(assistant_msg)
        db.commit()
        db.refresh(assistant_msg)

    return TutorTurnResponse(
        user_message=user_msg,  # type: ignore[arg-type]
        assistant_message=assistant_msg,  # type: ignore[arg-type]
        system_notice=assistant_msg,  # type: ignore[arg-type]
        engine_status=build_tutor_engine_status(db, user),
    )


async def stream_tutor_turn_sse(
    *,
    request: Request,
    db: Session,
    user: User,
    conversation_id: uuid.UUID,
    payload: MessageCreate,
) -> AsyncIterator[str]:
    """True incremental SSE streaming generator via LangGraph + LiteLLM."""

    def sse(event_name: str, data_obj: dict[str, Any]) -> str:
        return f"event: {event_name}\ndata: {json.dumps(data_obj)}\n\n"

    t0 = time.perf_counter()
    convo, user_msg, graph_state, user_creds, provider, model = _prepare_turn_context(
        db, user, conversation_id, payload
    )
    resolved = resolve_provider_config(provider=provider, model=model, user_credentials=user_creds)
    chunks: list[RetrievedChunk] = graph_state.get("retrieved_chunks") or []
    metrics = TutorTraceMetrics(
        provider=resolved.provider,
        model=resolved.model,
        tutor_mode=convo.tutor_mode,
        retrieval_latency_ms=float(graph_state.get("retrieval_latency_ms") or 0.0),
        retrieved_chunks_count=len(chunks),
        reranking_latency_ms=float(graph_state.get("reranking_latency_ms") or 0.0),
    )

    yield sse(
        "status",
        {
            "conversation_id": str(convo.id),
            "user_message_id": str(user_msg.id),
            "intent": graph_state.get("intent"),
            "graph_path": graph_state.get("planned_path", []),
            "retrieved_chunks": len(chunks),
            "sympy_used": bool(graph_state.get("math_result")),
            "provider": resolved.provider,
            "model": resolved.model,
            "configured": resolved.configured,
        },
    )

    if not resolved.configured:
        notice_text = (
            f"Provider **{resolved.provider}** is not configured yet. "
            "Add an API key in **Settings -> AI Providers** or `backend/.env`."
        )
        msg = Message(
            conversation_id=convo.id,
            role="system",
            content=notice_text,
            content_format="markdown",
            status="setup_required",
            citations=validate_and_build_citations("", chunks),
            metadata_json={"provider": resolved.provider, "model": resolved.model},
        )
        db.add(msg)
        db.commit()
        db.refresh(msg)
        yield sse("error", {"code": "provider_unconfigured", "message": notice_text})
        yield sse(
            "done",
            {
                "status": "setup_required",
                "message_id": str(msg.id),
                "citations": msg.citations,
            },
        )
        return

    cancel_ev = asyncio.Event()
    _active_cancellations[str(convo.id)] = cancel_ev
    adapter = LiteLLMProviderAdapter()
    accumulated: list[str] = []
    prompt_tokens = 0
    completion_tokens = 0
    used_model = resolved.model
    cancelled = False

    try:
        async for chunk in adapter.stream_chat(
            messages=graph_state["llm_messages"],
            provider=resolved.provider,
            model=resolved.model,
            user_credentials=user_creds,
        ):
            if cancel_ev.is_set() or await request.is_disconnected():
                cancelled = True
                break
            if chunk.delta:
                accumulated.append(chunk.delta)
                yield sse("token", {"delta": chunk.delta})
            if chunk.done:
                prompt_tokens = chunk.prompt_tokens
                completion_tokens = chunk.completion_tokens
                if chunk.resolved_model:
                    used_model = chunk.resolved_model

        full_text = "".join(accumulated).strip()
        if cancelled and not full_text:
            full_text = "_Generation stopped by learner._"

        citations = validate_and_build_citations(full_text, chunks)
        metrics.prompt_tokens = prompt_tokens
        metrics.completion_tokens = completion_tokens
        metrics.latency_ms = (time.perf_counter() - t0) * 1000.0
        metrics.stream_completed = not cancelled

        assistant_msg = Message(
            conversation_id=convo.id,
            role="assistant",
            content=full_text,
            content_format="markdown",
            status="partial" if cancelled else "completed",
            token_count=prompt_tokens + completion_tokens,
            citations=citations,
            metadata_json={
                "provider": resolved.provider,
                "model": used_model,
                "intent": graph_state.get("intent"),
                "graph_path": graph_state.get("planned_path", []),
                "sympy_used": bool(graph_state.get("math_result")),
                "metrics": metrics.to_dict(),
            },
        )
        if user.subscription and not cancelled:
            user.subscription.credits_used += 1
        db.add(assistant_msg)
        db.add(
            LearningEvent(
                user_id=user.id,
                event_type="tutor_stream_completed" if not cancelled else "tutor_stream_cancelled",
                entity_type="conversation",
                entity_id=str(convo.id),
                duration_seconds=60,
                payload={"tutor_mode": convo.tutor_mode, "provider": resolved.provider},
            )
        )
        db.commit()
        db.refresh(assistant_msg)

        get_observability().record_tutor_turn(
            user_id=str(user.id), conversation_id=str(convo.id), metrics=metrics
        )
        yield sse(
            "done",
            {
                "status": "cancelled" if cancelled else "completed",
                "message_id": str(assistant_msg.id),
                "citations": citations,
                "metrics": metrics.to_dict(),
            },
        )
    except IntegrationNotConfiguredError as exc:
        yield sse("error", {"code": "provider_unconfigured", "message": exc.message})
        yield sse("done", {"status": "setup_required"})
    except Exception as exc:
        safe_err = redact_secrets_from_text(str(exc))
        metrics.latency_ms = (time.perf_counter() - t0) * 1000.0
        metrics.error = safe_err[:250]
        get_observability().record_tutor_turn(
            user_id=str(user.id), conversation_id=str(convo.id), metrics=metrics
        )
        err_msg = Message(
            conversation_id=convo.id,
            role="system",
            content=f"Streaming interrupted: {safe_err}",
            content_format="markdown",
            status="error",
        )
        db.add(err_msg)
        db.commit()
        yield sse("error", {"code": "stream_error", "message": safe_err})
        yield sse("done", {"status": "error"})
    finally:
        _active_cancellations.pop(str(convo.id), None)
