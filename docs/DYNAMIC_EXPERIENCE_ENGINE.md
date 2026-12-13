# LEARNVERSE Dynamic Learning Experience Engine

`DynamicLearningExperienceEngine` (`backend/app/services/dynamic_experience_engine.py`) orchestrates LEARNVERSE as a unified, user-driven AI learning ecosystem instead of a static LMS.

## End-to-End Orchestration Pipeline

1. **User Request**: Any natural-language topic, question, engineering system, biological structure, mathematical curve, programming concept, or uploaded-document goal enters via `POST /api/v1/experience/launch`.
2. **Intent Understanding (`IntentUnderstandingService`)**: Classifies the canonical `topic`, `subject_area`, `intent_type`, recommended `tutor_mode`, module flags (`needs_3d_lab`, `needs_simulation`, `needs_code_sandbox`, `needs_math_visual`, `needs_knowledge_graph`, `needs_practice`), learning objectives, and key concepts.
3. **Research & Retrieval (`ResearchAndRetrievalService`)**: Combines private Qdrant/SQL RAG chunks (`retrieve_user_context`) over user documents and SymPy symbolic math checks when quantitative formulas apply.
4. **Learner Personalization (`PersonalizationService`)**: Injects `learning_level`, `explanation_style`, `learning_goals`, `subject_interests`, and `language` from `user_preferences` into every generation prompt and validates structured JSON outputs against Pydantic schemas with an automated repair retry.
5. **Coordinated Module Synthesis**:
   - **AI Tutor**: Creates or updates a linked `Conversation` + structured teaching response (and extracts runnable Python snippets for the sandbox when `needs_code_sandbox=True`).
   - **Interactive 3D Lab (`DynamicSceneGenerationService`)**: Generates a procedural multi-part `DynamicSceneSpec` + `DynamicSimulationSpec` (`parameters`, `outputs`, AST-evaluated formulas, component descriptions, `exploded_offset`).
   - **Dynamic Practice (`DynamicAssessmentService`)**: Generates multi-format assessments (`multiple_choice`, `short_answer`, `long_answer`, `numerical`, `coding`, `debugging`, `case_study`), progressive hints, grading, and targeted follow-up drills.
   - **Dynamic Knowledge Space (`DynamicKnowledgeService`)**: Generates an expandable concept graph (`DynamicKnowledgeGraph`) with prerequisites, equations, examples, and directional edges.
   - **Video Studio (`create_structured_video_lesson`)**: Optional/on-demand chaptered storyboard + Manim/Remotion/Edge-TTS/FFmpeg MP4 rendering grounded in conversation, document RAG, 3D scene, or knowledge map context.
6. **Shared Persistence & Synchronization (`LearningContextService`)**: Links `Conversation`, `DynamicLabExperience`, `Lesson`, `Quiz`, and `DynamicKnowledgeGraph` under one `LearningSession`, and indexes reopenable `SavedItem` records in My Library.
