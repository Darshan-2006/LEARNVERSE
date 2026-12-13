# LEARNVERSE — 3D Asset Generation & Licensing Architecture

Implemented in `backend/app/integrations/media_pipeline.py` (`SafeBlenderAssetAdapter`, `Generative3DAdapter`) and `backend/app/api/routes/laboratory.py` (`POST /api/v1/assets/generate`).

## 1. Adapter Architecture

LEARNVERSE separates **guaranteed procedural CPU/WebGL 3D scenes** (Three.js + React Three Fiber) from **optional heavy GPU mesh synthesis**:

- **`procedural_threejs`** *(Active Default, MIT, No GPU Required)*: Powers all 15 deterministic educational simulations directly in the browser with 2D SVG fallback.
- **`trellis` (`Microsoft/TRELLIS`, MIT Core)** *(Optional External Worker)*: Configured via `GENERATIVE_3D_PROVIDER=trellis` and `GENERATIVE_3D_ENDPOINT_URL`. Requires an isolated GPU worker host (**16–24 GB VRAM NVIDIA CUDA**). Submodules (`diff-gaussian-rasterization`, `nvdiffrast`) carry distinct license clauses that must be audited prior to commercial mesh serving.
- **`hunyuan3d` (`Tencent-Hunyuan/Hunyuan3D`)** *(License-Restricted Reference)*: Uses the non-OSI Tencent Hunyuan Community License, which **excludes the EU, UK, and South Korea** and imposes MAU caps. Disabled by default (`status: restricted_license`).
- **`blender` (`Blender Headless CLI`, GPL-3.0)** *(Optional Subprocess)*: Invoked strictly out-of-process (`BLENDER_BIN`) so GPL-3.0 isolation is preserved and no `bpy` runtime bloat enters FastAPI's `.venv`.

## 2. Current Host Limitation

On hosts without CUDA GPUs, Blender CLI, or an external worker URL, `POST /api/v1/assets/generate` returns an honest `unavailable_without_gpu_worker` status while the 15 procedural Three.js simulations continue operating normally.
