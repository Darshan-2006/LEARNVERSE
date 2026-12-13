# LEARNVERSE — Visual Engine, 3D Simulation, Video Synthesis & TTS Reference Research (Prompt 03)

This document synthesizes architectural, implementation, hardware, dependency, and licensing research across the 3D rendering, mathematical animation, programmatic video synthesis, 3D generative asset, TTS narration, and media-processing technologies evaluated for **LEARNVERSE** Prompt 03.

---

## Summary Comparison & Commercial Licensing Matrix

| Technology | Role | License | Commercial Use | GPU Required | Role in LEARNVERSE |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Three.js** | WebGL 3D Scene Graph | MIT | Yes (Unrestricted) | No (WebGL 2 / CPU fallback) | **Adopted** (`three@0.173.0`) |
| **React Three Fiber** | Declarative R3F Renderer | MIT | Yes (Unrestricted) | No (WebGL 2) | **Adopted** (`@react-three/fiber@9.0.4`, React 19) |
| **Drei** | R3F Controls & Helpers | MIT | Yes (Unrestricted) | No (WebGL 2) | **Adopted** (`@react-three/drei@10.0.0`, selective helpers) |
| **Manim CE** | Mathematical Animation | MIT | Yes (Unrestricted) | No (Cairo/OpenGL CPU render) | **Adopted** (`ManimRendererAdapter` via `manim` CE) |
| **Remotion** | React Video Composition | Remotion License (Eligibility-based) | Free for individuals, teams <=3, non-profits; **Paid Company License for 4+ team commercial SaaS** | No (Chromium/Node render) | **Hybrid Adapter** (React timeline composition + eligibility-gated `@remotion/renderer` / permissive Pillow+FFmpeg backend compositor) |
| **Blender** | Procedural 3D & Cycles/EEVEE | GPL-3.0 (binary; scripts/outputs yours) | Yes as external subprocess tool (`blender -b`); output GLB/MP4 owned by creator | Optional (CUDA/OptiX speeds Cycles; EEVEE/Workbench run on CPU) | **Optional External Subprocess Adapter** (`BlenderAssetAdapter`) |
| **Microsoft TRELLIS** | Text/Image-to-3D Mesh | MIT (core; check rasterization submodules) | Generally Yes (subject to submodule licenses) | **Yes (16–24 GB VRAM NVIDIA CUDA)** | **Optional External Worker Contract** (`Generative3DAdapter`) |
| **Tencent Hunyuan3D** | Text/Image-to-3D Mesh | Tencent Hunyuan Community License | **Restricted** (Excludes EU, UK, South Korea; MAU caps) | **Yes (12–24 GB VRAM NVIDIA CUDA)** | **Restricted Reference Only** (Weights not bundled or invoked by default) |
| **FFmpeg** | Muxing, Transcoding, Captions | LGPL-2.1+ / GPL-3.0 (depending on build flags) | Permissive with LGPL build; comply with GPL if using `--enable-gpl` static binary (`libx264`) | No (CPU `libx264`/`aac`; optional NVENC) | **Adopted** (`FFmpegMuxerAdapter` via `imageio-ffmpeg` / `FFMPEG_BIN`) |
| **Kokoro TTS (`hexgrad/kokoro`)** | Open-Weight Neural TTS (82M) | Apache-2.0 (Weights & Code) | Yes (Unrestricted) | No (Runs cleanly on CPU / ONNX) | **Supported Provider Contract** (`KokoroTTSProvider` / `kokoro-onnx` optional) |
| **Piper TTS (`OHF-Voice/piper1-gpl`)** | Fast Offline Neural TTS | MIT / GPL-3.0 (post-archive fork) | Verify GPLv3 boundary for `piper1-gpl` | No (CPU ONNX) | **Optional CLI Subprocess Adapter** (`PiperTTSProvider`) |
| **Coqui TTS (`coqui-ai/TTS`)** | Legacy Research TTS / XTTS | CPML (Non-Commercial for XTTS weights) | **Restricted** (CPML blocks commercial use of top weights) | Optional CUDA | **Rejected** for default commercial pipeline |
| **Edge Neural TTS (`edge-tts`)** | Cloud Neural TTS Fallback | LGPL-3.0 Python wrapper over Edge Read Aloud endpoint | Service terms governed by Microsoft endpoint; great for zero-GPU dev synthesis | No (Network HTTPS call) | **Optional Dev Provider** with explicit voice/network configuration |

---

## 1. Interactive 3D Rendering

### 1.1 Three.js (`mrdoob/three.js`)
1. **Purpose**: WebGL/WebGPU 3D graphics engine managing scene graphs, perspective/orthographic cameras, physically based (`MeshStandardMaterial`, `MeshPhysicalMaterial`) materials, parametric geometries, raycasting, GLTF/GLB loaders, and shader materials.
2. **Relevant architecture**: Retained-mode scene graph (`Scene`, `Group`, `Mesh`, `BufferGeometry`, `Material`) paired with `WebGLRenderer`. Explicitly separates data buffers (`BufferAttribute`) from draw calls and requires manual `.dispose()` lifecycle hygiene.
3. **Worth adopting**: `BufferGeometry` dynamic vertex updates (wave interference, 3D function surfaces, EM vector fields), `Raycaster` / pointer events on meshes, `Vector3`/`Matrix4`/`Quaternion` math, and `InstancedMesh` for multi-particle systems (orbitals, ionic crystal lattices, cellular molecules).
4. **Not worth adopting**: Heavy post-processing bloom/SSAO passes on every educational frame (hurts integrated/laptop GPUs and mobile battery) or forcing WebGPU-only compute shaders.
5. **License**: MIT License — fully commercial-friendly.
6. **Hardware**: Runs on standard integrated GPUs and mobile WebGL 2 contexts; pure software 2D SVG/Canvas fallback covers headless or WebGL-disabled devices.
7. **Compatibility**: Already installed (`three@0.173.0` + `@types/three@0.173.0`).
8. **Target modules**: `frontend/src/engines/simulation/`, `frontend/src/engines/visualization/LabThreeEngine.tsx`.

### 1.2 React Three Fiber (`pmndrs/react-three-fiber`)
1. **Purpose**: Declarative React reconciler over Three.js primitives (`<mesh>`, `<group>`, `useFrame`, `useThree`).
2. **Relevant architecture**: Synchronizes React component lifecycles (mount/unmount/props) with Three.js disposal and runs deterministic per-frame mutations inside `useFrame` without triggering React re-renders on every tick.
3. **Worth adopting**: Declarative scene composition per simulation module, `useFrame` animation loops driven by a deterministic simulation clock, `onClick`/`onPointerOver` object inspection handlers, and `frameloop="always" | "demand"` control when paused.
4. **Not worth adopting**: Heavy global React state updates inside `useFrame` (causes 60fps Virtual DOM churn).
5. **License**: MIT License.
6. **Hardware**: Same as Three.js; `dpr={[1, 1.75]}` adapts cleanly across Retina and low-end displays.
7. **Compatibility**: `@react-three/fiber@9.0.4` explicitly supports React 19 (`react@19.0.0`) already installed in LEARNVERSE.
8. **Target modules**: `frontend/src/engines/visualization/LabThreeEngine.tsx` and scene renderers under `frontend/src/engines/visualization/scenes/`.

### 1.3 Drei (`pmndrs/drei`)
1. **Purpose**: Curated React Three Fiber helpers (`OrbitControls`, `Line`, `Html`, `Text`, `GizmoHelper`, etc.).
2. **Worth adopting**: `OrbitControls` (camera orbit/zoom/pan + reset ref), `Line` (trajectories, bond vectors, coordinate axes, circuit wires, neural edges), and lightweight toggleable `Html` annotations anchored in 3D space.
3. **Not worth adopting**: Large HDR `<Environment>` presets or remote CDN `.hdr`/font fetches (break offline sandboxes and slow initial load). Use self-contained directional/hemisphere/point lighting.
4. **License**: MIT License.
5. **Compatibility**: `@react-three/drei@10.0.0` matches `@react-three/fiber@9` and React 19.
6. **Target modules**: `frontend/src/engines/visualization/LabThreeEngine.tsx` and scene sub-components.

---

## 2. Mathematical & Scientific Animation

### 2.1 Manim Community Edition (`ManimCommunity/manim`)
1. **Purpose**: Programmatic mathematical and scientific animation engine (axes, function plots, tangent secants, LaTeX/MathTex/Text equations, vector arrows, parametric curves, coordinate transforms) — distinct from the original `3b1b/manim` repository.
2. **Relevant architecture**: Scene classes (`Scene`) compose `Mobject` primitives animated via `self.play(...)` into Cairo or OpenGL frames piped to FFmpeg (`-pql` 480p15, `-pqm` 720p30, `-pqh` 1080p60).
3. **Worth adopting**: Data-driven constrained `Scene` templates generated *safely from validated JSON specs* (`VisualSceneSpec`) for equations, calculus derivatives/integrals, linear transformations, orbital plots, and wave graphs — **never executing arbitrary LLM Python code**. Also degrades gracefully to Cairo vector PNG/MP4 keyframes when LaTeX (`pdflatex`/`dvisvgm`) is absent by using Pango (`ManimPango` / `Text` / `MarkupText` without requiring full TeXLive on dev machines).
4. **Not worth adopting**: Blindly calling `exec()` on raw LLM-generated Manim Python strings (severe RCE security risk) or assuming a multi-GB TeXLive distribution is preinstalled.
5. **License**: MIT License (Community Edition) — commercially permissive.
6. **Hardware**: CPU rendering works smoothly for 480p–720p educational clips without GPU.
7. **Compatibility**: `manim` Python package (`0.22.x`) installs on Python 3.12 Windows via `ManimPango` + `pycairo` + `av` + `scipy`.
8. **Target modules**: `backend/app/integrations/media_pipeline.py` (`ManimRendererAdapter`), `backend/app/services/video_pipeline_service.py`.

---

## 3. Programmatic Video Generation

### 3.1 Remotion (`remotion-dev/remotion`)
1. **Purpose**: React frame-by-frame video composition framework (`AbsoluteFill`, `Sequence`, `useCurrentFrame`, `useVideoConfig`, `spring`, `interpolate`) with `@remotion/player` in-browser preview and `@remotion/renderer` headless Chromium MP4 export.
2. **Relevant architecture**: Deterministic pure function `f(frame) -> DOM` rendered across frames `[0, durationInFrames)` into PNG/JPEG streams encoded by FFmpeg.
3. **Worth adopting**: Frame-accurate React educational timeline composition patterns (`OpeningScene`, `ConceptBreakdown`, `EquationFocus`, `DiagramStage`, `RecapScene`, timed caption track overlay, 16:9 / 9:16 / 1:1 aspect presets) and optional `@remotion/renderer` execution when licensed and headless Chrome/Edge is available.
4. **Not worth adopting**: Making a commercial SaaS platform solely dependent on Remotion without verifying team size eligibility, or bundling giant Chromium binaries inside FastAPI's Python `.venv`.
5. **License & Commercial Eligibility (CRITICAL)**:
   - Remotion uses an **eligibility-based license** (NOT MIT/Apache-2.0):
     - **Free License**: Permitted for individuals, evaluations, non-profits, and commercial entities with **at most 3 total team members**.
     - **Company License Required**: Any for-profit organization with **4+ people** using Remotion for automated video generation (`Remotion for Automators`: $0.01/render, $100/month minimum; or `Creators`: $25/seat/month).
   - **LEARNVERSE Engineering Decision**: Implement Remotion-compatible declarative timeline specifications (`RemotionTimelineSpec`) inside `RemotionComposerAdapter`, gate `@remotion/renderer` CLI execution behind `REMOTION_LICENSE_ELIGIBLE=true`, and provide a **zero-restriction Apache/MIT backend compositor** (Matplotlib + Pillow + Manim + FFmpeg) as the default server-side MP4 renderer so commercial deployments of any size remain license-compliant without changing APIs.
6. **Hardware**: CPU + headless Edge/Chrome (if `@remotion/renderer` enabled) or CPU Pillow/Matplotlib/FFmpeg.
7. **Target modules**: `backend/app/integrations/media_pipeline.py` (`RemotionComposerAdapter`), `frontend/src/features/video-studio/`.

---

## 4. 3D Asset Creation & Generative 3D

### 4.1 Blender (`blender/blender`)
1. **Purpose**: Industry-standard 3D creation suite with a Python automation API (`bpy`) supporting procedural mesh generation, PBR materials, EEVEE/Cycles headless rendering, and `.glb` (glTF 2.0) export.
2. **Worth adopting**: Running `blender -b --python <validated_preset_script.py>` via `BlenderAssetAdapter` using a strict allowlist of procedural educational templates (exported to `.glb` for Three.js or rendered to PNG/MP4 plates).
3. **Not worth adopting**: Installing `bpy` directly inside the main FastAPI web worker (huge footprint + GPL-3.0 linking concerns if imported in-process). Running Blender strictly as an external subprocess isolates GPL-3.0 cleanly from FastAPI and makes it optional.
4. **License**: GPL-3.0 for Blender itself; scripts invoking CLI and generated `.glb`/media outputs are not bound by Blender's GPL.
5. **Target modules**: `backend/app/integrations/media_pipeline.py` (`BlenderAssetAdapter`), `backend/app/services/asset_generation_service.py`.

### 4.2 Microsoft TRELLIS (`microsoft/TRELLIS`)
1. **Purpose**: Structured 3D Latents (SLAT) model generating textured 3D meshes, radiance fields, and Gaussian splats from text or reference images.
2. **Worth adopting**: Async job request/validation contract (`text_to_3d`, `image_to_3d`), GLB format/manifold/polygon-budget verification, and storage ingestion into `ThreeDAsset`.
3. **Not worth adopting**: Installing PyTorch + CUDA + TRELLIS weights locally into the API backend (requires 16–24 GB VRAM GPU and multi-GB weights).
4. **License**: Core code & weights are **MIT**, but third-party rasterization/mesh submodules (e.g., `diff-gaussian-rasterization`, `nvdiffrast`) carry separate non-commercial/research clauses — audit submodules carefully before production deployment.
5. **Target modules**: `backend/app/integrations/media_pipeline.py` (`Generative3DAdapter`), `backend/app/services/asset_generation_service.py`.

### 4.3 Tencent Hunyuan3D (`Tencent-Hunyuan/Hunyuan3D-1` / `2`)
1. **Purpose**: High-fidelity image/text-to-3D geometry & PBR texture synthesis.
2. **License & Decision**: Uses the **Tencent Hunyuan Community License**, which imposes geographic exclusions (**EU, UK, South Korea**) and enterprise MAU/scale restrictions (non-OSI). Therefore, Hunyuan3D weights are **not bundled or enabled by default** in LEARNVERSE; only the normalized external HTTP adapter schema is documented for optional compliant deployments.

---

## 5. Audio Narration (TTS) & Media Processing

### 5.1 TTS Engine Evaluation (`Kokoro`, `Piper`, `Coqui TTS`, `edge-tts`)
- **Kokoro (`hexgrad/kokoro`, `Kokoro-82M`)**: **Apache-2.0** code + model weights, 82M parameters, fast CPU execution (`kokoro-onnx`), commercial-safe. Primary recommended self-hosted open-weight provider.
- **Piper (`OHF-Voice/piper1-gpl`)**: Original `rhasspy/piper` repo archived; active community maintenance moved to `OHF-Voice/piper1-gpl` (GPL-3.0 concerns on new fork). Supported via isolated CLI subprocess (`PIPER_BIN`) only if explicitly installed.
- **Coqui TTS (`coqui-ai/TTS`)**: Company shut down; flagship XTTS-v2 weights carry the non-commercial **Coqui Public Model License (CPML)**. **Rejected** for default commercial pipeline.
- **Edge Neural TTS (`edge-tts`)**: Lightweight Python client (`LGPL-3.0`) generating real MP3/WAV + exact word/sentence timing boundaries without local GPU weights when network access to Edge Read Aloud is enabled (`TTS_PROVIDER=edge`).
- **Honest Unavailable Behavior**: When no TTS binary/network provider is available (`TTS_PROVIDER=none` or unreachable), LEARNVERSE reports `narration_available: false` transparently instead of producing silent/fake audio claims.

### 5.2 FFmpeg (`FFmpeg/FFmpeg`)
1. **Purpose**: Authoritative muxing, H.264/AAC encoding (`yuv420p` + `+faststart` web optimization), frame concatenation, audio duration probing (`ffprobe`/demuxer), subtitle stream embedding/burn-in, and bitrate control.
2. **License**: LGPL-2.1+ or GPL-3.0 depending on build configuration (`libx264` builds are GPL; OpenH264/VP9 LGPL builds avoid GPL). Ship configured via `FFMPEG_BIN` or `imageio-ffmpeg` wheel.
3. **Security**: Invoked strictly with `subprocess.run([...], shell=False, timeout=...)` using validated paths — never string-concatenated shell commands.
4. **Target modules**: `backend/app/integrations/media_pipeline.py` (`FFmpegMuxerAdapter`).
