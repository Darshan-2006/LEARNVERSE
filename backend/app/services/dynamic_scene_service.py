"""Dynamic 3D scene specification and parametric simulation generation service."""

from __future__ import annotations

import ast
import math
import uuid
from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.security import sanitize_user_text
from app.integrations.storage import get_object_storage
from app.models.dynamic_learning import DynamicLabExperience
from app.models.laboratory import ThreeDAsset
from app.models.user import User
from app.schemas.dynamic_learning import (
    DynamicLabEvaluateResponse,
    DynamicLabStateUpdate,
    DynamicSceneSpec,
    DynamicSimulationSpec,
    SceneComponentSpec,
    SimulationOutputFormulaSpec,
    SimulationParameterSpec,
)
from app.services.mesh_builder_service import ProceduralGLBMeshBuilder
from app.services.personalization_service import LearningContextService, PersonalizationService

_SAFE_MATH_FUNCS: dict[str, Any] = {
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "sinh": math.sinh,
    "cosh": math.cosh,
    "tanh": math.tanh,
    "exp": math.exp,
    "log": math.log,
    "log10": math.log10,
    "sqrt": math.sqrt,
    "abs": abs,
    "pow": pow,
    "min": min,
    "max": max,
    "floor": math.floor,
    "ceil": math.ceil,
}

_SAFE_MATH_CONSTS: dict[str, float] = {
    "pi": math.pi,
    "e": math.e,
    "tau": math.tau,
}


def safe_eval_math_expression(expr: str, variables: dict[str, float]) -> float | None:
    """Evaluate a pure mathematical expression via restricted AST walking (zero eval())."""
    if not expr or len(expr) > 320:
        return None
    normalized = expr.strip().replace("^", "**")
    try:
        node = ast.parse(normalized, mode="eval")
    except SyntaxError:
        return None

    def _eval(n: ast.AST) -> float:
        if isinstance(n, ast.Expression):
            return _eval(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.Name):
            if n.id in variables:
                return float(variables[n.id])
            if n.id in _SAFE_MATH_CONSTS:
                return float(_SAFE_MATH_CONSTS[n.id])
            raise ValueError(f"Unknown variable {n.id}")
        if isinstance(n, ast.UnaryOp):
            val = _eval(n.operand)
            if isinstance(n.op, ast.UAdd):
                return val
            if isinstance(n.op, ast.USub):
                return -val
            raise ValueError("Unsupported unary op")
        if isinstance(n, ast.BinOp):
            left = _eval(n.left)
            right = _eval(n.right)
            if isinstance(n.op, ast.Add):
                return left + right
            if isinstance(n.op, ast.Sub):
                return left - right
            if isinstance(n.op, ast.Mult):
                return left * right
            if isinstance(n.op, ast.Div):
                return left / right if abs(right) > 1e-12 else 0.0
            if isinstance(n.op, ast.Pow):
                clamped = max(min(right, 12.0), -12.0)
                return float(left**clamped)
            if isinstance(n.op, ast.Mod):
                return left % right if abs(right) > 1e-12 else 0.0
            raise ValueError("Unsupported binary op")
        if isinstance(n, ast.Compare) and len(n.ops) == 1 and len(n.comparators) == 1:
            lv = _eval(n.left)
            rv = _eval(n.comparators[0])
            op = n.ops[0]
            if isinstance(op, ast.Gt):
                return 1.0 if lv > rv else 0.0
            if isinstance(op, ast.GtE):
                return 1.0 if lv >= rv else 0.0
            if isinstance(op, ast.Lt):
                return 1.0 if lv < rv else 0.0
            if isinstance(op, ast.LtE):
                return 1.0 if lv <= rv else 0.0
            if isinstance(op, ast.Eq):
                return 1.0 if abs(lv - rv) < 1e-9 else 0.0
            raise ValueError("Unsupported comparison")
        if isinstance(n, ast.IfExp):
            return _eval(n.body) if _eval(n.test) != 0.0 else _eval(n.orelse)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            fn = _SAFE_MATH_FUNCS.get(n.func.id)
            if fn is None:
                raise ValueError(f"Blocked function {n.func.id}")
            args = [_eval(a) for a in n.args]
            return float(fn(*args))
        raise ValueError("Disallowed AST node")

    try:
        result = _eval(node)
        if math.isnan(result) or math.isinf(result):
            return None
        return round(result, 6)
    except Exception:  # noqa: BLE001
        return None


class _GeneratedLabPayload(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    topic: str = Field(min_length=2, max_length=160)
    domain: str = Field(default="science", max_length=64)
    scene_spec: DynamicSceneSpec
    simulation_spec: DynamicSimulationSpec
    overview: str = ""
    intuition: str = ""
    real_world_applications: list[str] = Field(default_factory=list)
    interactive_tips: list[str] = Field(default_factory=list)


def _deterministic_math_wave_fallback(
    prompt: str, learner_level: str
) -> _GeneratedLabPayload | None:
    """Honest symbolic wave visualization when prompt is wave/Fourier math and LLM offline."""
    lower = prompt.lower()
    if not any(k in lower for k in ("fourier", "harmonic", "sine", "cosine", "wave", "signal")):
        return None

    return _GeneratedLabPayload(
        title="Fourier Harmonic Synthesis & Signal Spectrum",
        topic="Fourier Transform & Harmonic Decomposition",
        domain="mathematics",
        scene_spec=DynamicSceneSpec(
            visual_archetype="parametric_wave_analyzer",
            background_hex="#0B1220",
            camera_position=[0.0, 4.2, 10.5],
            ambient_light_intensity=0.85,
            components=[
                SceneComponentSpec(
                    id="composite_wave",
                    name="Composite Signal Wave f(t)",
                    role="primary_signal",
                    shape="parametric_wave",
                    position=[0.0, 1.3, 0.0],
                    geometry_params={
                        "harmonics": 4,
                        "points": 96,
                        "width": 8.0,
                        "tube_radius": 0.08,
                    },
                    color="#38BDF8",
                    emissive="#0284C7",
                    emissive_intensity=0.35,
                    animation={"wave_mode": "fourier", "speed_param": "frequency"},
                    description=(
                        "Superposition of odd/even sinusoidal harmonics controlled live by "
                        "frequency and harmonic count sliders."
                    ),
                    key_equation="f(t) = A * sum_{k=1..N} (1/k) * sin(k * omega * t)",
                ),
                SceneComponentSpec(
                    id="fundamental_phasor",
                    name="Fundamental Rotating Phasor Ring",
                    role="phasor_reference",
                    shape="orbital_ring",
                    position=[-3.8, -1.2, 0.0],
                    geometry_params={"radius": 1.1, "tube": 0.06},
                    color="#F59E0B",
                    emissive="#D97706",
                    emissive_intensity=0.3,
                    animation={"rotate_z": 1.4, "speed_param": "frequency"},
                    description="Represents angular velocity omega = 2*pi*f in the complex plane.",
                    key_equation="e^(i * omega * t) = cos(omega*t) + i*sin(omega*t)",
                ),
                SceneComponentSpec(
                    id="frequency_spectrum",
                    name="Frequency Domain Magnitude Bars",
                    role="spectrum_analyzer",
                    shape="bar_array",
                    position=[1.8, -1.4, 0.0],
                    geometry_params={"bars": 6, "spacing": 0.65, "bar_width": 0.36},
                    color="#10B981",
                    animation={"spectrum_mode": "harmonic_decay", "count_param": "harmonics"},
                    description="Discrete magnitude spectrum |F(k*omega)| decaying as 1/k.",
                    key_equation="|c_k| = A / k",
                ),
            ],
            axes_labels=["Time t / Harmonic Index k", "Amplitude |F(omega)|", "Phase Space"],
            supports_exploded_view=True,
            fidelity_disclaimer=(
                "Parametric Fourier synthesis engine computed mathematically; connect an AI "
                "provider key for open-ended non-mathematical 3D scene authoring."
            ),
        ),
        simulation_spec=DynamicSimulationSpec(
            parameters=[
                SimulationParameterSpec(
                    key="frequency",
                    label="Fundamental Frequency (f)",
                    unit="Hz",
                    min_value=0.5,
                    max_value=8.0,
                    step=0.25,
                    default_value=2.0,
                    description="Controls oscillation rate omega = 2*pi*f.",
                ),
                SimulationParameterSpec(
                    key="amplitude",
                    label="Base Amplitude (A)",
                    unit="V",
                    min_value=0.2,
                    max_value=3.0,
                    step=0.1,
                    default_value=1.2,
                    description="Scales peak signal energy.",
                ),
                SimulationParameterSpec(
                    key="harmonics",
                    label="Harmonic Terms (N)",
                    unit="terms",
                    min_value=1.0,
                    max_value=9.0,
                    step=1.0,
                    default_value=4.0,
                    description="Number of sinusoidal modes summed in the series.",
                ),
            ],
            outputs=[
                SimulationOutputFormulaSpec(
                    key="angular_freq",
                    label="Angular Frequency (omega)",
                    unit="rad/s",
                    expression="2 * pi * frequency",
                ),
                SimulationOutputFormulaSpec(
                    key="period_ms",
                    label="Fundamental Period (T)",
                    unit="ms",
                    expression="1000 / frequency",
                ),
                SimulationOutputFormulaSpec(
                    key="peak_power",
                    label="Relative Parseval Power",
                    unit="arb",
                    expression="0.5 * amplitude * amplitude * (1 + 0.25 * harmonics)",
                ),
            ],
            equations=[
                r"F(\omega) = \int_{-\infty}^{\infty} f(t) e^{-i\omega t}\,dt",
                r"f_N(t) = A \sum_{k=1}^{N} \frac{1}{k}\sin(2\pi k f t)",
            ],
            assumptions=[
                "Periodic real-valued time-domain signal",
                "Ideal linear harmonic superposition",
            ],
            chart_mode="line",
            chart_expression=(
                "amplitude * (sin(2 * pi * frequency * x) + "
                "(harmonics >= 2) * 0.5 * sin(4 * pi * frequency * x) + "
                "(harmonics >= 3) * 0.33 * sin(6 * pi * frequency * x))"
            ),
            chart_x_label="Time t (s)",
            chart_y_label="Amplitude f(t)",
        ),
        overview="Decompose a complex time-domain signal into sinusoidal frequency components.",
        intuition="Increasing frequency compresses oscillations; more harmonics sharpen edges.",
        real_world_applications=[
            "Audio compression (MP3/AAC)",
            "MRI image reconstruction",
            "5G OFDM modulation",
        ],
        interactive_tips=[
            "Increase Harmonic Terms (N) to watch Gibbs-like edge sharpening.",
            "Double Frequency to halve the fundamental period T.",
        ],
    )


_OUTER_SHELL_KEYWORDS = (
    "casing",
    "nacelle",
    "shroud",
    "housing",
    "shell",
    "outer_wall",
    "pericardium",
    "shield",
    "hull",
    "enclosure",
    "fairing",
)

_NON_PRIMITIVE_SHAPES = {
    "lathe_profile",
    "cutaway_shell",
    "radial_blades",
    "gear_wheel",
    "bearing_ring",
    "swept_tube",
    "organic_chamber",
    "helix_strand",
    "accretion_disk",
    "gravitational_lens",
    "polar_jet",
    "airflow_streamlines",
    "parametric_surface",
    "parametric_wave",
    "curve_tube",
}


def _normalize_vector(vec: list[float]) -> list[float]:
    if len(vec) != 3:
        return [0.0, 1.0, 0.0]
    mag = math.sqrt(sum(float(v) * float(v) for v in vec))
    if mag < 1e-6:
        return [0.0, 1.0, 0.0]
    return [round(float(v) / mag, 4) for v in vec]


def _normalize_and_enrich_scene_spec(
    spec: DynamicSceneSpec, *, domain: str, topic: str
) -> DynamicSceneSpec:
    """Ensure semantic hierarchy, explosion axes, cutaway casing metadata, and quality tier."""
    components = list(spec.components or [])
    subassemblies_seen: list[str] = list(spec.subassemblies or [])
    axis_hint = (
        "axial_x"
        if any(k in topic.lower() for k in ("engine", "turbine", "jet", "rocket", "pump"))
        else "radial"
    )

    is_bio = any(
        k in f"{domain} {topic}".lower()
        for k in ("bio", "heart", "cardiac", "anatomy", "med", "organ", "cell", "neuron")
    )

    enriched: list[SceneComponentSpec] = []
    has_cutaway_part = False
    for idx, comp in enumerate(components):
        comp_id_lower = f"{comp.id} {comp.name} {comp.role}".lower()
        is_outer_shell = any(k in comp_id_lower for k in _OUTER_SHELL_KEYWORDS)

        shape = comp.shape
        geom = dict(comp.geometry_params or {})
        rot = list(comp.rotation or [0.0, 0.0, 0.0])
        color = comp.color
        metalness = float(comp.metalness)
        roughness = float(comp.roughness)
        emissive_intensity = float(comp.emissive_intensity)
        hide_on_cutaway = bool(comp.hide_on_cutaway)
        cutaway_capable = bool(comp.cutaway_capable)

        # Biological anatomy guards: never use radial_blades/gear_wheel for valves or tin-can shells
        if is_bio:
            if "valve" in comp_id_lower and shape in {"radial_blades", "gear_wheel"}:
                shape = "torus"
                geom = {"radius": float(geom.get("tip_radius", 0.32)), "tube": 0.09}
            if is_outer_shell and shape == "cutaway_shell":
                shape = "organic_chamber"
                geom.setdefault("radius_x", float(geom.get("radius_outer", 1.35)))
                geom.setdefault("radius_y", float(geom.get("height", 2.0)) * 0.65)
                geom.setdefault("radius_z", float(geom.get("radius_outer", 1.35)) * 0.9)
            if is_outer_shell or "myocardium" in comp_id_lower or "pericardium" in comp_id_lower:
                hide_on_cutaway = True
                has_cutaway_part = True
            else:
                hide_on_cutaway = False
        else:
            if is_outer_shell and shape in {"cylinder", "cone_frustum"}:
                shape = "cutaway_shell"
                geom.setdefault("radius_outer", geom.get("radius_bottom", geom.get("radius", 1.5)))
                geom.setdefault("radius_inner", float(geom["radius_outer"]) * 0.88)
                geom.setdefault("height", geom.get("height", 2.4))
                geom.setdefault("arc_angle", 4.1)
                cutaway_capable = True
                has_cutaway_part = True
            elif is_outer_shell:
                hide_on_cutaway = True
                has_cutaway_part = True

        # Black hole event horizon must be pure light-absorbing black sphere
        if any(k in comp_id_lower for k in ("event_horizon", "singularity", "black_hole_core")):
            shape = "sphere"
            geom.setdefault("radius", 1.15)
            color = "#020617"
            metalness = 0.0
            roughness = 1.0
            emissive_intensity = 0.0

        # Ensure axial X alignment for propulsion shells & nozzles when left unrotated
        if axis_hint == "axial_x" and shape in {"cutaway_shell", "lathe_profile"}:
            if abs(rot[0]) < 0.05 and abs(rot[1]) < 0.05 and abs(rot[2]) < 0.05:
                rot = [0.0, 0.0, 1.5708]
            if shape == "lathe_profile" and not geom.get("profile"):
                geom["profile"] = [[0.92, -0.55], [0.82, 0.0], [0.56, 0.55]]

        raw_sub = comp.subassembly
        subassembly = (
            raw_sub
            if raw_sub and raw_sub != "primary"
            else (comp.role or f"stage_{(idx // 2) + 1}")
        )
        if subassembly not in subassemblies_seen:
            subassemblies_seen.append(subassembly)

        # Compute deterministic non-colliding separation vector & distance if omitted
        raw_offset = list(comp.exploded_offset or [0.0, 0.0, 0.0])
        sep_dir = list(comp.separation_direction or [0.0, 0.0, 0.0])
        sep_dist = float(comp.separation_distance or 0.0)
        offset_mag = math.sqrt(sum(float(v) * float(v) for v in raw_offset))

        if sep_dist <= 0.01 and offset_mag > 0.05:
            sep_dir = _normalize_vector(raw_offset)
            sep_dist = round(offset_mag, 3)
        elif sep_dist <= 0.01:
            if is_outer_shell:
                sep_dir = [0.0, 1.0, 0.0] if (idx % 2 == 0) else [0.0, -1.0, 0.0]
                sep_dist = 2.4
            elif axis_hint == "axial_x":
                centered = idx - (len(components) - 1) / 2.0
                sep_dir = [
                    1.0 if centered >= 0 else -1.0,
                    0.2 * math.sin(idx),
                    0.15 * math.cos(idx),
                ]
                sep_dir = _normalize_vector(sep_dir)
                sep_dist = round(0.75 + abs(centered) * 0.65, 3)
            else:
                angle = (idx / max(1, len(components))) * math.tau
                sep_dir = _normalize_vector(
                    [math.cos(angle), 0.35 * math.sin(idx * 1.3), math.sin(angle)]
                )
                sep_dist = round(1.2 + (idx % 3) * 0.45, 3)
        else:
            sep_dir = _normalize_vector(sep_dir)

        exploded_offset = [round(sep_dir[i] * sep_dist, 4) for i in range(3)]
        assembly_order = comp.assembly_order or (idx // 2) + 1

        enriched.append(
            comp.model_copy(
                update={
                    "shape": shape,
                    "geometry_params": geom,
                    "rotation": rot,
                    "color": color,
                    "metalness": metalness,
                    "roughness": roughness,
                    "emissive_intensity": emissive_intensity,
                    "subassembly": subassembly,
                    "assembly_order": assembly_order,
                    "separation_direction": sep_dir,
                    "separation_distance": sep_dist,
                    "exploded_offset": exploded_offset,
                    "cutaway_capable": cutaway_capable,
                    "hide_on_cutaway": hide_on_cutaway,
                }
            )
        )

    return spec.model_copy(
        update={
            "components": enriched,
            "subassemblies": subassemblies_seen,
            "supports_exploded_view": True,
            "supports_cutaway": bool(
                spec.supports_cutaway or has_cutaway_part or len(enriched) >= 5
            ),
        }
    )


def _classify_quality_tier(
    spec: DynamicSceneSpec, mesh_stats: dict[str, Any], gen_mode: str
) -> str:
    if spec.visual_archetype == "parametric_wave_analyzer" or gen_mode == "sympy_parametric_math":
        return "parametric_visualization"
    non_prim = sum(1 for c in spec.components if c.shape in _NON_PRIMITIVE_SHAPES)
    total_verts = int(mesh_stats.get("total_vertices") or 0)
    if total_verts >= 600 and (non_prim >= 1 or len(spec.components) >= 6):
        return "procedural_detailed_model"
    return "parametric_visualization"


class DynamicSceneGenerationService:
    """Generates multi-part 3D scene specs, real GLB assets, and parametric simulations."""

    @staticmethod
    async def generate(
        db: Session,
        user: User,
        *,
        prompt: str,
        session_id: uuid.UUID | None = None,
        learner_level: str | None = None,
        research_context: str = "",
        provider: str | None = None,
        model: str | None = None,
    ) -> tuple[DynamicLabExperience | None, bool, str | None]:
        profile = PersonalizationService.get_profile_dict(user, level_override=learner_level)
        guidance = PersonalizationService.format_prompt_guidance(profile)

        system_prompt = (
            "You are a Principal CAD & Scientific 3D Visualization Architect for LEARNVERSE.\n"
            "For ANY topic (turbofan jet engines, human heart, black holes, CRISPR, Fourier, "
            "electric motors, rockets, optics, cells), design a multi-subassembly 3D asset AND "
            "an interactive parametric simulation.\n"
            "AVOID crude toy blocks! Compose subjects from rich engineering, biological, "
            "astrophysical, or mathematical geometry with non-colliding separation vectors.\n\n"
            "RICH GEOMETRY VOCABULARY (use 10-20 hierarchical components):\n"
            '- "lathe_profile" (revolved profile: {"profile": [[r0,y0],...], "segments": 40})\n'
            '- "cutaway_shell" (open outer housing: {"radius_outer": float, '
            '"radius_inner": float, "height": float, "arc_angle": 4.1})\n'
            '- "radial_blades" (fan/compressor/turbine blades: {"blade_count": 12..24, '
            '"hub_radius": float, "tip_radius": float, "chord": float, "pitch": float})\n'
            '- "gear_wheel" ({"teeth": int, "radius": float, "thickness": float})\n'
            '- "bearing_ring" ({"radius": float, "ball_count": 12})\n'
            '- "swept_tube" / "curve_tube" (vessels, ducts: '
            '{"points": [[x,y,z],...], "tube_radius": float})\n'
            '- "organic_chamber" (anatomical lobes: '
            '{"radius_x": float, "radius_y": float, "radius_z": float})\n'
            '- "helix_strand" (DNA/coils: {"radius": float, "height": float, "turns": float})\n'
            '- "accretion_disk" (plasma disk: {"inner_radius": float, "outer_radius": float})\n'
            '- "gravitational_lens" (Einstein ring halo: {"radius": float, "tube": float})\n'
            '- "polar_jet" (bipolar plume cone: {"radius": float, "height": float})\n'
            '- "airflow_streamlines" (flow stream: '
            '{"count": 6, "length": float, "radius": float})\n'
            '- "parametric_wave" / "parametric_surface" / "bar_array" / '
            '"particle_ring" / "orbital_ring"\n'
            '- "sphere", "cylinder", "cone", "cone_frustum", "box", "torus" '
            "(for small cores/shafts)\n\n"
            "CRITICAL HIERARCHY & MATERIALS:\n"
            "- Group components with `subassembly` (e.g. 'fan_intake', 'combustor') "
            "and `assembly_order` (integer stage 1..6).\n"
            "- Set `separation_direction: [dx, dy, dz]` and `separation_distance: float` "
            "so exploded view separates subassemblies cleanly WITHOUT colliding.\n"
            '- Mark outer casings as `shape: "cutaway_shell"` (coaxial rotation '
            "`[0, 0, 1.5708]` for horizontal jet engines). NEVER use `radial_blades` "
            "or `cutaway_shell` on biological hearts/organs — use `organic_chamber`, "
            "`swept_tube`, and `torus` valve rings! Use pure black `sphere` for "
            "black hole event horizons.\n"
            "- Use realistic PBR `metalness` (0.0..0.92), `roughness` (0.12..0.85), `clearcoat`.\n"
            "- Formula `expression` MUST use ONLY parameter keys + basic arithmetic + "
            "pi/e/sin/cos/tan/sqrt/exp/log/pow/abs.\n\n"
            "Return JSON matching:\n"
            "{\n"
            '  "title": "...", "topic": "...", "domain": "...",\n'
            '  "scene_spec": {"visual_archetype": "...", "background_hex": "#0B1220", '
            '"camera_position": [6.5, 4.2, 7.5], "ambient_light_intensity": 0.9, '
            '"subassemblies": ["..."], "supports_exploded_view": true, '
            '"supports_cutaway": true, "components": [...], "axes_labels": [...], '
            '"fidelity_disclaimer": "..."},\n'
            '  "simulation_spec": {"parameters": [{"key": "...", "label": "...", '
            '"unit": "...", "min_value": 1, "max_value": 10, "step": 0.5, '
            '"default_value": 3, "description": "..."}], '
            '"outputs": [{"key": "...", "label": "...", "unit": "...", '
            '"expression": "...", "description": "..."}], '
            '"equations": ["LaTeX"], "assumptions": ["..."], '
            '"chart_mode": "line|spectrum|none", '
            '"chart_expression": "optional expr in x", '
            '"chart_x_label": "x", "chart_y_label": "y"},\n'
            '  "overview": "...", "intuition": "...", '
            '"real_world_applications": ["..."], "interactive_tips": ["..."]\n'
            "}"
        )
        user_prompt = (
            f"{guidance}\n"
            f"{research_context}\n"
            f"Build an accurate, engineering-grade interactive 3D Lab model for:\n{prompt}\n"
            "Use revolved profiles, radial blades, cutaway housings, swept vessels/ducts, "
            "or astrophysics shaders where appropriate. Give each component accurate PBR "
            "material properties, placement, description, and key equation."
        )

        payload, resolved, err = await PersonalizationService.call_structured_llm(
            db,
            user,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema=_GeneratedLabPayload,
            provider=provider,
            model=model,
            temperature=0.25,
        )
        gen_mode = f"ai_procedural_spec:{resolved.provider}:{resolved.model}"
        if payload is None:
            fallback = _deterministic_math_wave_fallback(prompt, profile["learner_level"])
            if fallback is None:
                return None, resolved.configured, err
            payload = fallback
            gen_mode = "sympy_parametric_math"

        normalized_scene = _normalize_and_enrich_scene_spec(
            payload.scene_spec, domain=payload.domain, topic=payload.topic
        )
        glb_bytes, mesh_stats = ProceduralGLBMeshBuilder.build_glb_bytes(normalized_scene)
        quality_tier = _classify_quality_tier(normalized_scene, mesh_stats, gen_mode)
        normalized_scene = normalized_scene.model_copy(
            update={"quality_tier": quality_tier, "mesh_stats": mesh_stats}
        )

        safe_slug_base = (
            "".join(ch if ch.isalnum() else "-" for ch in payload.topic.lower()).strip("-")[:48]
            or "model"
        )
        asset_id = uuid.uuid4()
        glb_storage_key, checksum = get_object_storage().put_bytes(
            key_prefix=f"assets_3d/{user.id}",
            filename=f"{safe_slug_base}.glb",
            content=glb_bytes,
        )

        asset_row = ThreeDAsset(
            id=asset_id,
            user_id=user.id,
            slug=f"{safe_slug_base}-{asset_id.hex[:8]}",
            title=sanitize_user_text(payload.title)[:160],
            category=sanitize_user_text(payload.domain)[:80],
            format="glb",
            storage_key=glb_storage_key,
            status="ready",
            metadata_json={
                "quality_tier": quality_tier,
                "mesh_stats": mesh_stats,
                "checksum_sha256": checksum,
                "generation_mode": gen_mode,
                "topic": sanitize_user_text(payload.topic)[:175],
            },
        )
        db.add(asset_row)

        default_params = {p.key: p.default_value for p in payload.simulation_spec.parameters}
        record = DynamicLabExperience(
            user_id=user.id,
            session_id=session_id,
            title=sanitize_user_text(payload.title)[:210],
            prompt=sanitize_user_text(prompt),
            topic=sanitize_user_text(payload.topic)[:175],
            domain=sanitize_user_text(payload.domain)[:60],
            learner_level=profile["learner_level"],
            generation_mode=gen_mode,
            quality_tier=quality_tier,
            asset_id=asset_id,
            glb_storage_key=glb_storage_key,
            scene_spec_json=normalized_scene.model_dump(),
            simulation_spec_json=payload.simulation_spec.model_dump(),
            explanations_json={
                "overview": payload.overview,
                "intuition": payload.intuition,
                "real_world_applications": payload.real_world_applications,
                "interactive_tips": payload.interactive_tips,
                "provider_used": resolved.provider if resolved.configured else None,
                "model_used": resolved.model if resolved.configured else None,
            },
            saved_params_json={
                "parameters": default_params,
                "exploded_factor": 0.0,
                "cutaway_enabled": False,
                "assembly_stage": None,
                "selected_component_id": (
                    normalized_scene.components[0].id if normalized_scene.components else None
                ),
            },
        )
        db.add(record)
        db.commit()
        db.refresh(record)

        if session_id is not None:
            try:
                sess = LearningContextService.get_user_session(db, user, session_id)
                LearningContextService.link_module_artifact(db, sess, scene_id=record.id)
            except NotFoundError:
                pass

        LearningContextService.upsert_library_item(
            db,
            user,
            item_type="scene_3d",
            title=record.title,
            topic_label=record.topic,
            summary=payload.overview[:400],
            reference_id=str(record.id),
            session_id=session_id,
            reopen_route=f"/lab?scene={record.id}"
            + (f"&session={session_id}" if session_id else ""),
            tags=["3d_lab", record.domain],
        )
        return record, resolved.configured, err

    @staticmethod
    def list_user_scenes(db: Session, user: User, limit: int = 30) -> list[DynamicLabExperience]:
        return list(
            db.scalars(
                select(DynamicLabExperience)
                .where(DynamicLabExperience.user_id == user.id)
                .order_by(desc(DynamicLabExperience.updated_at))
                .limit(limit)
            ).all()
        )

    @staticmethod
    def get_user_scene(db: Session, user: User, scene_id: uuid.UUID) -> DynamicLabExperience:
        scene = db.scalar(
            select(DynamicLabExperience).where(
                DynamicLabExperience.id == scene_id,
                DynamicLabExperience.user_id == user.id,
            )
        )
        if not scene:
            raise NotFoundError("Dynamic 3D lab scene not found.")
        return scene

    @staticmethod
    def update_state(
        db: Session, user: User, scene_id: uuid.UUID, payload: DynamicLabStateUpdate
    ) -> DynamicLabExperience:
        scene = DynamicSceneGenerationService.get_user_scene(db, user, scene_id)
        saved = dict(scene.saved_params_json or {})
        if payload.parameters is not None:
            saved["parameters"] = payload.parameters
        if payload.exploded_factor is not None:
            saved["exploded_factor"] = payload.exploded_factor
        if payload.cutaway_enabled is not None:
            saved["cutaway_enabled"] = payload.cutaway_enabled
        if "assembly_stage" in payload.model_fields_set:
            saved["assembly_stage"] = payload.assembly_stage
        if payload.selected_component_id is not None:
            saved["selected_component_id"] = payload.selected_component_id
        scene.saved_params_json = saved
        db.commit()
        db.refresh(scene)
        return scene

    @staticmethod
    def get_or_build_glb(db: Session, user: User, scene_id: uuid.UUID) -> tuple[bytes, str]:
        scene = DynamicSceneGenerationService.get_user_scene(db, user, scene_id)
        storage = get_object_storage()
        if scene.glb_storage_key:
            path = storage.resolve_local_path(scene.glb_storage_key)
            if path and path.exists():
                safe_name = (
                    "".join(ch if ch.isalnum() else "-" for ch in scene.topic.lower()).strip("-")[
                        :48
                    ]
                    or "model"
                )
                return path.read_bytes(), f"{safe_name}.glb"
        spec = DynamicSceneSpec.model_validate(scene.scene_spec_json or {})
        glb_bytes, mesh_stats = ProceduralGLBMeshBuilder.build_glb_bytes(spec)
        safe_name = (
            "".join(ch if ch.isalnum() else "-" for ch in scene.topic.lower()).strip("-")[:48]
            or "model"
        )
        key, _ = storage.put_bytes(
            key_prefix=f"assets_3d/{user.id}",
            filename=f"{safe_name}.glb",
            content=glb_bytes,
        )
        scene.glb_storage_key = key
        updated_spec = spec.model_copy(update={"mesh_stats": mesh_stats})
        scene.scene_spec_json = updated_spec.model_dump()
        db.commit()
        return glb_bytes, f"{safe_name}.glb"

    @staticmethod
    def delete_user_scene(db: Session, user: User, scene_id: uuid.UUID) -> None:
        scene = DynamicSceneGenerationService.get_user_scene(db, user, scene_id)
        db.delete(scene)
        db.commit()

    @staticmethod
    def evaluate_simulation(
        scene: DynamicLabExperience, overrides: dict[str, float]
    ) -> DynamicLabEvaluateResponse:
        sim_spec = DynamicSimulationSpec.model_validate(scene.simulation_spec_json or {})
        resolved_params: dict[str, float] = {}
        for p in sim_spec.parameters:
            raw = overrides.get(p.key, p.default_value)
            clamped = max(p.min_value, min(p.max_value, float(raw)))
            resolved_params[p.key] = round(clamped, 6)

        computed_outputs: dict[str, Any] = {}
        for out in sim_spec.outputs:
            val = safe_eval_math_expression(out.expression, resolved_params)
            computed_outputs[out.key] = {
                "label": out.label,
                "unit": out.unit,
                "value": val,
                "expression": out.expression,
            }

        chart_series: list[dict[str, float]] = []
        if sim_spec.chart_mode != "none" and sim_spec.chart_expression:
            for idx in range(41):
                x_val = idx * 0.05 if sim_spec.chart_mode == "line" else float(idx + 1)
                vars_with_x = {**resolved_params, "x": x_val, "t": x_val}
                y_val = safe_eval_math_expression(sim_spec.chart_expression, vars_with_x)
                if y_val is not None:
                    chart_series.append({"x": round(x_val, 3), "y": y_val})

        interpretation = (
            f"Evaluated {len(computed_outputs)} formulas for {scene.topic} with "
            + ", ".join(f"{k}={v}" for k, v in resolved_params.items())
            + "."
        )
        return DynamicLabEvaluateResponse(
            parameters=resolved_params,
            computed_outputs=computed_outputs,
            chart_series=chart_series,
            interpretation=interpretation,
        )
