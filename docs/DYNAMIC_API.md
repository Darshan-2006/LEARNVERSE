# LEARNVERSE Dynamic API Reference

All dynamic endpoints require Bearer JWT authentication (`get_current_user`) and enforce strict per-user ownership (`user_id == current_user.id`).

## Orchestration & Shared Sessions

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/api/v1/experience/launch` | Analyze any prompt, create/update `LearningSession`, synthesize Tutor/Lab/Practice/Graph/Video artifacts, and return `recommended_route`. |
| `GET` | `/api/v1/sessions` | List recent `LearningSession` records for the current user. |
| `GET` | `/api/v1/sessions/{session_id}` | Fetch shared cross-module session state and active module IDs. |
| `PATCH` | `/api/v1/sessions/{session_id}` | Update session level, style, status, or shared context (e.g., notes, weak concepts). |
| `DELETE` | `/api/v1/sessions/{session_id}` | Delete a user learning session. |

## Dynamic 3D Laboratory & Parametric Simulation

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/lab/dynamic` | List the current user's generated `DynamicLabExperience` models. |
| `POST` | `/api/v1/lab/dynamic/generate` | Generate a multi-part procedural WebGL scene + formula spec for any topic. |
| `GET` | `/api/v1/lab/dynamic/{scene_id}` | Inspect scene components, simulation parameters, and explanations. |
| `POST` | `/api/v1/lab/dynamic/{scene_id}/evaluate` | Evaluate AST-validated simulation formulas and return telemetry + live chart series. |
| `PATCH` | `/api/v1/lab/dynamic/{scene_id}/state` | Persist slider values, `exploded_factor`, and `selected_component_id`. |
| `DELETE` | `/api/v1/lab/dynamic/{scene_id}` | Delete a generated 3D experience. |

## Dynamic Practice & Isolated Code Sandbox

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/practice/dynamic` | List the current user's dynamic assessments (`Quiz.is_dynamic=True`). |
| `POST` | `/api/v1/practice/dynamic/generate` | Generate tailored multi-format questions for any topic and learner depth. |
| `POST` | `/api/v1/practice/dynamic/{quiz_id}/questions/{question_id}/hint` | Retrieve a scaffolding hint for a specific question. |
| `POST` | `/api/v1/practice/dynamic/{quiz_id}/submit` | Evaluate MCQ, numerical, coding (via sandbox + AI), and open-ended responses; compute `weak_concepts`. |
| `POST` | `/api/v1/practice/dynamic/{quiz_id}/follow-up` | Generate targeted reinforcement questions focused on `weak_concepts`. |
| `POST` | `/api/v1/sandbox/python` | Run user/lesson Python code inside an isolated AST-checked subprocess with a 4.0s timeout. |

## Dynamic Knowledge Space & Upgraded Library

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/knowledge/dynamic` | List the current user's saved `DynamicKnowledgeGraph` maps. |
| `POST` | `/api/v1/knowledge/dynamic/generate` | Generate an expandable concept graph for any topic. |
| `POST` | `/api/v1/knowledge/dynamic/{graph_id}/expand` | Expand any selected node with 2-3 new child concepts and edges. |
| `DELETE` | `/api/v1/knowledge/dynamic/{graph_id}` | Delete a user knowledge map. |
| `PATCH` | `/api/v1/library/items/{item_id}` | Rename, favorite (`is_favorite`), retag, or reassign collection on saved library assets. |
