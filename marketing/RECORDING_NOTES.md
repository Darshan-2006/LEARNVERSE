# LEARNVERSE — LinkedIn Demo Production & Recording Notes

## Export Specification
- **File**: `marketing/LEARNVERSE_LinkedIn_Demo_1080p.mp4`
- **Resolution & Aspect**: `1920 × 1080` (16:9 landscape, native browser capture)
- **Video Stream**: `H.264` (`libx264`, CRF 18, `yuv420p`, constant `30 fps`, `+faststart`)
- **Audio Stream**: `AAC` (`192 kbps`, `48 kHz`, stereo, `loudnorm` normalized to `-16 LUFS`)
- **Duration**: ~80 seconds (`79.8s`)

## Scene Breakdown & Assets Reused
1. **00:00 – 00:07.6 — Opening & Dynamic Home**: Branded LEARNVERSE title slate dissolving into live browser capture of Home (`/`) entering a jet engine learning request (`seg1_home.webm`).
2. **00:07.6 – 00:20.6 — AI Tutor & Knowledge Space**: Live capture of AI Tutor (`/tutor`) showing saved formatted explanations and entering a turbofan follow-up prompt (`seg2_tutor_qa.webm`), transitioning to Dynamic Knowledge Space (`/knowledge`) interactive concept maps (`seg2_clean.webm`).
3. **00:20.6 – 00:50.8 — Interactive 3D Laboratory (Turbofan Jet Engine)**: Native `1920×1080` Playwright WebGL captures (`lab_prompt_frames` + `lab_frames`) demonstrating:
   - Natural-language 3D prompt entry on `/lab`
   - Assembled High-Bypass Turbofan Engine (`Detailed CAD/Procedural GLB · 2,208 verts · 8 interactive parts`) with smooth orbital rotation
   - **Cutaway Mode** revealing internal coaxial fan blades, compressors, combustor, and turbines
   - Gradual **Exploded View (`0.0× → 1.0×`)** separation preserving assembly centerline
   - **Component Inspector** highlights (`Annular Combustion Chamber`, `High-Pressure Turbine (HPT)`) with thermodynamics equations and live telemetry
4. **00:50.8 – 00:69.8 — AI Video Studio & Library**: Live capture of Video Lesson Studio (`/video-studio`) playing the pre-rendered *How a Turbofan Jet Engine Works* documentary MP4 (`Shared 3D Lab Asset Reused · Visual QA Passed`, `76.8s`) with a brief ducked documentary audio excerpt, followed by My Learning Library (`seg4_videostudio.webm`).
5. **00:69.8 – 00:79.8 — Closing**: Restrained LEARNVERSE closing slate (`"Learn beyond boundaries."`).

## Voice Narration
- **Engine**: Local `edge-tts` (`en-US-AndrewNeural`, +2% speech rate, 0 paid API credits used).
- **Pronunciation**: Uses Title-Case `"Learnverse"` in the TTS text input so every spoken brand mention resolves cleanly to two syllables (`LURN-vurs`), while retaining `LEARNVERSE` on screen.
- **Synchronization**: Every narration segment was individually synthesized, measured via `FFmpeg`, delayed (`adelay`) to its exact visual chapter onset, and mixed cleanly with EBU R128 loudness normalization.

## Honest Production Notes
- Due to exhausted external Gemini API credits during final recording, dynamic UI workflows showcase pre-generated persistent database records (`High-Bypass Turbofan Engine` 3D GLB/scene, *Black Holes* AI Tutor thread & concept graph, and *How a Turbofan Jet Engine Works* rendered MP4) rather than executing fresh paid cloud LLM generations.
- Software WebGL (`SwiftShader`) continuous `recordVideo` caused frame stalls at 1080p on `/lab`; therefore the `/lab` interaction sequence was captured via real native `1920×1080` progressive browser frame captures during actual Playwright DOM/mouse/slider events and encoded cleanly at `30 fps`.
