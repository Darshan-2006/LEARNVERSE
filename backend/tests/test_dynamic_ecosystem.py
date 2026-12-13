"""Tests for DynamicLearningExperienceEngine, procedural 3D, sandbox, practice, and graphs."""

from __future__ import annotations

import json
from typing import Any

from fastapi.testclient import TestClient

from app.integrations.ai_provider import LiteLLMProviderAdapter
from app.services.dynamic_scene_service import safe_eval_math_expression


def _register_and_auth(client: TestClient, email: str, name: str = "Learner") -> dict[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "StrongPassword123!"},
    )
    assert reg.status_code == 201
    token = reg.json()["data"]["tokens"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_python_sandbox_execution_and_security_controls(client: TestClient) -> None:
    headers = _register_and_auth(client, "sandbox_user@learnverse.ai", "Ada Lovelace")

    # 1. Legitimate educational decorator snippet executes safely
    good_code = (
        "def trace(fn):\n"
        "    def wrapper(*args):\n"
        "        print('calling', fn.__name__)\n"
        "        return fn(*args)\n"
        "    return wrapper\n\n"
        "@trace\n"
        "def square(x):\n"
        "    return x * x\n\n"
        "print('result=', square(6))\n"
    )
    ok_res = client.post("/api/v1/sandbox/python", headers=headers, json={"code": good_code})
    assert ok_res.status_code == 200
    body = ok_res.json()["data"]
    assert body["executed"] is True
    assert body["exit_code"] == 0
    assert "calling square" in body["stdout"]
    assert "result= 36" in body["stdout"]

    # 2. Dangerous module/builtin calls blocked cleanly by AST guard
    for bad_snippet in [
        "import os\nprint(os.listdir('.'))",
        "open('secret.txt', 'w').write('x')",
        "print(''.__class__.__subclasses__())",
    ]:
        bad_res = client.post("/api/v1/sandbox/python", headers=headers, json={"code": bad_snippet})
        assert bad_res.status_code == 200
        bad_data = bad_res.json()["data"]
        assert bad_data["executed"] is False
        assert bad_data["blocked_reason"] is not None


def test_fourier_math_engine_and_formula_evaluation(client: TestClient, monkeypatch: Any) -> None:
    headers = _register_and_auth(client, "fourier_user@learnverse.ai", "Joseph Fourier")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("DEFAULT_LLM_PROVIDER", "gemini")

    # Mathematical Fourier wave request synthesizes mathematically cleanly even without API key
    res = client.post(
        "/api/v1/lab/dynamic/generate",
        headers=headers,
        json={"prompt": "Visualize the Fourier transform of a signal with adjustable frequency"},
    )
    assert res.status_code == 201
    scene = res.json()["data"]
    assert scene["generation_mode"] == "sympy_parametric_math"
    assert len(scene["scene_spec_json"]["components"]) >= 3

    eval_res = client.post(
        f"/api/v1/lab/dynamic/{scene['id']}/evaluate",
        headers=headers,
        json={"parameters": {"frequency": 4.0, "amplitude": 2.0, "harmonics": 5.0}},
    )
    assert eval_res.status_code == 200
    eval_data = eval_res.json()["data"]
    assert eval_data["computed_outputs"]["period_ms"]["value"] == 250.0
    assert len(eval_data["chart_series"]) >= 20

    # Pure math AST evaluator rejects arbitrary attribute calls
    assert safe_eval_math_expression("2 * pi * f", {"f": 5.0}) is not None
    assert safe_eval_math_expression("__import__('os')", {}) is None


def test_unconfigured_provider_honest_response_on_non_math_3d(
    client: TestClient, monkeypatch: Any
) -> None:
    headers = _register_and_auth(client, "unconf_user@learnverse.ai")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("DEFAULT_LLM_PROVIDER", "gemini")

    # Non-mathematical 3D request reports honest 424 provider-required instead of faking geometry
    lab_res = client.post(
        "/api/v1/lab/dynamic/generate",
        headers=headers,
        json={"prompt": "Build an interactive 3D human heart anatomy"},
    )
    assert lab_res.status_code == 424

    graph_res = client.post(
        "/api/v1/knowledge/dynamic/generate",
        headers=headers,
        json={"topic": "Quantum Entanglement"},
    )
    assert graph_res.status_code == 424


def test_dynamic_experience_engine_cross_module_continuity_mocked_llm(
    client: TestClient, monkeypatch: Any
) -> None:
    headers_a = _register_and_auth(client, "pilot_a@learnverse.ai", "Amelia Earhart")
    headers_b = _register_and_auth(client, "pilot_b@learnverse.ai", "Other Learner")

    # Configure encrypted provider credential for User A cleanly (without resetting SECRET_KEY)
    cred_res = client.put(
        "/api/v1/users/me/providers",
        headers=headers_a,
        json={"provider": "gemini", "api_key": "test-key-mocked-for-unit-suite", "is_active": True},
    )
    assert cred_res.status_code == 200

    # Update User A personalization settings
    pref_res = client.patch(
        "/api/v1/users/me/preferences",
        headers=headers_a,
        json={
            "learning_level": "intermediate",
            "explanation_style": "intuitive",
            "learning_goals": ["Understand jet propulsion"],
            "subject_interests": ["Aerospace Engineering", "Physics"],
            "content_preferences": {"prefer_3d_visuals": True},
        },
    )
    assert pref_res.status_code == 200
    assert pref_res.json()["data"]["explanation_style"] == "intuitive"

    async def fake_complete_chat(
        self: Any,
        *,
        messages: list[dict[str, str]],
        provider: str,
        model: str | None = None,
        user_credentials: Any = None,
        temperature: float = 0.25,
    ) -> tuple[str, int, int, str]:
        _ = (self, provider, user_credentials, temperature)
        sys_txt = messages[0]["content"]
        if "Intent Understanding" in sys_txt:
            return (
                json.dumps(
                    {
                        "topic": "Turbofan Jet Engine Propulsion",
                        "subject_area": "Aerospace Engineering",
                        "intent_type": "build_3d_model",
                        "target_modules": ["tutor", "lab", "practice", "knowledge"],
                        "recommended_tutor_mode": "tutor_me",
                        "needs_3d_lab": True,
                        "needs_simulation": True,
                        "needs_code_sandbox": False,
                        "needs_math_visual": False,
                        "needs_knowledge_graph": True,
                        "needs_practice": True,
                        "learning_objectives": [
                            "Identify intake fan, compressor, combustor, turbine, and nozzle",
                            "Explain the Brayton thermodynamic cycle inside a jet engine",
                        ],
                        "key_concepts": ["Brayton Cycle", "Bypass Ratio", "Thrust Equation"],
                    }
                ),
                50,
                40,
                model or "mock-gemini",
            )
        if "3D Visualization Architect" in sys_txt:
            return (
                json.dumps(
                    {
                        "title": "Interactive Turbofan Jet Engine Assembly",
                        "topic": "Turbofan Jet Engine Propulsion",
                        "domain": "aerospace",
                        "scene_spec": {
                            "visual_archetype": "turbofan_assembly",
                            "background_hex": "#0B1220",
                            "camera_position": [7, 3, 7],
                            "ambient_light_intensity": 0.85,
                            "components": [
                                {
                                    "id": "intake_fan",
                                    "name": "Front Intake Fan",
                                    "role": "mass_flow_intake",
                                    "shape": "cylinder",
                                    "position": [-2.4, 0.0, 0.0],
                                    "rotation": [0.0, 0.0, 1.57],
                                    "scale": [1.0, 1.0, 1.0],
                                    "exploded_offset": [-1.2, 0.0, 0.0],
                                    "geometry_params": {
                                        "radius_top": 1.4,
                                        "radius_bottom": 1.4,
                                        "height": 0.6,
                                    },
                                    "color": "#38BDF8",
                                    "animation": {"rotate_x": 2.5, "speed_param": "throttle"},
                                    "description": "Accelerates bypass and core intake air.",
                                    "key_equation": "F = m_dot * (V_exit - V_in)",
                                },
                                {
                                    "id": "combustor_core",
                                    "name": "Annular Combustion Chamber",
                                    "role": "heat_addition",
                                    "shape": "torus",
                                    "position": [0.4, 0.0, 0.0],
                                    "rotation": [0.0, 1.57, 0.0],
                                    "scale": [1.0, 1.0, 1.0],
                                    "exploded_offset": [0.4, 0.8, 0.0],
                                    "geometry_params": {"radius": 0.85, "tube": 0.25},
                                    "color": "#F97316",
                                    "emissive": "#EA580C",
                                    "emissive_intensity": 0.45,
                                    "description": "Burns atomized jet fuel at constant pressure.",
                                    "key_equation": "Q_in = c_p * (T_4 - T_3)",
                                },
                            ],
                            "axes_labels": ["Axial Flow X", "Radial Y", "Z"],
                            "supports_exploded_view": True,
                            "fidelity_disclaimer": "Conceptual aerospace 3D schematic.",
                        },
                        "simulation_spec": {
                            "parameters": [
                                {
                                    "key": "throttle",
                                    "label": "Throttle Setting",
                                    "unit": "%",
                                    "min_value": 10,
                                    "max_value": 100,
                                    "step": 5,
                                    "default_value": 75,
                                    "description": "Controls fan RPM and fuel flow.",
                                }
                            ],
                            "outputs": [
                                {
                                    "key": "net_thrust_kn",
                                    "label": "Estimated Net Thrust",
                                    "unit": "kN",
                                    "expression": "1.15 * throttle",
                                    "description": "Linearized thrust estimate.",
                                }
                            ],
                            "equations": [r"F = \dot{m}(V_{exit} - V_{\infty})"],
                            "assumptions": ["Steady sea-level static airflow"],
                            "chart_mode": "none",
                            "chart_x_label": "x",
                            "chart_y_label": "y",
                        },
                        "overview": (
                            "Suck, squeeze, bang, blow across compressor, combustor, and turbine."
                        ),
                        "intuition": (
                            "Momentum change of accelerated exhaust + bypass produces thrust."
                        ),
                        "real_world_applications": ["Commercial high-bypass airliners"],
                        "interactive_tips": [
                            "Adjust throttle to scale angular velocity and thrust."
                        ],
                    }
                ),
                80,
                150,
                model or "mock-gemini",
            )
        if "Adaptive Assessment Architect" in sys_txt:
            return (
                json.dumps(
                    {
                        "title": "Jet Engine & Brayton Cycle Check",
                        "topic_label": "Turbofan Jet Engine Propulsion",
                        "description": "Tests jet engine stage roles and thrust formula intuition.",
                        "difficulty_level": "intermediate",
                        "questions": [
                            {
                                "question_type": "multiple_choice",
                                "prompt": (
                                    "Which stage adds thermal energy at nearly constant pressure?"
                                ),
                                "options": [
                                    "Combustion chamber",
                                    "Intake fan",
                                    "Exhaust cone",
                                    "Shaft",
                                ],
                                "correct_answer": "Combustion chamber",
                                "explanation": (
                                    "Fuel ignites in combustor during isobaric heat addition."
                                ),
                                "hint_text": (
                                    "Think about the third stroke: suck, squeeze, bang, blow."
                                ),
                                "concept_tag": "Brayton Cycle",
                                "difficulty": "intermediate",
                                "expected_concepts": ["combustion"],
                                "points": 2,
                            },
                            {
                                "question_type": "numerical",
                                "prompt": (
                                    "Compute net force F if m_dot=100 kg/s and dV=250 m/s (in N)."
                                ),
                                "options": [],
                                "correct_answer": "25000",
                                "explanation": "F = m_dot * delta_v = 100 * 250 = 25000 N.",
                                "hint_text": "Multiply mass flow rate by velocity gain.",
                                "concept_tag": "Thrust Equation",
                                "difficulty": "intermediate",
                                "expected_concepts": ["25000"],
                                "points": 2,
                            },
                        ],
                    }
                ),
                60,
                120,
                model or "mock-gemini",
            )
        if "Knowledge Architect" in sys_txt:
            return (
                json.dumps(
                    {
                        "title": "Turbofan Propulsion Concept Map",
                        "topic": "Turbofan Jet Engine Propulsion",
                        "summary": (
                            "Maps thermodynamics and fluid momentum inside a turbofan engine."
                        ),
                        "nodes": [
                            {
                                "id": "root_jet",
                                "label": "Turbofan Engine",
                                "category": "core",
                                "summary": "Airbreathing reaction engine generating thrust.",
                                "equations": ["F = m_dot * dV"],
                                "examples": ["CFM LEAP"],
                                "prerequisites": ["Newton's 3rd Law"],
                                "follow_ups": ["Afterburners"],
                                "depth": 0,
                            },
                            {
                                "id": "compressor",
                                "label": "Axial Compressor",
                                "category": "mechanism",
                                "summary": "Increases air pressure before combustion.",
                                "equations": [],
                                "examples": ["Multi-stage rotor-stator blades"],
                                "prerequisites": [],
                                "follow_ups": ["Compressor surge"],
                                "depth": 1,
                            },
                            {
                                "id": "turbine",
                                "label": "High-Pressure Turbine",
                                "category": "mechanism",
                                "summary": "Extracts work from hot gas to spin fan/compressor.",
                                "equations": [],
                                "examples": ["Single-crystal nickel blades"],
                                "prerequisites": [],
                                "follow_ups": ["Film cooling"],
                                "depth": 1,
                            },
                        ],
                        "edges": [
                            {
                                "id": "e1",
                                "source": "root_jet",
                                "target": "compressor",
                                "relationship": "contains",
                            },
                            {
                                "id": "e2",
                                "source": "compressor",
                                "target": "turbine",
                                "relationship": "driven_by",
                            },
                        ],
                    }
                ),
                60,
                100,
                model or "mock-gemini",
            )
        if "expand a selected node" in sys_txt:
            return (
                json.dumps(
                    {
                        "new_nodes": [
                            {
                                "id": "compressor_surge",
                                "label": "Compressor Stall & Surge",
                                "category": "pitfall",
                                "summary": "Aerodynamic flow reversal across blades.",
                                "equations": [],
                                "examples": ["Variable stator vanes prevent stall"],
                                "prerequisites": ["Axial Compressor"],
                                "follow_ups": [],
                                "depth": 2,
                            }
                        ],
                        "new_edges": [
                            {
                                "id": "e_exp",
                                "source": "compressor",
                                "target": "compressor_surge",
                                "relationship": "risk_mode",
                            }
                        ],
                    }
                ),
                40,
                50,
                model or "mock-gemini",
            )
        return (
            "A turbofan engine accelerates intake bypass air while burning fuel in "
            "its core.\n\n- **Compressor** raises pressure.\n- **Combustor** adds heat.",
            50,
            60,
            model or "mock-gemini",
        )

    monkeypatch.setattr(LiteLLMProviderAdapter, "complete_chat", fake_complete_chat)

    launch_res = client.post(
        "/api/v1/experience/launch",
        headers=headers_a,
        json={"prompt": "Create an interactive 3D jet engine and explain how it works"},
    )
    assert launch_res.status_code == 201
    launch = launch_res.json()["data"]
    assert launch["recommended_route"].startswith("/lab?scene=")
    session_id = launch["session"]["id"]
    scene_id = launch["scene_id"]
    quiz_id = launch["quiz_id"]
    graph_id = launch["knowledge_graph_id"]
    assert launch["conversation_id"] is not None
    assert scene_id is not None and quiz_id is not None and graph_id is not None

    # Expand knowledge graph node dynamically
    exp_res = client.post(
        f"/api/v1/knowledge/dynamic/{graph_id}/expand",
        headers=headers_a,
        json={"node_id": "compressor"},
    )
    assert exp_res.status_code == 200
    assert len(exp_res.json()["data"]["nodes_json"]) == 4

    # Submit practice with 1 right and 1 wrong answer -> weak concept identified & synced to session
    q_list = client.get(f"/api/v1/practice/dynamic/{quiz_id}", headers=headers_a).json()["data"][
        "questions"
    ]
    sub_res = client.post(
        f"/api/v1/practice/dynamic/{quiz_id}/submit",
        headers=headers_a,
        json={
            "answers": [
                {"question_id": q_list[0]["id"], "selected_answer": "Combustion chamber"},
                {"question_id": q_list[1]["id"], "selected_answer": "123"},
            ]
        },
    )
    assert sub_res.status_code == 200
    sub_data = sub_res.json()["data"]
    assert "Thrust Equation" in sub_data["weak_concepts"]

    sess_after = client.get(f"/api/v1/sessions/{session_id}", headers=headers_a).json()["data"]
    assert "Thrust Equation" in sess_after["shared_context_json"].get("weak_concepts", [])

    # Library has synchronized assets + supports rename & favorite toggle + reopen route
    lib_items = client.get("/api/v1/library/items", headers=headers_a).json()["data"]
    assert len(lib_items) >= 4
    first_item = lib_items[0]
    patch_item = client.patch(
        f"/api/v1/library/items/{first_item['id']}",
        headers=headers_a,
        json={"is_favorite": True, "title": "Pinned Jet Engine Study"},
    )
    assert patch_item.status_code == 200
    assert patch_item.json()["data"]["is_favorite"] is True

    # Strict cross-user isolation checks (User B cannot access User A's dynamic assets)
    assert client.get(f"/api/v1/sessions/{session_id}", headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/lab/dynamic/{scene_id}", headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/knowledge/dynamic/{graph_id}", headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/practice/dynamic/{quiz_id}", headers=headers_b).status_code == 404
