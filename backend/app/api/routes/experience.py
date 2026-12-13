"""Dynamic learning experience, session, 3D lab, practice, sandbox, and knowledge map routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.security import sanitize_user_text
from app.database.session import get_db
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.dynamic_learning import (
    DynamicAssessmentGenerateRequest,
    DynamicExperienceLaunchRequest,
    DynamicExperienceLaunchResponse,
    DynamicFollowUpRequest,
    DynamicHintResponse,
    DynamicKnowledgeExpandRequest,
    DynamicKnowledgeGenerateRequest,
    DynamicKnowledgeGraphRead,
    DynamicLabEvaluateRequest,
    DynamicLabEvaluateResponse,
    DynamicLabExperienceRead,
    DynamicLabGenerateRequest,
    DynamicLabStateUpdate,
    DynamicQuizRead,
    DynamicQuizSubmitRequest,
    DynamicQuizSubmitResponse,
    LearningSessionRead,
    LearningSessionUpdate,
    PythonSandboxRequest,
    PythonSandboxResponse,
)
from app.services.code_sandbox_service import execute_python_sandbox
from app.services.dynamic_assessment_service import DynamicAssessmentService
from app.services.dynamic_experience_engine import DynamicLearningExperienceEngine
from app.services.dynamic_knowledge_service import DynamicKnowledgeService
from app.services.dynamic_scene_service import DynamicSceneGenerationService
from app.services.intent_research_service import ResearchAndRetrievalService
from app.services.personalization_service import LearningContextService

experience_router = APIRouter(prefix="/experience", tags=["Dynamic Experience Engine"])
sessions_router = APIRouter(prefix="/sessions", tags=["Learning Sessions"])
dynamic_lab_router = APIRouter(prefix="/lab/dynamic", tags=["Dynamic 3D Lab"])
dynamic_practice_router = APIRouter(prefix="/practice/dynamic", tags=["Dynamic Practice"])
sandbox_router = APIRouter(prefix="/sandbox", tags=["Code Sandbox"])
dynamic_knowledge_router = APIRouter(prefix="/knowledge/dynamic", tags=["Dynamic Knowledge Space"])


@experience_router.post(
    "/launch",
    response_model=ApiResponse[DynamicExperienceLaunchResponse],
    status_code=status.HTTP_201_CREATED,
)
async def launch_dynamic_experience(
    payload: DynamicExperienceLaunchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[DynamicExperienceLaunchResponse]:
    result = await DynamicLearningExperienceEngine.launch(db, current_user, payload)
    return ApiResponse(
        data=result,
        message=result.generation_notice or "Dynamic learning experience created.",
    )


# -------- Shared Learning Sessions --------


@sessions_router.get("", response_model=ApiResponse[list[LearningSessionRead]])
def list_sessions(
    limit: int = Query(default=30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[list[LearningSessionRead]]:
    rows = LearningContextService.list_user_sessions(db, current_user, limit=limit)
    return ApiResponse(data=[LearningSessionRead.model_validate(r) for r in rows])


@sessions_router.get("/{session_id}", response_model=ApiResponse[LearningSessionRead])
def get_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[LearningSessionRead]:
    row = LearningContextService.get_user_session(db, current_user, session_id)
    return ApiResponse(data=LearningSessionRead.model_validate(row))


@sessions_router.patch("/{session_id}", response_model=ApiResponse[LearningSessionRead])
def update_session(
    session_id: uuid.UUID,
    payload: LearningSessionUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[LearningSessionRead]:
    row = LearningContextService.get_user_session(db, current_user, session_id)
    if payload.title is not None:
        row.title = sanitize_user_text(payload.title)[:210]
    if payload.learner_level is not None:
        row.learner_level = payload.learner_level
    if payload.explanation_style is not None:
        row.explanation_style = payload.explanation_style
    if payload.status is not None:
        row.status = payload.status
    if payload.shared_context_patch:
        merged = dict(row.shared_context_json or {})
        merged.update(payload.shared_context_patch)
        row.shared_context_json = merged
    db.commit()
    db.refresh(row)
    return ApiResponse(data=LearningSessionRead.model_validate(row))


@sessions_router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    row = LearningContextService.get_user_session(db, current_user, session_id)
    db.delete(row)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# -------- Dynamic 3D Procedural Lab & Simulation --------


@dynamic_lab_router.get("", response_model=ApiResponse[list[DynamicLabExperienceRead]])
def list_dynamic_scenes(
    limit: int = Query(default=30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[list[DynamicLabExperienceRead]]:
    rows = DynamicSceneGenerationService.list_user_scenes(db, current_user, limit=limit)
    return ApiResponse(data=[DynamicLabExperienceRead.model_validate(r) for r in rows])


@dynamic_lab_router.post(
    "/generate",
    response_model=ApiResponse[DynamicLabExperienceRead],
    status_code=status.HTTP_201_CREATED,
)
async def generate_dynamic_scene(
    payload: DynamicLabGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[DynamicLabExperienceRead]:
    research = ResearchAndRetrievalService.gather_context(db, current_user, query=payload.prompt)
    record, configured, err = await DynamicSceneGenerationService.generate(
        db,
        current_user,
        prompt=payload.prompt,
        session_id=payload.session_id,
        learner_level=payload.learner_level,
        research_context=research["formatted_context"],
        provider=payload.provider,
        model=payload.model,
    )
    if record is None:
        raise HTTPException(
            status_code=424 if not configured else 502,
            detail=err or "Could not generate dynamic 3D lab scene.",
        )
    return ApiResponse(
        data=DynamicLabExperienceRead.model_validate(record),
        message="Dynamic 3D lab experience generated.",
    )


@dynamic_lab_router.get("/{scene_id}", response_model=ApiResponse[DynamicLabExperienceRead])
def get_dynamic_scene(
    scene_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[DynamicLabExperienceRead]:
    row = DynamicSceneGenerationService.get_user_scene(db, current_user, scene_id)
    return ApiResponse(data=DynamicLabExperienceRead.model_validate(row))


@dynamic_lab_router.get("/{scene_id}/glb")
def download_dynamic_scene_glb(
    scene_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    glb_bytes, filename = DynamicSceneGenerationService.get_or_build_glb(db, current_user, scene_id)
    return Response(
        content=glb_bytes,
        media_type="model/gltf-binary",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@dynamic_lab_router.post(
    "/{scene_id}/evaluate", response_model=ApiResponse[DynamicLabEvaluateResponse]
)
def evaluate_dynamic_scene_simulation(
    scene_id: uuid.UUID,
    payload: DynamicLabEvaluateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[DynamicLabEvaluateResponse]:
    row = DynamicSceneGenerationService.get_user_scene(db, current_user, scene_id)
    result = DynamicSceneGenerationService.evaluate_simulation(row, payload.parameters)
    return ApiResponse(data=result)


@dynamic_lab_router.patch("/{scene_id}/state", response_model=ApiResponse[DynamicLabExperienceRead])
def save_dynamic_scene_state(
    scene_id: uuid.UUID,
    payload: DynamicLabStateUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[DynamicLabExperienceRead]:
    updated = DynamicSceneGenerationService.update_state(db, current_user, scene_id, payload)
    return ApiResponse(data=DynamicLabExperienceRead.model_validate(updated))


@dynamic_lab_router.delete("/{scene_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dynamic_scene(
    scene_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    DynamicSceneGenerationService.delete_user_scene(db, current_user, scene_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# -------- Dynamic Multi-Format Practice --------


@dynamic_practice_router.get("", response_model=ApiResponse[list[DynamicQuizRead]])
def list_dynamic_quizzes(
    limit: int = Query(default=30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[list[DynamicQuizRead]]:
    rows = DynamicAssessmentService.list_user_quizzes(db, current_user, limit=limit)
    return ApiResponse(data=[DynamicQuizRead.model_validate(r) for r in rows])


@dynamic_practice_router.post(
    "/generate",
    response_model=ApiResponse[DynamicQuizRead],
    status_code=status.HTTP_201_CREATED,
)
async def generate_dynamic_quiz(
    payload: DynamicAssessmentGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[DynamicQuizRead]:
    research = ResearchAndRetrievalService.gather_context(
        db, current_user, query=payload.topic_prompt
    )
    quiz, configured, err = await DynamicAssessmentService.generate_quiz(
        db,
        current_user,
        payload,
        research_context=research["formatted_context"],
    )
    if quiz is None:
        raise HTTPException(
            status_code=424 if not configured else 502,
            detail=err or "Could not generate dynamic assessment.",
        )
    return ApiResponse(
        data=DynamicQuizRead.model_validate(quiz), message="Dynamic assessment ready."
    )


@dynamic_practice_router.get("/{quiz_id}", response_model=ApiResponse[DynamicQuizRead])
def get_dynamic_quiz(
    quiz_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[DynamicQuizRead]:
    quiz = DynamicAssessmentService.get_user_quiz(db, current_user, quiz_id)
    return ApiResponse(data=DynamicQuizRead.model_validate(quiz))


@dynamic_practice_router.post(
    "/{quiz_id}/questions/{question_id}/hint",
    response_model=ApiResponse[DynamicHintResponse],
)
def get_question_hint(
    quiz_id: uuid.UUID,
    question_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[DynamicHintResponse]:
    hint, concepts = DynamicAssessmentService.get_hint(db, current_user, quiz_id, question_id)
    return ApiResponse(
        data=DynamicHintResponse(question_id=question_id, hint=hint, key_concepts=concepts)
    )


@dynamic_practice_router.post(
    "/{quiz_id}/submit", response_model=ApiResponse[DynamicQuizSubmitResponse]
)
async def submit_dynamic_quiz(
    quiz_id: uuid.UUID,
    payload: DynamicQuizSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[DynamicQuizSubmitResponse]:
    res = await DynamicAssessmentService.submit_answers(db, current_user, quiz_id, payload)
    return ApiResponse(data=res, message=res.feedback_summary)


@dynamic_practice_router.post(
    "/{quiz_id}/follow-up",
    response_model=ApiResponse[DynamicQuizRead],
    status_code=status.HTTP_201_CREATED,
)
async def generate_targeted_followup(
    quiz_id: uuid.UUID,
    payload: DynamicFollowUpRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[DynamicQuizRead]:
    parent_quiz = DynamicAssessmentService.get_user_quiz(db, current_user, quiz_id)
    focus = payload.focus_concepts or [parent_quiz.topic_label or parent_quiz.title]
    req = DynamicAssessmentGenerateRequest(
        topic_prompt=f"Targeted reinforcement on {parent_quiz.topic_label or parent_quiz.title}",
        session_id=parent_quiz.session_id,
        difficulty=parent_quiz.difficulty_level,
        question_count=payload.question_count,
        weak_concepts=focus,
        provider=payload.provider,
        model=payload.model,
    )
    follow_quiz, configured, err = await DynamicAssessmentService.generate_quiz(
        db, current_user, req
    )
    if follow_quiz is None:
        raise HTTPException(
            status_code=424 if not configured else 502,
            detail=err or "Could not generate targeted follow-up assessment.",
        )
    return ApiResponse(
        data=DynamicQuizRead.model_validate(follow_quiz),
        message="Targeted follow-up practice generated.",
    )


# -------- Safe Python Learning Sandbox --------


@sandbox_router.post("/python", response_model=ApiResponse[PythonSandboxResponse])
def run_python_sandbox_route(
    payload: PythonSandboxRequest,
    current_user: User = Depends(get_current_user),
) -> ApiResponse[PythonSandboxResponse]:
    _ = current_user
    res = execute_python_sandbox(payload.code, stdin=payload.stdin)
    return ApiResponse(data=res)


# -------- Dynamic Knowledge Space --------


@dynamic_knowledge_router.get("", response_model=ApiResponse[list[DynamicKnowledgeGraphRead]])
def list_dynamic_graphs(
    limit: int = Query(default=30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[list[DynamicKnowledgeGraphRead]]:
    rows = DynamicKnowledgeService.list_user_graphs(db, current_user, limit=limit)
    return ApiResponse(data=[DynamicKnowledgeGraphRead.model_validate(r) for r in rows])


@dynamic_knowledge_router.post(
    "/generate",
    response_model=ApiResponse[DynamicKnowledgeGraphRead],
    status_code=status.HTTP_201_CREATED,
)
async def generate_dynamic_graph(
    payload: DynamicKnowledgeGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[DynamicKnowledgeGraphRead]:
    research = ResearchAndRetrievalService.gather_context(db, current_user, query=payload.topic)
    graph, configured, err = await DynamicKnowledgeService.generate_graph(
        db,
        current_user,
        topic=payload.topic,
        session_id=payload.session_id,
        learner_level=payload.learner_level,
        research_context=research["formatted_context"],
        provider=payload.provider,
        model=payload.model,
    )
    if graph is None:
        raise HTTPException(
            status_code=424 if not configured else 502,
            detail=err or "Could not generate dynamic knowledge graph.",
        )
    return ApiResponse(
        data=DynamicKnowledgeGraphRead.model_validate(graph),
        message="Dynamic concept knowledge map created.",
    )


@dynamic_knowledge_router.get("/{graph_id}", response_model=ApiResponse[DynamicKnowledgeGraphRead])
def get_dynamic_graph(
    graph_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[DynamicKnowledgeGraphRead]:
    graph = DynamicKnowledgeService.get_user_graph(db, current_user, graph_id)
    return ApiResponse(data=DynamicKnowledgeGraphRead.model_validate(graph))


@dynamic_knowledge_router.post(
    "/{graph_id}/expand", response_model=ApiResponse[DynamicKnowledgeGraphRead]
)
async def expand_dynamic_graph_node(
    graph_id: uuid.UUID,
    payload: DynamicKnowledgeExpandRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[DynamicKnowledgeGraphRead]:
    graph, configured, err = await DynamicKnowledgeService.expand_node(
        db,
        current_user,
        graph_id=graph_id,
        node_id=payload.node_id,
        provider=payload.provider,
        model=payload.model,
    )
    if err and not configured:
        raise HTTPException(status_code=424, detail=err)
    if err:
        raise HTTPException(status_code=502, detail=err)
    return ApiResponse(
        data=DynamicKnowledgeGraphRead.model_validate(graph),
        message="Concept branch expanded.",
    )


@dynamic_knowledge_router.delete("/{graph_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dynamic_graph(
    graph_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    DynamicKnowledgeService.delete_user_graph(db, current_user, graph_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
