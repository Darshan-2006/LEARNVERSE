"""Complete Prompt 03 Video Generation Pipeline (Stages 1–9).

Stages:
  queued -> analysing -> planning -> storyboarding -> generating_assets
  -> generating_narration -> composing -> rendering -> quality_checking
  -> completed | failed | cancelled

Strict security rules:
  - Never executes arbitrary Python/JS/FFmpeg strings emitted by an LLM.
  - Validates all storyboards against Pydantic `StoryboardSpec`.
  - Runs rendering in isolated temporary workspaces and cleans temp artifacts cleanly.
  - Reports real TTS/Manim/FFmpeg availability honestly (no fake audio or silent pass).
"""

from __future__ import annotations

import logging
import re
import tempfile
import threading
import uuid
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field
from pydantic import ValidationError as PydanticValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.core.security import sanitize_user_text
from app.integrations.media_pipeline import (
    HybridRemotionComposer,
    MultiProviderTTSService,
    SafeManimRenderer,
    SubprocessFFmpegMuxer,
)
from app.integrations.storage import get_object_storage
from app.integrations.webgl_video_renderer import HeadlessWebGLVideoRenderer
from app.models.document import Document
from app.models.learning import BackgroundJob, LearningEvent
from app.models.lesson import Lesson, LessonAsset, LessonChapter, LessonScene
from app.models.tutor import Conversation
from app.models.user import User
from app.services.rag_service import retrieve_user_context
from app.services.video_qa_service import VisualQualityAuditService

logger = logging.getLogger(__name__)

_RENDER_CANCEL_FLAGS: dict[str, threading.Event] = {}
_RENDER_SEMAPHORE: threading.Semaphore | None = None


def _get_render_semaphore() -> threading.Semaphore:
    global _RENDER_SEMAPHORE
    if _RENDER_SEMAPHORE is None:
        _RENDER_SEMAPHORE = threading.Semaphore(max(1, get_settings().max_concurrent_renders))
    return _RENDER_SEMAPHORE


def request_lesson_render_cancel(lesson_id: uuid.UUID) -> bool:
    ev = _RENDER_CANCEL_FLAGS.get(str(lesson_id))
    if ev is not None:
        ev.set()
        return True
    return False


class StoryboardSceneSpec(BaseModel):
    scene_id: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=2, max_length=160)
    narration: str = Field(min_length=5, max_length=2500)
    on_screen_text: str = Field(min_length=2, max_length=600)
    visual_description: str = Field(min_length=2, max_length=800)
    visual_type: Literal[
        "remotion_title",
        "manim_equation",
        "manim_graph",
        "diagram_flow",
        "three_d_concept",
        "recap_cards",
    ] = "diagram_flow"
    animation_instructions: str = Field(default="Smooth reveal and vector callout", max_length=400)
    duration_seconds: int = Field(default=5, ge=3, le=60)
    required_assets: list[str] = Field(default_factory=list)
    formulas: list[str] = Field(default_factory=list)
    source_references: list[dict[str, Any]] = Field(default_factory=list)
    transition: Literal["fade", "slide", "cut", "dissolve"] = "fade"
    camera_shot: str = Field(default="orbit_slow", max_length=48)
    animation_mode: str = Field(default="orbit", max_length=48)
    focus_component_id: str | None = Field(default=None, max_length=64)
    cutaway: bool = False
    exploded_factor: float = Field(default=0.0, ge=0.0, le=2.0)
    visual_treatment: str = Field(default="documentary_3d", max_length=64)


class StoryboardSpec(BaseModel):
    title: str = Field(min_length=2, max_length=220)
    subject_area: str = Field(default="General Science", max_length=80)
    learning_objectives: list[str] = Field(default_factory=list)
    prerequisites: list[str] = Field(default_factory=list)
    key_formulas: list[str] = Field(default_factory=list)
    recap: str = Field(default="")
    source_citations: list[dict[str, Any]] = Field(default_factory=list)
    scenes: list[StoryboardSceneSpec] = Field(min_length=2, max_length=12)


def _infer_subject_domain(topic_text: str) -> str:
    low = topic_text.lower()
    if any(
        k in low
        for k in (
            "derivative",
            "integral",
            "matrix",
            "eigen",
            "calculus",
            "equation",
            "theorem",
            "fourier",
        )
    ):
        return "Mathematics"
    if any(
        k in low
        for k in (
            "jet",
            "turbofan",
            "turbine",
            "rocket",
            "motor",
            "engine",
            "gear",
            "aerospace",
            "propulsion",
        )
    ):
        return "Engineering & Propulsion"
    if any(
        k in low
        for k in (
            "orbit",
            "gravity",
            "black hole",
            "wave",
            "projectile",
            "circuit",
            "harmonic",
            "quantum",
            "force",
        )
    ):
        return "Physics & Astronomy"
    if any(
        k in low
        for k in ("molecule", "atom", "bond", "reaction", "orbital", "valence", "chemistry")
    ):
        return "Chemistry"
    if any(
        k in low
        for k in (
            "dna",
            "cell",
            "neuron",
            "helix",
            "protein",
            "synapse",
            "biology",
            "heart",
            "cardiac",
        )
    ):
        return "Biology & Medicine"
    if any(k in low for k in ("tree", "graph", "algorithm", "neural", "sort", "network", "cpu")):
        return "Computer Science"
    return "General Academic"


def _default_formulas_for_topic(topic_text: str, domain: str) -> list[str]:
    low = topic_text.lower()
    if "fourier" in low or "harmonic" in low:
        return [
            r"F(\omega) = \int f(t) e^{-i\omega t} dt",
            r"f_N(t) = A \sum (1/k) \sin(k \omega t)",
        ]
    if "derivative" in low or "tangent" in low or "gradient" in low:
        return ["f'(x) = lim(h->0) [f(x+h) - f(x)] / h", "D_u f = grad(f) . u"]
    if "jet" in low or "turbofan" in low or "turbine" in low or "engine" in low:
        return ["F = m_dot * (v_exhaust - v_flight)", "eta_thermal = 1 - 1 / r_p^((gamma-1)/gamma)"]
    if "black hole" in low or "gravity" in low or "orbit" in low:
        return ["r_s = 2GM / c^2", "T = 2*pi * sqrt(a^3 / GM)"]
    if "eigen" in low or "matrix" in low:
        return ["A v = lambda v", "det(A - lambda*I) = 0"]
    if "wave" in low:
        return ["z(x,t) = A * sin(kx - omega*t)", "lambda = 2*pi / k"]
    if "circuit" in low or "ohm" in low:
        return ["V = I * R", "tau = R * C"]
    if "heart" in low or "cardiac" in low:
        return ["CO = HR * SV", "MAP = CO * SVR"]
    if domain == "Chemistry":
        return ["PV = nRT", "Delta G = Delta H - T * Delta S"]
    if domain.startswith("Biology"):
        return ["L_DNA = (N_bp - 1) * 0.34 nm", "CO = HR * SV"]
    return ["Key Relation: Cause -> Mechanism -> Observable"]


def _synthesize_fallback_3d_scene_spec(
    title: str, topic_prompt: str, domain: str
) -> dict[str, Any]:
    """Build procedural 3D scene spec for WebGL video rendering when no Lab scene is attached."""
    low = f"{title} {topic_prompt}".lower()
    if any(k in low for k in ("jet", "turbofan", "turbine", "engine", "propulsion")):
        return {
            "visual_archetype": "turbofan_cutaway_propulsion",
            "background_hex": "#070D19",
            "camera_position": [6.8, 3.6, 7.6],
            "components": [
                {
                    "id": "outer_nacelle",
                    "name": "Outer Bypass Nacelle Casing",
                    "role": "outer_housing",
                    "shape": "cutaway_shell",
                    "position": [0.0, 0.0, 0.0],
                    "rotation": [0.0, 0.0, 1.5708],
                    "scale": [1.0, 1.0, 1.0],
                    "exploded_offset": [0.0, 2.2, 0.0],
                    "geometry_params": {
                        "radius_outer": 1.65,
                        "radius_inner": 1.44,
                        "height": 5.2,
                        "arc_angle": 4.05,
                    },
                    "color": "#64748B",
                    "metalness": 0.82,
                    "roughness": 0.28,
                    "hide_on_cutaway": False,
                },
                {
                    "id": "intake_fan",
                    "name": "High-Bypass Titan Fan Stage",
                    "role": "fan_intake",
                    "shape": "radial_blades",
                    "position": [-2.1, 0.0, 0.0],
                    "rotation": [0.0, 0.0, 0.0],
                    "scale": [1.0, 1.0, 1.0],
                    "exploded_offset": [-2.2, 0.0, 0.0],
                    "geometry_params": {
                        "blade_count": 20,
                        "hub_radius": 0.42,
                        "tip_radius": 1.38,
                        "chord": 0.32,
                        "pitch": 0.48,
                    },
                    "color": "#38BDF8",
                    "metalness": 0.88,
                    "roughness": 0.18,
                    "animation": {"rotate_x": 2.4},
                },
                {
                    "id": "compressor_rotor",
                    "name": "Multi-Stage Axial Compressor",
                    "role": "compressor",
                    "shape": "radial_blades",
                    "position": [-0.7, 0.0, 0.0],
                    "rotation": [0.0, 0.0, 0.0],
                    "scale": [1.0, 1.0, 1.0],
                    "exploded_offset": [-0.8, 0.35, 0.0],
                    "geometry_params": {
                        "blade_count": 18,
                        "hub_radius": 0.34,
                        "tip_radius": 0.96,
                        "chord": 0.24,
                        "pitch": 0.55,
                    },
                    "color": "#94A3B8",
                    "metalness": 0.86,
                    "roughness": 0.2,
                    "animation": {"rotate_x": 3.2},
                },
                {
                    "id": "combustor_chamber",
                    "name": "Annular Combustion Chamber",
                    "role": "combustor",
                    "shape": "torus",
                    "position": [0.55, 0.0, 0.0],
                    "rotation": [0.0, 1.5708, 0.0],
                    "scale": [1.0, 1.0, 1.0],
                    "exploded_offset": [0.5, -0.35, 0.0],
                    "geometry_params": {"radius": 0.72, "tube": 0.24},
                    "color": "#F97316",
                    "emissive": "#EA580C",
                    "emissive_intensity": 0.55,
                    "metalness": 0.35,
                    "roughness": 0.32,
                },
                {
                    "id": "turbine_stage",
                    "name": "High-Pressure Turbine Rotor",
                    "role": "turbine",
                    "shape": "radial_blades",
                    "position": [1.65, 0.0, 0.0],
                    "rotation": [0.0, 0.0, 0.0],
                    "scale": [1.0, 1.0, 1.0],
                    "exploded_offset": [1.4, 0.0, 0.0],
                    "geometry_params": {
                        "blade_count": 16,
                        "hub_radius": 0.32,
                        "tip_radius": 0.92,
                        "chord": 0.22,
                        "pitch": -0.52,
                    },
                    "color": "#FBBF24",
                    "metalness": 0.85,
                    "roughness": 0.22,
                    "animation": {"rotate_x": 3.6},
                },
                {
                    "id": "exhaust_nozzle",
                    "name": "Convergent Exhaust Nozzle",
                    "role": "nozzle",
                    "shape": "lathe_profile",
                    "position": [2.55, 0.0, 0.0],
                    "rotation": [0.0, 0.0, 1.5708],
                    "scale": [1.0, 1.0, 1.0],
                    "exploded_offset": [2.4, 0.0, 0.0],
                    "geometry_params": {"profile": [[0.92, -0.55], [0.78, 0.0], [0.56, 0.6]]},
                    "color": "#475569",
                    "metalness": 0.88,
                    "roughness": 0.25,
                },
            ],
        }
    if any(k in low for k in ("black hole", "accretion", "schwarzschild", "relativ")):
        return {
            "visual_archetype": "relativistic_black_hole",
            "background_hex": "#040711",
            "camera_position": [6.8, 3.2, 7.6],
            "components": [
                {
                    "id": "event_horizon",
                    "name": "Event Horizon Shadow Sphere",
                    "role": "singularity_horizon",
                    "shape": "sphere",
                    "position": [0.0, 0.0, 0.0],
                    "geometry_params": {"radius": 1.15},
                    "color": "#020617",
                    "metalness": 0.1,
                    "roughness": 0.9,
                },
                {
                    "id": "einstein_lens",
                    "name": "Gravitational Lensing Photon Ring",
                    "role": "lensing_halo",
                    "shape": "gravitational_lens",
                    "position": [0.0, 0.0, 0.0],
                    "geometry_params": {"radius": 1.55, "tube": 0.14},
                    "color": "#FDE68A",
                },
                {
                    "id": "accretion_plasma",
                    "name": "Relativistic Accretion Disk",
                    "role": "accretion_disk",
                    "shape": "accretion_disk",
                    "position": [0.0, 0.0, 0.0],
                    "geometry_params": {"inner_radius": 1.45, "outer_radius": 4.4},
                    "color": "#F59E0B",
                },
                {
                    "id": "polar_jets",
                    "name": "Relativistic Bipolar Jets",
                    "role": "polar_jet",
                    "shape": "polar_jet",
                    "position": [0.0, 0.0, 0.0],
                    "geometry_params": {"radius": 0.42, "height": 3.1},
                    "color": "#60A5FA",
                },
            ],
        }
    if any(k in low for k in ("fourier", "harmonic", "spectrum", "fft", "frequency", "wave")):
        return {
            "visual_archetype": "fourier_harmonic_analyzer",
            "background_hex": "#07101E",
            "camera_position": [6.4, 3.8, 6.8],
            "components": [
                {
                    "id": "superposition_wave",
                    "name": "Synthesized Square-Wave Superposition",
                    "role": "waveform",
                    "shape": "parametric_wave",
                    "position": [0.0, 0.9, 0.0],
                    "exploded_offset": [0.0, 1.5, 0.0],
                    "geometry_params": {
                        "amplitude": 0.85,
                        "frequency": 1.0,
                        "harmonics": 4,
                        "length": 5.2,
                    },
                    "color": "#38BDF8",
                    "metalness": 0.35,
                    "roughness": 0.25,
                    "animation": {"oscillate_y": 0.25},
                },
                {
                    "id": "frequency_spectrum",
                    "name": "Harmonic Frequency Magnitude Spectrum (1/k)",
                    "role": "spectrum",
                    "shape": "bar_array",
                    "position": [0.0, -1.05, 0.0],
                    "exploded_offset": [0.0, -1.35, 0.0],
                    "geometry_params": {
                        "count": 7,
                        "bars": 7,
                        "heights": [1.85, 0.2, 0.68, 0.15, 0.42, 0.1, 0.28],
                        "spacing": 0.65,
                    },
                    "color": "#10B981",
                    "metalness": 0.6,
                    "roughness": 0.28,
                },
                {
                    "id": "phasor_ring",
                    "name": "Complex Plane Rotating Phasor Ring",
                    "role": "phasor",
                    "shape": "orbital_ring",
                    "position": [-2.7, 0.85, 0.0],
                    "rotation": [0.0, 1.5708, 0.0],
                    "exploded_offset": [-1.8, 0.6, 0.0],
                    "geometry_params": {"radius": 1.05, "tube": 0.06},
                    "color": "#F59E0B",
                    "animation": {"rotate_x": 1.8},
                },
            ],
        }
    # Generic multi-part domain educational scene
    return {
        "visual_archetype": "scientific_procedural_assembly",
        "background_hex": "#0B1220",
        "camera_position": [6.2, 3.6, 6.8],
        "components": [
            {
                "id": "outer_housing",
                "name": f"{title[:34]} Outer Boundary",
                "role": "boundary",
                "shape": "cutaway_shell",
                "position": [0.0, 0.0, 0.0],
                "exploded_offset": [0.0, 1.8, 0.0],
                "geometry_params": {
                    "radius_outer": 1.55,
                    "radius_inner": 1.38,
                    "height": 2.4,
                    "arc_angle": 4.1,
                },
                "color": "#64748B",
                "metalness": 0.65,
                "roughness": 0.3,
            },
            {
                "id": "primary_core",
                "name": f"{title[:34]} Core",
                "role": "core",
                "shape": "organic_chamber" if "Bio" in domain else "lathe_profile",
                "position": [0.0, 0.0, 0.0],
                "exploded_offset": [-1.2, 0.0, 0.0],
                "geometry_params": {"radius_x": 0.72, "radius_y": 0.95, "radius_z": 0.72},
                "color": "#FB7185" if "Bio" in domain else "#38BDF8",
                "metalness": 0.25 if "Bio" in domain else 0.75,
                "roughness": 0.4 if "Bio" in domain else 0.25,
            },
            {
                "id": "field_ring",
                "name": "Harmonic Field Ring",
                "role": "interaction",
                "shape": "torus",
                "position": [0.0, 0.0, 0.0],
                "rotation": [1.0, 0.3, 0.0],
                "exploded_offset": [1.4, 0.4, 0.0],
                "geometry_params": {"radius": 1.9, "tube": 0.09},
                "color": "#F59E0B",
                "animation": {"rotate_y": 0.9},
            },
        ],
    }


def _build_grounded_storyboard(
    *,
    title: str,
    topic_prompt: str,
    learning_question: str | None,
    difficulty: str,
    target_duration_minutes: int,
    source_docs_excerpts: list[dict[str, Any]],
    conversation_summary: str | None,
    scene_components: list[dict[str, Any]] | None = None,
) -> StoryboardSpec:
    """Construct a structured, multi-shot cinematic StoryboardSpec."""
    domain = _infer_subject_domain(f"{title} {topic_prompt}")
    formulas = _default_formulas_for_topic(f"{title} {topic_prompt}", domain)
    citations = [
        {
            "document_id": ex.get("document_id"),
            "document_title": ex.get("document_title"),
            "page_number": ex.get("page_number"),
            "excerpt": str(ex.get("content", ""))[:180],
        }
        for ex in source_docs_excerpts[:3]
    ]

    comps = scene_components or []
    lead_comp = comps[0] if comps else {}
    focus_comp = comps[min(1, len(comps) - 1)] if comps else {}
    lead_id = str(lead_comp.get("id") or "") or None
    focus_id = str(focus_comp.get("id") or "") or None
    comp_summary = ", ".join(str(c.get("name", "")) for c in comps[:4])

    per_sec = max(4, min(6, (max(24, target_duration_minutes * 4)) // 6))
    lead_excerpt = (
        str(source_docs_excerpts[0]["content"])[:160].strip() if source_docs_excerpts else ""
    )
    convo_snippet = (conversation_summary or "").strip()[:160]
    hook_text = (
        learning_question
        or f"How do the hidden structures inside {title} produce its real-world behavior?"
    )

    is_math_heavy = domain == "Mathematics" or any(
        k in f"{title} {topic_prompt}".lower()
        for k in ("fourier", "derivative", "integral", "equation")
    )

    scenes = [
        StoryboardSceneSpec(
            scene_id="scene-1",
            title=f"Overview: Inside {title[:56]}",
            narration=(
                f"Welcome to this {difficulty} documentary exploration of {title}. {hook_text}"
            ),
            on_screen_text=f"{title} — Architectural & Physical Overview",
            visual_description=(
                "Wide establishing WebGL 3D camera sweep over the complete multi-part system."
            ),
            visual_type="three_d_concept" if not is_math_heavy else "remotion_title",
            animation_instructions="Wide establishing camera sweep with ambient rim lighting.",
            duration_seconds=per_sec,
            required_assets=["webgl_3d_render"] if not is_math_heavy else ["typography_card"],
            formulas=[],
            source_references=citations[:1],
            transition="fade",
            camera_shot="wide_establishing",
            animation_mode="orbit",
            focus_component_id=lead_id,
            cutaway=False,
            exploded_factor=0.0,
            visual_treatment="documentary_3d",
        ),
        StoryboardSceneSpec(
            scene_id="scene-2",
            title="Cutaway: Internal Architecture",
            narration=(
                f"Peeling back the outer casing exposes how "
                f"{comp_summary or 'the internal subassemblies'} work together seamlessly."
            ),
            on_screen_text=f"Cutaway View · {comp_summary or 'Internal Subassemblies'}",
            visual_description=(
                "Cross-section cutaway view slicing open the shell to reveal internal stages."
            ),
            visual_type="three_d_concept",
            animation_instructions=(
                "Activate cutaway cross-section and glide across internal core components."
            ),
            duration_seconds=per_sec,
            required_assets=["webgl_3d_cutaway"],
            formulas=formulas[:1],
            source_references=citations[:1],
            transition="dissolve",
            camera_shot="cutaway_view",
            animation_mode="orbit",
            focus_component_id=focus_id,
            cutaway=True,
            exploded_factor=0.0,
            visual_treatment="cutaway_engineering",
        ),
        StoryboardSceneSpec(
            scene_id="scene-3",
            title="Exploded Assembly & Flow",
            narration=(
                "In exploded view, each subsystem separates along its mechanical axis, "
                "clarifying how energy, matter, or information flows from stage to stage."
            ),
            on_screen_text="Exploded Sequence · Semantic Subassembly Separation",
            visual_description="Animated 3D exploded reveal separating subassemblies cleanly.",
            visual_type="three_d_concept",
            animation_instructions="Animate exploded_factor 0.0 -> 1.35 while rotating gently.",
            duration_seconds=per_sec,
            required_assets=["webgl_3d_exploded"],
            formulas=[],
            source_references=citations,
            transition="slide",
            camera_shot="exploded_reveal",
            animation_mode="explode_sweep",
            focus_component_id=lead_id,
            cutaway=False,
            exploded_factor=1.25,
            visual_treatment="exploded_breakdown",
        ),
        StoryboardSceneSpec(
            scene_id="scene-4",
            title="Governing Physics & Mathematics",
            narration=(
                f"Mathematically, {title} is governed by {formulas[0]}. "
                f"{lead_excerpt or convo_snippet or 'Equations link geometry to dynamics.'}"
            ),
            on_screen_text=f"{formulas[0]}",
            visual_description="Manim CE animated mathematical derivation and curve morph.",
            visual_type="manim_graph",
            animation_instructions="Plot and morph mathematical curves dynamically using Manim CE.",
            duration_seconds=per_sec,
            required_assets=["manim_animation"],
            formulas=formulas,
            source_references=citations,
            transition="fade",
            camera_shot="wide_establishing",
            animation_mode="manim_plot",
            focus_component_id=None,
            cutaway=False,
            exploded_factor=0.0,
            visual_treatment="manim_mathematical",
        ),
        StoryboardSceneSpec(
            scene_id="scene-5",
            title=f"Close-Up: {str(focus_comp.get('name') or 'Critical Core')[:44]}",
            narration=(
                f"Zooming into {focus_comp.get('name') or 'the active core'} reveals "
                "the primary interaction zone where key state changes occur."
            ),
            on_screen_text=f"Macro Focus · {focus_comp.get('name') or 'Active Mechanism'}",
            visual_description="Tight macro close-up camera orbit locked onto key subsystem.",
            visual_type="three_d_concept" if not is_math_heavy else "manim_equation",
            animation_instructions="Macro close-up camera orbit targeting key active component.",
            duration_seconds=per_sec,
            required_assets=["webgl_3d_macro"],
            formulas=formulas[:1],
            source_references=citations,
            transition="dissolve",
            camera_shot="macro_closeup",
            animation_mode="orbit",
            focus_component_id=focus_id,
            cutaway=True,
            exploded_factor=0.35,
            visual_treatment="macro_focus",
        ),
        StoryboardSceneSpec(
            scene_id="scene-6",
            title="Synthesis & Interactive Exploration",
            narration=(
                f"By linking cutaway geometry and {formulas[0]}, we see {title} as one system. "
                "Open the matching 3D Laboratory model to adjust live parameters yourself."
            ),
            on_screen_text=f"Key Principle: {formulas[0]} | Interactive 3D Lab Ready",
            visual_description="Synthesis card connecting governing laws to lab exploration.",
            visual_type="recap_cards",
            animation_instructions="Editorial recap card with synchronized lower-third equations.",
            duration_seconds=per_sec,
            required_assets=["summary_plate"],
            formulas=formulas[:1],
            source_references=citations,
            transition="fade",
            camera_shot="dolly_in",
            animation_mode="static_hold",
            focus_component_id=None,
            cutaway=False,
            exploded_factor=0.0,
            visual_treatment="recap_synthesis",
        ),
    ]

    return StoryboardSpec(
        title=title,
        subject_area=domain,
        learning_objectives=[
            f"Inspect the internal and external 3D subassemblies of {title}.",
            f"Connect quantitative equations ({formulas[0]}) to dynamic spatial behavior.",
            "Explore parameter trade-offs interactively in the linked 3D Laboratory.",
        ],
        prerequisites=[domain, "Core physical and algebraic intuition"],
        key_formulas=formulas,
        recap=f"{title}: verified via 3D cutaway geometry, exploded parts, and {formulas[0]}.",
        source_citations=citations,
        scenes=scenes,
    )


def _try_ai_cinematic_storyboard(
    db: Session,
    user: User,
    *,
    title: str,
    topic_prompt: str,
    learning_question: str | None,
    difficulty: str,
    rag_excerpts: list[dict[str, Any]],
    convo_summary: str | None,
    scene_components: list[dict[str, Any]],
) -> StoryboardSpec | None:
    """Optionally use LLM to direct a 6-scene documentary storyboard with camera choreography."""
    import asyncio
    from concurrent.futures import ThreadPoolExecutor

    from app.services.personalization_service import PersonalizationService

    resolved, _ = PersonalizationService.resolve_user_provider(db, user)
    if not resolved.configured:
        return None

    comp_lines = "\n".join(
        f"- id={c.get('id')}, name={c.get('name')}, shape={c.get('shape')}, role={c.get('role')}"
        for c in scene_components[:12]
    )
    excerpt_txt = "\n".join(str(e.get("content", ""))[:200] for e in rag_excerpts[:2])

    sys_prompt = (
        "You are a Scientific Documentary Director and Pedagogical Storyboard Architect.\n"
        "Create a 6-scene cinematic educational storyboard JSON matching `StoryboardSpec`.\n"
        "Mix `three_d_concept` scenes (using EXACT component IDs below with varied "
        "`camera_shot`: `wide_establishing`, `cutaway_view`, `exploded_reveal`, "
        "`macro_closeup`, `dolly_in` plus `cutaway` and `exploded_factor: 0.0..1.35`) "
        "with `manim_graph` / `manim_equation` scenes and a `recap_cards` closing scene.\n"
        "Set `duration_seconds` between 4 and 8 per scene so narration paces naturally.\n"
        "Visual types allowed ONLY: remotion_title, manim_equation, manim_graph, "
        "diagram_flow, three_d_concept, recap_cards."
    )
    usr_prompt = (
        f"Title: {title}\nTopic: {topic_prompt}\nLevel: {difficulty}\n"
        f"Guiding Question: {learning_question or 'How does this system operate?'}\n"
        f"Linked 3D Model Components:\n{comp_lines or 'None (focus on visual 3D metaphor)'}\n"
        f"Context:\n{excerpt_txt or convo_summary or ''}"
    )

    async def _run_call() -> StoryboardSpec | None:
        sb, _, _ = await PersonalizationService.call_structured_llm(
            db,
            user,
            system_prompt=sys_prompt,
            user_prompt=usr_prompt,
            schema=StoryboardSpec,
            temperature=0.3,
        )
        return sb

    try:
        try:
            asyncio.get_running_loop()
            with ThreadPoolExecutor(max_workers=1) as pool:
                return pool.submit(asyncio.run, _run_call()).result(timeout=22)
        except RuntimeError:
            return asyncio.run(_run_call())
    except Exception as exc:  # noqa: BLE001
        logger.info("AI storyboard direction skipped cleanly (%s); using grounded director.", exc)
        return None


def create_structured_video_lesson(
    db: Session,
    user: User,
    *,
    title: str,
    topic_prompt: str,
    learning_question: str | None = None,
    subject_id: uuid.UUID | None = None,
    source_document_id: uuid.UUID | None = None,
    source_conversation_id: uuid.UUID | None = None,
    session_id: uuid.UUID | None = None,
    source_scene_id: uuid.UUID | None = None,
    source_asset_id: uuid.UUID | None = None,
    source_graph_id: uuid.UUID | None = None,
    custom_outline: list[str] | None = None,
    difficulty_level: str = "intermediate",
    language: str = "en",
    target_duration_minutes: int = 6,
    aspect_ratio: str = "16:9",
    visual_style: str = "editorial_science",
    narration_enabled: bool = True,
    narration_voice: str = "en-US-AriaNeural",
) -> tuple[Lesson, BackgroundJob]:
    """Execute Stages 1–3 (Analysis -> Lesson Plan -> Storyboard) and persist Lesson + Job."""
    clean_title = sanitize_user_text(title)
    clean_topic = sanitize_user_text(topic_prompt)
    clean_question = sanitize_user_text(learning_question) if learning_question else None

    if source_document_id is not None:
        doc = db.get(Document, source_document_id)
        if not doc:
            raise NotFoundError("Selected source document not found.")
        if doc.user_id != user.id:
            raise ForbiddenError("You do not have access to this source document.")

    convo_summary: str | None = None
    if source_conversation_id is not None:
        convo = db.scalar(
            select(Conversation)
            .options(selectinload(Conversation.messages))
            .where(Conversation.id == source_conversation_id)
        )
        if not convo:
            raise NotFoundError("Selected tutor conversation not found.")
        if convo.user_id != user.id:
            raise ForbiddenError("You do not have access to this tutor conversation.")
        assistant_msgs = [
            m.content for m in convo.messages if m.role == "assistant" and m.content.strip()
        ]
        if assistant_msgs:
            convo_summary = assistant_msgs[-1][:400]

    linked_scene_components: list[dict[str, Any]] = []
    from app.models.dynamic_learning import DynamicLabExperience

    linked_scene: DynamicLabExperience | None = None
    if source_scene_id is not None:
        linked_scene = db.scalar(
            select(DynamicLabExperience).where(
                DynamicLabExperience.id == source_scene_id,
                DynamicLabExperience.user_id == user.id,
            )
        )
    elif source_asset_id is not None:
        linked_scene = db.scalar(
            select(DynamicLabExperience).where(
                DynamicLabExperience.asset_id == source_asset_id,
                DynamicLabExperience.user_id == user.id,
            )
        )
    if linked_scene is not None:
        source_scene_id = linked_scene.id
        if source_asset_id is None:
            source_asset_id = linked_scene.asset_id
        linked_scene_components = list((linked_scene.scene_spec_json or {}).get("components") or [])
        comp_names = ", ".join(str(c.get("name", "")) for c in linked_scene_components[:6])
        extra = f"3D Lab Model '{linked_scene.title}' components: {comp_names}."
        convo_summary = f"{convo_summary}\n{extra}".strip() if convo_summary else extra

    if source_graph_id is not None:
        from app.models.dynamic_learning import DynamicKnowledgeGraph

        graph = db.scalar(
            select(DynamicKnowledgeGraph).where(
                DynamicKnowledgeGraph.id == source_graph_id,
                DynamicKnowledgeGraph.user_id == user.id,
            )
        )
        if graph is not None:
            node_labels = ", ".join(str(n.get("label", "")) for n in (graph.nodes_json or [])[:6])
            extra = f"Knowledge Map '{graph.title}' covers: {node_labels}."
            convo_summary = f"{convo_summary}\n{extra}".strip() if convo_summary else extra

    if custom_outline:
        outline_str = "Outline: " + " -> ".join(custom_outline[:6])
        clean_topic = f"{clean_topic}\n{outline_str}"

    # Stage 1: RAG grounding if document attached
    rag_excerpts: list[dict[str, Any]] = []
    if source_document_id is not None:
        rag_res = retrieve_user_context(
            db,
            user_id=user.id,
            query=f"{clean_title} {clean_topic}",
            document_ids=[source_document_id],
            top_k=4,
        )
        rag_excerpts = [
            {
                "document_id": c.document_id,
                "document_title": c.document_title,
                "page_number": c.page_number,
                "content": c.content,
            }
            for c in rag_res.chunks
        ]

    # Stage 2–3: AI-directed cinematic documentary storyboard or grounded 6-scene blueprint
    storyboard = _try_ai_cinematic_storyboard(
        db,
        user,
        title=clean_title,
        topic_prompt=clean_topic,
        learning_question=clean_question,
        difficulty=difficulty_level,
        rag_excerpts=rag_excerpts,
        convo_summary=convo_summary,
        scene_components=linked_scene_components,
    )
    if storyboard is None:
        storyboard = _build_grounded_storyboard(
            title=clean_title,
            topic_prompt=clean_topic,
            learning_question=clean_question,
            difficulty=difficulty_level,
            target_duration_minutes=target_duration_minutes,
            source_docs_excerpts=rag_excerpts,
            conversation_summary=convo_summary,
            scene_components=linked_scene_components,
        )

    transcript = "\n\n".join(f"[{sc.title}] {sc.narration}" for sc in storyboard.scenes)

    lesson = Lesson(
        user_id=user.id,
        subject_id=subject_id,
        source_document_id=source_document_id,
        source_conversation_id=source_conversation_id,
        source_scene_id=source_scene_id,
        source_asset_id=source_asset_id,
        session_id=session_id,
        title=clean_title,
        topic_prompt=clean_topic,
        learning_question=clean_question,
        difficulty_level=difficulty_level,
        language=language,
        target_duration_minutes=target_duration_minutes,
        aspect_ratio=aspect_ratio,
        visual_style=visual_style,
        narration_voice=narration_voice,
        narration_enabled=narration_enabled,
        status="storyboard_ready",
        render_progress=25,
        duration_seconds=float(sum(s.duration_seconds for s in storyboard.scenes)),
        storyboard_json=storyboard.model_dump(mode="json"),
        transcript=transcript,
        related_questions=[
            f"What assumptions govern {clean_title}?",
            f"How do parameters alter {clean_title} in the 3D Laboratory?",
        ],
        metadata_json={
            "subject_area": storyboard.subject_area,
            "citations_count": len(storyboard.source_citations),
            "remotion_timeline_ready": True,
        },
    )
    db.add(lesson)
    db.flush()

    cursor_sec = 0
    for idx, sc in enumerate(storyboard.scenes):
        ch = LessonChapter(
            lesson_id=lesson.id,
            chapter_index=idx,
            title=sc.title,
            summary=sc.on_screen_text,
            start_second=cursor_sec,
            duration_seconds=sc.duration_seconds,
        )
        db.add(ch)
        db.flush()
        db.add(
            LessonScene(
                chapter_id=ch.id,
                scene_index=0,
                renderer_type="manim" if sc.visual_type.startswith("manim") else "remotion",
                narration_text=sc.narration,
                visual_spec=sc.model_dump(mode="json"),
                duration_seconds=sc.duration_seconds,
                render_status="planned",
            )
        )
        cursor_sec += sc.duration_seconds

    job = BackgroundJob(
        user_id=user.id,
        task_name="video_rendering",
        status="storyboard_ready",
        progress_percent=25,
        input_payload={"lesson_id": str(lesson.id), "aspect_ratio": aspect_ratio},
        result_payload={
            "stage": "storyboarding",
            "scenes_count": len(storyboard.scenes),
            "citations_count": len(storyboard.source_citations),
        },
    )
    db.add(job)
    db.add(
        LearningEvent(
            user_id=user.id,
            event_type="lesson_blueprint_created",
            entity_type="lesson",
            entity_id=str(lesson.id),
            duration_seconds=90,
            payload={
                "difficulty": lesson.difficulty_level,
                "subject_area": storyboard.subject_area,
            },
        )
    )
    db.commit()

    loaded = db.scalar(
        select(Lesson)
        .options(
            selectinload(Lesson.chapters).selectinload(LessonChapter.scenes),
            selectinload(Lesson.assets),
        )
        .where(Lesson.id == lesson.id)
    )
    assert loaded is not None
    db.refresh(job)

    from app.services.personalization_service import LearningContextService

    if session_id is not None:
        try:
            sess = LearningContextService.get_user_session(db, user, session_id)
            LearningContextService.link_module_artifact(db, sess, lesson_id=loaded.id)
        except NotFoundError:
            pass
        LearningContextService.upsert_library_item(
            db,
            user,
            item_type="lesson",
            title=loaded.title,
            topic_label=storyboard.subject_area,
            summary=storyboard.recap[:400],
            reference_id=str(loaded.id),
            session_id=session_id,
            reopen_route=f"/video-studio?lesson={loaded.id}&session={session_id}",
            tags=["video_lesson", difficulty_level],
        )
    return loaded, job


def update_lesson_storyboard(
    db: Session,
    user: User,
    lesson_id: uuid.UUID,
    *,
    scenes_payload: list[dict[str, Any]],
    aspect_ratio: str | None = None,
    narration_enabled: bool | None = None,
) -> Lesson:
    """Validate and apply permitted storyboard edits (narration, text, duration, order)."""
    lesson = db.scalar(
        select(Lesson)
        .options(
            selectinload(Lesson.chapters).selectinload(LessonChapter.scenes),
            selectinload(Lesson.assets),
        )
        .where(Lesson.id == lesson_id)
    )
    if not lesson:
        raise NotFoundError("Lesson not found.")
    if lesson.user_id != user.id:
        raise ForbiddenError("You do not have access to this lesson.")

    if aspect_ratio and aspect_ratio in {"16:9", "9:16", "1:1"}:
        lesson.aspect_ratio = aspect_ratio
    if narration_enabled is not None:
        lesson.narration_enabled = narration_enabled

    sanitized_scenes: list[dict[str, Any]] = []
    for raw in scenes_payload:
        item = dict(raw)
        item["title"] = sanitize_user_text(str(item.get("title", "Scene")))
        item["narration"] = sanitize_user_text(str(item.get("narration", "")))
        item["on_screen_text"] = sanitize_user_text(str(item.get("on_screen_text", "")))
        item["visual_description"] = sanitize_user_text(str(item.get("visual_description", "")))
        sanitized_scenes.append(item)

    try:
        sb_dict = dict(lesson.storyboard_json or {"title": lesson.title, "scenes": []})
        sb_dict["title"] = lesson.title
        sb_dict["scenes"] = sanitized_scenes
        validated = StoryboardSpec.model_validate(sb_dict)
    except PydanticValidationError as exc:
        raise ValidationError(f"Invalid storyboard schema: {exc.errors()[0].get('msg')}") from exc

    # Rebuild chapters/scenes cleanly to match updated ordering/timing
    for ch in list(lesson.chapters):
        db.delete(ch)
    db.flush()

    cursor = 0
    for idx, sc in enumerate(validated.scenes):
        ch = LessonChapter(
            lesson_id=lesson.id,
            chapter_index=idx,
            title=sc.title,
            summary=sc.on_screen_text,
            start_second=cursor,
            duration_seconds=sc.duration_seconds,
        )
        db.add(ch)
        db.flush()
        db.add(
            LessonScene(
                chapter_id=ch.id,
                scene_index=0,
                renderer_type="manim" if sc.visual_type.startswith("manim") else "remotion",
                narration_text=sc.narration,
                visual_spec=sc.model_dump(mode="json"),
                duration_seconds=sc.duration_seconds,
                render_status="edited",
            )
        )
        cursor += sc.duration_seconds

    lesson.storyboard_json = validated.model_dump(mode="json")
    lesson.transcript = "\n\n".join(f"[{sc.title}] {sc.narration}" for sc in validated.scenes)
    lesson.duration_seconds = float(cursor)
    if lesson.status not in {"rendering", "composing"}:
        lesson.status = "storyboard_ready"
    db.commit()

    refreshed = db.scalar(
        select(Lesson)
        .options(
            selectinload(Lesson.chapters).selectinload(LessonChapter.scenes),
            selectinload(Lesson.assets),
        )
        .where(Lesson.id == lesson.id)
    )
    assert refreshed is not None
    return refreshed


def regenerate_single_scene(
    db: Session, user: User, lesson_id: uuid.UUID, scene_id: str, instruction: str | None = None
) -> Lesson:
    """Refresh an individual storyboard scene without overwriting other user-edited scenes."""
    lesson = db.scalar(
        select(Lesson)
        .options(
            selectinload(Lesson.chapters).selectinload(LessonChapter.scenes),
            selectinload(Lesson.assets),
        )
        .where(Lesson.id == lesson_id)
    )
    if not lesson:
        raise NotFoundError("Lesson not found.")
    if lesson.user_id != user.id:
        raise ForbiddenError("You do not have access to this lesson.")

    sb = dict(lesson.storyboard_json or {})
    scenes = list(sb.get("scenes") or [])
    matched = False
    clean_instr = sanitize_user_text(instruction) if instruction else None
    for sc in scenes:
        if sc.get("scene_id") == scene_id:
            matched = True
            sc["narration"] = (
                f"{sc.get('title', 'Concept')}: {clean_instr}. "
                f"Notice how visual evidence illustrates the core relationship cleanly."
                if clean_instr
                else (
                    f"Refined explanation for {sc.get('title')}: "
                    "connecting formal structure to visual intuition."
                )
            )
            if clean_instr:
                sc["on_screen_text"] = clean_instr[:260]
    if not matched:
        raise NotFoundError(f"Scene '{scene_id}' not found in storyboard.")
    return update_lesson_storyboard(db, user, lesson_id, scenes_payload=scenes)


def _format_vtt_timestamp(sec: float) -> str:
    ms_total = max(0, int(round(sec * 1000)))
    hours, rem = divmod(ms_total, 3_600_000)
    mins, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{mins:02d}:{secs:02d}.{ms:03d}"


def _format_srt_timestamp(sec: float) -> str:
    return _format_vtt_timestamp(sec).replace(".", ",")


def build_captions_tracks(
    cues: list[tuple[float, float, str]],
) -> tuple[str, str]:
    """Generate synchronized WebVTT & SRT caption tracks aligned to actual scene/audio timing."""
    vtt_lines = ["WEBVTT", ""]
    srt_lines: list[str] = []
    idx = 1
    for start_s, end_s, text in cues:
        clean = re.sub(r"\s+", " ", text).strip()
        if not clean:
            continue
        # Split long narration across 2–3 balanced subtitle cues inside the scene duration
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean) if s.strip()]
        if not sentences:
            sentences = [clean]
        total_chars = max(1, sum(len(s) for s in sentences))
        cursor = start_s
        for sent in sentences:
            portion = (end_s - start_s) * (len(sent) / total_chars)
            sent_end = min(end_s, max(cursor + 0.8, cursor + portion))
            vtt_lines.append(
                f"{_format_vtt_timestamp(cursor)} --> {_format_vtt_timestamp(sent_end)}"
            )
            vtt_lines.append(sent)
            vtt_lines.append("")
            srt_lines.extend(
                [
                    str(idx),
                    f"{_format_srt_timestamp(cursor)} --> {_format_srt_timestamp(sent_end)}",
                    sent,
                    "",
                ]
            )
            cursor = sent_end
            idx += 1
    return "\n".join(vtt_lines), "\n".join(srt_lines)


def _update_stage(
    db: Session,
    lesson: Lesson,
    job: BackgroundJob | None,
    *,
    stage: str,
    progress: int,
    error_message: str | None = None,
) -> None:
    lesson.status = stage
    lesson.render_progress = progress
    if error_message is not None:
        lesson.error_message = error_message
    if job is not None:
        job.status = stage
        job.progress_percent = progress
        if error_message is not None:
            job.error_message = error_message
    db.commit()


def execute_video_render_pipeline(
    db: Session, lesson_id: uuid.UUID, job_id: uuid.UUID | None = None
) -> Lesson:
    """Run Stages 4–9: Asset Gen -> Narration -> Composition -> Rendering -> QA -> Persist."""
    lesson = db.scalar(
        select(Lesson)
        .options(
            selectinload(Lesson.chapters).selectinload(LessonChapter.scenes),
            selectinload(Lesson.assets),
        )
        .where(Lesson.id == lesson_id)
    )
    if not lesson:
        raise NotFoundError("Lesson not found.")

    job = db.get(BackgroundJob, job_id) if job_id else None
    cancel_ev = threading.Event()
    _RENDER_CANCEL_FLAGS[str(lesson.id)] = cancel_ev

    storage = get_object_storage()
    muxer = SubprocessFFmpegMuxer()
    manim_renderer = SafeManimRenderer()
    compositor = HybridRemotionComposer()
    tts = MultiProviderTTSService()

    def _check_cancel() -> bool:
        if cancel_ev.is_set():
            _update_stage(
                db,
                lesson,
                job,
                stage="cancelled",
                progress=lesson.render_progress,
                error_message="Render cancelled by user.",
            )
            return True
        return False

    sem = _get_render_semaphore()
    acquired = sem.acquire(timeout=30)
    if not acquired:
        _update_stage(
            db,
            lesson,
            job,
            stage="failed",
            progress=lesson.render_progress,
            error_message="Render concurrency queue busy; please retry shortly.",
        )
        _RENDER_CANCEL_FLAGS.pop(str(lesson.id), None)
        return lesson

    try:
        sb_dict = dict(lesson.storyboard_json or {})
        if not sb_dict.get("scenes"):
            sb = _build_grounded_storyboard(
                title=lesson.title,
                topic_prompt=lesson.topic_prompt,
                learning_question=lesson.learning_question,
                difficulty=lesson.difficulty_level,
                target_duration_minutes=lesson.target_duration_minutes,
                source_docs_excerpts=[],
                conversation_summary=None,
            )
            sb_dict = sb.model_dump(mode="json")
            lesson.storyboard_json = sb_dict
            db.commit()

        validated_sb = StoryboardSpec.model_validate(sb_dict)
        if not muxer.is_available():
            _update_stage(
                db,
                lesson,
                job,
                stage="failed",
                progress=15,
                error_message="FFmpeg binary unavailable on render host.",
            )
            return lesson

        # Stage 4–5: Visual Planning & Asset Generation
        _update_stage(db, lesson, job, stage="generating_assets", progress=35)
        if _check_cancel():
            return lesson

        remotion_spec = compositor.build_remotion_timeline_spec(
            {
                "aspect_ratio": lesson.aspect_ratio,
                "fps": 24,
                "scenes": [s.model_dump() for s in validated_sb.scenes],
            }
        )
        lesson.metadata_json = {**(lesson.metadata_json or {}), "remotion_spec": remotion_spec}
        db.commit()

        with tempfile.TemporaryDirectory(prefix=f"lv_render_{str(lesson.id)[:8]}_") as tmpdir:
            tmp = Path(tmpdir)
            scene_audio_paths: list[str] = []
            scene_durations: list[float] = []
            narration_notices: list[str] = []
            narration_provider_used: str = "none"

            # Stage 6: Narration synthesis per scene (if enabled)
            _update_stage(db, lesson, job, stage="generating_narration", progress=50)
            for idx, sc in enumerate(validated_sb.scenes):
                if _check_cancel():
                    return lesson
                audio_file = tmp / f"narration_{idx:02d}.mp3"
                actual_dur = float(sc.duration_seconds)
                if lesson.narration_enabled:
                    nar = tts.synthesize(
                        sc.narration, str(audio_file), voice=lesson.narration_voice
                    )
                    narration_provider_used = nar.provider
                    if nar.available and nar.audio_path and nar.duration_seconds > 0.5:
                        scene_audio_paths.append(nar.audio_path)
                        actual_dur = max(
                            float(sc.duration_seconds), round(nar.duration_seconds + 0.4, 2)
                        )
                    elif nar.notice:
                        narration_notices.append(nar.notice)
                scene_durations.append(actual_dur)

            # Stage 7: Caption track construction matching real per-scene durations
            cues: list[tuple[float, float, str]] = []
            t_cursor = 0.0
            for sc, dur in zip(validated_sb.scenes, scene_durations, strict=True):
                cues.append((t_cursor, t_cursor + dur, sc.narration))
                t_cursor += dur
            vtt_str, srt_str = build_captions_tracks(cues)

            # Resolve shared 3D scene spec once (linked DynamicLabExperience or procedural fallback)
            shared_scene_spec: dict[str, Any] | None = None
            shared_scene_title: str = lesson.title
            from app.models.dynamic_learning import DynamicLabExperience

            linked_lab: DynamicLabExperience | None = None
            if lesson.source_scene_id is not None:
                linked_lab = db.scalar(
                    select(DynamicLabExperience).where(
                        DynamicLabExperience.id == lesson.source_scene_id,
                        DynamicLabExperience.user_id == lesson.user_id,
                    )
                )
            elif lesson.source_asset_id is not None:
                linked_lab = db.scalar(
                    select(DynamicLabExperience).where(
                        DynamicLabExperience.asset_id == lesson.source_asset_id,
                        DynamicLabExperience.user_id == lesson.user_id,
                    )
                )
            if linked_lab is not None and linked_lab.scene_spec_json:
                shared_scene_spec = dict(linked_lab.scene_spec_json)
                shared_scene_title = linked_lab.title
                if lesson.source_asset_id is None and linked_lab.asset_id is not None:
                    lesson.source_asset_id = linked_lab.asset_id
            elif any(s.visual_type == "three_d_concept" for s in validated_sb.scenes):
                shared_scene_spec = _synthesize_fallback_3d_scene_spec(
                    lesson.title, lesson.topic_prompt, validated_sb.subject_area
                )

            webgl_renderer = HeadlessWebGLVideoRenderer()

            # Stage 8: Composing & Rendering scenes (WebGL 3D + Manim CE + Permissive Compositor)
            _update_stage(db, lesson, job, stage="composing", progress=65)
            scene_clips: list[str] = []
            manim_clips_used = 0
            webgl_3d_clips_used = 0
            for idx, (sc, dur) in enumerate(zip(validated_sb.scenes, scene_durations, strict=True)):
                if _check_cancel():
                    return lesson
                _update_stage(db, lesson, job, stage="rendering", progress=min(85, 66 + idx * 4))
                clip_out = tmp / f"scene_{idx:02d}.mp4"
                sc_payload = sc.model_dump()
                sc_payload["duration_seconds"] = dur
                rendered_specialized = False

                if sc.visual_type == "three_d_concept" and shared_scene_spec is not None:
                    try:
                        res3d = webgl_renderer.render_3d_scene_clip(
                            scene_spec=shared_scene_spec,
                            output_path=str(clip_out),
                            title=sc.title,
                            subtitle=sc.on_screen_text,
                            badge_text=f"{shared_scene_title[:36]} · 3D VIEW",
                            formula=sc.formulas[0] if sc.formulas else None,
                            camera_shot=sc.camera_shot,
                            animation_mode=sc.animation_mode,
                            focus_component_id=sc.focus_component_id,
                            cutaway=sc.cutaway,
                            exploded_factor=sc.exploded_factor,
                            aspect_ratio=lesson.aspect_ratio,
                            duration_seconds=dur,
                            render_fps=12,
                            target_fps=24,
                        )
                        rendered_specialized = clip_out.exists() and clip_out.stat().st_size > 1000
                        if (
                            rendered_specialized
                            and res3d.metadata.get("engine") == "threejs_headless_webgl"
                        ):
                            webgl_3d_clips_used += 1
                    except Exception as exc:
                        logger.warning(
                            "Headless WebGL 3D render failed, falling back to plate: %s", exc
                        )

                if (
                    not rendered_specialized
                    and sc.visual_type in {"manim_equation", "manim_graph"}
                    and manim_renderer.is_available()
                ):
                    try:
                        manim_renderer.render_scene(
                            {
                                "title": sc.title,
                                "topic": lesson.title,
                                "formula": sc.formulas[0] if sc.formulas else lesson.title,
                                "on_screen_text": sc.on_screen_text,
                                "visual_type": sc.visual_type,
                                "duration_seconds": dur,
                                "aspect_ratio": lesson.aspect_ratio,
                            },
                            str(clip_out),
                        )
                        rendered_specialized = clip_out.exists() and clip_out.stat().st_size > 1000
                        if rendered_specialized:
                            manim_clips_used += 1
                    except Exception as exc:
                        logger.warning("Manim render fell back to Matplotlib/Pillow plate: %s", exc)

                if not rendered_specialized:
                    compositor.render_scene_plate_mp4(
                        sc_payload,
                        str(clip_out),
                        scene_index=idx,
                        total_scenes=len(validated_sb.scenes),
                        aspect_ratio=lesson.aspect_ratio,
                        fps=24,
                        visual_style=lesson.visual_style,
                    )
                scene_clips.append(str(clip_out))

            if _check_cancel():
                return lesson

            stitched_video = tmp / "stitched.mp4"
            muxer.concat_video_clips(
                scene_clips,
                str(stitched_video),
                aspect_ratio=lesson.aspect_ratio,
                fps=24,
                fade_edges=True,
            )

            vtt_path = tmp / "captions.vtt"
            srt_path = tmp / "captions.srt"
            vtt_path.write_text(vtt_str, encoding="utf-8")
            srt_path.write_text(srt_str, encoding="utf-8")

            final_video = tmp / "final_lesson.mp4"
            audio_muxed = False
            combined_audio: Path | None = None
            if len(scene_audio_paths) == len(validated_sb.scenes) and scene_audio_paths:
                raw_combined = tmp / "combined_speech.mp3"
                muxer.concat_audio_tracks(scene_audio_paths, str(raw_combined))
                combined_audio = tmp / "combined_narration.mp3"
                try:
                    muxer.mix_ambient_bed(
                        str(raw_combined), str(combined_audio), duration_seconds=t_cursor
                    )
                except Exception:
                    combined_audio = raw_combined
                muxer.mux_streams(
                    str(stitched_video),
                    str(combined_audio),
                    str(final_video),
                    subtitle_path=str(srt_path),
                )
                audio_muxed = True
            else:
                final_video = stitched_video

            # Stage 9: Automated Visual Quality Check & Representative Frame Extraction
            _update_stage(db, lesson, job, stage="quality_checking", progress=92)
            qa_frames_dir = tmp / "qa_frames"
            qa_report, qa_frame_paths = VisualQualityAuditService.inspect_rendered_video(
                final_video,
                expected_duration=t_cursor,
                frames_out_dir=qa_frames_dir,
                require_audio=False,
            )
            qa = muxer.probe_streams(final_video)
            if not qa.get("valid") or not final_video.exists() or final_video.stat().st_size < 1024:
                raise RuntimeError(f"Output MP4 failed quality validation: {qa}")

            # Persist assets cleanly in configured ObjectStorage
            for old_asset in list(lesson.assets):
                try:
                    storage.delete(old_asset.storage_key)
                except Exception:
                    pass
                db.delete(old_asset)
            db.flush()

            key_prefix = f"lessons/{lesson.user_id}/{lesson.id}"
            video_bytes = final_video.read_bytes()
            video_key, _ = storage.put_bytes(
                key_prefix=key_prefix, filename="lesson.mp4", content=video_bytes
            )
            db.add(
                LessonAsset(
                    lesson_id=lesson.id,
                    asset_type="video_mp4",
                    storage_key=video_key,
                    mime_type="video/mp4",
                    status="ready",
                    metadata_json={
                        "size_bytes": len(video_bytes),
                        "duration_seconds": qa.get("duration_seconds"),
                        "has_audio": qa.get("has_audio", False),
                        "manim_clips_used": manim_clips_used,
                        "webgl_3d_clips_used": webgl_3d_clips_used,
                        "shared_scene_reused": bool(linked_lab is not None),
                        "aspect_ratio": lesson.aspect_ratio,
                    },
                )
            )

            for f_idx, fp in enumerate(qa_frame_paths[:4]):
                f_bytes = fp.read_bytes()
                f_key, _ = storage.put_bytes(
                    key_prefix=key_prefix, filename=fp.name, content=f_bytes
                )
                db.add(
                    LessonAsset(
                        lesson_id=lesson.id,
                        asset_type=f"qa_frame_{f_idx + 1}",
                        storage_key=f_key,
                        mime_type="image/png",
                        status="ready",
                        metadata_json={"frame_index": f_idx + 1, "size_bytes": len(f_bytes)},
                    )
                )

            vtt_key, _ = storage.put_bytes(
                key_prefix=key_prefix,
                filename="captions.vtt",
                content=vtt_str.encode("utf-8"),
            )
            db.add(
                LessonAsset(
                    lesson_id=lesson.id,
                    asset_type="captions_vtt",
                    storage_key=vtt_key,
                    mime_type="text/vtt",
                    status="ready",
                    metadata_json={"cues_count": len(cues)},
                )
            )

            srt_key, _ = storage.put_bytes(
                key_prefix=key_prefix,
                filename="captions.srt",
                content=srt_str.encode("utf-8"),
            )
            db.add(
                LessonAsset(
                    lesson_id=lesson.id,
                    asset_type="captions_srt",
                    storage_key=srt_key,
                    mime_type="application/x-subrip",
                    status="ready",
                    metadata_json={"cues_count": len(cues)},
                )
            )

            if audio_muxed and combined_audio and combined_audio.exists():
                audio_bytes = combined_audio.read_bytes()
                audio_key, _ = storage.put_bytes(
                    key_prefix=key_prefix, filename="narration.mp3", content=audio_bytes
                )
                db.add(
                    LessonAsset(
                        lesson_id=lesson.id,
                        asset_type="audio_mp3",
                        storage_key=audio_key,
                        mime_type="audio/mpeg",
                        status="ready",
                        metadata_json={
                            "provider": narration_provider_used,
                            "size_bytes": len(audio_bytes),
                        },
                    )
                )

            for ch in lesson.chapters:
                for sc_row in ch.scenes:
                    sc_row.render_status = "completed"

            lesson.duration_seconds = float(qa.get("duration_seconds") or t_cursor)
            lesson.error_message = None
            lesson.metadata_json = {
                **(lesson.metadata_json or {}),
                "narration_available": audio_muxed,
                "narration_provider": narration_provider_used,
                "narration_notice": narration_notices[0] if narration_notices else None,
                "manim_clips_used": manim_clips_used,
                "webgl_3d_clips_used": webgl_3d_clips_used,
                "shared_scene_reused": bool(linked_lab is not None),
                "qa_verified": bool(qa_report.get("passed", True)),
                "quality_report": qa_report,
                "video_size_bytes": len(video_bytes),
            }
            if job is not None:
                job.result_payload = {
                    "lesson_id": str(lesson.id),
                    "duration_seconds": lesson.duration_seconds,
                    "audio_muxed": audio_muxed,
                    "manim_clips_used": manim_clips_used,
                    "webgl_3d_clips_used": webgl_3d_clips_used,
                    "qa_passed": bool(qa_report.get("passed", True)),
                    "size_bytes": len(video_bytes),
                }
            _update_stage(db, lesson, job, stage="completed", progress=100)

        return db.scalar(
            select(Lesson)
            .options(
                selectinload(Lesson.chapters).selectinload(LessonChapter.scenes),
                selectinload(Lesson.assets),
            )
            .where(Lesson.id == lesson.id)
        )  # type: ignore[return-value]
    except Exception as exc:
        logger.exception("Video render pipeline failed for lesson=%s", lesson_id)
        _update_stage(
            db,
            lesson,
            job,
            stage="failed",
            progress=lesson.render_progress,
            error_message=str(exc)[:500],
        )
        return lesson
    finally:
        sem.release()
        _RENDER_CANCEL_FLAGS.pop(str(lesson.id), None)


def user_prefix(user_id: uuid.UUID) -> str:
    return str(user_id)
