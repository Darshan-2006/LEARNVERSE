<div align="center">

<img src="./docs/samples/learnverse_hero.svg" alt="LEARNVERSE — Multimodal AI Education OS" width="100%" />

# LEARNVERSE

> *"Don't just explain knowledge. Let students experience it."*

A multimodal, interactive AI learning workspace combining stateful multi-mode tutoring, document-grounded RAG, procedural 3D WebGL laboratories, deterministic scientific simulations, and automated educational video synthesis inside one unified full-stack application.

[![Demo Video](https://img.shields.io/badge/Watch_1080p_Demo-MP4-2563EB?style=for-the-badge&logo=youtube&logoColor=white)](https://github.com/Darshan-2006/LEARNVERSE/blob/master/marketing/LEARNVERSE_LinkedIn_Demo_1080p.mp4)
&nbsp;
[![Architecture](https://img.shields.io/badge/Architecture-Overview-0B192B?style=for-the-badge)](./ARCHITECTURE.md)
&nbsp;
[![Project Status](https://img.shields.io/badge/Verification-22_Pytest_%C2%B7_6_Vitest-0F766E?style=for-the-badge)](./PROJECT_STATUS.md)

</div>

---

## Product Demonstration

A native `1920 × 1080` (`30 fps`, `79.80s`) screen-recorded walkthrough with synchronized English voiceover demonstrates the complete LEARNVERSE workflow — Home prompt entry, AI Tutor Q&A, Dynamic Knowledge Space concept maps, the **High-Bypass Turbofan Engine** 3D progression (**Assembled → Cutaway → Exploded `1.0×` → Component Inspector**), and Video Studio documentary playback.

<div align="center">
  <a href="https://github.com/Darshan-2006/LEARNVERSE/blob/master/marketing/LEARNVERSE_LinkedIn_Demo_1080p.mp4">
    <img src="./docs/samples/ui_lab_exploded_inspector.png" alt="LEARNVERSE Interactive 3D Turbofan Laboratory — Click to open 1080p Demo Video" width="96%" />
  </a>
  <p>
    <sub>
      Click the preview above to open <a href="https://github.com/Darshan-2006/LEARNVERSE/blob/master/marketing/LEARNVERSE_LinkedIn_Demo_1080p.mp4"><code>marketing/LEARNVERSE_LinkedIn_Demo_1080p.mp4</code></a>
      &nbsp;|&nbsp; See also <a href="./marketing/VOICEOVER_SCRIPT.md">Voiceover Script</a> &amp; <a href="./marketing/RECORDING_NOTES.md">Recording Notes</a>
    </sub>
  </p>
</div>

---

## Why LEARNVERSE?

Most digital learning platforms separate text explanations from visual intuition and hands-on experimentation. Learners read static paragraphs in one tool, try to picture 3D mechanisms in their head, switch to another tool for code or math, and lack a coherent workspace connecting concepts across formats.

LEARNVERSE addresses this by connecting every learning modality through one shared session context (`LearningSession`):

- **Ask instead of browsing static menus** — describe a phenomenon, mechanism, or topic in plain language.
- **Verify rather than trusting hallucinated math** — route algebraic and calculus queries through SymPy and isolated Python subprocess sandboxes.
- **Inspect 3D assemblies dynamically** — switch between assembled geometry, wireframe/open cutaways, gradual exploded views, and part-level equations.
- **Reuse models across media** — feed the exact 3D asset synthesized in the Interactive Lab directly into Video Studio documentaries.

---

## Core Learning Experiences

| Workspace | Route | Key Implemented Capabilities |
| :--- | :--- | :--- |
| **Dynamic Home Launcher** | `/` | Universal natural-language prompt entry tied to `DynamicLearningExperienceEngine`, intent routing, and quick reopening of saved assets. |
| **AI Tutor & RAG** | `/tutor` | Stateful **LangGraph** routing across 7 pedagogical modes (`Tutor Me`, `Direct Answer`, `Socratic`, `Exam Prep`, `Code Tutor`, `Math Tutor`, `Custom`), SSE streaming with cooperative cancellation, **SymPy** symbolic solver, AST-guarded `python -I` sandbox, and **Qdrant + FastEmbed** document-grounded citations with tenant isolation. |
| **Interactive 3D Lab** | `/lab` | Prompt-driven **Three.js / React Three Fiber** viewport with ACES Filmic studio lighting, procedural CAD/organic/astrophysics builders, custom GLSL accretion shaders, **Cutaway Mode**, coaxial **Exploded View (`0.0× → 1.0×`)**, **Assembly Stage Scrubber**, **Component Inspector**, `trimesh` `.glb` export, and a 2D schematic fallback. |
| **Scientific Simulations** | `/lab` | **15 deterministic educational simulations** across Physics, Astronomy, Chemistry, Mathematics, Biology, and Computer Science backed by backend parameter validation and user-owned saved snapshots. |
| **AI Video Studio** | `/video-studio` | Multi-source generator (Topic, Document RAG, Tutor Chat, **Existing 3D Model**, Knowledge Map, Custom Outline) combining **Headless Edge WebGL** 3D captures, **Manim CE** math animations, **Edge Neural TTS**, synchronized `.vtt`/`.srt` captions, sequential **FFmpeg** muxing, and 4-frame visual QA checks. |
| **Dynamic Practice** | `/practice` | Adaptive question generation across 7 formats (`multiple_choice`, `short_answer`, `long_answer`, `numerical`, `coding`, `debugging`, `case_study`), hint requests, answer diagnostics, and targeted follow-up drills. |
| **Knowledge Space** | `/knowledge` | Interactive expandable SVG concept graphs displaying nodes, prerequisites, governing equations, examples, and direct deep-links into Tutor, 3D Lab, and Practice. |
| **My Library & Settings** | `/library`, `/settings` | Personal archive for documents (`.pdf`, `.docx`, `.pptx`, `.txt`, `.md`, `.csv`, images), lessons, notes (Tiptap), 3D scenes, collections, favorites, personalization depth/style settings, and Fernet-encrypted BYOK API key management. |

---

## Visual Showcase

### Interactive 3D Assembly Progression — High-Bypass Turbofan Engine

Generated 3D scenes maintain hierarchical parent/child assembly positions and deterministic separation vectors (`Detailed CAD/Procedural GLB · 2,208 vertices · 8 parts`):

| Assembled CAD View | Cutaway Mode (Internal Core Exposed) | Exploded View (`1.0×` Axial Separation) |
| :---: | :---: | :---: |
| <img src="./docs/samples/lab_turbofan_assembled.png" alt="Turbofan Assembled 3D View" width="100%" /> | <img src="./docs/samples/lab_turbofan_cutaway.png" alt="Turbofan Cutaway 3D View" width="100%" /> | <img src="./docs/samples/lab_turbofan_exploded.png" alt="Turbofan Exploded 3D View" width="100%" /> |

### Scientific Domains & Automated Documentary Frames

| Anatomical Human Heart (Cutaway) | Kerr Black Hole (GLSL Accretion Disk) | Video Studio Documentary (`Shared 3D Asset`) |
| :---: | :---: | :---: |
| <img src="./docs/samples/lab_human_heart_cutaway.png" alt="Anatomical Human Heart Cutaway" width="100%" /> | <img src="./docs/samples/lab_black_hole.png" alt="Kerr Black Hole Accretion Disk" width="100%" /> | <img src="./docs/samples/ui_video_studio.png" alt="Video Studio Playing Rendered Turbofan Documentary" width="100%" /> |

| Fourier Harmonic 3D Analyzer (`Video QA`) | Manim CE Equation Animation (`Video QA`) | Dynamic Knowledge Space (`Black Holes`) |
| :---: | :---: | :---: |
| <img src="./docs/samples/fourier_qa_frame_2.png" alt="Fourier 3D Wave and Harmonic Spectrum" width="100%" /> | <img src="./docs/samples/fourier_qa_frame_3.png" alt="Fourier Harmonic Bridge Frame" width="100%" /> | <img src="./docs/samples/ui_knowledge_space.png" alt="Interactive Black Holes Concept Map" width="100%" /> |

---

## Technical Architecture

```mermaid
flowchart LR
    UI["React 19 + TypeScript SPA (R3F WebGL · KaTeX · Tiptap · Zustand)"] -->|HTTP / SSE| API["FastAPI v1 Routers (JWT Auth · Rate Limit · Request ID)"]
    API --> ORCH["DynamicLearningExperienceEngine & LearningContextService"]
    API --> TUTOR["LangGraph Tutor Engine (7 Modes · SymPy · Python Sandbox)"]
    API --> RAG["Document & RAG Pipeline (PyPDF · RapidOCR · FastEmbed · Qdrant)"]
    API --> LAB["3D Scene & Simulation Engine (SimulationEngine · Trimesh GLB)"]
    API --> VIDEO["Video Pipeline (Headless WebGL · Manim CE · Edge TTS · FFmpeg · QA)"]
    ORCH --> DB["SQLAlchemy 2.0 + Alembic (PostgreSQL / SQLite WAL)"]
    VIDEO --> STORAGE["ObjectStorage (Local Disk / S3-Compatible)"]
```

- **Shared Context & Asset Reuse**: `DynamicSceneGenerationService` synthesizes multi-mesh `.glb` geometry via `trimesh`, registers persistent `ThreeDAsset` records (`asset_id`, `glb_storage_key`), and exposes `GET /api/v1/lab/dynamic/{scene_id}/glb`. Video Studio accepts `source_scene_id` / `source_asset_id` so documentaries animate the exact 3D component hierarchy inside headless Edge WebGL rather than generic placeholders.
- **Security & Isolation**: Passwords are hashed with `bcrypt`, JWT access/refresh tokens support rotation and revocation, user-provided API keys are encrypted at rest with Fernet (`UserProviderCredential`), retrieved RAG excerpts are wrapped in `<retrieved_document_excerpts untrusted="true">` XML boundaries filtered strictly by `user_id`, and Python code snippets execute inside AST-filtered `python -I` subprocesses.

---

## Technology Stack

| Layer | Technologies Used |
| :--- | :--- |
| **Frontend** | `React 19`, `TypeScript`, `Vite 7`, `Tailwind CSS v4`, `Radix UI`, `Framer Motion`, `GSAP`, `Three.js`, `@react-three/fiber`, `@react-three/drei`, `Zustand`, `TanStack Query`, `React Router v7`, `KaTeX`, `MathLive`, `Tiptap`, `Lucide` |
| **Backend & Data** | `Python 3.12`, `FastAPI`, `Pydantic v2`, `SQLAlchemy 2.0`, `Alembic` (5 migrations to `a73731060954`), `PostgreSQL` (`psycopg`), `SQLite` WAL fallback, `Redis`, `Celery`, `bcrypt`, `PyJWT`, `cryptography` (Fernet), `nh3` |
| **AI, Math & RAG** | `LangGraph`, `LiteLLM` (`Gemini`, `OpenAI`, `Anthropic`, `DeepSeek`, `Qwen DashScope`, `OpenAI-Compatible`, `Ollama`), `Langfuse` (optional), `SymPy`, `Qdrant`, `FastEmbed` (`BAAI/bge-small-en-v1.5`), `pypdf`, `pdfplumber`, `python-docx`, `python-pptx`, `rapidocr-onnxruntime` |
| **3D, Video & QA** | `trimesh`, `pygltflib`, `Manim CE 0.22.1`, `Matplotlib`, `Pillow`, `edge-tts`, `imageio-ffmpeg` (`FFmpeg 9`), `Playwright`, `Pytest`, `Ruff`, `Vitest`, `ESLint` |

---

## Getting Started

### Prerequisites

- **Python** `3.12+`
- **Node.js** `20+` (verified on `Node 26` / `npm 11`)
- **Optional**: Docker (`PostgreSQL 16` + `Redis 7` via `docker-compose.yml`); local SQLite WAL runs automatically when `DATABASE_URL` uses the default `sqlite:///./learnverse.db` configuration.

### 1. Environment Configuration

Copy the environment template if you want to customize settings or supply LLM provider keys:

```powershell
copy .env.example backend\.env
```

> **Local vs. Cloud Credentials**: Authentication, SQLite/PostgreSQL persistence, document upload/chunking, deterministic 15-scene simulations, SymPy symbolic math, Python sandbox execution, `.glb` mesh generation, Manim CE rendering, and FFmpeg compositing all work locally without cloud keys. Dynamic LLM tutoring, AI-directed storyboards, and fresh AI-authored quizzes/3D specs require either environment keys (such as `GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `OLLAMA_BASE_URL`) or a per-user encrypted credential saved in **Settings**.

### 2. Backend Setup (Windows PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 3. Frontend Setup & Unified Root Launcher

```powershell
cd frontend
npm install
cd ..
npm run dev
```

*(For bash/macOS/Linux, activate with `source backend/.venv/bin/activate` before running `alembic upgrade head` or `npm run dev`.)*

Once running:

- **Frontend App**: `http://127.0.0.1:5173`
- **Backend API**: `http://127.0.0.1:8000/api/v1`
- **OpenAPI / Swagger UI**: `http://127.0.0.1:8000/docs`
- **Health Check**: `http://127.0.0.1:8000/api/v1/health`

Or launch the full container stack (PostgreSQL + Redis + Celery + Backend + Frontend):

```powershell
docker compose up --build
```

---

## Project Structure

```text
LEARNVERSE/
├── backend/
│   ├── app/
│   │   ├── agents/          # LangGraph tutor graph + deterministic SymPy math tool
│   │   ├── api/routes/      # Versioned /api/v1 routers (auth, tutor, lab, lessons, rag, etc.)
│   │   ├── core/            # Config, JWT/bcrypt/Fernet security, exceptions, logging
│   │   ├── engines/         # Deterministic scientific simulation kernels
│   │   ├── integrations/    # LiteLLM, Qdrant/OCR, WebGL/Manim/FFmpeg/3D adapters, storage
│   │   ├── models/ & schemas/
│   │   ├── services/        # Experience orchestrator, 3D scene & GLB builders, video pipeline & QA
│   │   └── workers/         # Celery task definitions & background tracking
│   ├── migrations/          # Alembic database schema revisions
│   ├── scripts/             # Headless Edge Three.js WebGL frame renderer
│   └── tests/               # 5 automated Pytest suites
├── frontend/
│   ├── src/
│   │   ├── app/             # Lazy router, providers, shell layout
│   │   ├── components/      # UI primitives, KaTeX, MathLive, Tiptap, CodeSandboxRunner
│   │   ├── engines/         # DynamicProceduralScene, LabThreeEngine, simulation catalog
│   │   ├── features/        # 8 interactive modules + Auth
│   │   └── services/ & stores/
│   └── tests/               # Vitest unit tests + Playwright E2E spec
├── docs/samples/            # Verified 3D renders, video QA frames, UI screenshots & hero SVG
└── marketing/               # 1080p MP4 demo video, voiceover script, notes & caption
```

---

## Testing and Verification

Verified local suite results (most recent execution after final code & demo updates):

| Check | Command | Verified Result |
| :--- | :--- | :--- |
| **Backend Linter** | `ruff check .` | Passed (`All checks passed!`) |
| **Schema Sync** | `alembic check` | Passed (`No new upgrade operations detected.`) |
| **Backend Tests** | `pytest -v` | **`22 passed, 0 failed`** (`test_api.py`, `test_dynamic_ecosystem.py`, `test_prompt02_ai_rag.py`, `test_prompt03_visual_studio.py`, `test_visual_overhaul.py`) |
| **Frontend Types** | `npm run typecheck` | Passed (`tsc -b --noEmit`, `0` errors) |
| **Frontend Lint** | `npm run lint` | Passed (`eslint .`, `0` errors) |
| **Frontend Unit Tests** | `npm run test` | **`6 passed`** (`frontend/tests/app.test.tsx`) |
| **Production Build** | `npm run build` | Passed (`tsc -b && vite build`) |
| **Video & Visual QA** | FFmpeg decode + `volumedetect` | Verified `LEARNVERSE_LinkedIn_Demo_1080p.mp4` (`1920 × 1080`, `30 fps`, `79.80s`, `0` decode errors, `-20.7 dB` mean loudness) + 10 inspected frames |

> **Verification Scope Note**: All automated unit/integration tests and the final demo walkthrough ran against local deterministic engines and previously persisted assets (`High-Bypass Turbofan Engine`, *Black Holes* Tutor/Graph records, and rendered documentaries). Fresh live cloud LLM generations via external APIs were not re-executed in the final closure pass due to exhausted Gemini API quota; live `gemini/gemini-3.5-flash-lite` generation and full Playwright E2E creation were previously executed during earlier development milestones (recorded in [PROJECT_STATUS.md](./PROJECT_STATUS.md)).

---

## Current Status & Known Limitations

- **Implemented**: Unified 8-module React 19 UI, FastAPI v1 backend + Alembic migrations, encrypted BYOK credentials, LangGraph 7-mode tutor with SSE streaming, SymPy math tool, hybrid Qdrant + FastEmbed RAG, AST-sandboxed Python execution, 15 deterministic simulations, procedural 3D PBR/GLB studio with Cutaway + Exploded View + Inspector, headless WebGL + Manim + Edge TTS + FFmpeg video synthesis with 4-frame QA, and Library continuity.
- **External Provider & Hardware Dependencies**:
  - Live LLM completions require configured API keys with active quota (or a local Ollama server).
  - External generative 3D adapters (`Tripo3D`, `Meshy`, remote `TRELLIS` / `Stable Fast 3D`) and optional offline `Blender` CLI rendering are capability-gated behind credentials/binaries not provisioned in local default runs; `trimesh` `.glb` synthesis + Three.js procedural builders handle local 3D generation.
  - Under headless software WebGL (`SwiftShader`), continuous 1080p `recordVideo` is CPU-heavy; standard hardware-accelerated desktop browsers render interactive scenes smoothly.
- **Planned Next**: Full Redis + Celery distributed worker validation against multi-tenant PostgreSQL and remote generative text-to-3D hardware deployments.

---

## Documentation & References

- [ARCHITECTURE.md](./ARCHITECTURE.md) — System topology, database schema, AI/RAG pipelines, and hybrid 3D/video engines.
- [DEVELOPMENT.md](./DEVELOPMENT.md) — Local setup, database migrations, Docker Compose, and test commands.
- [PROJECT_STATUS.md](./PROJECT_STATUS.md) — Complete milestone summary, verified suites, and environment matrix.
- [docs/VISUAL_ENGINE_REFERENCE_RESEARCH.md](./docs/VISUAL_ENGINE_REFERENCE_RESEARCH.md) & [docs/REFERENCE_RESEARCH.md](./docs/REFERENCE_RESEARCH.md) — Open-source architecture and license reviews.

---

<div align="center">

Built by **[Darshan R](https://github.com/Darshan-2006)** — explore the code, run the stack locally, or watch the [1080p walkthrough video](https://github.com/Darshan-2006/LEARNVERSE/blob/master/marketing/LEARNVERSE_LinkedIn_Demo_1080p.mp4). Feedback and ideas are welcome.

</div>
