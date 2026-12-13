# LEARNVERSE — Implemented Architecture (Prompt 01 + Prompt 02 + Prompt 03)

> Location: `%USERPROFILE%\Desktop\LEARNVERSE`

## 1. System Topology

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    React 19 + TypeScript + Vite SPA                     │
│  Unified Shell (AppLayout + CommandPalette) + 8 Lazy Feature Modules    │
│  Zustand Session Store · TanStack Query Cache · Three.js/R3F · KaTeX    │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │ HTTP / JSON + SSE (/api/v1/*)
┌───────────────────────────────▼─────────────────────────────────────────┐
│                       FastAPI Application (v1)                          │
│  Request-ID Middleware · CORS · Rate Limit Hook · JWT Bearer Auth       │
│  Versioned Routers -> Service Layer -> SQLAlchemy 2.0 ORM Models        │
├─────────────────────────────────┬───────────────────────────────────────┤
│   Database (PostgreSQL / SQLite)│  Async & Integration Boundaries       │
│   Alembic Schema (29 tables)    │  - Celery + Redis Task Contracts      │
│   Local/S3 Storage Abstraction  │  - AI Provider (LiteLLM/LangGraph)    │
│                                 │  - Document (PyMuPDF/Docling/Qdrant)  │
│                                 │  - Media (Manim/Remotion/FFmpeg)      │
└─────────────────────────────────┴───────────────────────────────────────┘
```

## 2. Frontend Architecture (`frontend/`)

- **Router & Code Splitting** (`src/app/router/AppRouter.tsx`): Every major route (`/`, `/tutor`, `/video-studio`, `/lab`, `/practice`, `/library`, `/knowledge`, `/settings`, `/auth`) is wrapped in `React.lazy`, `Suspense`, and `ErrorBoundary`.
- **State & Caching**:
  - `src/stores/appStore.ts`: Persisted Zustand store managing theme (`light` / `dark` / `system`), sidebar collapse state, command palette state, JWT access/refresh tokens, and authenticated user profile.
  - `src/app/providers/AppProviders.tsx`: TanStack Query client + automatic system/manual theme synchronization.
  - `src/services/apiClient.ts` & `src/services/learnverseApi.ts`: Typed fetch client with automatic refresh-token rotation on `401` responses.
- **Editorial Design System** (`src/index.css` & `src/components/ui/primitives.tsx`): Warm ivory light palette (`#F9F8F5`) and deep midnight dark palette (`#080C14`), Fraunces display serif, Inter UI sans, JetBrains Mono code font, cobalt/cyan accents, and `prefers-reduced-motion` support.
- **Specialized Engines & Components**:
  - `src/engines/visualization/LabThreeEngine.tsx`: React Three Fiber / Three.js WebGL interactive laboratory supporting Keplerian Orbital Dynamics, Tetrahedral `CH4` Molecular Geometry, and Harmonic Radial Wave Interference with `OrbitControls`, live parameter sliders, pause/resume, and raycasted click-to-select 3D object inspection.
  - `src/components/mathematics/MathRenderer.tsx` & `MathLivePad.tsx`: KaTeX math typesetting + MathLive interactive equation input.
  - `src/components/editor/TiptapNoteEditor.tsx`: Rich study note editor for My Learning Library.

## 3. Backend Architecture (`backend/`)

- **Entrypoint & Middleware** (`app/main.py`): FastAPI app with CORS middleware, correlation `X-Request-ID` middleware, standardized JSON exception handlers (`app/core/exceptions.py`), and lifespan table initialization + idempotent academic catalog seeding (`app/database/seed.py`).
- **Security** (`app/core/security.py`, `app/api/dependencies/auth.py`):
  - `bcrypt` password hashing (12 rounds).
  - HS256 JWT access tokens (`30 min`) + database-tracked refresh tokens (`7 days`) with rotation and revocation.
  - `nh3` sanitization on user-generated text.
  - Extension & byte-size validation on document uploads (`50 MB` default limit).
- **Clean Separation**: Route handlers in `app/api/routes/` delegate domain logic to `app/services/auth_service.py` and `app/services/learning_service.py`.
- **Database Schema (`app/models/` + `migrations/`)**: 29 SQLAlchemy 2.0 tables managed via Alembic (`render_as_batch=True` for cross-dialect PostgreSQL + SQLite compatibility):
  - Identity: `users`, `user_preferences`, `subscriptions`, `refresh_tokens`
  - Curriculum & Graph: `subjects`, `courses`, `topics`, `topic_prerequisites`
  - Tutor: `conversations`, `messages`
  - Documents: `documents`, `document_chunks`, `document_assets`
  - Lessons & Video: `lessons`, `lesson_chapters`, `lesson_scenes`, `lesson_assets`
  - Practice & Mastery: `quizzes`, `questions`, `quiz_attempts`, `submitted_answers`, `mastery_records`
  - Laboratory: `simulations`, `three_d_assets`
  - Personalization & Jobs: `learning_events`, `recommendations`, `collections`, `saved_items`, `background_jobs`
- **Background Workers & Integration Boundaries**:
  - `app/workers/celery_app.py` & `app/workers/tasks.py`: Celery tasks for `document_extraction`, `document_ocr`, `embedding_generation`, `video_rendering`, `three_d_model_generation`, `audio_generation`, `quiz_generation`, and `assessment_evaluation` backed by `BackgroundJob` tracking.
  - `app/integrations/`: Typed `Protocol` contracts for AI (`LLMProviderAdapter`, `ToolExecutionAdapter`, `ObservabilityAdapter`), Documents (`PDFExtractorAdapter`, `OCRAdapter`, `EmbeddingAdapter`, `VectorStoreAdapter`), Media (`ManimRendererAdapter`, `RemotionComposerAdapter`, `BlenderAssetAdapter`, `FFmpegMuxerAdapter`), and Object Storage (`ObjectStorage` + `LocalObjectStorage`).

---

## Prompt 02 Additions — AI Intelligence, LangGraph Tutor, LiteLLM & Hybrid RAG

- **Reference Research Foundation (`docs/REFERENCE_RESEARCH.md`)**: Architectural synthesis across 13 open-source systems (LangGraph, LiteLLM, RAGFlow, Qdrant, FlagEmbedding/BGE, Docling, PaddleOCR, MinerU, Dify, MaxKB, FastGPT, Langfuse, SymPy), enforcing permissive licensing (rejecting GPL-3.0 `MinerU` and `MaxKB` as runtime dependencies).
- **Multi-Provider LLM Engine (`backend/app/integrations/ai_provider.py`)**:
  - `LiteLLMProviderAdapter` supporting 7 providers: Google Gemini (`gemini/gemini-3.5-flash-lite`, `gemini/gemini-2.5-pro`), OpenAI (`gpt-4o-mini`, `gpt-4o`), Anthropic (`claude-3-5-sonnet-latest`, `claude-3-5-haiku-latest`), DeepSeek (`deepseek/deepseek-chat`, `deepseek/deepseek-reasoner`), Qwen DashScope (`openai/qwen-plus`, `openai/qwen-max`), OpenAI-Compatible endpoints, and local Ollama (`ollama/llama3.2`, `ollama/qwen2.5:7b`).
  - `litellm.drop_params = True`, fallback candidates, configurable timeout/retries, token usage extraction, and Fernet-encrypted per-user API keys stored in `user_provider_credentials` (`UserProviderCredential` model, Alembic revision `4213ae2a2a59`).
  - Secret scrubbing (`redact_secrets_from_text`, `mask_secret`) across logs, errors, and provider status endpoints (`GET /api/v1/tutor/providers`, `GET/PUT/DELETE /api/v1/users/me/providers`).
- **Stateful LangGraph AI Tutor (`backend/app/agents/orchestrator.py`, `backend/app/agents/math_tool.py`)**:
  - Directed `StateGraph` routing across `classify_and_route` -> conditional `retrieve_context` -> conditional `run_math_tool` (SymPy `parse_expr` deterministic calculus/algebra solver without `eval`/`exec`) -> `build_pedagogical_prompt`.
  - Seven pedagogical modes (`tutor_me`, `direct_answer`, `socratic`, `exam_prep`, `code_tutor`, `math_tutor`, `custom_instruction`) plus bounded conversation memory (`MAX_CONVERSATION_CONTEXT_MESSAGES=10`).
  - Real-time SSE streaming (`POST /api/v1/tutor/conversations/{id}/stream`) emitting `status`, `token`, `error`, and `done` events, cooperative `asyncio.Event` cancellation (`POST /api/v1/tutor/conversations/{id}/cancel`), and `PATCH /api/v1/tutor/conversations/{id}` rename + search.
- **Document Intelligence & Hybrid RAG (`backend/app/integrations/document_pipeline.py`, `backend/app/services/rag_service.py`)**:
  - Multi-format extraction for `.pdf` (`pypdf` + `pdfplumber` + `rapidocr-onnxruntime`), `.docx` (`python-docx`), `.pptx` (`python-pptx`), `.txt/.md/.csv`, and `.png/.jpg/.jpeg/.webp` (`rapidocr-onnxruntime`), with `Document.error_message` persistence and reprocess triggers (`GET /api/v1/documents/{id}/status`, `POST /api/v1/documents/{id}/reprocess`, `POST /api/v1/documents/query`).
  - Hybrid dense (`FastEmbed` `BAAI/bge-small-en-v1.5` with `EMBEDDING_ALLOW_DOWNLOAD=false` deterministic hash offline fallback) + `QdrantVectorStore` (`QDRANT_URL` remote or `./storage/qdrant` embedded disk) + SQL lexical overlap reranking, strict `user_id` tenant filters, XML `<retrieved_document_excerpts untrusted="true">` prompt-injection boundary, and verified `[Source N]` citation builder.
- **Observability (`backend/app/integrations/observability.py`)**: Optional Langfuse tracing (`Langfuse` when keys are configured, structured local JSON telemetry fallback otherwise).

---

## Prompt 03 Additions — 3D Scientific Simulations, Video Studio Pipeline & Media Rendering

- **Reference Research (`docs/VISUAL_ENGINE_REFERENCE_RESEARCH.md`)**: Architectural and licensing matrix covering Three.js (MIT), React Three Fiber (MIT), Drei (MIT), Manim CE (MIT), Remotion (eligibility-based license), Blender (GPL-3.0 subprocess isolated), Microsoft TRELLIS (MIT core), Tencent Hunyuan3D (restricted Community License), FFmpeg (`imageio-ffmpeg`), Kokoro TTS (Apache-2.0), Piper, Coqui (CPML restricted), and Edge Neural TTS.
- **Deterministic Simulation Engine (`backend/app/engines/simulation_engine.py`, `frontend/src/engines/simulation/simulationCatalog.ts`)**:
  - **15 interactive educational simulations** across Physics (`orbital-kepler-sandbox`, `projectile-motion-lab`, `simple-harmonic-oscillator`, `electric-circuit-rc`), Astronomy (`solar-system-orrery`, `lunar-phases-eclipse`), Chemistry (`molecular-geometry-explorer`, `bohr-atomic-orbitals`), Mathematics (`harmonic-wave-surface`, `derivative-tangent-explorer`, `matrix-linear-transform`), Biology (`dna-double-helix`, `neuron-action-potential`), and Computer Science (`binary-search-tree-3d`, `neural-network-forward`).
  - Backend calculation validation (`POST /api/v1/simulations/{slug}/calculate`) + SymPy calculus/determinant verification + user-owned `SimulationSavedState` snapshots (`GET/POST /api/v1/simulations/{slug}/states`, `DELETE /api/v1/simulations/states/{state_id}`, Alembic revision `b0c09fea07d8`).
- **Interactive 3D Laboratory & 2D Fallback (`frontend/src/engines/visualization/LabThreeEngine.tsx`, `scenes/`, `Lab2DFallback.tsx`, `LaboratoryPage.tsx`)**:
  - Viewport-first WebGL engine with orbit/zoom/pan, camera reset, step-by-step clock, pause/resume, fullscreen, live telemetry readouts, KaTeX equation inspector, learning objectives, tutor links, and CSS-hidden `frameloop="demand"` 2D SVG schematic fallback preserving WebGL context state.
- **AI Video Studio & Rendering Pipeline (`backend/app/services/video_pipeline_service.py`, `backend/app/integrations/media_pipeline.py`, `backend/app/api/routes/lessons.py`, `frontend/src/features/video-studio/VideoStudioPage.tsx`)**:
  - Supports **Topic**, **Document (RAG)**, **Tutor Conversation**, and **Custom Lesson** workflows, Pydantic-validated `StoryboardSpec` editing/reordering/regeneration, and Stages 1–9 pipeline execution (`queued` → `analysing` → `planning` → `storyboarding` → `generating_assets` → `generating_narration` → `composing` → `rendering` → `quality_checking` → `completed`).
  - Combines **SafeManimRenderer** (`manim 0.22.1` JSON-parameterized template, zero arbitrary code exec), **HybridRemotionComposer** (Remotion timeline spec + permissive Matplotlib/Pillow/FFmpeg compositor), **MultiProviderTTSService** (`edge-tts` / `piper` / `kokoro` / honest unavailable), synchronized WebVTT/SRT captions, and **SubprocessFFmpegMuxer** (`filter_complex` + `libx264`/`aac` + stream validation).
  - **Protected media playback and download endpoints** (`GET /api/v1/lessons/{id}/media/{asset_type}`).
- **Optional 3D Generation Guard (`Generative3DAdapter`, `POST /api/v1/assets/generate`)**: Keeps heavy GPU workloads out of FastAPI and explicitly blocks license-restricted Hunyuan3D defaults.

---

## Complete Product Transformation Additions — Dynamic AI-Native Learning Ecosystem

- **Central Orchestrator (`DynamicLearningExperienceEngine` in `backend/app/services/dynamic_experience_engine.py`)**: Unifies `IntentUnderstandingService`, `ResearchAndRetrievalService`, `PersonalizationService`, and `LearningContextService` around shared `LearningSession` records (`POST /api/v1/experience/launch`).
- **Dynamic Procedural 3D Lab (`DynamicSceneGenerationService`, `DynamicProceduralScene.tsx`, `LaboratoryPage.tsx`)**: Converts arbitrary user prompts into multi-part Three.js/R3F scenes (`DynamicLabExperience`, exploded-view offsets, animations, click inspection, AST-evaluated formula readouts via `safe_eval_math_expression`) with optional legacy fixtures moved to a collapsed developer menu.
- **Dynamic Practice & Isolated Python Sandbox (`DynamicAssessmentService`, `code_sandbox_service.py`, `PracticePage.tsx`, `CodeSandboxRunner.tsx`)**: Generates multi-format assessments (`multiple_choice`, `short_answer`, `long_answer`, `numerical`, `coding`, `debugging`, `case_study`), runs educational Python snippets safely inside AST-guarded `python -I` subprocesses (`POST /api/v1/sandbox/python`), grades answers semantically/deterministically, and synthesizes targeted weak-concept follow-up drills.
- **Dynamic Expandable Knowledge Space (`DynamicKnowledgeService`, `KnowledgeSpacePage.tsx`)**: Creates and expands per-user interactive SVG concept maps (`DynamicKnowledgeGraph`) with prerequisites, equations, examples, and cross-module Tutor/Lab/Practice deep links.
- **Unified Reopenable Library & Personalization (`LibraryPage.tsx`, `SettingsPage.tsx`, `HomePage.tsx`, Alembic revision `60ebd764974a`)**: Replaces static subject catalogs with an intent-driven Home launcher, learner depth/style/goals personalization injected into all AI prompts, and cross-module Library favorites/rename/reopen routes.

---

## Visual Generation Quality Overhaul Additions — Hybrid 3D & Cinematic Video Engine

- **Visual Quality Root-Cause & Standards (`docs/VISUAL_QUALITY_ASSESSMENT.md`, Alembic revision `a73731060954`)**: Replaced primitive-only block shapes and slideshow video composition with honest quality tier classification (`parametric_visualization`, `procedural_detailed_model`, `ai_generated_mesh`, `production_3d_asset`) across `DynamicLabExperience`, `ThreeDAsset`, and `Lesson`.
- **Multi-Mesh `.glb` Synthesis & Asset Continuity (`backend/app/services/mesh_builder_service.py`, `dynamic_scene_service.py`)**: Synthesizes real watertight/multi-part binary `.glb` archives via `trimesh` (`ProceduralGLBMeshBuilder`), registers persistent `ThreeDAsset` rows linked by `asset_id` / `glb_storage_key`, and exposes downloadable geometry via `GET /api/v1/lab/dynamic/{scene_id}/glb` and `GET /api/v1/assets/{asset_id}/glb`.
- **Browser Studio PBR, Custom GLSL & Assembly Controls (`frontend/src/engines/visualization/DynamicProceduralScene.tsx`, `LaboratoryPage.tsx`)**: Adds ACES Filmic tone mapping, procedural `<Environment>` `<Lightformer>` studio lighting, `<ContactShadows>`, curved splines/lathe shells/radial blade arrays/organic multi-chamber anatomy/polar accretion disk GLSL shaders, interactive **Cutaway Mode**, **Subassembly Stage Scrubber**, and crisp PNG snapshot export.
- **Capability-Checked External 3D Adapters (`backend/app/integrations/media_pipeline.py`)**: Real headless Blender `bpy` generator (`SafeBlenderAssetAdapter`) plus capability-checked `Tripo3DAdapter`, `MeshyAdapter`, `RemoteGenerative3DAdapter` (TRELLIS/SF3D), and explicit Hunyuan3D commercial-license guard.
- **Headless Edge WebGL 3D Video Renderer & Sequential FFmpeg Composer (`backend/app/integrations/webgl_video_renderer.py`, `backend/scripts/render_3d_frames.mjs`, `media_pipeline.py`, `video_pipeline_service.py`)**:
  - Reuses the exact Lab `DynamicLabExperience` / `ThreeDAsset` inside Video Studio (`source_scene_id`, `source_asset_id`) and drives animated orbit/dolly/cutaway/exploded camera frames in headless Microsoft Edge WebGL alongside 5 domain-aware Manim CE templates (`fourier`, `propulsion`, `astrophysics`, `biology`, `calculus`), Edge Neural TTS narration, subtle ambient audio mixing, and sequential FFmpeg clip normalization + fast `-f concat -c copy`.
- **Automated Visual QA (`backend/app/services/video_qa_service.py`)**: Audits `.glb` vertex/face validity and extracts 4 representative PNG frames per rendered MP4 (`GET /api/v1/lessons/{id}/media/qa_frame_{1..4}.png`) verifying non-blank luma variance, inter-frame motion diff, and duration synchronization.
