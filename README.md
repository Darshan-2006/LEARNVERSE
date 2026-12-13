# LEARNVERSE

> *"Don't just explain knowledge. Let students experience it."*

**LEARNVERSE** is an interactive, multimodal AI Education OS uniting conversational tutoring, document-grounded RAG, interactive procedural 3D laboratories, scientific simulations, automated educational video synthesis, adaptive practice, and expandable concept knowledge maps in a single unified workspace.

## Core Capabilities

- **Dynamic AI Learning Workspace (`/`)**: Natural-language learning launcher that coordinates intent understanding, context persistence, and cross-module assets around any requested subject.
- **Stateful AI Tutor Workspace (`/tutor`)**: Multi-provider LiteLLM engine + LangGraph orchestration supporting 7 pedagogical modes (`Tutor Me`, `Direct Answer`, `Socratic`, `Exam Prep`, `Code Tutor`, `Math Tutor`, `Custom`), deterministic SymPy symbolic math verification, inline AST-guarded Python sandbox execution, document-grounded hybrid RAG citations (Qdrant + BGE/FastEmbed), and real-time SSE streaming.
- **Interactive 3D & Simulation Laboratory (`/lab`)**: Dynamic React Three Fiber / Three.js WebGL studio featuring ACES Filmic tone mapping, procedural PBR geometries, custom GLSL astrophysics shaders, **Cutaway Mode**, animated axial **Exploded View (`0.0× → 1.0×`)**, **Assembly Stage Scrubber**, **Component Inspector**, live telemetry equations, downloadable `.glb` archives (`trimesh`), and a 2D SVG map fallback.
- **AI Video Lesson Studio (`/video-studio`)**: Converts topics, documents, Tutor threads, Knowledge Maps, and **existing 3D Lab models (`ThreeDAsset` reuse)** into structured multi-scene educational documentaries via **Headless Edge WebGL 3D rendering**, **Manim CE** animations, **Edge Neural TTS** narration, synchronized WebVTT/SRT captions, sequential **FFmpeg** muxing, and automated 4-frame visual QA.
- **Dynamic Practice (`/practice`) & Knowledge Space (`/knowledge`)**: Multi-format problem generation with hint/diagnosis flows plus interactive expandable SVG concept graphs.
- **My Learning Library (`/library`) & Personalization (`/settings`)**: Unified repository for saved lessons, 3D scenes, documents, Tiptap notes, collections, and Fernet-encrypted BYOK provider credentials.

## Product Demo & Sample Renders

- **1080p Walkthrough Video**: [`marketing/LEARNVERSE_LinkedIn_Demo_1080p.mp4`](marketing/LEARNVERSE_LinkedIn_Demo_1080p.mp4) (`1920×1080`, `30 fps`, ~80s with synced English voiceover — see [`marketing/VOICEOVER_SCRIPT.md`](marketing/VOICEOVER_SCRIPT.md) & [`marketing/RECORDING_NOTES.md`](marketing/RECORDING_NOTES.md))
- **Sample Renders**: [`docs/samples/`](docs/samples/) (Interactive 3D Turbofan assembled/cutaway/exploded views, Anatomical Human Heart, Kerr Black Hole, and Video Studio QA frames)

## Technology Stack

- **Frontend (`frontend/`)**: React 19, TypeScript, Vite 7, Tailwind CSS v4, Radix UI, Framer Motion, Three.js + React Three Fiber + Drei, Zustand, TanStack Query, React Router v7, KaTeX, MathLive, Tiptap.
- **Backend (`backend/`)**: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, PostgreSQL (with automatic local SQLite WAL fallback), Redis + Celery workers, LangGraph, LiteLLM, SymPy, Qdrant, FastEmbed, Trimesh, Manim CE, Edge TTS, FFmpeg (`imageio-ffmpeg`).

## Architecture Overview

- `frontend/src/features/` — Feature-isolated workspaces (`home`, `tutor`, `video-studio`, `laboratory`, `practice`, `library`, `knowledge-space`, `settings`, `auth`)
- `frontend/src/engines/` — Three.js / R3F WebGL scene renderers (`DynamicProceduralScene.tsx`, `LabThreeEngine.tsx`) and deterministic simulation catalog
- `backend/app/api/routes/` — Versioned REST + SSE `/api/v1/*` routes (`auth`, `tutor`, `documents`, `lessons`, `laboratory`, `experience`, `knowledge`, `assessments`, `library`, `assets`)
- `backend/app/services/` — Dynamic experience orchestrator, RAG, 3D mesh/scene builders (`mesh_builder_service.py`, `dynamic_scene_service.py`), video pipeline & visual QA (`video_pipeline_service.py`, `video_qa_service.py`)
- `backend/app/integrations/` — Multi-provider LLM, document extractors, Manim/Remotion/Blender/WebGL/FFmpeg media adapters, and local/S3 storage abstractions

## Local Setup & Startup

1. **Environment variables** (optional for local SQLite development; add `GEMINI_API_KEY` or other provider keys in `backend/.env` for live cloud LLM generation):
   ```bash
   cp .env.example backend/.env
   ```
2. **Install backend & frontend dependencies** (see [DEVELOPMENT.md](DEVELOPMENT.md) for Python `.venv` and Playwright setup):
   ```bash
   # Backend
   cd backend && python -m venv .venv && .\.venv\Scripts\python -m pip install -r requirements.txt
   .\.venv\Scripts\alembic upgrade head

   # Frontend
   cd ../frontend && npm install
   ```
3. **Run unified dev environment** (from repo root):
   ```bash
   npm run dev
   ```
   - **Frontend**: `http://127.0.0.1:5173`
   - **Backend API**: `http://127.0.0.1:8000/api/v1`
   - **OpenAPI Docs**: `http://127.0.0.1:8000/docs`
   - **Health Check**: `http://127.0.0.1:8000/api/v1/health`

## Documentation

- [DEVELOPMENT.md](DEVELOPMENT.md) — Dependency setup, Alembic migrations, test commands, and production builds.
- [ARCHITECTURE.md](ARCHITECTURE.md) — End-to-end topology, database schema, AI/RAG, 3D WebGL/GLB, and video rendering pipelines.
- [PROJECT_STATUS.md](PROJECT_STATUS.md) — Implemented features, latest verification results, and environment notes.
