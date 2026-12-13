# LEARNVERSE Visual Quality Assessment & Redesign Architecture

## Part 1 Diagnosis: Why Previous Visual Outputs Looked Primitive

Inspecting `dynamic_scene_service.py`, `DynamicProceduralScene.tsx`, `LaboratoryPage.tsx`, `video_pipeline_service.py`, and `media_pipeline.py` revealed seven structural causes:

1. **Primitive-Only 3D Vocabulary**: `dynamic_scene_service.py` restricted all 3D models to 11 basic primitives (`sphere`, `cylinder`, `cone`, `cone_frustum`, `box`, `torus`, `curve_tube`, `parametric_wave`, `particle_ring`, `orbital_ring`, `bar_array`). Complex subjects such as a turbofan engine or human heart were forced into unrefined cylinders, boxes, and spheres instead of airfoil blade cascades, lathe aerodynamic cowlings, involute toothed gears, lofted muscular chambers, or GLSL astrophysics shaders.
2. **Flat Hierarchy & Arbitrary Exploded View**: `SceneComponentSpec` had no `parent_id`, `subassembly`, `separation_direction`, `separation_distance`, or `assembly_order` stage. Toggling exploded view merely multiplied arbitrary `[dx, dy, dz]` offsets without subassembly coherence, cutaway shell slicing, or step-by-step assembly sequencing.
3. **Zero GLB Persistence / Asset Registry**: Generated dynamic scenes lived solely as inline JSON dicts in `DynamicLabExperience` rather than exporting real glTF 2.0 (`.glb`) multi-mesh geometry persisted in `ThreeDAsset` and `ObjectStorage`.
4. **Basic Material & Lighting Setup**: `DynamicProceduralScene.tsx` used a single flat `<ambientLight>` + two directional lights with no studio HDR environment reflections, no `ContactShadows`, no ACES Filmic tone mapping, and no cutaway or domain shaders.
5. **Template 3-Slide Video Pipeline**: `_build_grounded_storyboard()` generated three static slides (`Intuition`, `Mathematical & Structural Mechanics`, `Synthesis`) for every topic regardless of structure, without camera shot direction, hooks, cutaways, or assembly reveals.
6. **Generic Stock Plot Overlays**: `HybridRemotionComposer` rendered 6 fps Pillow rounded cards paired with one hardcoded quadratic parabola (`0.4 * x**2 - 0.6`) in Matplotlib—even for aerospace, anatomy, or computer science lessons.
7. **Disconnected 3D & Video Pipelines**: Passing `source_scene_id` to Video Studio only appended one text sentence to `convo_summary`. Video Studio never rendered frames from the actual shared 3D model, camera paths, cutaways, or exploded sequences.

---

## Hardware, Licensing & Provider Audit (Host Environment)

- **Host CPU/RAM/Disk**: Windows 11, 15.7 GB RAM, 195.3 GB free on `C:`.
- **GPU**: `Intel(R) Iris(R) Xe Graphics` (~2 GB integrated shared memory; **no NVIDIA CUDA VRAM**). Local execution of 6–29 GB CUDA neural 3D weights (`Hunyuan3D-2`, `TRELLIS`, `Stable Fast 3D`) is hardware-infeasible locally and must route to remote worker endpoints when enabled.
- **Blender CLI**: Not installed on host (`BLENDER_BIN` absent); `SafeBlenderAssetAdapter` remains wired as a subprocess adapter when installed on a worker/container.
- **Installed Local Visual Stack**: Node.js, Vite, Three.js (`0.173.0`), R3F (`9.0.4`), Drei (`10.0.0`), Playwright + Microsoft Edge WebGL, Python 3.12, `manim 0.22.1`, `numpy`, `scipy`, `matplotlib`, `Pillow`, `imageio-ffmpeg`, `edge-tts`, `trimesh` (MIT pure-Python glTF 2.0 `.glb` mesh builder).
- **Configured Live AI**: `GEMINI_API_KEY` active (`gemini/gemini-3.5-flash-lite`); `TRIPO_API_KEY`, `MESHY_API_KEY`, and `GENERATIVE_3D_ENDPOINT_URL` are currently unconfigured (external 3D mesh adapters implemented with strict capability checks and honest status reporting).

---

## Target Architecture (Quality Overhaul)

1. **Hybrid Multi-Mesh & GLB 3D Pipeline (`trimesh` + Three.js + Provider Adapters)**:
   - Install `trimesh` (MIT) to synthesize real multi-mesh `.glb` (glTF 2.0) assets with spun lathe nozzles/casings, twisted airfoil blade arrays, toothed gears, spline-swept vessels/DNA helices, and cutaway outer shells.
   - Support real async adapters for Tripo3D (`TRIPO_API_KEY`), Meshy (`MESHY_API_KEY`), remote TRELLIS / SF3D workers (`GENERATIVE_3D_ENDPOINT_URL`), and Blender CLI (`BLENDER_BIN`), each reporting genuine configuration state.
   - Upgrade `DynamicSceneSpec` + `DynamicProceduralScene.tsx` with parent-child subassemblies, semantic `separation_direction`/`separation_distance`/`assembly_order`, studio `<Environment>` lightformers, `ContactShadows`, ACES Filmic tone mapping, interactive **Cutaway Toggle**, **Assembly Stage Timeline**, **GLB Download**, GLSL accretion-disk & gravitational lensing shaders, airflow streamlines, and explicit quality classification (`parametric_visualization`, `procedural_detailed_model`, `ai_generated_mesh`, `high_quality_production_asset`).
2. **Unified 3D-to-Video Production Pipeline**:
   - Store every generated 3D experience in shared `ThreeDAsset` (`storage_key` `.glb` + linked `DynamicLabExperience`).
   - Upgrade `video_pipeline_service.py` to generate AI-directed **6–8 scene cinematic storyboards** with camera shots (`wide_establishing`, `dolly_in`, `orbit_slow`, `cutaway_view`, `exploded_reveal`, `macro_closeup`), animation modes, narration, and formulas.
   - Build a **Headless WebGL Three.js Studio Frame Renderer** (powered by Playwright + Three.js rendering the exact shared `.glb` + `DynamicSceneSpec` with camera interpolation, cutaway slicing, exploded disassembly, and airflow streamlines!) combined cleanly with **Manim CE** math scenes, **Edge Neural TTS**, **WebVTT/SRT captions**, and **FFmpeg multi-clip composition + smooth `xfade` transitions + optional subtle synthesized ambient audio bed**.
   - Add automated visual inspection & QA verifying actual rendered frame entropy/non-emptiness, distinct scene progression, GLB integrity, MP4 stream validity, and visual frame screenshots.
