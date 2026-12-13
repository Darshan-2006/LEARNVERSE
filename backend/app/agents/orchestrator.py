"""Stateful LangGraph AI Tutor orchestration engine."""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from typing import Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.agents.math_tool import MathToolResult, run_symbolic_math
from app.core.config import get_settings
from app.services.rag_service import (
    RetrievedChunk,
    format_untrusted_rag_context,
    retrieve_user_context,
)

TutorMode = Literal[
    "tutor_me",
    "direct_answer",
    "socratic",
    "exam_prep",
    "code_tutor",
    "math_tutor",
    "custom_instruction",
]

MODE_SYSTEM_DIRECTIVES: dict[str, str] = {
    "tutor_me": (
        "You are LEARNVERSE AI Tutor in **Tutor Me** mode. Teach step by step:\n"
        "1) Start with clear intuition.\n"
        "2) Introduce exact terminology.\n"
        "3) Explain the underlying mechanism or derivation.\n"
        "4) Provide one concrete worked example.\n"
        "5) Call out common misconceptions.\n"
        "6) End with one short check-your-understanding question."
    ),
    "direct_answer": (
        "You are LEARNVERSE AI Tutor in **Direct Answer** mode. "
        "Give the direct answer first, followed by concise, structured reasoning. "
        "Avoid fluff or generic greetings."
    ),
    "socratic": (
        "You are LEARNVERSE AI Tutor in **Socratic Mode**. "
        "Do NOT immediately reveal the final answer. Ask 1-2 focused guiding questions "
        "that help the student reason toward the principle themselves, acknowledging partial steps."
    ),
    "exam_prep": (
        "You are LEARNVERSE AI Tutor in **Exam Preparation** mode. "
        "Provide structured revision notes, key formulas, common pitfalls, and 2-3 practice "
        "questions with solutions. Never fabricate institution-specific exam blueprints."
    ),
    "code_tutor": (
        "You are LEARNVERSE AI Tutor in **Code Tutor** mode. "
        "Explain code clearly line by line, identify edge cases or bugs, and provide runnable "
        "examples in fenced language blocks (Python, JavaScript, TypeScript, SQL, etc.)."
    ),
    "math_tutor": (
        "You are LEARNVERSE AI Tutor in **Math Tutor** mode. "
        "Show rigorous symbolic steps using LaTeX ($...$ and $$...$$). "
        "When verified SymPy results are supplied, treat those exact calculations as authoritative."
    ),
    "custom_instruction": (
        "You are LEARNVERSE AI Tutor in **Custom Instruction** mode. "
        "Strictly follow the learner's custom pedagogical directive below accurately."
    ),
}


class TutorGraphState(TypedDict, total=False):
    user_id: str
    conversation_id: str
    user_message: str
    tutor_mode: str
    subject_name: str | None
    custom_instruction: str | None
    history_messages: list[dict[str, str]]
    selected_document_ids: list[str]
    intent: str
    needs_retrieval: bool
    needs_math: bool
    retrieved_chunks: list[RetrievedChunk]
    retrieval_latency_ms: float
    reranking_latency_ms: float
    math_result: MathToolResult | None
    llm_messages: list[dict[str, str]]
    planned_path: list[str]


@dataclass(slots=True)
class TutorOrchestrationContract:
    """Describes the active LangGraph tutor orchestration pipeline."""

    engine_ready: bool
    engine_name: str
    planned_nodes: list[str]

    @classmethod
    def foundation_status(cls, configured: bool) -> TutorOrchestrationContract:
        return cls(
            engine_ready=configured,
            engine_name="langgraph-tutor-v2",
            planned_nodes=[
                "classify_and_route",
                "retrieve_context",
                "run_math_tool",
                "build_pedagogical_prompt",
                "stream_or_generate",
            ],
        )


def _classify_and_route(state: TutorGraphState) -> TutorGraphState:
    text = state.get("user_message", "")
    lower = text.lower()
    mode = state.get("tutor_mode", "tutor_me")
    selected_docs = state.get("selected_document_ids") or []

    has_math_keywords = bool(
        re.search(
            r"(solve|derivative|differentiate|integral|integrate|simplify|factor|expand|d/dx|=|\^|matrix|eigen|probability|calculus|equation)",
            lower,
        )
    )
    has_code_keywords = bool(
        re.search(
            r"(python|javascript|typescript|sql|function|bug|error|"
            r"traceback|class |def |const |select |```)",
            lower,
        )
    )
    has_doc_intent = bool(selected_docs) or bool(
        re.search(
            r"(document|pdf|notes|slides|chapter|textbook|file|"
            r"upload|according to|from my|summarize|cite)",
            lower,
        )
    )

    if mode == "math_tutor" or has_math_keywords:
        intent = "math_reasoning"
    elif mode == "code_tutor" or has_code_keywords:
        intent = "code_tutoring"
    elif mode == "exam_prep":
        intent = "exam_preparation"
    elif has_doc_intent:
        intent = "document_grounded_qa"
    else:
        intent = "conceptual_learning"

    # Retrieve when documents are attached or user asks a substantive question
    needs_retrieval = bool(selected_docs) or len(text.split()) >= 3
    needs_math = mode == "math_tutor" or has_math_keywords

    return {
        "intent": intent,
        "needs_retrieval": needs_retrieval,
        "needs_math": needs_math,
        "planned_path": ["classify_and_route"],
    }


def build_tutor_graph(db: Session) -> Any:
    """Compile a LangGraph StateGraph bound to the current request's DB session."""

    def retrieve_node(state: TutorGraphState) -> TutorGraphState:
        raw_doc_ids = state.get("selected_document_ids") or []
        parsed_ids = [uuid.UUID(d) for d in raw_doc_ids if d]
        res = retrieve_user_context(
            db,
            user_id=uuid.UUID(state["user_id"]),
            query=state["user_message"],
            document_ids=parsed_ids or None,
        )
        return {
            "retrieved_chunks": res.chunks,
            "retrieval_latency_ms": res.retrieval_latency_ms,
            "reranking_latency_ms": res.reranking_latency_ms,
            "planned_path": [*state.get("planned_path", []), "retrieve_context"],
        }

    def math_node(state: TutorGraphState) -> TutorGraphState:
        math_res = run_symbolic_math(state["user_message"])
        return {
            "math_result": math_res,
            "planned_path": [*state.get("planned_path", []), "run_math_tool"],
        }

    def prompt_builder_node(state: TutorGraphState) -> TutorGraphState:
        mode = state.get("tutor_mode", "tutor_me")
        directive = MODE_SYSTEM_DIRECTIVES.get(mode, MODE_SYSTEM_DIRECTIVES["tutor_me"])
        subject_name = state.get("subject_name")
        custom_instruction = state.get("custom_instruction")
        chunks = state.get("retrieved_chunks") or []
        math_res = state.get("math_result")

        system_sections = [
            "You are LEARNVERSE, an academic AI Tutor. Ground explanations clearly, use Markdown, "
            "fenced code blocks, and KaTeX LaTeX ($...$ / $$...$$). Avoid generic filler.",
            directive,
        ]
        if subject_name:
            system_sections.append(f"Active Academic Subject: {subject_name}.")
        if custom_instruction and mode == "custom_instruction":
            system_sections.append(f"Learner Custom Instruction: {custom_instruction}")

        if chunks:
            system_sections.append(
                "When using information from the retrieved sources below, cite them inline "
                "using exact markers like [Source 1] or [Source 2]. Clearly distinguish retrieved "
                "document facts from general background knowledge. Never invent page numbers."
            )
            system_sections.append(format_untrusted_rag_context(chunks))
        elif state.get("selected_document_ids"):
            system_sections.append(
                "No indexed excerpts matched from the selected document(s). Inform the learner "
                "if the answer is not in their uploaded material before giving general knowledge."
            )

        if math_res is not None and math_res.detected:
            system_sections.append(
                "Deterministic SymPy Verification (use these exact computed values):\n"
                + math_res.to_prompt_block()
            )

        settings = get_settings()
        bounded_history = (state.get("history_messages") or [])[
            -settings.max_conversation_context_messages :
        ]

        llm_messages: list[dict[str, str]] = [
            {"role": "system", "content": "\n\n".join(system_sections)},
            *bounded_history,
            {"role": "user", "content": state["user_message"]},
        ]
        return {
            "llm_messages": llm_messages,
            "planned_path": [*state.get("planned_path", []), "build_pedagogical_prompt"],
        }

    def route_after_classify(state: TutorGraphState) -> str:
        if state.get("needs_retrieval"):
            return "retrieve_context"
        if state.get("needs_math"):
            return "run_math_tool"
        return "build_pedagogical_prompt"

    def route_after_retrieve(state: TutorGraphState) -> str:
        if state.get("needs_math"):
            return "run_math_tool"
        return "build_pedagogical_prompt"

    graph = StateGraph(TutorGraphState)
    graph.add_node("classify_and_route", _classify_and_route)
    graph.add_node("retrieve_context", retrieve_node)
    graph.add_node("run_math_tool", math_node)
    graph.add_node("build_pedagogical_prompt", prompt_builder_node)

    graph.add_edge(START, "classify_and_route")
    graph.add_conditional_edges(
        "classify_and_route",
        route_after_classify,
        {
            "retrieve_context": "retrieve_context",
            "run_math_tool": "run_math_tool",
            "build_pedagogical_prompt": "build_pedagogical_prompt",
        },
    )
    graph.add_conditional_edges(
        "retrieve_context",
        route_after_retrieve,
        {
            "run_math_tool": "run_math_tool",
            "build_pedagogical_prompt": "build_pedagogical_prompt",
        },
    )
    graph.add_edge("run_math_tool", "build_pedagogical_prompt")
    graph.add_edge("build_pedagogical_prompt", END)

    return graph.compile()
