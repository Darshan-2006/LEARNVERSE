"""Central DynamicLearningExperienceEngine orchestrating all modules around one LearningSession."""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.security import sanitize_user_text
from app.integrations.ai_provider import LiteLLMProviderAdapter
from app.models.tutor import Conversation, Message
from app.models.user import User
from app.schemas.dynamic_learning import (
    DynamicAssessmentGenerateRequest,
    DynamicExperienceLaunchRequest,
    DynamicExperienceLaunchResponse,
    LearningSessionRead,
)
from app.services.dynamic_assessment_service import DynamicAssessmentService
from app.services.dynamic_knowledge_service import DynamicKnowledgeService
from app.services.dynamic_scene_service import DynamicSceneGenerationService
from app.services.intent_research_service import (
    IntentUnderstandingService,
    ResearchAndRetrievalService,
)
from app.services.personalization_service import (
    LearningContextService,
    PersonalizationService,
)
from app.services.video_pipeline_service import create_structured_video_lesson


class DynamicLearningExperienceEngine:
    """Central orchestration pipeline:
    User Request -> Intent Understanding -> Research & Retrieval -> Personalization
    -> Coordinated Content/3D/Video/Assessment/Knowledge Generation -> Persistence & Sync.
    """

    @staticmethod
    async def launch(
        db: Session,
        user: User,
        payload: DynamicExperienceLaunchRequest,
    ) -> DynamicExperienceLaunchResponse:
        clean_prompt = sanitize_user_text(payload.prompt)
        profile = PersonalizationService.get_profile_dict(
            user, level_override=payload.level_override
        )
        guidance = PersonalizationService.format_prompt_guidance(profile)

        # 1. Intent understanding & objective decomposition
        (
            intent,
            provider_configured,
            provider_used,
            model_used,
            intent_err,
        ) = await IntentUnderstandingService.analyze(
            db,
            user,
            prompt=clean_prompt,
            preferred_modules=payload.preferred_modules,
            level_override=payload.level_override,
            provider=payload.provider,
            model=payload.model,
        )

        # 2. Research & retrieval (RAG + SymPy verification)
        research = ResearchAndRetrievalService.gather_context(
            db,
            user,
            query=f"{intent.topic} — {clean_prompt}",
            document_ids=payload.document_ids or None,
        )

        # 3. Create or reuse LearningSession
        if payload.session_id is not None:
            try:
                session = LearningContextService.get_user_session(db, user, payload.session_id)
                session.topic = intent.topic
                session.subject_area = intent.subject_area
                session.intent_type = intent.intent_type
                session.objectives_json = intent.learning_objectives
                session.key_concepts_json = intent.key_concepts
                merged_ctx = dict(session.shared_context_json or {})
                merged_ctx["research_summary"] = research["formatted_context"][:1200]
                session.shared_context_json = merged_ctx
                db.commit()
                db.refresh(session)
            except NotFoundError:
                session = LearningContextService.create_session(
                    db,
                    user,
                    title=intent.topic,
                    root_prompt=clean_prompt,
                    topic=intent.topic,
                    subject_area=intent.subject_area,
                    intent_type=intent.intent_type,
                    learner_level=profile["learner_level"],
                    explanation_style=profile["explanation_style"],
                    objectives=intent.learning_objectives,
                    key_concepts=intent.key_concepts,
                    shared_context={
                        "research_summary": research["formatted_context"][:1200],
                        "document_ids": [str(d) for d in payload.document_ids],
                    },
                )
        else:
            session = LearningContextService.create_session(
                db,
                user,
                title=intent.topic,
                root_prompt=clean_prompt,
                topic=intent.topic,
                subject_area=intent.subject_area,
                intent_type=intent.intent_type,
                learner_level=profile["learner_level"],
                explanation_style=profile["explanation_style"],
                objectives=intent.learning_objectives,
                key_concepts=intent.key_concepts,
                shared_context={
                    "research_summary": research["formatted_context"][:1200],
                    "document_ids": [str(d) for d in payload.document_ids],
                },
            )

        # 4. Create synced Tutor conversation & initial AI teaching response
        convo = Conversation(
            user_id=user.id,
            session_id=session.id,
            title=intent.topic[:195],
            tutor_mode=intent.recommended_tutor_mode,
            metadata_json={"session_id": str(session.id), "topic": intent.topic},
        )
        db.add(convo)
        db.flush()
        db.add(
            Message(
                conversation_id=convo.id,
                role="user",
                content=clean_prompt,
                status="completed",
            )
        )

        tutor_summary: str | None = None
        runnable_code: str | None = None
        notice_parts: list[str] = []
        if intent_err:
            notice_parts.append(intent_err)

        resolved, creds = PersonalizationService.resolve_user_provider(
            db, user, provider=payload.provider, model=payload.model
        )
        if resolved.configured:
            try:
                adapter = LiteLLMProviderAdapter()
                code_instr = (
                    "Include a self-contained executable Python block (```python ... ```) "
                    "using only Python stdlib that prints educational examples."
                    if intent.needs_code_sandbox
                    else (
                        "Use clear intuitive structure, LaTeX equations where relevant, "
                        "and concrete examples."
                    )
                )
                tutor_reply, p_tok, c_tok, actual_model = await adapter.complete_chat(
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                f"You are the LEARNVERSE AI Personal Tutor. {guidance}\n"
                                f"Learning objectives: {intent.learning_objectives}\n"
                                f"{code_instr}\n"
                                f"{research['formatted_context']}"
                            ),
                        },
                        {"role": "user", "content": clean_prompt},
                    ],
                    provider=resolved.provider,
                    model=resolved.model,
                    user_credentials=creds,
                    temperature=0.35,
                )
                tutor_summary = tutor_reply
                if intent.needs_code_sandbox and "```python" in tutor_reply:
                    chunk = tutor_reply.split("```python", 1)[1].split("```", 1)[0].strip()
                    runnable_code = chunk or None
                db.add(
                    Message(
                        conversation_id=convo.id,
                        role="assistant",
                        content=tutor_reply,
                        token_count=p_tok + c_tok,
                        follow_up_prompts=[
                            f"Build an interactive 3D simulation for {intent.topic}",
                            f"Quiz me on {intent.topic}",
                            f"Show common mistakes in {intent.topic}",
                        ],
                        metadata_json={
                            "provider": resolved.provider,
                            "model": actual_model,
                            "runnable_code": runnable_code,
                            "session_id": str(session.id),
                        },
                    )
                )
            except Exception as exc:  # noqa: BLE001
                notice_parts.append(f"Tutor generation failed: {str(exc)[:180]}")
        else:
            notice_parts.append(
                f"Provider '{resolved.provider}' is not configured yet. Connect an API key in "
                "Settings for full live AI explanations."
            )

        db.commit()
        db.refresh(convo)

        # 5. Dispatch module generation tasks
        should_build_lab = (
            payload.generate_lab
            if payload.generate_lab is not None
            else (
                intent.needs_3d_lab
                or intent.needs_simulation
                or intent.needs_math_visual
                or "lab" in payload.preferred_modules
            )
        )

        scene_id: uuid.UUID | None = None
        scene_asset_id: uuid.UUID | None = None
        if should_build_lab:
            scene_rec, _, lab_err = await DynamicSceneGenerationService.generate(
                db,
                user,
                prompt=clean_prompt,
                session_id=session.id,
                learner_level=profile["learner_level"],
                research_context=research["formatted_context"],
                provider=payload.provider,
                model=payload.model,
            )
            if scene_rec is not None:
                scene_id = scene_rec.id
                scene_asset_id = scene_rec.asset_id
            elif lab_err:
                notice_parts.append(f"3D Lab: {lab_err}")

        quiz_id: uuid.UUID | None = None
        if payload.generate_practice and intent.needs_practice and resolved.configured:
            fmt_list: list[Any] = (
                ["multiple_choice", "coding", "debugging", "short_answer"]
                if intent.needs_code_sandbox
                else ["multiple_choice", "short_answer", "numerical", "case_study"]
            )
            quiz_rec, _, quiz_err = await DynamicAssessmentService.generate_quiz(
                db,
                user,
                DynamicAssessmentGenerateRequest(
                    topic_prompt=f"{intent.topic}: {clean_prompt}",
                    session_id=session.id,
                    difficulty=profile["learner_level"],
                    question_count=4,
                    question_formats=fmt_list,
                    provider=payload.provider,
                    model=payload.model,
                ),
                research_context=research["formatted_context"],
            )
            if quiz_rec is not None:
                quiz_id = quiz_rec.id
            elif quiz_err:
                notice_parts.append(f"Practice: {quiz_err}")

        graph_id: uuid.UUID | None = None
        if (
            payload.generate_knowledge_graph
            and intent.needs_knowledge_graph
            and resolved.configured
        ):
            graph_rec, _, graph_err = await DynamicKnowledgeService.generate_graph(
                db,
                user,
                topic=intent.topic,
                session_id=session.id,
                learner_level=profile["learner_level"],
                research_context=research["formatted_context"],
                provider=payload.provider,
                model=payload.model,
            )
            if graph_rec is not None:
                graph_id = graph_rec.id
            elif graph_err:
                notice_parts.append(f"Knowledge Map: {graph_err}")

        lesson_id: uuid.UUID | None = None
        if (
            payload.generate_video_storyboard
            or intent.intent_type == "video_lesson"
            or "video" in payload.preferred_modules
        ):
            lesson_obj, _ = create_structured_video_lesson(
                db,
                user,
                title=intent.topic,
                topic_prompt=clean_prompt,
                source_conversation_id=convo.id,
                session_id=session.id,
                source_scene_id=scene_id,
                source_asset_id=scene_asset_id,
                source_graph_id=graph_id,
                difficulty_level=(
                    "foundation"
                    if profile["learner_level"] == "beginner"
                    else profile["learner_level"]
                ),
            )
            lesson_id = lesson_obj.id

        # 6. Cross-module synchronization & unified Library entries
        updated_session = LearningContextService.link_module_artifact(
            db,
            session,
            conversation_id=convo.id,
            scene_id=scene_id,
            lesson_id=lesson_id,
            quiz_id=quiz_id,
            graph_id=graph_id,
            context_patch={
                "runnable_code_example": runnable_code,
                "tutor_preview": (tutor_summary or "")[:400],
            },
        )

        saved_ids: list[uuid.UUID] = []
        session_item = LearningContextService.upsert_library_item(
            db,
            user,
            item_type="session",
            title=updated_session.title,
            topic_label=updated_session.subject_area,
            summary=f"Learning Session: {', '.join(updated_session.objectives_json[:2])}"[:400],
            reference_id=str(updated_session.id),
            session_id=updated_session.id,
            reopen_route=f"/tutor?conversation={convo.id}&session={updated_session.id}",
            tags=["session", updated_session.intent_type],
        )
        saved_ids.append(session_item.id)
        convo_item = LearningContextService.upsert_library_item(
            db,
            user,
            item_type="conversation",
            title=convo.title,
            topic_label=updated_session.topic,
            summary=(tutor_summary or clean_prompt)[:320],
            reference_id=str(convo.id),
            session_id=updated_session.id,
            reopen_route=f"/tutor?conversation={convo.id}&session={updated_session.id}",
            tags=["tutor", convo.tutor_mode],
        )
        saved_ids.append(convo_item.id)

        # 7. Recommended route selection based on primary user intent
        recommended_route = f"/tutor?conversation={convo.id}&session={updated_session.id}"
        if intent.intent_type in {"build_3d_model", "interactive_simulation"} and scene_id:
            recommended_route = f"/lab?scene={scene_id}&session={updated_session.id}"
        elif intent.intent_type == "video_lesson" and lesson_id:
            recommended_route = f"/video-studio?lesson={lesson_id}&session={updated_session.id}"
        elif intent.intent_type == "knowledge_map" and graph_id:
            recommended_route = f"/knowledge?graph={graph_id}&session={updated_session.id}"
        elif intent.intent_type == "assessment" and quiz_id:
            recommended_route = f"/practice?quiz={quiz_id}&session={updated_session.id}"

        await asyncio.sleep(0)
        return DynamicExperienceLaunchResponse(
            session=LearningSessionRead.model_validate(updated_session),
            intent=intent,
            provider_configured=provider_configured,
            provider_used=provider_used if provider_configured else None,
            model_used=model_used if provider_configured else None,
            generation_notice=" | ".join(notice_parts) if notice_parts else None,
            recommended_route=recommended_route,
            conversation_id=convo.id,
            scene_id=scene_id,
            quiz_id=quiz_id,
            knowledge_graph_id=graph_id,
            lesson_id=lesson_id,
            tutor_summary=tutor_summary,
            runnable_code_example=runnable_code,
            saved_item_ids=saved_ids,
        )
