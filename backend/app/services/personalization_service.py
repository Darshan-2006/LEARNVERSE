"""Personalization, structured LLM JSON helper, and cross-module LearningContextService."""

from __future__ import annotations

import json
import re
import uuid
from typing import Any, TypeVar

from pydantic import BaseModel
from pydantic import ValidationError as PydanticValidationError
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.core.security import sanitize_user_text
from app.integrations.ai_provider import (
    LiteLLMProviderAdapter,
    ResolvedProviderConfig,
    resolve_provider_config,
)
from app.models.dynamic_learning import LearningSession
from app.models.learning import SavedItem
from app.models.user import User, UserPreference
from app.services.auth_service import load_user_provider_credentials

TModel = TypeVar("TModel", bound=BaseModel)


def _extract_json_blob(raw: str) -> str:
    text = raw.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    start_obj = text.find("{")
    start_arr = text.find("[")
    if start_obj == -1 and start_arr == -1:
        return text
    if start_arr != -1 and (start_obj == -1 or start_arr < start_obj):
        end_arr = text.rfind("]")
        return text[start_arr : end_arr + 1] if end_arr > start_arr else text[start_arr:]
    end_obj = text.rfind("}")
    return text[start_obj : end_obj + 1] if end_obj > start_obj else text[start_obj:]


class PersonalizationService:
    """Builds learner preference context and runs schema-validated LLM generation."""

    @staticmethod
    def get_profile_dict(user: User, level_override: str | None = None) -> dict[str, Any]:
        pref: UserPreference | None = user.preference
        settings = get_settings()
        level = level_override or (pref.learning_level if pref else "intermediate")
        return {
            "learner_level": level,
            "explanation_style": pref.explanation_style if pref else "balanced",
            "learning_goals": list(pref.learning_goals or []) if pref else [],
            "subject_interests": list(pref.subject_interests or []) if pref else [],
            "content_preferences": dict(pref.content_preferences or {}) if pref else {},
            "language": pref.language if pref else "en",
            "default_tutor_mode": pref.default_tutor_mode if pref else "tutor_me",
            "preferred_ai_provider": (
                pref.preferred_ai_provider if pref else settings.default_llm_provider
            ),
            "preferred_ai_model": pref.preferred_ai_model if pref else settings.default_llm_model,
        }

    @staticmethod
    def format_prompt_guidance(profile: dict[str, Any]) -> str:
        goals = (
            ", ".join(str(g) for g in profile.get("learning_goals", [])[:6]) or "general mastery"
        )
        interests = (
            ", ".join(str(s) for s in profile.get("subject_interests", [])[:6])
            or "interdisciplinary"
        )
        return (
            f"Learner Profile -> level={profile.get('learner_level', 'intermediate')}, "
            f"explanation_style={profile.get('explanation_style', 'balanced')}, "
            f"language={profile.get('language', 'en')}, "
            f"goals=[{goals}], interests=[{interests}]. "
            "Adapt depth, math rigor, examples, and vocabulary cleanly to this learner."
        )

    @staticmethod
    def resolve_user_provider(
        db: Session,
        user: User,
        provider: str | None = None,
        model: str | None = None,
    ) -> tuple[ResolvedProviderConfig, dict[str, dict[str, Any]]]:
        creds = load_user_provider_credentials(db, user.id)
        profile = PersonalizationService.get_profile_dict(user)
        target_provider = provider or profile["preferred_ai_provider"]
        target_model = model or (profile["preferred_ai_model"] if not provider else None)
        resolved = resolve_provider_config(
            provider=target_provider,
            model=target_model,
            user_credentials=creds,
        )
        return resolved, creds

    @staticmethod
    async def call_structured_llm(
        db: Session,
        user: User,
        *,
        system_prompt: str,
        user_prompt: str,
        schema: type[TModel],
        provider: str | None = None,
        model: str | None = None,
        temperature: float = 0.25,
    ) -> tuple[TModel | None, ResolvedProviderConfig, str | None]:
        """Call configured LLM expecting JSON matching `schema`, retrying once on repair."""
        resolved, creds = PersonalizationService.resolve_user_provider(
            db, user, provider=provider, model=model
        )
        if not resolved.configured:
            return (
                None,
                resolved,
                (
                    f"AI provider '{resolved.provider}' is not configured with a key. "
                    "Add an API key in Settings to unlock live AI generation."
                ),
            )

        adapter = LiteLLMProviderAdapter()
        messages = [
            {
                "role": "system",
                "content": (
                    f"{system_prompt}\n"
                    "CRITICAL OUTPUT RULE: Respond with strictly valid JSON matching the schema. "
                    "Do not wrap with explanatory prose before or after the JSON object."
                ),
            },
            {"role": "user", "content": user_prompt},
        ]

        last_err = ""
        raw_reply = ""
        for attempt in range(2):
            try:
                raw_reply, _, _, _ = await adapter.complete_chat(
                    messages=messages,
                    provider=resolved.provider,
                    model=resolved.model,
                    user_credentials=creds,
                    temperature=temperature,
                )
                json_text = _extract_json_blob(raw_reply)
                parsed_dict = json.loads(json_text)
                validated = schema.model_validate(parsed_dict)
                return validated, resolved, None
            except (json.JSONDecodeError, PydanticValidationError) as exc:
                last_err = str(exc)
                if attempt == 0 and raw_reply:
                    messages.append({"role": "assistant", "content": raw_reply})
                    messages.append(
                        {
                            "role": "user",
                            "content": (
                                "Your previous JSON output failed schema validation:\n"
                                f"{last_err[:500]}\n"
                                "Return ONLY corrected valid JSON conforming to the exact schema."
                            ),
                        }
                    )
            except Exception as exc:  # noqa: BLE001
                last_err = str(exc)
                break

        return (
            None,
            resolved,
            f"Provider '{resolved.provider}' returned unusable structured output: {last_err[:200]}",
        )


class LearningContextService:
    """Manages persistent LearningSession records and cross-module artifact synchronization."""

    @staticmethod
    def create_session(
        db: Session,
        user: User,
        *,
        title: str,
        root_prompt: str,
        topic: str,
        subject_area: str = "General",
        intent_type: str = "learn_topic",
        learner_level: str = "intermediate",
        explanation_style: str = "balanced",
        objectives: list[str] | None = None,
        key_concepts: list[str] | None = None,
        shared_context: dict[str, Any] | None = None,
    ) -> LearningSession:
        session = LearningSession(
            user_id=user.id,
            title=sanitize_user_text(title)[:210],
            root_prompt=sanitize_user_text(root_prompt),
            topic=sanitize_user_text(topic)[:175],
            subject_area=sanitize_user_text(subject_area)[:115],
            intent_type=intent_type,
            learner_level=learner_level,
            explanation_style=explanation_style,
            objectives_json=list(objectives or []),
            key_concepts_json=list(key_concepts or []),
            shared_context_json=dict(shared_context or {}),
            status="active",
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        return session

    @staticmethod
    def get_user_session(db: Session, user: User, session_id: uuid.UUID) -> LearningSession:
        session = db.scalar(
            select(LearningSession).where(
                LearningSession.id == session_id,
                LearningSession.user_id == user.id,
            )
        )
        if not session:
            raise NotFoundError("Learning session not found.")
        return session

    @staticmethod
    def list_user_sessions(db: Session, user: User, limit: int = 30) -> list[LearningSession]:
        return list(
            db.scalars(
                select(LearningSession)
                .where(LearningSession.user_id == user.id)
                .order_by(desc(LearningSession.updated_at))
                .limit(limit)
            ).all()
        )

    @staticmethod
    def link_module_artifact(
        db: Session,
        session: LearningSession,
        *,
        conversation_id: uuid.UUID | None = None,
        scene_id: uuid.UUID | None = None,
        lesson_id: uuid.UUID | None = None,
        quiz_id: uuid.UUID | None = None,
        graph_id: uuid.UUID | None = None,
        context_patch: dict[str, Any] | None = None,
    ) -> LearningSession:
        if conversation_id is not None:
            session.active_conversation_id = conversation_id
        if scene_id is not None:
            session.active_scene_id = scene_id
        if lesson_id is not None:
            session.active_lesson_id = lesson_id
        if quiz_id is not None:
            session.active_quiz_id = quiz_id
        if graph_id is not None:
            session.active_graph_id = graph_id
        if context_patch:
            merged = dict(session.shared_context_json or {})
            merged.update(context_patch)
            session.shared_context_json = merged
        db.commit()
        db.refresh(session)
        return session

    @staticmethod
    def upsert_library_item(
        db: Session,
        user: User,
        *,
        item_type: str,
        title: str,
        reference_id: str,
        reopen_route: str,
        topic_label: str | None = None,
        summary: str | None = None,
        session_id: uuid.UUID | None = None,
        tags: list[str] | None = None,
        content_markdown: str | None = None,
    ) -> SavedItem:
        existing = db.scalar(
            select(SavedItem).where(
                SavedItem.user_id == user.id,
                SavedItem.item_type == item_type,
                SavedItem.reference_id == reference_id,
            )
        )
        if existing:
            existing.title = sanitize_user_text(title)[:210]
            if topic_label:
                existing.topic_label = sanitize_user_text(topic_label)[:175]
            if summary:
                existing.summary = sanitize_user_text(summary)[:950]
            existing.reopen_route = reopen_route
            if session_id:
                existing.session_id = session_id
            db.commit()
            db.refresh(existing)
            return existing

        item = SavedItem(
            user_id=user.id,
            session_id=session_id,
            item_type=item_type,
            title=sanitize_user_text(title)[:210],
            topic_label=sanitize_user_text(topic_label)[:175] if topic_label else None,
            summary=sanitize_user_text(summary)[:950] if summary else None,
            reference_id=reference_id,
            reopen_route=reopen_route,
            content_markdown=content_markdown,
            tags=list(tags or []),
        )
        db.add(item)
        db.commit()
        db.refresh(item)
        return item
