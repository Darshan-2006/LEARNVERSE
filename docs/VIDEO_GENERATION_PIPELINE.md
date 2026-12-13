# LEARNVERSE — Video Generation Pipeline (Stages 1–9)

Implemented in `backend/app/services/video_pipeline_service.py` and `backend/app/integrations/media_pipeline.py`.

## 1. Lifecycle Stages

Every video job transitions observables fields on both `Lesson` and `BackgroundJob`:

1. `queued` (`10%`) — Job validated and queued within `MAX_CONCURRENT_RENDERS` concurrency semaphore.
2. `analysing` / `planning` / `storyboarding` (`25%`) — Topic, RAG excerpts, or Tutor context structured into `StoryboardSpec` (Pydantic-validated).
3. `generating_assets` (`35%`) — Declarative Remotion timeline spec built (`build_remotion_timeline_spec`) and scene math/diagram descriptors prepared.
4. `generating_narration` (`50%`) — Optional TTS synthesis (`edge` / `piper` / `kokoro`); actual MP3 durations measured via FFmpeg so scene durations adjust cleanly. When TTS is disabled or offline, `narration_available: false` is recorded honestly without generating fake silence audio.
5. `composing` / `rendering` (`65%–85%`) —
   - Mathematical graph/equation scenes (`manim_graph`, `manim_equation`) render through **SafeManimRenderer** (sandboxed Manim CE `0.22.1` Python template parameterized strictly by JSON — never running LLM-generated code).
   - Motion typography, diagrams, and recap scenes render through **HybridRemotionComposer** (`Matplotlib` Agg + `Pillow` + `FFmpeg`), falling back cleanly if Manim fails or headless Chromium is excluded under Remotion licensing.
6. `quality_checking` (`92%`) — `SubprocessFFmpegMuxer` stitches scene MP4s, muxes AAC audio + `mov_text` captions (when narration exists), and validates non-zero file size, `video` stream presence, and `duration_seconds > 0.1`.
7. `completed` (`100%`) | `failed` | `cancelled` — Stores MP4, WebVTT, SRT, and optional MP3 inside `ObjectStorage` and registers `LessonAsset` rows.

## 2. Security Boundaries

- **Zero Arbitrary Code Execution**: Neither LLM outputs nor edited storyboards are ever executed as Python, JavaScript, or shell strings. Manim runs a static audited `Scene` template consuming read-only JSON, and FFmpeg invokes explicit argument vectors with `shell=False` and `RENDER_TIMEOUT_SECONDS`.
- **Ownership Isolation**: Every read, edit, render, cancel, and `/media/{asset_type}` download verifies `lesson.user_id == current_user.id`.
