"""Dynamic multi-format assessment generation, hint delivery, and adaptive follow-up."""

from __future__ import annotations

import re
import uuid
from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import NotFoundError
from app.core.security import sanitize_user_text
from app.models.assessment import Question, Quiz, QuizAttempt, SubmittedAnswer
from app.models.user import User
from app.schemas.dynamic_learning import (
    DynamicAnswerFeedbackRead,
    DynamicAssessmentGenerateRequest,
    DynamicQuizSubmitRequest,
    DynamicQuizSubmitResponse,
)
from app.services.code_sandbox_service import execute_python_sandbox
from app.services.personalization_service import LearningContextService, PersonalizationService


class _GeneratedQuestionItem(BaseModel):
    question_type: Literal[
        "multiple_choice",
        "short_answer",
        "long_answer",
        "numerical",
        "coding",
        "debugging",
        "case_study",
    ]
    prompt: str = Field(min_length=5, max_length=2500)
    options: list[str] = Field(default_factory=list)
    correct_answer: str = Field(min_length=1, max_length=4000)
    explanation: str = Field(min_length=5, max_length=2500)
    hint_text: str = Field(default="", max_length=800)
    starter_code: str | None = Field(default=None, max_length=2500)
    concept_tag: str = Field(default="Core Concept", max_length=120)
    difficulty: Literal["beginner", "foundation", "intermediate", "advanced"] = "intermediate"
    expected_concepts: list[str] = Field(default_factory=list)
    points: int = Field(default=2, ge=1, le=5)


class _GeneratedQuizPayload(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    topic_label: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=5, max_length=1200)
    difficulty_level: Literal["beginner", "foundation", "intermediate", "advanced"] = "intermediate"
    questions: list[_GeneratedQuestionItem] = Field(min_length=1, max_length=10)


class _SemanticGradeItem(BaseModel):
    question_id: str
    is_correct: bool
    score_ratio: float = Field(ge=0.0, le=1.0)
    feedback: str = Field(min_length=3, max_length=1000)


class _SemanticBatchGrade(BaseModel):
    grades: list[_SemanticGradeItem] = Field(default_factory=list)
    overall_summary: str = ""
    next_recommendation: str = ""


def _parse_float_safe(text: str) -> float | None:
    match = re.search(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", text.replace(",", ""))
    if not match:
        return None
    try:
        return float(match.group(0))
    except ValueError:
        return None


class DynamicAssessmentService:
    """Generates and evaluates personalized multi-format practice assessments for any topic."""

    @staticmethod
    async def generate_quiz(
        db: Session,
        user: User,
        payload: DynamicAssessmentGenerateRequest,
        *,
        research_context: str = "",
    ) -> tuple[Quiz | None, bool, str | None]:
        profile = PersonalizationService.get_profile_dict(
            user,
            level_override=None if payload.difficulty == "adaptive" else payload.difficulty,
        )
        guidance = PersonalizationService.format_prompt_guidance(profile)
        formats_hint = (
            ", ".join(payload.question_formats)
            if payload.question_formats
            else (
                "mix of multiple_choice, short_answer, numerical/coding/debugging "
                "where natural, and case_study"
            )
        )
        weak_hint = (
            f"Prioritize diagnosing and reinforcing these weak concepts: {payload.weak_concepts}."
            if payload.weak_concepts
            else ""
        )

        system_prompt = (
            "You are an Adaptive Assessment Architect for LEARNVERSE.\n"
            "Generate an educational assessment set for ANY topic as valid JSON matching:\n"
            "{\n"
            '  "title": "concise assessment title",\n'
            '  "topic_label": "canonical topic name",\n'
            '  "description": "what skills this assessment evaluates",\n'
            '  "difficulty_level": "beginner|foundation|intermediate|advanced",\n'
            '  "questions": [\n'
            "    {\n"
            '      "question_type": "multiple_choice | short_answer | long_answer | '
            'numerical | coding | debugging | case_study",\n'
            '      "prompt": "clear academic/practical problem statement",\n'
            '      "options": ["only for multiple_choice (4 distinct choices), else []"],\n'
            '      "correct_answer": "canonical answer or reference Python code '
            'with print(...) for coding/debugging",\n'
            '      "explanation": "detailed solution explanation and why misconceptions fail",\n'
            '      "hint_text": "helpful scaffolding hint without giving away the answer",\n'
            '      "starter_code": "optional starter Python snippet for coding/debugging",\n'
            '      "concept_tag": "specific sub-concept tested",\n'
            '      "difficulty": "beginner|foundation|intermediate|advanced",\n'
            '      "expected_concepts": ["key phrases or concepts expected in a strong answer"],\n'
            '      "points": 2\n'
            "    }\n"
            "  ]\n"
            "}\n"
            "IMPORTANT: Never put letters like 'A)' in `options` unless exact; make "
            "`correct_answer` match one of `options` verbatim for `multiple_choice`! For coding, "
            "use only Python stdlib and print observable verification output."
        )
        user_prompt = (
            f"{guidance}\n"
            f"{research_context}\n"
            f"Topic / Request: {payload.topic_prompt}\n"
            f"Question count: {payload.question_count}\n"
            f"Requested question formats: {formats_hint}\n"
            f"{weak_hint}\n"
        )

        generated, resolved, err = await PersonalizationService.call_structured_llm(
            db,
            user,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema=_GeneratedQuizPayload,
            provider=payload.provider,
            model=payload.model,
            temperature=0.3,
        )
        if generated is None:
            return None, resolved.configured, err

        quiz = Quiz(
            user_id=user.id,
            session_id=payload.session_id,
            title=sanitize_user_text(generated.title)[:195],
            topic_label=sanitize_user_text(generated.topic_label)[:175],
            description=sanitize_user_text(generated.description),
            mode="practice",
            difficulty_level=generated.difficulty_level,
            is_published=True,
            is_dynamic=True,
            metadata_json={
                "provider_used": resolved.provider,
                "model_used": resolved.model,
                "source_prompt": payload.topic_prompt,
                "weak_concepts_seed": payload.weak_concepts,
            },
        )
        db.add(quiz)
        db.flush()

        for idx, q in enumerate(generated.questions):
            options = q.options if q.question_type == "multiple_choice" else []
            question = Question(
                quiz_id=quiz.id,
                question_order=idx,
                question_type=q.question_type,
                prompt=q.prompt,
                options=options,
                correct_answer=q.correct_answer,
                explanation=q.explanation,
                hint_text=q.hint_text or "Break the problem down from first principles.",
                starter_code=q.starter_code,
                concept_tag=q.concept_tag,
                difficulty=q.difficulty,
                expected_concepts=q.expected_concepts,
                points=q.points,
            )
            db.add(question)

        db.commit()
        loaded = db.scalar(
            select(Quiz).options(selectinload(Quiz.questions)).where(Quiz.id == quiz.id)
        )
        assert loaded is not None

        if payload.session_id is not None:
            try:
                sess = LearningContextService.get_user_session(db, user, payload.session_id)
                LearningContextService.link_module_artifact(db, sess, quiz_id=loaded.id)
            except NotFoundError:
                pass

        LearningContextService.upsert_library_item(
            db,
            user,
            item_type="assessment",
            title=loaded.title,
            topic_label=loaded.topic_label or loaded.title,
            summary=loaded.description[:400],
            reference_id=str(loaded.id),
            session_id=payload.session_id,
            reopen_route=f"/practice?quiz={loaded.id}"
            + (f"&session={payload.session_id}" if payload.session_id else ""),
            tags=["practice", loaded.difficulty_level],
        )
        return loaded, resolved.configured, err

    @staticmethod
    def list_user_quizzes(db: Session, user: User, limit: int = 30) -> list[Quiz]:
        return list(
            db.scalars(
                select(Quiz)
                .options(selectinload(Quiz.questions))
                .where(Quiz.user_id == user.id, Quiz.is_dynamic.is_(True))
                .order_by(desc(Quiz.created_at))
                .limit(limit)
            ).all()
        )

    @staticmethod
    def get_user_quiz(db: Session, user: User, quiz_id: uuid.UUID) -> Quiz:
        quiz = db.scalar(
            select(Quiz)
            .options(selectinload(Quiz.questions))
            .where(Quiz.id == quiz_id, Quiz.user_id == user.id)
        )
        if not quiz:
            raise NotFoundError("Dynamic practice set not found.")
        return quiz

    @staticmethod
    async def submit_answers(
        db: Session,
        user: User,
        quiz_id: uuid.UUID,
        payload: DynamicQuizSubmitRequest,
    ) -> DynamicQuizSubmitResponse:
        quiz = DynamicAssessmentService.get_user_quiz(db, user, quiz_id)
        submitted_map = {a.question_id: a.selected_answer.strip() for a in payload.answers}

        attempt = QuizAttempt(
            quiz_id=quiz.id,
            user_id=user.id,
            mode=payload.mode,
            status="completed",
            started_at=datetime.now(UTC),
            completed_at=datetime.now(UTC),
        )
        db.add(attempt)
        db.flush()

        preliminary: dict[uuid.UUID, dict[str, Any]] = {}
        needs_ai_eval: list[Question] = []

        for q in quiz.questions:
            ans_text = submitted_map.get(q.id, "")
            if q.question_type == "multiple_choice":
                is_ok = ans_text.lower() == q.correct_answer.strip().lower()
                preliminary[q.id] = {
                    "is_correct": is_ok,
                    "points": q.points if is_ok else 0,
                    "feedback": (
                        "Correct choice!" if is_ok else f"Incorrect. Expected: {q.correct_answer}"
                    ),
                }
            elif q.question_type == "numerical":
                user_num = _parse_float_safe(ans_text)
                ref_num = _parse_float_safe(q.correct_answer)
                if user_num is not None and ref_num is not None:
                    tol = max(abs(ref_num) * 0.03, 0.02)
                    is_ok = abs(user_num - ref_num) <= tol
                    preliminary[q.id] = {
                        "is_correct": is_ok,
                        "points": q.points if is_ok else 0,
                        "feedback": (
                            f"Numerically accurate ({user_num})."
                            if is_ok
                            else f"Submitted {user_num}, expected approx. {ref_num}."
                        ),
                    }
                else:
                    needs_ai_eval.append(q)
            elif q.question_type in {"coding", "debugging"}:
                if not ans_text:
                    preliminary[q.id] = {
                        "is_correct": False,
                        "points": 0,
                        "feedback": "No code submitted.",
                    }
                else:
                    run_res = execute_python_sandbox(ans_text)
                    if not run_res.executed or (run_res.exit_code or 0) != 0 or run_res.timed_out:
                        err_msg = run_res.blocked_reason or run_res.stderr or "Runtime failure"
                        preliminary[q.id] = {
                            "is_correct": False,
                            "points": 0,
                            "feedback": f"Sandbox execution failed: {err_msg[:300]}",
                        }
                    else:
                        preliminary[q.id] = {
                            "sandbox_stdout": run_res.stdout[:500],
                        }
                        needs_ai_eval.append(q)
            else:
                if not ans_text:
                    preliminary[q.id] = {
                        "is_correct": False,
                        "points": 0,
                        "feedback": "No response submitted.",
                    }
                else:
                    needs_ai_eval.append(q)

        ai_summary = ""
        ai_next_rec = ""
        if needs_ai_eval:
            eval_items = []
            for q in needs_ai_eval:
                extra = preliminary.get(q.id, {})
                eval_items.append(
                    {
                        "question_id": str(q.id),
                        "question_type": q.question_type,
                        "prompt": q.prompt,
                        "reference_answer": q.correct_answer,
                        "expected_concepts": q.expected_concepts,
                        "student_answer": submitted_map.get(q.id, ""),
                        "sandbox_stdout": extra.get("sandbox_stdout"),
                    }
                )
            grade_result, _, _ = await PersonalizationService.call_structured_llm(
                db,
                user,
                system_prompt=(
                    "You are an expert grader for LEARNVERSE. Grade each open-ended, numerical, "
                    "case study, or coding submission against expected concepts and correctness.\n"
                    'Return JSON: {"grades": [{"question_id": "...", "is_correct": bool, '
                    '"score_ratio": 0..1, "feedback": "..."}], '
                    '"overall_summary": "...", "next_recommendation": "..."}'
                ),
                user_prompt=f"Grade these submissions:\n{eval_items}",
                schema=_SemanticBatchGrade,
                provider=payload.provider,
                model=payload.model,
                temperature=0.1,
            )
            if grade_result is not None:
                ai_summary = grade_result.overall_summary
                ai_next_rec = grade_result.next_recommendation
                grade_by_id = {g.question_id: g for g in grade_result.grades}
                for q in needs_ai_eval:
                    g = grade_by_id.get(str(q.id))
                    if g:
                        pts = max(0, min(q.points, round(q.points * g.score_ratio)))
                        preliminary[q.id] = {
                            "is_correct": g.is_correct,
                            "points": pts,
                            "feedback": g.feedback,
                        }

            # Fallback lexical rubric check only for any ungraded entries when provider is absent
            for q in needs_ai_eval:
                if "is_correct" not in preliminary.get(q.id, {}):
                    ans_low = submitted_map.get(q.id, "").lower()
                    keywords = [
                        k.lower() for k in (q.expected_concepts or []) if isinstance(k, str)
                    ]
                    hits = sum(1 for k in keywords if k in ans_low)
                    passed = len(ans_low) >= 12 and (
                        hits >= max(1, len(keywords) // 2) if keywords else True
                    )
                    pts = q.points if passed else (1 if hits > 0 and q.points > 1 else 0)
                    preliminary[q.id] = {
                        "is_correct": passed,
                        "points": pts,
                        "feedback": (
                            "Sandbox ran & expected concepts detected."
                            if "sandbox_stdout" in preliminary.get(q.id, {})
                            else (
                                "Key concepts present in response (deterministic check)."
                                if passed
                                else (
                                    "Missing key concepts: "
                                    f"{', '.join(q.expected_concepts[:3]) or 'core terminology'}."
                                )
                            )
                        ),
                    }

        earned = 0
        total = 0
        weak_concepts: list[str] = []
        strong_concepts: list[str] = []
        feedback_rows: list[DynamicAnswerFeedbackRead] = []

        for q in quiz.questions:
            info = preliminary.get(
                q.id,
                {"is_correct": False, "points": 0, "feedback": "Unanswered."},
            )
            pts = int(info["points"])
            is_ok = bool(info["is_correct"])
            earned += pts
            total += q.points
            tag = q.concept_tag or quiz.topic_label or quiz.title
            if is_ok:
                if tag not in strong_concepts:
                    strong_concepts.append(tag)
            else:
                if tag not in weak_concepts:
                    weak_concepts.append(tag)

            db.add(
                SubmittedAnswer(
                    attempt_id=attempt.id,
                    question_id=q.id,
                    selected_answer=submitted_map.get(q.id, ""),
                    is_correct=is_ok,
                    points_awarded=pts,
                    feedback=str(info["feedback"]),
                )
            )
            feedback_rows.append(
                DynamicAnswerFeedbackRead(
                    question_id=q.id,
                    question_type=q.question_type,
                    concept_tag=q.concept_tag,
                    selected_answer=submitted_map.get(q.id, ""),
                    correct_answer=q.correct_answer,
                    is_correct=is_ok,
                    points_awarded=pts,
                    max_points=q.points,
                    feedback=str(info["feedback"]),
                    explanation=q.explanation,
                )
            )

        score_pct = round((earned / total) * 100.0, 2) if total > 0 else 0.0
        summary_text = ai_summary or (
            f"Scored {score_pct:.0f}% ({earned}/{total} pts). "
            + (
                f"Focus next on: {', '.join(weak_concepts)}."
                if weak_concepts
                else "Strong mastery demonstrated across all tested concepts."
            )
        )
        next_rec = ai_next_rec or (
            f"Generate targeted follow-up drills for: {', '.join(weak_concepts)}"
            if weak_concepts
            else f"Explore advanced applications of {quiz.topic_label or quiz.title}."
        )

        attempt.earned_points = earned
        attempt.total_points = total
        attempt.score_percent = score_pct
        attempt.weak_concepts_json = weak_concepts
        attempt.feedback_summary = summary_text
        db.commit()

        if quiz.session_id is not None:
            try:
                sess = LearningContextService.get_user_session(db, user, quiz.session_id)
                LearningContextService.link_module_artifact(
                    db,
                    sess,
                    quiz_id=quiz.id,
                    context_patch={"weak_concepts": weak_concepts, "last_score_percent": score_pct},
                )
            except NotFoundError:
                pass

        return DynamicQuizSubmitResponse(
            attempt_id=attempt.id,
            quiz_id=quiz.id,
            score_percent=score_pct,
            earned_points=earned,
            total_points=total,
            weak_concepts=weak_concepts,
            strong_concepts=strong_concepts,
            feedback_summary=summary_text,
            next_recommendation=next_rec,
            answers=feedback_rows,
        )

    @staticmethod
    def get_hint(
        db: Session, user: User, quiz_id: uuid.UUID, question_id: uuid.UUID
    ) -> tuple[str, list[str]]:
        quiz = DynamicAssessmentService.get_user_quiz(db, user, quiz_id)
        for q in quiz.questions:
            if q.id == question_id:
                hint = q.hint_text or (
                    f"Consider how '{q.concept_tag or quiz.topic_label}' "
                    "governs the relationship in this problem."
                )
                concepts = [c for c in (q.expected_concepts or []) if isinstance(c, str)]
                return hint, concepts
        raise NotFoundError("Question not found in assessment.")
