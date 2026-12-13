# LEARNVERSE — AI Video Studio Guide

## 1. Creation Workflows

1. **Topic to Video**: Enter a title, visual goal prompt, and optional guiding question.
2. **Document to Video (RAG Grounded)**: Select any uploaded and indexed document from **My Library**; the pipeline retrieves grounded excerpts via Hybrid RAG and stores verified source citations inside the lesson storyboard.
3. **Tutor Conversation to Video**: Select an existing **AI Tutor** thread to turn its explanation into a structured storyboard.
4. **Custom Lesson**: Choose aspect ratio (`16:9` landscape, `9:16` portrait, `1:1` square), difficulty (`foundation`, `intermediate`, `advanced`), duration, language, and voice narration toggle.

## 2. Interactive Storyboard & Rendering

- After creating a blueprint (`POST /api/v1/lessons`), each scene appears in the **Interactive Storyboard Editor** (`VideoStudioPage.tsx`).
- Learners can edit scene narration text, adjust scene duration (`3–60s`), reorder scenes (`Move up` / `Move down`), save changes (`PUT /api/v1/lessons/{id}/storyboard`), or regenerate an individual scene (`POST /api/v1/lessons/{id}/scenes/{scene_id}/regenerate`).
- Clicking **Render MP4 Video** (`POST /api/v1/lessons/{id}/render`) launches real rendering across Manim CE, Matplotlib/Pillow, TTS (when configured), and FFmpeg.
- Completed lessons render inside an HTML5 `<video controls>` player with toggleable synchronized WebVTT captions (`<track kind="subtitles">`), transcript viewer, and authenticated **Download MP4** / **VTT** export.

## 3. Generating a Sample Video via API

```powershell
# 1. Register / authenticate to obtain $TOKEN
# 2. Create storyboard
POST /api/v1/lessons
{
  "title": "Derivatives & Tangent Geometry",
  "topic_prompt": "Show how secant slopes approach the instantaneous tangent derivative",
  "aspect_ratio": "16:9",
  "narration_enabled": true
}
# 3. Trigger rendering & poll status -> download MP4
POST /api/v1/lessons/{lesson_id}/render?sync=true
GET  /api/v1/lessons/{lesson_id}/media/video_mp4?download=true
```
