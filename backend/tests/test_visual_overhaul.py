"""Tests for Visual Generation Quality Overhaul (GLB meshes, WebGL 3D video, Manim modes, QA)."""

from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi.testclient import TestClient

from app.integrations.ai_provider import LiteLLMProviderAdapter
from app.integrations.media_pipeline import Generative3DAdapter, SafeBlenderAssetAdapter
from app.integrations.webgl_video_renderer import HeadlessWebGLVideoRenderer
from app.schemas.dynamic_learning import DynamicSceneSpec, SceneComponentSpec
from app.services.dynamic_scene_service import _normalize_and_enrich_scene_spec
from app.services.mesh_builder_service import ProceduralGLBMeshBuilder
from app.services.video_qa_service import VisualQualityAuditService


def _register_and_auth(client: TestClient, email: str, name: str = "Engineer") -> dict[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "StrongPassword123!"},
    )
    assert reg.status_code == 201
    token = reg.json()["data"]["tokens"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_glb_builder_and_scene_normalization() -> None:
    raw_spec = DynamicSceneSpec(
        visual_archetype="turbofan_jet_engine",
        components=[
            SceneComponentSpec(
                id="outer_nacelle_casing",
                name="Outer Nacelle Casing",
                role="outer_housing",
                shape="cylinder",
                position=[0.0, 0.0, 0.0],
                geometry_params={"radius_top": 1.6, "radius_bottom": 1.6, "height": 4.2},
                color="#64748B",
                metalness=0.85,
                roughness=0.25,
            ),
            SceneComponentSpec(
                id="intake_fan",
                name="Intake Fan Rotor",
                role="fan_intake",
                shape="radial_blades",
                position=[-1.8, 0.0, 0.0],
                geometry_params={"blade_count": 18, "hub_radius": 0.4, "tip_radius": 1.35},
                color="#38BDF8",
            ),
            SceneComponentSpec(
                id="exhaust_nozzle",
                name="Exhaust Nozzle",
                role="nozzle",
                shape="lathe_profile",
                position=[1.9, 0.0, 0.0],
                geometry_params={"profile": [[0.9, -0.5], [0.75, 0.0], [0.5, 0.6]]},
                color="#475569",
            ),
            SceneComponentSpec(
                id="spool_bearing",
                name="Main Shaft Bearing",
                role="bearing",
                shape="bearing_ring",
                position=[-0.4, 0.0, 0.0],
                geometry_params={"radius": 0.65, "ball_count": 10},
                color="#CBD5E1",
            ),
            SceneComponentSpec(
                id="accessory_gear",
                name="Accessory Gearbox",
                role="gearbox",
                shape="gear_wheel",
                position=[0.2, -1.2, 0.0],
                geometry_params={"teeth": 14, "radius": 0.45, "thickness": 0.18},
                color="#94A3B8",
            ),
            SceneComponentSpec(
                id="black_hole_disk",
                name="Relativistic Accretion Ring",
                role="disk",
                shape="accretion_disk",
                position=[0.0, 0.0, 3.0],
                geometry_params={"inner_radius": 0.9, "outer_radius": 2.1},
                color="#F59E0B",
            ),
        ],
    )

    normalized = _normalize_and_enrich_scene_spec(
        raw_spec, domain="engineering", topic="Turbofan Jet Engine"
    )
    assert normalized.supports_cutaway is True
    assert normalized.components[0].shape == "cutaway_shell"
    assert normalized.components[0].cutaway_capable is True
    assert len(normalized.subassemblies) >= 4
    for comp in normalized.components:
        assert comp.separation_distance > 0.1

    glb_bytes, mesh_stats = ProceduralGLBMeshBuilder.build_glb_bytes(normalized)
    assert glb_bytes[:4] == b"glTF"
    assert mesh_stats["total_vertices"] >= 800
    assert mesh_stats["total_faces"] >= 800

    qa = VisualQualityAuditService.inspect_glb_bytes(glb_bytes)
    assert qa["passed"] is True
    assert qa["vertex_count"] >= 800


def test_generative_3d_adapters_capabilities_and_license_guard() -> None:
    caps = Generative3DAdapter().capabilities()
    ids = {a["id"]: a for a in caps["adapters"]}
    assert ids["procedural_detailed_glb"]["configured"] is True
    assert ids["hunyuan3d"]["configured"] is False
    assert "tripo3d" in ids and "meshy" in ids and "trellis" in ids and "sf3d" in ids
    assert SafeBlenderAssetAdapter().is_available() in {True, False}


def test_shared_3d_asset_continuity_glb_export_and_video_qa(
    client: TestClient, monkeypatch: Any
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-present")
    monkeypatch.setenv("DEFAULT_LLM_PROVIDER", "gemini")
    from app.core.config import get_settings

    get_settings.cache_clear()
    headers = _register_and_auth(client, "overhaul@learnverse.ai", "Dr. Wright")

    async def _fake_complete_chat(*args: Any, **kwargs: Any) -> tuple[str, int, int, str]:
        schema_prompt = str(kwargs.get("messages", [{}])[0].get("content", ""))
        if "StoryboardSpec" in schema_prompt:
            payload = {
                "title": "Turbofan Jet Engine Documentary",
                "subject_area": "Engineering & Propulsion",
                "learning_objectives": ["Understand turbofan compression and bypass thrust."],
                "prerequisites": ["Newton third law"],
                "key_formulas": ["F = m_dot * (v_e - v_0)"],
                "recap": "Cutaway and exploded views clarify bypass thrust mechanics.",
                "source_citations": [],
                "scenes": [
                    {
                        "scene_id": "scene-1",
                        "title": "Overview: Turbofan Nacelle",
                        "narration": (
                            "Air enters the high-bypass turbofan nacelle at the front intake."
                        ),
                        "on_screen_text": "Turbofan Intake & Bypass Architecture",
                        "visual_description": "Wide 3D establishing shot of turbofan.",
                        "visual_type": "three_d_concept",
                        "animation_instructions": "Wide establishing orbit.",
                        "duration_seconds": 3,
                        "required_assets": ["webgl_3d_render"],
                        "formulas": [],
                        "source_references": [],
                        "transition": "fade",
                        "camera_shot": "wide_establishing",
                        "animation_mode": "orbit",
                        "focus_component_id": "intake_fan",
                        "cutaway": False,
                        "exploded_factor": 0.0,
                    },
                    {
                        "scene_id": "scene-2",
                        "title": "Cutaway & Exploded Compressor",
                        "narration": (
                            "Slicing the outer housing exposes the axial compressor "
                            "and combustor core."
                        ),
                        "on_screen_text": "Cutaway Cross-Section · Axial Compression",
                        "visual_description": "Cutaway and exploded separation.",
                        "visual_type": "three_d_concept",
                        "animation_instructions": "Explode sweep with cutaway.",
                        "duration_seconds": 3,
                        "required_assets": ["webgl_3d_cutaway"],
                        "formulas": ["F = m_dot * (v_e - v_0)"],
                        "source_references": [],
                        "transition": "dissolve",
                        "camera_shot": "exploded_reveal",
                        "animation_mode": "explode_sweep",
                        "focus_component_id": "combustor_chamber",
                        "cutaway": True,
                        "exploded_factor": 1.15,
                    },
                    {
                        "scene_id": "scene-3",
                        "title": "Brayton Cycle Thermodynamics",
                        "narration": "Thermal efficiency depends on compressor pressure ratio.",
                        "on_screen_text": "Brayton Cycle P-v Curve",
                        "visual_description": "Manim animated PV diagram.",
                        "visual_type": "manim_graph",
                        "animation_instructions": "Animate Brayton loop.",
                        "duration_seconds": 3,
                        "required_assets": ["manim_animation"],
                        "formulas": ["F = m_dot * (v_e - v_0)"],
                        "source_references": [],
                        "transition": "fade",
                    },
                ],
            }
            return json.dumps(payload), 15, 25, "mock-director"

        lab_payload = {
            "title": "Turbofan Jet Engine Assembly",
            "topic": "Turbofan Jet Engine",
            "domain": "engineering",
            "scene_spec": {
                "visual_archetype": "turbofan_jet_engine",
                "background_hex": "#0B1220",
                "camera_position": [6.5, 3.8, 7.2],
                "ambient_light_intensity": 0.85,
                "components": [
                    {
                        "id": "outer_nacelle",
                        "name": "Outer Nacelle Housing",
                        "role": "outer_housing",
                        "shape": "cutaway_shell",
                        "subassembly": "housing",
                        "assembly_order": 4,
                        "position": [0.0, 0.0, 0.0],
                        "rotation": [0.0, 0.0, 1.57],
                        "scale": [1.0, 1.0, 1.0],
                        "exploded_offset": [0.0, 2.2, 0.0],
                        "separation_direction": [0.0, 1.0, 0.0],
                        "separation_distance": 2.2,
                        "geometry_params": {
                            "radius_outer": 1.55,
                            "radius_inner": 1.38,
                            "height": 3.8,
                        },
                        "color": "#64748B",
                        "metalness": 0.85,
                        "roughness": 0.25,
                        "description": "Bypass cowl housing.",
                    },
                    {
                        "id": "intake_fan",
                        "name": "Titanium Intake Fan",
                        "role": "fan_intake",
                        "shape": "radial_blades",
                        "subassembly": "fan_stage",
                        "assembly_order": 1,
                        "position": [-1.5, 0.0, 0.0],
                        "rotation": [0.0, 0.0, 0.0],
                        "scale": [1.0, 1.0, 1.0],
                        "exploded_offset": [-1.8, 0.0, 0.0],
                        "separation_direction": [-1.0, 0.0, 0.0],
                        "separation_distance": 1.8,
                        "geometry_params": {
                            "blade_count": 16,
                            "hub_radius": 0.35,
                            "tip_radius": 1.28,
                        },
                        "color": "#38BDF8",
                        "metalness": 0.88,
                        "roughness": 0.18,
                        "animation": {"rotate_x": 2.2},
                        "description": "Primary bypass fan blades.",
                    },
                    {
                        "id": "combustor_chamber",
                        "name": "Annular Combustor Ring",
                        "role": "combustor",
                        "shape": "torus",
                        "subassembly": "core",
                        "assembly_order": 2,
                        "position": [0.3, 0.0, 0.0],
                        "rotation": [0.0, 1.57, 0.0],
                        "scale": [1.0, 1.0, 1.0],
                        "exploded_offset": [0.8, 0.0, 0.0],
                        "separation_direction": [1.0, 0.0, 0.0],
                        "separation_distance": 0.8,
                        "geometry_params": {"radius": 0.72, "tube": 0.22},
                        "color": "#F97316",
                        "description": "Fuel-air combustion chamber.",
                    },
                    {
                        "id": "exhaust_nozzle",
                        "name": "Convergent Exhaust Nozzle",
                        "role": "nozzle",
                        "shape": "lathe_profile",
                        "subassembly": "exhaust",
                        "assembly_order": 3,
                        "position": [1.7, 0.0, 0.0],
                        "rotation": [0.0, 0.0, 1.57],
                        "scale": [1.0, 1.0, 1.0],
                        "exploded_offset": [1.8, 0.0, 0.0],
                        "separation_direction": [1.0, 0.0, 0.0],
                        "separation_distance": 1.8,
                        "geometry_params": {"profile": [[0.85, -0.5], [0.7, 0.0], [0.48, 0.6]]},
                        "color": "#475569",
                        "metalness": 0.86,
                        "roughness": 0.26,
                        "description": "Accelerates exhaust gas.",
                    },
                ],
                "axes_labels": ["Axial", "Vertical", "Lateral"],
                "supports_exploded_view": True,
                "fidelity_disclaimer": "Procedural CAD engineering model.",
            },
            "simulation_spec": {
                "parameters": [
                    {
                        "key": "rpm",
                        "label": "Shaft RPM",
                        "unit": "kRPM",
                        "min_value": 2.0,
                        "max_value": 15.0,
                        "step": 0.5,
                        "default_value": 8.0,
                        "description": "Spool speed",
                    }
                ],
                "outputs": [
                    {
                        "key": "thrust_kn",
                        "label": "Net Thrust",
                        "unit": "kN",
                        "expression": "rpm * 14.5",
                        "description": "Approximate thrust output",
                    }
                ],
                "equations": ["F = m_dot * (v_e - v_0)"],
                "assumptions": ["Sea level static air"],
                "chart_mode": "line",
                "chart_expression": "rpm * 2.5 * x",
                "chart_x_label": "Throttle",
                "chart_y_label": "Thrust",
            },
            "overview": "Cutaway turbofan model.",
            "intuition": "Large fan moves high mass flow.",
            "real_world_applications": ["Commercial aviation"],
            "interactive_tips": ["Toggle Cutaway Mode"],
        }
        return json.dumps(lab_payload), 20, 40, "mock-3d"

    monkeypatch.setattr(LiteLLMProviderAdapter, "complete_chat", _fake_complete_chat)

    # 1. Generate 3D scene -> exports GLB & links ThreeDAsset
    lab_res = client.post(
        "/api/v1/lab/dynamic/generate",
        headers=headers,
        json={"prompt": "Turbofan jet engine cutaway"},
    )
    assert lab_res.status_code == 201
    scene_data = lab_res.json()["data"]
    assert scene_data["asset_id"] is not None
    assert scene_data["glb_storage_key"] is not None
    assert scene_data["quality_tier"] == "procedural_detailed_model"

    # 2. Download binary GLB from both scene endpoint and shared asset endpoint
    glb_dl = client.get(f"/api/v1/lab/dynamic/{scene_data['id']}/glb", headers=headers)
    assert glb_dl.status_code == 200
    assert glb_dl.content[:4] == b"glTF"

    asset_dl = client.get(f"/api/v1/assets/{scene_data['asset_id']}/glb", headers=headers)
    assert asset_dl.status_code == 200
    assert asset_dl.content[:4] == b"glTF"

    # 3. Save cutaway & assembly stage state
    patch_res = client.patch(
        f"/api/v1/lab/dynamic/{scene_data['id']}/state",
        headers=headers,
        json={"cutaway_enabled": True, "assembly_stage": 2, "exploded_factor": 0.6},
    )
    assert patch_res.status_code == 200
    saved = patch_res.json()["data"]["saved_params_json"]
    assert saved["cutaway_enabled"] is True
    assert saved["assembly_stage"] == 2

    # 4. Create video lesson linked to the same 3D Lab asset & render synchronously
    lesson_res = client.post(
        "/api/v1/lessons",
        headers=headers,
        json={
            "title": "Turbofan Jet Engine Documentary",
            "topic_prompt": "Explain turbofan jet engine compression and thrust",
            "source_scene_id": scene_data["id"],
            "source_asset_id": scene_data["asset_id"],
            "difficulty_level": "intermediate",
            "language": "en",
            "target_duration_minutes": 4,
            "narration_enabled": False,
        },
    )
    assert lesson_res.status_code == 201
    lesson = lesson_res.json()["data"]["lesson"]
    assert uuid.UUID(lesson["source_scene_id"]) == uuid.UUID(scene_data["id"])
    assert uuid.UUID(lesson["source_asset_id"]) == uuid.UUID(scene_data["asset_id"])

    render_res = client.post(
        f"/api/v1/lessons/{lesson['id']}/render?sync=true",
        headers=headers,
    )
    assert render_res.status_code == 200
    rendered = render_res.json()["data"]["lesson"]
    assert rendered["status"] == "completed", rendered.get("error_message")
    meta = rendered["metadata_json"]
    assert meta["shared_scene_reused"] is True
    assert meta["qa_verified"] is True
    assert meta["quality_report"]["frames_extracted"] >= 3
    if HeadlessWebGLVideoRenderer().is_available():
        assert meta["webgl_3d_clips_used"] >= 1

    # 5. Verify QA preview frames can be retrieved via API
    qa_frame_dl = client.get(f"/api/v1/lessons/{lesson['id']}/media/qa_frame_1", headers=headers)
    assert qa_frame_dl.status_code == 200
    assert qa_frame_dl.content[:8] == b"\x89PNG\r\n\x1a\n"
