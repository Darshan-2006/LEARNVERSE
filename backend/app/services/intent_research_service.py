"""Intent understanding, learning objective extraction, and RAG/SymPy research services."""

from __future__ import annotations

import re
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.agents.math_tool import run_symbolic_math
from app.models.user import User
from app.schemas.dynamic_learning import IntentAnalysisResult
from app.services.personalization_service import PersonalizationService
from app.services.rag_service import retrieve_user_context


def _heuristic_intent_fallback(prompt: str, preferred_modules: list[str]) -> IntentAnalysisResult:
    lower = prompt.lower()
    cleaned_topic = re.sub(
        r"^(explain|teach me|show me|create|build|visualize|generate|how do(?:es)?|what is)\s+",
        "",
        prompt.strip(),
        flags=re.IGNORECASE,
    ).strip(" ?.")
    topic = (cleaned_topic or prompt.strip())[:140]

    wants_3d = any(
        k in lower
        for k in (
            "3d",
            "model",
            "jet engine",
            "heart",
            "molecule",
            "orbit",
            "architecture",
            "anatomy",
        )
    )
    wants_sim = any(
        k in lower
        for k in (
            "visual",
            "simulate",
            "simulation",
            "slider",
            "adjustable",
            "fourier",
            "wave",
            "pendulum",
            "field",
            "frequency",
            "black hole",
        )
    )
    wants_code = any(
        k in lower
        for k in (
            "python",
            "javascript",
            "typescript",
            "rust",
            "decorator",
            "algorithm",
            "code",
            "programming",
            "debug",
            "function",
            "recursion",
        )
    )
    wants_video = any(k in lower for k in ("video", "storyboard", "animation lesson", "explainer"))
    wants_math = any(
        k in lower
        for k in (
            "equation",
            "integral",
            "derivative",
            "fourier",
            "matrix",
            "calculus",
            "eigenvalue",
        )
    )

    if "lab" in preferred_modules or wants_3d:
        intent_type = "build_3d_model"
    elif wants_sim:
        intent_type = "interactive_simulation"
    elif "video" in preferred_modules or wants_video:
        intent_type = "video_lesson"
    elif wants_code:
        intent_type = "coding_practice"
    elif "knowledge" in preferred_modules:
        intent_type = "knowledge_map"
    elif "practice" in preferred_modules:
        intent_type = "assessment"
    else:
        intent_type = "learn_topic"

    subject_area = (
        "Computer Science" if wants_code else ("Mathematics" if wants_math else "Science & Systems")
    )
    tutor_mode = "code_tutor" if wants_code else ("math_tutor" if wants_math else "tutor_me")

    modules = list(dict.fromkeys(["tutor", *preferred_modules]))
    if wants_3d or wants_sim:
        modules.append("lab")
    if wants_video:
        modules.append("video")
    modules.extend(["practice", "knowledge"])
    modules = list(dict.fromkeys(modules))

    return IntentAnalysisResult(
        topic=topic,
        subject_area=subject_area,
        intent_type=intent_type,  # type: ignore[arg-type]
        target_modules=modules,
        recommended_tutor_mode=tutor_mode,
        needs_3d_lab=wants_3d or wants_sim,
        needs_simulation=wants_sim or wants_3d,
        needs_code_sandbox=wants_code,
        needs_math_visual=wants_math or wants_sim,
        needs_knowledge_graph=True,
        needs_practice=True,
        learning_objectives=[
            f"Build mental model and core intuition for {topic}",
            f"Explore key mechanisms, trade-offs, and applied examples of {topic}",
            f"Verify mastery of {topic} through targeted problem solving",
        ],
        key_concepts=[topic, f"{topic} core mechanism", f"{topic} practical applications"],
    )


class IntentUnderstandingService:
    """Understands arbitrary natural-language learning requests via LLM + schema validation."""

    @staticmethod
    async def analyze(
        db: Session,
        user: User,
        *,
        prompt: str,
        preferred_modules: list[str] | None = None,
        level_override: str | None = None,
        provider: str | None = None,
        model: str | None = None,
    ) -> tuple[IntentAnalysisResult, bool, str | None, str | None, str | None]:
        profile = PersonalizationService.get_profile_dict(user, level_override=level_override)
        guidance = PersonalizationService.format_prompt_guidance(profile)
        pref_mods = preferred_modules or []

        system_prompt = (
            "You are the Intent Understanding & Curriculum Architect of LEARNVERSE.\n"
            "Given ANY natural-language learning request, extract structured JSON matching:\n"
            "{\n"
            '  "topic": "concise canonical topic title (3-10 words)",\n'
            '  "subject_area": "broad discipline",\n'
            '  "intent_type": "learn_topic | build_3d_model | interactive_simulation | '
            'video_lesson | coding_practice | assessment | knowledge_map | document_study",\n'
            '  "target_modules": ["tutor", "lab", "practice", "knowledge", "video"],\n'
            '  "recommended_tutor_mode": '
            '"tutor_me|direct_answer|socratic|exam_prep|code_tutor|math_tutor",\n'
            '  "needs_3d_lab": true/false,\n'
            '  "needs_simulation": true/false,\n'
            '  "needs_code_sandbox": true/false,\n'
            '  "needs_math_visual": true/false,\n'
            '  "needs_knowledge_graph": true/false,\n'
            '  "needs_practice": true/false,\n'
            '  "learning_objectives": ["3-5 concrete measurable learning objectives"],\n'
            '  "key_concepts": ["4-7 essential concepts to master"]\n'
            "}"
        )
        user_prompt = (
            f"{guidance}\n"
            f"Requested preferred modules hint: {pref_mods}\n"
            f"User Request: {prompt}\n"
            "Determine accurately whether this benefits from interactive 3D simulation, "
            "executable code sandbox, mathematical visualization, knowledge map, or video lesson."
        )

        parsed, resolved, err = await PersonalizationService.call_structured_llm(
            db,
            user,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema=IntentAnalysisResult,
            provider=provider,
            model=model,
            temperature=0.15,
        )
        if parsed is not None:
            return parsed, True, resolved.provider, resolved.model, None

        fallback = _heuristic_intent_fallback(prompt, pref_mods)
        return fallback, resolved.configured, resolved.provider, resolved.model, err


class ResearchAndRetrievalService:
    """Combines private RAG chunks and SymPy math checks for grounded synthesis."""

    @staticmethod
    def gather_context(
        db: Session,
        user: User,
        *,
        query: str,
        document_ids: list[uuid.UUID] | None = None,
    ) -> dict[str, Any]:
        rag_hits: list[dict[str, Any]] = []
        try:
            rag_res = retrieve_user_context(
                db,
                user_id=user.id,
                query=query,
                document_ids=document_ids,
                top_k=5,
            )
            rag_hits = [
                {
                    "document_id": str(h.document_id),
                    "document_title": h.document_title,
                    "page_number": h.page_number,
                    "section_title": h.section_title,
                    "content": h.content[:700],
                    "score": float(h.score),
                }
                for h in rag_res.chunks
            ]
        except Exception:  # noqa: BLE001
            rag_hits = []

        sympy_notes: str | None = None
        if any(
            k in query.lower()
            for k in (
                "solve",
                "derivative",
                "integral",
                "factor",
                "simplify",
                "limit",
                "=",
                "x^",
                "fourier",
            )
        ):
            sympy_res = run_symbolic_math(query)
            if sympy_res:
                sympy_notes = sympy_res[:1200]

        context_blocks: list[str] = []
        if rag_hits:
            joined = "\n".join(
                f"- [{h['document_title']} p.{h['page_number'] or '?'}]: {h['content']}"
                for h in rag_hits
            )
            context_blocks.append(f"Retrieved User Document Context:\n{joined}")
        if sympy_notes:
            context_blocks.append(f"SymPy Verified Math Reference:\n{sympy_notes}")

        return {
            "rag_hits": rag_hits,
            "sympy_notes": sympy_notes,
            "formatted_context": "\n\n".join(context_blocks),
        }
