# LEARNVERSE Database & Cross-Module Persistence Architecture

Migration head: `60ebd764974a_dynamic_learning_ecosystem` (`alembic upgrade head`).

## New Dynamic Tables

1. **`learning_sessions` (`LearningSession`)**
   - Stores `root_prompt`, `topic`, `subject_area`, `intent_type`, `learner_level`, `explanation_style`, `objectives_json`, `key_concepts_json`, and `shared_context_json`.
   - Links module outputs via `active_conversation_id`, `active_scene_id`, `active_lesson_id`, `active_quiz_id`, and `active_graph_id`.
2. **`dynamic_lab_experiences` (`DynamicLabExperience`)**
   - Stores per-user generated procedural 3D specs (`scene_spec_json`), parametric math/simulation specs (`simulation_spec_json`), educational breakdowns (`explanations_json`), and saved UI slider state (`saved_params_json`).
3. **`dynamic_knowledge_graphs` (`DynamicKnowledgeGraph`)**
   - Stores per-user interactive concept maps (`nodes_json`, `edges_json`) supporting node expansion and cross-module jump routes.

## Additive Extensions to Existing Tables

- `user_preferences`: `learning_level`, `explanation_style`, `learning_goals`, `subject_interests`, `content_preferences`.
- `saved_items`: `session_id`, `topic_label`, `reopen_route`, `is_favorite`.
- `quizzes`: `session_id`, `topic_label`, `is_dynamic`.
- `questions`: `hint_text`, `starter_code`, `concept_tag`, `difficulty`, `expected_concepts`.
- `quiz_attempts`: `weak_concepts_json`, `feedback_summary`.
- `conversations` and `lessons`: `session_id`.

## Security & Isolation Guarantees

- All user-owned tables enforce `user_id` ownership checks at the service/route layer (`403` / `404`).
- Simulation formula evaluation (`safe_eval_math_expression`) walks Python `ast` nodes with an explicit arithmetic/math allowlist instead of `eval()`.
- Educational Python execution (`execute_python_sandbox`) runs in `python -I` subprocesses (`shell=False`, 4.0s timeout) guarded by AST blocking of dangerous modules (`os`, `sys`, `subprocess`, `socket`, `pathlib`, `shutil`, `ctypes`, `importlib`) and reflective attributes (`__subclasses__`, `__globals__`, etc.).
