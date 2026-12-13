# LEARNVERSE — Rendering, FFmpeg, Manim, Remotion & TTS Setup

## 1. Installed & Optional Binaries

| Component | Package / Binary | Required? | Purpose & Notes |
| :--- | :--- | :--- | :--- |
| **FFmpeg** | `imageio-ffmpeg` wheel (or system `ffmpeg` via `FFMPEG_BIN`) | **Required for Video Export** | Provides static H.264/AAC binary cleanly on Windows/Linux without manual PATH setup. |
| **Manim CE** | `manim` Python package (`0.22.1`) | Included in `requirements.txt` | Renders animated mathematical scenes (`Text`/`Axes`/`FunctionGraph`) without requiring full TeXLive. |
| **Matplotlib + Pillow** | `matplotlib`, `pillow` | Included in `requirements.txt` | Renders deterministic scientific charts and motion graphics plates. |
| **Remotion** | `@remotion/renderer` + Chromium/Edge | Optional / License-gated | Default `REMOTION_LICENSE_ELIGIBLE=false` uses permissive Python/FFmpeg compositor to respect Remotion's 4+ team Commercial License terms. Set `true` only if eligible or licensed. |
| **TTS (`edge-tts` / `piper` / `kokoro`)** | `TTS_PROVIDER` (`edge`, `kokoro`, `piper`, `none`) | Optional | `edge` requires outbound HTTPS access; `kokoro` requires local/remote `KOKORO_ENDPOINT_URL` (`Kokoro-82M`, Apache-2.0); `none` outputs visual + WebVTT caption MP4 cleanly. |
| **Blender** | `BLENDER_BIN` | Optional CLI | Headless `.glb`/cycles subprocess export when installed. |

## 2. Worker & Resource Controls

- Configure `MAX_CONCURRENT_RENDERS=2` and `RENDER_TIMEOUT_SECONDS=180` in `backend/.env` to protect CPU/memory on multi-user hosts.
- When running PostgreSQL + Redis in multi-container deployments (`docker-compose.yml`), launch a dedicated Celery worker (`celery -A app.workers.celery_app worker --loglevel=info`) with `CELERY_TASK_ALWAYS_EAGER=false`.
- All temporary rendering directories (`tempfile.TemporaryDirectory`) are automatically purged after completion or error.
