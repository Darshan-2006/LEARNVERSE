# LEARNVERSE — AI Tutor Engine Architecture (Prompt 02)

## 1. LangGraph StateGraph Flow

Implemented in `backend/app/agents/orchestrator.py` (`build_tutor_graph`) and executed by `backend/app/services/tutor_service.py`:

```
START
  │
  ▼
classify_and_route  ──(needs_retrieval)──▶ retrieve_context (Hybrid Qdrant + SQL)
  │                                              │
  ├──(needs_math, no retrieval)──────────────────┼──(needs_math)──▶ run_math_tool (SymPy)
  │                                              │                         │
  └──────────────────────────────────────────────┴─────────────────────────▼
                                                            build_pedagogical_prompt
                                                                           │
                                                                           ▼
                                                                          END
                                                          (streamed via LiteLLM SSE)
```

## 2. Pedagogical Tutor Modes

Every mode alters the system prompt strategy and tool routing inside `MODE_SYSTEM_DIRECTIVES`:

1. **`tutor_me`**: Intuition -> terminology -> mechanism -> worked example -> common misconceptions -> understanding check.
2. **`direct_answer`**: Direct answer first followed by concise structured reasoning.
3. **`socratic`**: Withholds final answer; poses 1–2 guiding discovery questions.
4. **`exam_prep`**: Revision notes, key formulas, common pitfalls, and practice checks (never fabricates institution-specific exam claims).
5. **`code_tutor`**: Line-by-line code analysis, bug identification, and runnable fenced examples (never executes arbitrary user code on the backend).
6. **`math_tutor`**: Rigorous LaTeX steps paired with deterministic SymPy verification.
7. **`custom_instruction`**: Honors learner-supplied pedagogical rules.

## 3. Deterministic Mathematics (SymPy)

`backend/app/agents/math_tool.py` (`run_symbolic_math`) parses derivatives, integrals, equations, factoring, expansion, and simplifications safely using `sympy.parsing.sympy_parser.parse_expr` with a strict allowlist of symbols and functions — never invoking `eval()` or `exec()`.

## 4. Real-Time SSE Streaming & Conversation Management

- **Endpoint**: `POST /api/v1/tutor/conversations/{id}/stream` (`text/event-stream`)
- **Events**:
  - `event: status`: graph path, intent, retrieved chunk count, SymPy status, provider/model
  - `event: token`: incremental token `delta` directly from LiteLLM `acompletion(..., stream=True)`
  - `event: error`: normalized provider/configuration errors (secrets redacted)
  - `event: done`: completion status (`completed`, `cancelled`, `setup_required`, `error`), persisted `message_id`, validated `citations`, and trace metrics
- **Cancellation**: `POST /api/v1/tutor/conversations/{id}/cancel` sets an `asyncio.Event` checked on every token chunk; partial output is saved safely.
- **Bounded Memory**: Only the most recent `MAX_CONVERSATION_CONTEXT_MESSAGES` (default 10) completed turns are loaded into the prompt context.
