"""Prompt 03 tests: Simulation engine, SymPy math validation, Video Studio pipeline, and "
"real MP4/Manim/FFmpeg."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core.exceptions import ValidationError
from app.engines.simulation_engine import (
    SIMULATION_CATALOG,
    compute_simulation_results,
    validate_simulation_params,
)
from app.services.video_pipeline_service import build_captions_tracks


def _auth_headers(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Ada Test", "password": "StrongPassword123!"},
    )
    assert resp.status_code == 201, resp.text
    return {"Authorization": f"Bearer {resp.json()['data']['tokens']['access_token']}"}


def test_simulation_catalog_and_deterministic_formulas() -> None:
    assert len(SIMULATION_CATALOG) >= 15

    # Projectile Motion: v0=20, angle=30 deg, g=10, height=0 => vy0=10, t_flight=2.0s, H=5.0m
    proj = compute_simulation_results(
        "projectile-motion-lab",
        {"velocity": 20.0, "angle": 30.0, "gravity": 10.0, "height": 0.0},
    )
    by_label = {o["label"]: o["numeric"] for o in proj["outputs"]}
    assert by_label["Flight Time"] == pytest.approx(2.0, rel=1e-3)
    assert by_label["Maximum Height"] == pytest.approx(5.0, rel=1e-3)
    assert by_label["Horizontal Range"] == pytest.approx(34.641, rel=1e-2)

    # RC Circuit: V=10V, R=100 ohm => I0 = 0.1 A; C=10mF => tau = 1.0 s; at t=1.0s => 6.321 V
    rc = compute_simulation_results(
        "electric-circuit-rc",
        {"voltage": 10.0, "resistance": 100.0, "capacitance": 10.0, "elapsedTime": 1.0},
    )
    rc_by_label = {o["label"]: o["numeric"] for o in rc["outputs"]}
    assert rc_by_label["Peak Current I0"] == pytest.approx(0.1, rel=1e-4)
    assert rc_by_label["Time Constant tau"] == pytest.approx(1.0, rel=1e-4)
    assert rc_by_label["Capacitor Voltage Vc(t)"] == pytest.approx(6.3212, rel=1e-2)

    # SymPy Derivative Tangent Explorer: f(x,y) = 0.5 x^2 => df/dx = x; @ x0=1.2 => exact=1.2
    deriv = compute_simulation_results(
        "derivative-tangent-explorer",
        {"alpha": 0.5, "beta": -0.3, "x0": 1.2, "stepH": 0.2},
    )
    d_by_label = {o["label"]: o["numeric"] for o in deriv["outputs"]}
    assert d_by_label["Exact Tangent Slope @x0"] == pytest.approx(1.2, rel=1e-4)
    assert d_by_label["Secant Slope (x0 -> x0+h)"] == pytest.approx(1.3, rel=1e-4)

    # Matrix Determinant: scaleX=2.0, scaleY=1.5, shear preserves area => det = 3.0
    mat = compute_simulation_results(
        "matrix-linear-transform",
        {"scaleX": 2.0, "scaleY": 1.5, "shearXY": 0.8, "yawDeg": 30.0},
    )
    m_by_label = {o["label"]: o["numeric"] for o in mat["outputs"]}
    assert m_by_label["Determinant det(A)"] == pytest.approx(3.0, rel=1e-3)


def test_simulation_parameter_validation_and_saved_state_isolation(client: TestClient) -> None:
    with pytest.raises(ValidationError):
        validate_simulation_params("projectile-motion-lab", {"gravity": 999.0})
    with pytest.raises(ValidationError):
        validate_simulation_params("non-existent-sim", {})

    sims = client.get("/api/v1/simulations?page_size=30")
    assert sims.status_code == 200
    assert len(sims.json()["data"]) >= 15

    calc = client.post(
        "/api/v1/simulations/simple-harmonic-oscillator/calculate",
        json={"parameters": {"mass": 1.0, "stiffness": 16.0, "amplitude": 1.0, "damping": 0.0}},
    )
    assert calc.status_code == 200
    outputs = {o["label"]: o["numeric"] for o in calc.json()["data"]["outputs"]}
    assert outputs["Angular Frequency w0"] == pytest.approx(4.0, rel=1e-4)

    # User state persistence + cross-user isolation
    user_a = _auth_headers(client, "laba@learnverse.dev")
    user_b = _auth_headers(client, "labb@learnverse.dev")

    saved = client.post(
        "/api/v1/simulations/projectile-motion-lab/states",
        headers=user_a,
        json={"title": "Lunar 45 deg", "parameters": {"gravity": 1.62, "angle": 45}},
    )
    assert saved.status_code == 201
    state_id = saved.json()["data"]["id"]

    # User B cannot see or delete User A's saved state
    listed_b = client.get("/api/v1/simulations/projectile-motion-lab/states", headers=user_b)
    assert listed_b.status_code == 200
    assert len(listed_b.json()["data"]) == 0

    del_b = client.delete(f"/api/v1/simulations/states/{state_id}", headers=user_b)
    assert del_b.status_code == 403


def test_captions_timing_and_generative_3d_license_guard(client: TestClient) -> None:
    vtt, srt = build_captions_tracks(
        [(0.0, 4.0, "First sentence explaining motion. Second sentence checks conservation.")]
    )
    assert vtt.startswith("WEBVTT")
    assert "00:00:00.000 -->" in vtt
    assert "00:00:00,000 -->" in srt

    headers = _auth_headers(client, "asset_guard@learnverse.dev")
    hunyuan = client.post(
        "/api/v1/assets/generate",
        headers=headers,
        json={"prompt": "A planetary nebula sphere", "provider": "hunyuan3d"},
    )
    assert hunyuan.status_code == 200
    assert hunyuan.json()["data"]["accepted"] is False
    assert hunyuan.json()["data"]["status"] == "restricted_license"

    trellis = client.post(
        "/api/v1/assets/generate",
        headers=headers,
        json={"prompt": "DNA double helix", "provider": "trellis"},
    )
    assert trellis.status_code == 200
    assert trellis.json()["data"]["status"] == "unavailable_without_gpu_worker"


def test_video_studio_storyboard_render_mp4_download_and_isolation(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Disable external Edge TTS network call inside unit test so render verifies pure Manim+FFmpeg
    # cleanly
    monkeypatch.setenv("TTS_PROVIDER", "none")

    user_a = _auth_headers(client, "video_a@learnverse.dev")
    user_b = _auth_headers(client, "video_b@learnverse.dev")

    created = client.post(
        "/api/v1/lessons",
        headers=user_a,
        json={
            "title": "Derivatives & Tangent Geometry",
            "topic_prompt": "Explain tangent slopes vs secant approximations visually",
            "difficulty_level": "intermediate",
            "aspect_ratio": "16:9",
            "narration_enabled": False,
            "target_duration_minutes": 4,
        },
    )
    assert created.status_code == 201
    lesson_id = created.json()["data"]["lesson"]["id"]
    scenes = created.json()["data"]["lesson"]["storyboard_json"]["scenes"]
    assert len(scenes) >= 3

    # Edit storyboard duration & narration safely
    scenes[0]["narration"] = "Updated opening hook on derivatives and slope convergence."
    for idx_s in range(len(scenes)):
        scenes[idx_s]["duration_seconds"] = 3
    edited = client.put(
        f"/api/v1/lessons/{lesson_id}/storyboard",
        headers=user_a,
        json={"scenes": scenes},
    )
    assert edited.status_code == 200

    # Invalid storyboard validation (narration too short)
    bad = list(scenes)
    bad[0] = {**bad[0], "narration": "x"}
    invalid = client.put(
        f"/api/v1/lessons/{lesson_id}/storyboard",
        headers=user_a,
        json={"scenes": bad},
    )
    assert invalid.status_code == 422

    # Execute synchronous real render (Manim CE + Pillow/Matplotlib Compositor + FFmpeg)
    rendered = client.post(f"/api/v1/lessons/{lesson_id}/render?sync=true", headers=user_a)
    assert rendered.status_code == 200
    lesson_data = rendered.json()["data"]["lesson"]
    assert lesson_data["status"] == "completed", lesson_data.get("error_message")
    assert lesson_data["duration_seconds"] >= 6.0

    # Download real MP4 and VTT captions and confirm non-empty MP4 container header
    mp4 = client.get(f"/api/v1/lessons/{lesson_id}/media/video_mp4?download=true", headers=user_a)
    assert mp4.status_code == 200
    assert mp4.headers["content-type"] == "video/mp4"
    assert len(mp4.content) > 5000
    assert b"ftyp" in mp4.content[:64]

    vtt_resp = client.get(f"/api/v1/lessons/{lesson_id}/media/captions_vtt", headers=user_a)
    assert vtt_resp.status_code == 200
    assert "WEBVTT" in vtt_resp.text

    # Cross-user isolation on media downloads
    forbidden = client.get(f"/api/v1/lessons/{lesson_id}/media/video_mp4", headers=user_b)
    assert forbidden.status_code == 403
