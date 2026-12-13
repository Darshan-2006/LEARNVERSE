"""Media synthesis, Manim, Remotion, Blender, TTS, Generative 3D, and FFmpeg adapters (Prompt 03).

All external processes are invoked strictly via explicit argument lists (`shell=False`),
validated schemas, bounded timeouts, and temporary directory hygiene — never passing
raw user or LLM strings to shells or `eval`/`exec`.
"""

from __future__ import annotations

import asyncio
import json
import logging
import math
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from PIL import Image, ImageDraw, ImageFont

from app.core.config import get_settings

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class MediaRenderResult:
    output_key: str
    mime_type: str
    duration_seconds: float
    metadata: dict[str, Any] = field(default_factory=dict)


class ManimRendererAdapter(Protocol):
    """Boundary for mathematical animation rendering via Manim (Prompt 03)."""

    def render_scene(self, scene_spec: dict[str, Any], output_path: str) -> MediaRenderResult: ...


class RemotionComposerAdapter(Protocol):
    """Boundary for React-based lesson video composition via Remotion (Prompt 03)."""

    def compose_lesson(
        self, timeline_spec: dict[str, Any], output_path: str
    ) -> MediaRenderResult: ...


class BlenderAssetAdapter(Protocol):
    """Boundary for procedural 3D model synthesis via Blender headless CLI (Prompt 03)."""

    def generate_glb(self, asset_spec: dict[str, Any], output_path: str) -> MediaRenderResult: ...


class FFmpegMuxerAdapter(Protocol):
    """Boundary for audio/video transcoding and muxing via FFmpeg (Prompt 03)."""

    def mux_streams(
        self, video_path: str, audio_path: str, output_path: str
    ) -> MediaRenderResult: ...


def resolve_ffmpeg_executable() -> str | None:
    """Resolve configured FFmpeg binary on PATH or via `imageio-ffmpeg` wheel."""
    settings = get_settings()
    if settings.ffmpeg_bin:
        found = shutil.which(settings.ffmpeg_bin)
        if found:
            return found
        candidate = Path(settings.ffmpeg_bin)
        if candidate.exists() and candidate.is_file():
            return str(candidate)
    try:
        import imageio_ffmpeg

        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and Path(exe).exists():
            return exe
    except Exception:
        pass
    return None


def resolve_manim_available() -> tuple[bool, str | None]:
    """Check whether Manim CE is importable or available on PATH."""
    settings = get_settings()
    cli = shutil.which(settings.manim_bin)
    if cli:
        return True, cli
    try:
        import importlib.util

        if importlib.util.find_spec("manim") is not None:
            return True, "python -m manim"
    except Exception:
        pass
    return False, None


def _aspect_resolution(aspect_ratio: str) -> tuple[int, int]:
    if aspect_ratio == "9:16":
        return 720, 1280
    if aspect_ratio == "1:1":
        return 720, 720
    return 1280, 720


def _load_font(size: int, mono: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/consola.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]
        if mono
        else [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _wrap_text_lines(
    draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int
) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        trial = f"{cur} {w}".strip()
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _pretty_unicode_formula(text: str) -> str:
    """Convert common LaTeX math tokens into clean Unicode for Pillow/Manim Text."""
    if not text:
        return ""
    out = text.replace("$", "").strip()
    out = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"(\1)/(\2)", out)
    out = re.sub(r"\\sqrt\{([^{}]+)\}", r"√(\1)", out)
    replacements = (
        ("\\omega", "ω"),
        ("\\Omega", "Ω"),
        ("\\theta", "θ"),
        ("\\phi", "φ"),
        ("\\pi", "π"),
        ("\\lambda", "λ"),
        ("\\eta", "η"),
        ("\\gamma", "γ"),
        ("\\alpha", "α"),
        ("\\beta", "β"),
        ("\\delta", "δ"),
        ("\\Delta", "Δ"),
        ("\\sigma", "σ"),
        ("\\int", "∫"),
        ("\\sum", "∑"),
        ("\\prod", "∏"),
        ("\\nabla", "∇"),
        ("\\partial", "∂"),
        ("\\infty", "∞"),
        ("\\cdot", "·"),
        ("\\times", "×"),
        ("\\approx", "≈"),
        ("\\neq", "≠"),
        ("\\leq", "≤"),
        ("\\geq", "≥"),
        ("\\rightarrow", "→"),
        ("\\to", "→"),
        ("\\sin", "sin"),
        ("\\cos", "cos"),
        ("\\exp", "exp"),
        ("\\ln", "ln"),
    )
    for src, dst in replacements:
        out = out.replace(src, dst)
    out = out.replace("{", "(").replace("}", ")")
    return re.sub(r"\s{2,}", " ", out).strip()


class SubprocessFFmpegMuxer:
    """Safe subprocess FFmpeg adapter using explicit arg vectors (`shell=False`)."""

    def __init__(self) -> None:
        self.ffmpeg_exe = resolve_ffmpeg_executable()

    def is_available(self) -> bool:
        return bool(self.ffmpeg_exe)

    def _run(
        self, args: list[str], timeout: float | None = None
    ) -> subprocess.CompletedProcess[str]:
        if not self.ffmpeg_exe:
            raise RuntimeError("FFmpeg executable not found (install ffmpeg or imageio-ffmpeg).")
        settings = get_settings()
        return subprocess.run(
            [self.ffmpeg_exe, "-y", "-nostdin", *args],
            check=True,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout or settings.render_timeout_seconds,
            shell=False,
        )

    def probe_duration(self, media_path: str | Path) -> float:
        """Inspect media duration cleanly using FFmpeg stderr metadata."""
        if not self.ffmpeg_exe:
            return 0.0
        proc = subprocess.run(
            [self.ffmpeg_exe, "-hide_banner", "-i", str(media_path)],
            capture_output=True,
            text=True,
            timeout=20,
            shell=False,
        )
        m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr or "")
        if not m:
            return 0.0
        hours, mins, secs = int(m.group(1)), int(m.group(2)), float(m.group(3))
        return round(hours * 3600 + mins * 60 + secs, 3)

    def probe_streams(self, media_path: str | Path) -> dict[str, Any]:
        """Verify video and optional audio streams exist inside an output MP4."""
        if not self.ffmpeg_exe:
            return {"valid": False, "reason": "ffmpeg_missing"}
        proc = subprocess.run(
            [self.ffmpeg_exe, "-hide_banner", "-i", str(media_path)],
            capture_output=True,
            text=True,
            timeout=20,
            shell=False,
        )
        stderr = proc.stderr or ""
        has_video = "Video:" in stderr
        has_audio = "Audio:" in stderr
        duration = self.probe_duration(media_path)
        return {
            "valid": has_video and duration > 0.1,
            "has_video": has_video,
            "has_audio": has_audio,
            "duration_seconds": duration,
        }

    def mux_streams(
        self,
        video_path: str,
        audio_path: str,
        output_path: str,
        subtitle_path: str | None = None,
    ) -> MediaRenderResult:
        """Mux H.264 MP4 video + audio track (+ optional WebVTT/SRT soft captions)."""
        args = [
            "-i",
            str(video_path),
            "-i",
            str(audio_path),
        ]
        if subtitle_path and Path(subtitle_path).exists():
            args.extend(["-i", str(subtitle_path)])
            args.extend(
                [
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a:0",
                    "-map",
                    "2:s:0",
                    "-c:v",
                    "copy",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "128k",
                    "-c:s",
                    "mov_text",
                    "-shortest",
                    "-movflags",
                    "+faststart",
                    str(output_path),
                ]
            )
        else:
            args.extend(
                [
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a:0",
                    "-c:v",
                    "copy",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "128k",
                    "-shortest",
                    "-movflags",
                    "+faststart",
                    str(output_path),
                ]
            )
        self._run(args)
        dur = self.probe_duration(output_path)
        return MediaRenderResult(
            output_key=str(output_path),
            mime_type="video/mp4",
            duration_seconds=dur,
            metadata={"muxed_audio": True, "subtitles_embedded": bool(subtitle_path)},
        )

    def concat_audio_tracks(self, audio_paths: list[str], output_path: str) -> MediaRenderResult:
        """Concatenate scene MP3/WAV tracks safely via FFmpeg concat demuxer."""
        if not audio_paths:
            raise RuntimeError("No audio tracks provided to concatenate.")
        if len(audio_paths) == 1:
            shutil.copy2(audio_paths[0], output_path)
            return MediaRenderResult(
                output_key=str(output_path),
                mime_type="audio/mpeg",
                duration_seconds=self.probe_duration(output_path),
            )
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as fh:
            list_path = fh.name
            for p in audio_paths:
                escaped = str(Path(p).resolve()).replace("'", "'\\''")
                fh.write(f"file '{escaped}'\n")
        try:
            self._run(
                [
                    "-f",
                    "concat",
                    "-safe",
                    "0",
                    "-i",
                    list_path,
                    "-c:a",
                    "libmp3lame",
                    "-q:a",
                    "4",
                    str(output_path),
                ]
            )
        except subprocess.CalledProcessError:
            # Fallback to AAC-encoded m4a/mp3 re-encode
            self._run(
                [
                    "-f",
                    "concat",
                    "-safe",
                    "0",
                    "-i",
                    list_path,
                    "-ar",
                    "44100",
                    "-ac",
                    "1",
                    str(output_path),
                ]
            )
        finally:
            try:
                os.unlink(list_path)
            except OSError:
                pass
        return MediaRenderResult(
            output_key=str(output_path),
            mime_type="audio/mpeg",
            duration_seconds=self.probe_duration(output_path),
        )

    def concat_video_clips(
        self,
        clip_paths: list[str],
        output_path: str,
        *,
        aspect_ratio: str = "16:9",
        fps: int = 24,
        fade_edges: bool = True,
    ) -> MediaRenderResult:
        """Normalize clips sequentially then join via concat demuxer for brisk low-RAM stitching."""
        if not clip_paths:
            raise RuntimeError("No video clips provided.")
        width, height = _aspect_resolution(aspect_ratio)
        with tempfile.TemporaryDirectory(prefix="lv_norm_") as tmpdir:
            tmp_path = Path(tmpdir)
            norm_files: list[Path] = []
            for idx, p in enumerate(clip_paths):
                src = Path(p).resolve()
                dur = self.probe_duration(src)
                fade_chain = ""
                if fade_edges and dur >= 1.2:
                    fade_out_st = max(0.3, dur - 0.28)
                    fade_chain = f",fade=t=in:st=0:d=0.24,fade=t=out:st={fade_out_st:.2f}:d=0.24"
                vf = (
                    f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
                    f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=#0a101d,"
                    f"setsar=1,fps={fps},format=yuv420p{fade_chain}"
                )
                norm_out = tmp_path / f"norm_{idx:03d}.mp4"
                self._run(
                    [
                        "-i",
                        str(src),
                        "-vf",
                        vf,
                        "-c:v",
                        "libx264",
                        "-preset",
                        "ultrafast",
                        "-crf",
                        "21",
                        "-video_track_timescale",
                        "12288",
                        "-pix_fmt",
                        "yuv420p",
                        "-an",
                        str(norm_out),
                    ]
                )
                norm_files.append(norm_out)

            list_file = tmp_path / "concat_list.txt"
            list_lines = [
                "file '" + str(nf.resolve()).replace("'", "'\\''") + "'" for nf in norm_files
            ]
            list_file.write_text("\n".join(list_lines) + "\n", encoding="utf-8")
            self._run(
                [
                    "-f",
                    "concat",
                    "-safe",
                    "0",
                    "-i",
                    str(list_file),
                    "-c",
                    "copy",
                    "-movflags",
                    "+faststart",
                    str(output_path),
                ]
            )
        dur = self.probe_duration(output_path)
        return MediaRenderResult(
            output_key=str(output_path),
            mime_type="video/mp4",
            duration_seconds=dur,
            metadata={"width": width, "height": height, "fps": fps, "fade_edges": fade_edges},
        )

    def mix_ambient_bed(
        self, speech_audio_path: str, output_path: str, duration_seconds: float
    ) -> MediaRenderResult:
        """Layer a subtle, copyright-free warm harmonic ambient bed beneath narration audio."""
        dur = max(1.0, duration_seconds)
        self._run(
            [
                "-i",
                str(Path(speech_audio_path).resolve()),
                "-f",
                "lavfi",
                "-i",
                f"aevalsrc=0.025*sin(2*PI*110*t)+0.018*sin(2*PI*164.81*t)+0.012*sin(2*PI*220*t):d={dur:.2f}",
                "-filter_complex",
                "[1:a]lowpass=f=360,afade=t=in:st=0:d=0.8,afade=t=out:st="
                f"{max(0.5, dur - 1.0):.2f}:d=0.9,volume=0.32[bed];"
                "[0:a][bed]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                "-map",
                "[aout]",
                "-c:a",
                "libmp3lame",
                "-q:a",
                "4",
                str(output_path),
            ]
        )
        return MediaRenderResult(
            output_key=str(output_path),
            mime_type="audio/mpeg",
            duration_seconds=self.probe_duration(output_path) or dur,
            metadata={"ambient_bed": True},
        )


_SAFE_MANIM_SCRIPT = """
import json
import math
import os
import numpy as np
from manim import *

SPEC_PATH = os.environ["LEARNVERSE_MANIM_SPEC"]
with open(SPEC_PATH, "r", encoding="utf-8") as fh:
    SPEC = json.load(fh)


def _detect_mode(spec):
    blob = " ".join([
        str(spec.get("title", "")),
        str(spec.get("formula", "")),
        str(spec.get("on_screen_text", "")),
        str(spec.get("topic", "")),
    ]).lower()
    if any(k in blob for k in ("fourier", "harmonic", "fft", "frequency", "spectrum", "wave")):
        return "fourier"
    if any(k in blob for k in ("jet", "turbofan", "brayton", "thrust", "turbine", "nozzle")):
        return "propulsion"
    if any(k in blob for k in ("black hole", "schwarzschild", "relativ", "accretion", "lensing")):
        return "astrophysics"
    if any(k in blob for k in ("heart", "cardiac", "ventric", "ecg", "neuron", "dna", "cell")):
        return "biology"
    return "calculus"


class LearnverseMathScene(Scene):
    def construct(self):
        self.camera.background_color = "#080c14"
        title_text = SPEC.get("title", "Mathematical Concept")[:72]
        formula_text = SPEC.get("formula", "f(x) = x^2")[:96]
        caption = SPEC.get("on_screen_text", "")[:140]
        visual_type = SPEC.get("visual_type", "manim_graph")
        target_dur = max(2.8, min(float(SPEC.get("duration_seconds", 4.5)), 16.0))
        mode = _detect_mode(SPEC)

        header = Text(title_text, font_size=32, color="#f8fafc", weight=BOLD).to_edge(UP, buff=0.42)
        self.play(FadeIn(header, shift=DOWN * 0.2), run_time=0.55)
        elapsed = 0.55

        if visual_type == "manim_equation":
            eq = Text(formula_text, font_size=38, color="#38bdf8")
            box = SurroundingRectangle(eq, color="#2563eb", buff=0.35, corner_radius=0.14)
            self.play(Write(eq), Create(box), run_time=1.15)
            elapsed += 1.15
            if caption:
                note = Text(caption[:100], font_size=22, color="#cbd5e1").next_to(
                    box, DOWN, buff=0.5
                )
                self.play(FadeIn(note), run_time=0.55)
                elapsed += 0.55
        elif mode == "fourier":
            axes = Axes(
                x_range=[-3.2, 3.2, 1],
                y_range=[-1.6, 1.6, 0.5],
                x_length=7.4,
                y_length=3.4,
                axis_config={"color": "#64748b", "include_tip": True},
            ).shift(DOWN * 0.25)
            ftxt = formula_text or "f(t) = sum (4/pi*k) sin(k*omega*t)"
            eq_label = Text(ftxt, font_size=24, color="#93c5fd").next_to(axes, UP, buff=0.2)
            self.play(Create(axes), FadeIn(eq_label), run_time=0.7)
            elapsed += 0.7

            w1 = axes.plot(lambda x: 1.2 * np.sin(2.0 * x), color="#38bdf8", x_range=[-3.0, 3.0])
            w3 = axes.plot(
                lambda x: 1.2 * (np.sin(2 * x) + np.sin(6 * x) / 3.0),
                color="#a78bfa",
                x_range=[-3.0, 3.0],
            )
            w7 = axes.plot(
                lambda x: 1.2 * (
                    np.sin(2 * x)
                    + np.sin(6 * x) / 3.0
                    + np.sin(10 * x) / 5.0
                    + np.sin(14 * x) / 7.0
                ),
                color="#22d3ee",
                x_range=[-3.0, 3.0],
            )
            tag1 = Text("N = 1 harmonic", font_size=20, color="#38bdf8").to_corner(DR, buff=0.5)
            t3 = Text("N = 3 harmonics", font_size=20, color="#a78bfa").to_corner(DR, buff=0.5)
            t7 = Text("N = 7 synthesis", font_size=20, color="#22d3ee").to_corner(DR, buff=0.5)
            self.play(Create(w1), FadeIn(tag1), run_time=0.7)
            self.play(Transform(w1, w3), Transform(tag1, t3), run_time=0.75)
            self.play(Transform(w1, w7), Transform(tag1, t7), run_time=0.8)
            elapsed += 2.25
        elif mode == "propulsion":
            axes = Axes(
                x_range=[0.4, 3.6, 0.5],
                y_range=[0, 4.2, 1],
                x_length=7.0,
                y_length=3.5,
                axis_config={"color": "#64748b", "include_tip": True},
            ).shift(DOWN * 0.25)
            ptxt = formula_text or "Brayton P-v Cycle & Specific Thrust"
            eq_label = Text(ptxt, font_size=24, color="#fbbf24").next_to(axes, UP, buff=0.2)
            self.play(Create(axes), FadeIn(eq_label), run_time=0.7)
            comp = axes.plot(lambda v: 3.4 / (v ** 1.35), color="#38bdf8", x_range=[0.75, 2.5])
            y_top = 3.4 / (0.75 ** 1.35)
            comb = Line(axes.c2p(0.75, y_top), axes.c2p(1.35, y_top), color="#ef4444")
            expn = axes.plot(
                lambda v: (1.35 / 0.75) * 3.4 / (v ** 1.35),
                color="#f59e0b",
                x_range=[1.35, 2.5],
            )
            dot = Dot(axes.c2p(0.75, y_top), color="#facc15", radius=0.09)
            self.play(Create(comp), Create(comb), Create(expn), FadeIn(dot), run_time=1.4)
            elapsed += 2.1
        elif mode == "astrophysics":
            axes = Axes(
                x_range=[0.6, 4.5, 0.5],
                y_range=[-2.8, 2.2, 1],
                x_length=7.2,
                y_length=3.5,
                axis_config={"color": "#64748b", "include_tip": True},
            ).shift(DOWN * 0.25)
            atxt = formula_text or "V_eff(r) = -GM/r + L^2/(2r^2) - GML^2/(c^2 r^3)"
            eq_label = Text(atxt, font_size=22, color="#fbbf24").next_to(axes, UP, buff=0.2)
            self.play(Create(axes), FadeIn(eq_label), run_time=0.7)
            pot = axes.plot(
                lambda r: -2.4 / r + 1.9 / (r ** 2) - 0.85 / (r ** 3),
                color="#f59e0b",
                x_range=[0.72, 4.3],
            )
            horizon = DashedLine(axes.c2p(0.95, -2.5), axes.c2p(0.95, 2.0), color="#ef4444")
            self.play(Create(pot), Create(horizon), run_time=1.3)
            elapsed += 2.0
        elif mode == "biology":
            axes = Axes(
                x_range=[0, 6.28, 1],
                y_range=[-1.2, 2.8, 1],
                x_length=7.2,
                y_length=3.4,
                axis_config={"color": "#64748b", "include_tip": True},
            ).shift(DOWN * 0.25)
            btxt = formula_text or "Cardiac Pressure & Flow Cycle"
            eq_label = Text(btxt, font_size=24, color="#fb7185").next_to(axes, UP, buff=0.2)
            self.play(Create(axes), FadeIn(eq_label), run_time=0.65)
            ecg = axes.plot(
                lambda x: (
                    0.25 * np.exp(-((x - 1.2) / 0.25) ** 2)
                    + 2.1 * np.exp(-((x - 2.6) / 0.14) ** 2)
                    - 0.45 * np.exp(-((x - 2.95) / 0.12) ** 2)
                    + 0.55 * np.exp(-((x - 4.3) / 0.35) ** 2)
                ),
                color="#fb7185",
                x_range=[0.2, 6.0],
            )
            self.play(Create(ecg), run_time=1.35)
            elapsed += 2.0
        else:
            axes = Axes(
                x_range=[-3, 3, 1],
                y_range=[-2, 4, 1],
                x_length=6.8,
                y_length=3.5,
                axis_config={"color": "#64748b", "include_tip": True},
            ).shift(DOWN * 0.3)
            curve = axes.plot(lambda x: 0.45 * (x ** 2) - 0.8, color="#38bdf8", x_range=[-2.8, 2.8])
            eq_label = Text(formula_text, font_size=25, color="#93c5fd").next_to(axes, UP, buff=0.2)
            x_val = ValueTracker(-1.4)
            dot = always_redraw(
                lambda: Dot(
                    axes.c2p(x_val.get_value(), 0.45 * (x_val.get_value() ** 2) - 0.8),
                    color="#22d3ee",
                    radius=0.09,
                )
            )
            tangent = always_redraw(
                lambda: axes.plot(
                    lambda t: (
                        (0.9 * x_val.get_value()) * (t - x_val.get_value())
                        + (0.45 * (x_val.get_value() ** 2) - 0.8)
                    ),
                    color="#f59e0b",
                    x_range=[x_val.get_value() - 1.3, x_val.get_value() + 1.3],
                )
            )
            self.play(Create(axes), FadeIn(eq_label), Create(curve), run_time=0.8)
            self.play(FadeIn(dot, tangent), run_time=0.4)
            self.play(x_val.animate.set_value(1.6), run_time=1.3)
            elapsed += 2.5

        remaining = max(0.3, target_dur - elapsed)
        self.wait(remaining)
"""


class SafeManimRenderer:
    """Data-driven Manim Community Edition renderer using strictly sandboxed templates."""

    def __init__(self) -> None:
        self.available, self.command_desc = resolve_manim_available()
        self.muxer = SubprocessFFmpegMuxer()

    def is_available(self) -> bool:
        return self.available

    def render_scene(self, scene_spec: dict[str, Any], output_path: str) -> MediaRenderResult:
        """Render a Manim mathematical animation from a validated scene dict (no arbitrary code)."""
        if not self.available:
            raise RuntimeError("Manim CE is not installed in the Python environment.")

        import sys

        settings = get_settings()
        with tempfile.TemporaryDirectory(prefix="lv_manim_") as tmpdir:
            tmp = Path(tmpdir)
            spec_file = tmp / "scene_spec.json"
            script_file = tmp / "scene.py"
            media_dir = tmp / "media"
            clean_spec = dict(scene_spec)
            clean_spec["title"] = _pretty_unicode_formula(str(clean_spec.get("title", "")))
            clean_spec["formula"] = _pretty_unicode_formula(str(clean_spec.get("formula", "")))
            clean_spec["on_screen_text"] = _pretty_unicode_formula(
                str(clean_spec.get("on_screen_text", ""))
            )
            spec_file.write_text(json.dumps(clean_spec), encoding="utf-8")
            script_file.write_text(_SAFE_MANIM_SCRIPT, encoding="utf-8")

            env = os.environ.copy()
            env["LEARNVERSE_MANIM_SPEC"] = str(spec_file)
            ffmpeg_exe = resolve_ffmpeg_executable()
            if ffmpeg_exe:
                env["PATH"] = f"{Path(ffmpeg_exe).parent}{os.pathsep}{env.get('PATH', '')}"

            aspect = str(scene_spec.get("aspect_ratio", "16:9"))
            res_flag = (
                "720,1280" if aspect == "9:16" else ("720,720" if aspect == "1:1" else "1280,720")
            )
            cmd = [
                sys.executable,
                "-m",
                "manim",
                "render",
                "-ql",
                "--resolution",
                res_flag,
                "--fps",
                "24",
                "--disable_caching",
                "--media_dir",
                str(media_dir),
                "-o",
                "rendered_clip.mp4",
                str(script_file),
                "LearnverseMathScene",
            ]
            subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                text=True,
                timeout=settings.render_timeout_seconds,
                env=env,
                shell=False,
            )
            rendered = list(media_dir.rglob("rendered_clip.mp4"))
            if not rendered:
                raise RuntimeError("Manim completed but did not emit rendered_clip.mp4.")
            shutil.copy2(rendered[0], output_path)

        dur = self.muxer.probe_duration(output_path) or float(
            scene_spec.get("duration_seconds", 4.0)
        )
        return MediaRenderResult(
            output_key=str(output_path),
            mime_type="video/mp4",
            duration_seconds=dur,
            metadata={"engine": "manim_ce"},
        )


class HybridRemotionComposer:
    """Remotion timeline specification & permissive Python+Pillow+Matplotlib+FFmpeg compositor.

    Honors Remotion's eligibility-based license: generates standard Remotion timeline JSON
    specs for frontend `<Player>` preview and gated `@remotion/renderer` usage, while defaulting
    server-side MP4 generation to an unrestricted Python + Pillow + Matplotlib + FFmpeg renderer.
    """

    def __init__(self) -> None:
        self.muxer = SubprocessFFmpegMuxer()

    def build_remotion_timeline_spec(self, timeline_spec: dict[str, Any]) -> dict[str, Any]:
        width, height = _aspect_resolution(str(timeline_spec.get("aspect_ratio", "16:9")))
        fps = int(timeline_spec.get("fps", 24))
        scenes = timeline_spec.get("scenes", [])
        cursor = 0
        tracks = []
        for idx, sc in enumerate(scenes):
            dur = max(3.0, float(sc.get("duration_seconds", 6.0)))
            frames = int(round(dur * fps))
            tracks.append(
                {
                    "scene_id": sc.get("scene_id", f"scene-{idx + 1}"),
                    "from_frame": cursor,
                    "duration_in_frames": frames,
                    "title": sc.get("title", f"Scene {idx + 1}"),
                    "visual_type": sc.get("visual_type", "diagram_flow"),
                    "on_screen_text": sc.get("on_screen_text", ""),
                    "narration": sc.get("narration", ""),
                    "formulas": sc.get("formulas", []),
                    "transition": sc.get("transition", "fade"),
                }
            )
            cursor += frames
        return {
            "compositionId": "LearnverseEducationalVideo",
            "width": width,
            "height": height,
            "fps": fps,
            "durationInFrames": max(fps, cursor),
            "tracks": tracks,
            "licenseMode": "remotion_eligible"
            if get_settings().remotion_license_eligible
            else "permissive_python_compositor",
        }

    def render_scene_plate_mp4(
        self,
        scene: dict[str, Any],
        output_path: str,
        *,
        scene_index: int = 0,
        total_scenes: int = 1,
        aspect_ratio: str = "16:9",
        fps: int = 24,
        visual_style: str = "editorial_science",
    ) -> MediaRenderResult:
        """Render an animated educational motion-graphics clip via Pillow + FFmpeg."""
        if not self.muxer.is_available():
            raise RuntimeError("FFmpeg is required to encode composed frames into MP4.")

        width, height = _aspect_resolution(aspect_ratio)
        duration = max(3.0, min(float(scene.get("duration_seconds", 6.0)), 45.0))
        # Render keyframe progression via smooth Pillow motion frames + matplotlib plot plate
        num_frames = max(24, int(round(duration * fps)))
        # Optimize by rendering animated frames at 6fps and encoding at target fps
        step_fps = 6
        step_count = max(8, int(round(duration * step_fps)))

        title_font = _load_font(max(24, width // 30))
        body_font = _load_font(max(16, width // 46))
        mono_font = _load_font(max(14, width // 54), mono=True)
        caption_font = _load_font(max(15, width // 50))

        is_dark = visual_style != "ivory_editorial"
        bg_color = (10, 16, 29) if is_dark else (249, 248, 245)
        fg_color = (241, 245, 249) if is_dark else (15, 23, 42)
        accent_color = (56, 189, 248) if is_dark else (37, 99, 235)
        panel_bg = (17, 25, 44) if is_dark else (238, 242, 247)

        scene_title = _pretty_unicode_formula(
            str(scene.get("title", f"Concept Stage {scene_index + 1}"))
        )
        on_screen = _pretty_unicode_formula(str(scene.get("on_screen_text", "")))
        visual_desc = _pretty_unicode_formula(str(scene.get("visual_description", "")))
        formulas = [_pretty_unicode_formula(str(f)) for f in (scene.get("formulas") or [])[:2]]
        caption_text = str(scene.get("narration", "")).strip()
        visual_type = str(scene.get("visual_type", "diagram_flow"))

        # Pre-render deterministic Matplotlib scientific plot asset for editorial cards & diagrams
        plot_img: Image.Image | None = None
        if visual_type in {
            "diagram_flow",
            "three_d_concept",
            "manim_graph",
            "manim_equation",
            "remotion_title",
            "recap_cards",
        }:
            plot_img = _render_matplotlib_visual_plate(
                title=scene_title,
                formulas=formulas,
                visual_type=visual_type,
                width_px=int(width * 0.44),
                height_px=int(height * 0.48),
                dark_mode=is_dark,
            )

        with tempfile.TemporaryDirectory(prefix="lv_comp_") as tmpdir:
            frame_dir = Path(tmpdir)
            for idx in range(step_count):
                t_norm = idx / max(1, step_count - 1)
                ease = 1.0 - (1.0 - min(1.0, t_norm * 2.2)) ** 3
                img = Image.new("RGB", (width, height), bg_color)
                draw = ImageDraw.Draw(img)

                pad = max(36, width // 22)
                # Top progress indicator pill & chapter tag
                draw.rounded_rectangle(
                    [pad, pad - 10, width - pad, pad - 4],
                    radius=3,
                    fill=(30, 41, 59) if is_dark else (203, 213, 225),
                )
                overall_frac = (scene_index + t_norm) / max(1, total_scenes)
                draw.rounded_rectangle(
                    [pad, pad - 10, pad + int((width - 2 * pad) * overall_frac), pad - 4],
                    radius=3,
                    fill=accent_color,
                )

                badge_text = (
                    f"CHAPTER {scene_index + 1}/{total_scenes}  |  "
                    f"{visual_type.replace('_', ' ').upper()}"
                )
                draw.text((pad, pad + 8), badge_text, font=mono_font, fill=accent_color)

                # Main headline slides gently upward on entry
                y_cursor = pad + 44 + int((1.0 - ease) * 18)
                title_lines = _wrap_text_lines(draw, scene_title, title_font, width - pad * 2)[:2]
                for line in title_lines:
                    draw.text((pad, y_cursor), line, font=title_font, fill=fg_color)
                    y_cursor += max(34, width // 26)

                # Two-column or vertical layout depending on aspect ratio
                content_top = y_cursor + 12
                if aspect_ratio != "9:16" and plot_img is not None:
                    left_w = int(width * 0.44)
                    panel_bottom = height - 110
                    # Left educational text card
                    draw.rounded_rectangle(
                        [pad, content_top, pad + left_w, panel_bottom],
                        radius=18,
                        fill=panel_bg,
                        outline=(37, 99, 235) if is_dark else (148, 163, 184),
                        width=2,
                    )
                    ty = content_top + 22
                    primary_copy = on_screen or visual_desc
                    for line in _wrap_text_lines(draw, primary_copy, body_font, left_w - 36)[:5]:
                        draw.text((pad + 18, ty), line, font=body_font, fill=fg_color)
                        ty += 28
                    if visual_desc and visual_desc != primary_copy and ty + 54 < panel_bottom - 80:
                        ty += 8
                        for line in _wrap_text_lines(draw, visual_desc, mono_font, left_w - 36)[:3]:
                            draw.text(
                                (pad + 18, ty),
                                line,
                                font=mono_font,
                                fill=(148, 163, 184) if is_dark else (71, 85, 105),
                            )
                            ty += 22
                    if formulas and ty + 58 < panel_bottom - 12:
                        ty += 12
                        draw.rounded_rectangle(
                            [pad + 16, ty, pad + left_w - 16, min(panel_bottom - 14, ty + 62)],
                            radius=12,
                            fill=bg_color,
                            outline=accent_color,
                            width=1,
                        )
                        draw.text(
                            (pad + 28, ty + 18),
                            formulas[0][:44],
                            font=mono_font,
                            fill=accent_color,
                        )
                    # Paste Matplotlib plot on right with subtle frame
                    px = width - pad - plot_img.width
                    draw.rounded_rectangle(
                        [
                            px - 2,
                            content_top - 2,
                            px + plot_img.width + 2,
                            content_top + plot_img.height + 2,
                        ],
                        radius=14,
                        outline=(37, 99, 235) if is_dark else (148, 163, 184),
                        width=2,
                    )
                    img.paste(plot_img, (px, content_top))
                else:
                    # Centered card + optional plot below
                    box_bottom = height - 120
                    draw.rounded_rectangle(
                        [pad, content_top, width - pad, box_bottom],
                        radius=18,
                        fill=panel_bg,
                    )
                    ty = content_top + 24
                    for line in _wrap_text_lines(
                        draw, on_screen or visual_desc, body_font, width - pad * 2 - 44
                    )[:6]:
                        draw.text((pad + 22, ty), line, font=body_font, fill=fg_color)
                        ty += 30
                    if formulas:
                        ty += 12
                        draw.text(
                            (pad + 22, ty), formulas[0][:48], font=mono_font, fill=accent_color
                        )
                    if plot_img is not None and box_bottom - (ty + 40) > 180:
                        resized = plot_img.resize(
                            (width - pad * 2 - 40, min(280, box_bottom - ty - 54))
                        )
                        img.paste(resized, (pad + 20, ty + 40))

                # Lower-third synchronized caption strip (never covers top visuals)
                if caption_text:
                    words = caption_text.split()
                    chunk_idx = min(2, int(t_norm * 3))
                    per = max(1, math.ceil(len(words) / 3))
                    slice_words = " ".join(words[chunk_idx * per : (chunk_idx + 1) * per])
                    cap_lines = _wrap_text_lines(
                        draw, slice_words, caption_font, width - pad * 2 - 32
                    )[:2]
                    if cap_lines:
                        cap_top = height - 86
                        draw.rounded_rectangle(
                            [pad, cap_top, width - pad, height - 20],
                            radius=12,
                            fill=(6, 10, 19) if is_dark else (15, 23, 42),
                        )
                        cy = cap_top + 10
                        for cl in cap_lines:
                            draw.text((pad + 16, cy), cl, font=caption_font, fill=(248, 250, 252))
                            cy += 24

                img.save(frame_dir / f"frame_{idx:04d}.png", format="PNG")

            self.muxer._run(
                [
                    "-framerate",
                    str(step_fps),
                    "-i",
                    str(frame_dir / "frame_%04d.png"),
                    "-t",
                    f"{duration:.3f}",
                    "-vf",
                    f"fps={fps},format=yuv420p",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "ultrafast",
                    "-crf",
                    "23",
                    "-pix_fmt",
                    "yuv420p",
                    str(output_path),
                ]
            )
        return MediaRenderResult(
            output_key=str(output_path),
            mime_type="video/mp4",
            duration_seconds=self.muxer.probe_duration(output_path) or duration,
            metadata={"engine": "permissive_python_compositor", "frames": num_frames},
        )

    def compose_lesson(self, timeline_spec: dict[str, Any], output_path: str) -> MediaRenderResult:
        """Compose a full multi-scene storyboard into a single MP4 clip."""
        scenes = timeline_spec.get("scenes", [])
        aspect_ratio = str(timeline_spec.get("aspect_ratio", "16:9"))
        fps = int(timeline_spec.get("fps", 24))
        visual_style = str(timeline_spec.get("visual_style", "editorial_science"))
        with tempfile.TemporaryDirectory(prefix="lv_lesson_comp_") as tmpdir:
            clips: list[str] = []
            for idx, sc in enumerate(scenes):
                clip_path = str(Path(tmpdir) / f"scene_{idx:02d}.mp4")
                self.render_scene_plate_mp4(
                    sc,
                    clip_path,
                    scene_index=idx,
                    total_scenes=len(scenes),
                    aspect_ratio=aspect_ratio,
                    fps=fps,
                    visual_style=visual_style,
                )
                clips.append(clip_path)
            return self.muxer.concat_video_clips(
                clips, output_path, aspect_ratio=aspect_ratio, fps=fps
            )


def _render_matplotlib_visual_plate(
    *,
    title: str,
    formulas: list[str],
    visual_type: str,
    width_px: int,
    height_px: int,
    dark_mode: bool,
) -> Image.Image:
    """Render deterministic scientific matplotlib plots cleanly on Agg backend."""
    import io

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    dpi = 100
    fig, ax = plt.subplots(figsize=(max(3.2, width_px / dpi), max(2.4, height_px / dpi)), dpi=dpi)
    bg = "#0f172a" if dark_mode else "#ffffff"
    fg = "#e2e8f0" if dark_mode else "#0f172a"
    grid_c = "#1e293b" if dark_mode else "#e2e8f0"

    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)
    x = np.linspace(-3.0, 3.0, 240)

    if visual_type == "three_d_concept":
        theta = np.linspace(0, 2 * np.pi, 240)
        ax.plot(
            np.cos(theta) * 2.2, np.sin(theta) * 1.5, color="#38bdf8", lw=2.2, label="Orbit Path"
        )
        ax.scatter([0.6], [0.0], color="#f59e0b", s=120, zorder=5, label="Central Focus")
        ax.scatter([2.2 * np.cos(0.9)], [1.5 * np.sin(0.9)], color="#22d3ee", s=70, zorder=6)
        ax.set_aspect("equal", adjustable="datalim")
    elif visual_type in {"manim_graph", "manim_equation"}:
        y = 0.4 * x**2 - 0.6
        ax.plot(x, y, color="#38bdf8", lw=2.4, label="f(x)")
        tangent_x = np.linspace(-0.8, 2.6, 80)
        ax.plot(
            tangent_x,
            0.8 * tangent_x - 1.0,
            color="#f59e0b",
            lw=2.0,
            ls="--",
            label="Tangent @ x=1",
        )
        ax.scatter([1.0], [-0.2], color="#22d3ee", s=70, zorder=5)
    else:
        y1 = np.sin(2.2 * x) * np.exp(-0.12 * x**2)
        y2 = 0.65 * np.cos(1.5 * x)
        ax.plot(x, y1, color="#38bdf8", lw=2.2, label="Wave Mode 1")
        ax.plot(x, y2, color="#a855f7", lw=1.8, ls="--", label="Harmonic Basis")
        ax.fill_between(x, y1, y2, color="#2563eb", alpha=0.14)

    ax.grid(True, color=grid_c, alpha=0.8, lw=0.7)
    ax.tick_params(colors=fg, labelsize=8)
    for spine in ax.spines.values():
        spine.set_color(grid_c)
    ax.set_title(formulas[0][:38] if formulas else title[:38], color=fg, fontsize=10, pad=8)
    ax.legend(facecolor=bg, edgecolor=grid_c, labelcolor=fg, fontsize=8, loc="upper right")
    fig.tight_layout(pad=1.0)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=bg)
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).convert("RGB").resize((width_px, height_px))


_BLENDER_HEADLESS_SCRIPT = """
import json
import math
import sys
import bpy

argv = sys.argv
spec_path = argv[argv.index("--") + 1]
out_path = argv[argv.index("--") + 2]
with open(spec_path, "r", encoding="utf-8") as fh:
    spec = json.load(fh)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# Studio 3-point lighting setup
world = bpy.data.worlds.new("StudioWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.04, 0.06, 0.1, 1.0)
    bg.inputs[1].default_value = 0.8

for name, loc, energy in [
    ("KeyLight", (6.0, -5.0, 7.0), 420.0),
    ("FillLight", (-6.0, -4.0, 4.0), 180.0),
    ("RimLight", (0.0, 6.0, 5.5), 260.0),
]:
    light_data = bpy.data.lights.new(name=name, type="AREA")
    light_data.energy = energy
    light_data.size = 3.5
    light_obj = bpy.data.objects.new(name, light_data)
    light_obj.location = loc
    bpy.context.collection.objects.link(light_obj)

def _hex_rgba(value):
    s = str(value or "#38bdf8").lstrip("#")
    if len(s) != 6:
        return (0.22, 0.74, 0.97, 1.0)
    return tuple(int(s[i : i + 2], 16) / 255.0 for i in (0, 2, 4)) + (1.0,)

for idx, comp in enumerate(spec.get("components", [])[:40]):
    shape = str(comp.get("shape", "cylinder")).lower()
    pos = comp.get("position") or [0.0, 0.0, 0.0]
    scale = comp.get("scale") or [1.0, 1.0, 1.0]
    rot = comp.get("rotation") or [0.0, 0.0, 0.0]
    loc = (float(pos[0]), float(pos[2]), float(pos[1]))
    if shape in {"sphere", "orbital_shell", "nucleolus", "organic_chamber"}:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=24, radius=0.5, location=loc)
    elif shape in {"cone", "arrow"}:
        bpy.ops.mesh.primitive_cone_add(vertices=36, radius1=0.5, depth=1.0, location=loc)
    elif shape in {"torus", "bearing_ring", "coil", "accretion_disk", "gravitational_lens"}:
        bpy.ops.mesh.primitive_torus_add(
            major_segments=48, minor_segments=20, major_radius=0.5, minor_radius=0.14, location=loc
        )
    elif shape in {"box", "plane"}:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    else:
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.5, depth=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = str(comp.get("id") or f"part_{idx}")
    obj.scale = (max(0.04, float(scale[0])), max(0.04, float(scale[2])), max(0.04, float(scale[1])))
    obj.rotation_euler = (float(rot[0]), float(rot[2]), float(rot[1]))
    bpy.ops.object.shade_smooth()
    bevel = obj.modifiers.new(name="Bevel", type="BEVEL")
    bevel.width = 0.02
    bevel.segments = 2

    mat = bpy.data.materials.new(name=f"mat_{idx}")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = _hex_rgba(comp.get("color"))
        bsdf.inputs["Metallic"].default_value = float(comp.get("metalness", 0.35))
        bsdf.inputs["Roughness"].default_value = float(comp.get("roughness", 0.32))
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = float(comp.get("opacity", 1.0))
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)

bpy.ops.export_scene.gltf(filepath=out_path, export_format="GLB", export_apply=True)
"""


class SafeBlenderAssetAdapter:
    """Optional external Blender CLI subprocess adapter (GPL isolated via subprocess)."""

    def __init__(self) -> None:
        settings = get_settings()
        self.blender_exe = shutil.which(settings.blender_bin)

    def is_available(self) -> bool:
        return bool(self.blender_exe)

    def generate_glb(self, asset_spec: dict[str, Any], output_path: str) -> MediaRenderResult:
        if not self.blender_exe:
            raise RuntimeError(
                "Blender binary not installed (BLENDER_BIN); optional CLI rendering unavailable."
            )
        out_file = Path(output_path)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="learnverse_blender_") as tmp_dir:
            tmp_path = Path(tmp_dir)
            script_path = tmp_path / "build_asset.py"
            spec_path = tmp_path / "asset_spec.json"
            script_path.write_text(_BLENDER_HEADLESS_SCRIPT.strip(), encoding="utf-8")
            spec_path.write_text(json.dumps(asset_spec), encoding="utf-8")
            completed = subprocess.run(
                [
                    self.blender_exe,
                    "--background",
                    "--factory-startup",
                    "--python",
                    str(script_path),
                    "--",
                    str(spec_path),
                    str(out_file),
                ],
                capture_output=True,
                text=True,
                timeout=180,
                shell=False,
                check=False,
            )
        if completed.returncode != 0 or not out_file.exists() or out_file.stat().st_size == 0:
            raise RuntimeError(
                f"Blender headless export failed (exit {completed.returncode}): "
                f"{completed.stderr[-400:]}"
            )
        return MediaRenderResult(
            output_key=str(out_file),
            mime_type="model/gltf-binary",
            duration_seconds=0.0,
            metadata={"engine": "blender_headless_cli", "size_bytes": out_file.stat().st_size},
        )


@dataclass(slots=True)
class NarrationResult:
    available: bool
    provider: str
    audio_path: str | None
    duration_seconds: float
    notice: str | None = None


class MultiProviderTTSService:
    """TTS narration abstraction supporting Edge Neural TTS, Piper, Kokoro, or honest none."""

    def __init__(self) -> None:
        self.muxer = SubprocessFFmpegMuxer()

    def status(self) -> dict[str, Any]:
        settings = get_settings()
        provider = settings.tts_provider.strip().lower()
        if provider == "none":
            return {
                "configured": False,
                "provider": "none",
                "reason": "TTS disabled (TTS_PROVIDER=none).",
            }
        if provider == "piper":
            exe = shutil.which(settings.piper_bin)
            return {
                "configured": bool(exe),
                "provider": "piper",
                "reason": None if exe else "Piper binary not found on PATH.",
            }
        if provider == "kokoro":
            return {
                "configured": bool(settings.kokoro_endpoint_url),
                "provider": "kokoro",
                "reason": None
                if settings.kokoro_endpoint_url
                else "KOKORO_ENDPOINT_URL not configured.",
            }
        # Default: edge
        try:
            import importlib.util

            has_edge = importlib.util.find_spec("edge_tts") is not None
        except Exception:
            has_edge = False
        return {
            "configured": has_edge,
            "provider": "edge",
            "reason": None if has_edge else "edge-tts package is not installed.",
        }

    def synthesize(
        self, text: str, output_path: str, *, voice: str | None = None
    ) -> NarrationResult:
        """Synthesize real spoken audio; never creates fake silent audio masquerading as voice."""
        settings = get_settings()
        provider = settings.tts_provider.strip().lower()
        selected_voice = voice or settings.tts_voice or "en-US-AriaNeural"
        clean_text = re.sub(r"\s+", " ", text).strip()
        if not clean_text or provider == "none":
            return NarrationResult(
                available=False,
                provider=provider,
                audio_path=None,
                duration_seconds=0.0,
                notice="TTS narration disabled or empty narration text.",
            )

        if provider == "edge":
            try:
                import edge_tts

                async def _save() -> None:
                    communicate = edge_tts.Communicate(clean_text, selected_voice)
                    await communicate.save(output_path)

                try:
                    asyncio.run(_save())
                except RuntimeError:
                    loop = asyncio.new_event_loop()
                    try:
                        loop.run_until_complete(_save())
                    finally:
                        loop.close()
                if Path(output_path).exists() and Path(output_path).stat().st_size > 200:
                    dur = self.muxer.probe_duration(output_path)
                    return NarrationResult(
                        available=True,
                        provider="edge",
                        audio_path=output_path,
                        duration_seconds=dur,
                    )
            except Exception as exc:
                logger.warning("Edge TTS narration unavailable: %s", exc)
                return NarrationResult(
                    available=False,
                    provider="edge",
                    audio_path=None,
                    duration_seconds=0.0,
                    notice=(
                        f"Edge TTS unavailable ({type(exc).__name__}); "
                        "rendering visual+caption video without audio."
                    ),
                )

        if provider == "kokoro" and settings.kokoro_endpoint_url:
            import httpx

            try:
                resp = httpx.post(
                    settings.kokoro_endpoint_url,
                    json={"input": clean_text, "voice": selected_voice},
                    timeout=30.0,
                )
                resp.raise_for_status()
                Path(output_path).write_bytes(resp.content)
                dur = self.muxer.probe_duration(output_path)
                return NarrationResult(
                    available=True,
                    provider="kokoro",
                    audio_path=output_path,
                    duration_seconds=dur,
                )
            except Exception as exc:
                return NarrationResult(
                    available=False,
                    provider="kokoro",
                    audio_path=None,
                    duration_seconds=0.0,
                    notice=f"Kokoro TTS endpoint failed ({type(exc).__name__}).",
                )

        return NarrationResult(
            available=False,
            provider=provider,
            audio_path=None,
            duration_seconds=0.0,
            notice=f"TTS provider '{provider}' is not configured in this environment.",
        )


class Generative3DAdapter:
    """Adapter boundary for procedural GLB and remote text-to-3D providers."""

    def capabilities(self) -> dict[str, Any]:
        settings = get_settings()
        blender = SafeBlenderAssetAdapter()
        tripo_ok = bool(settings.tripo_api_key and settings.tripo_api_key.strip())
        meshy_ok = bool(settings.meshy_api_key and settings.meshy_api_key.strip())
        endpoint_ok = bool(
            settings.generative_3d_endpoint_url and settings.generative_3d_endpoint_url.strip()
        )
        provider = (settings.generative_3d_provider or "procedural_threejs").strip().lower()
        return {
            "active_provider": provider,
            "external_worker_configured": endpoint_ok or tripo_ok or meshy_ok,
            "tripo_configured": tripo_ok,
            "meshy_configured": meshy_ok,
            "blender_cli_available": blender.is_available(),
            "adapters": [
                {
                    "id": "procedural_detailed_glb",
                    "name": "Procedural Multi-Mesh CAD/Organic GLB + Three.js PBR Studio",
                    "configured": True,
                    "gpu_required": False,
                    "license": "MIT",
                    "notes": (
                        "Builds multi-mesh glTF 2.0 (.glb) assets via trimesh "
                        "and renders studio PBR/GLSL at 60fps."
                    ),
                },
                {
                    "id": "tripo3d",
                    "name": "Tripo3D v3 Text/Image-to-3D API",
                    "configured": tripo_ok,
                    "gpu_required": False,
                    "license": "Commercial API (TRIPO_API_KEY)",
                    "notes": "Set TRIPO_API_KEY in backend/.env to enable AI .glb meshes.",
                },
                {
                    "id": "meshy",
                    "name": "Meshy v2 Text-to-3D PBR API",
                    "configured": meshy_ok,
                    "gpu_required": False,
                    "license": "Commercial API (MESHY_API_KEY)",
                    "notes": "Set MESHY_API_KEY in backend/.env for textured PBR AI meshes.",
                },
                {
                    "id": "trellis",
                    "name": "Microsoft TRELLIS",
                    "configured": provider == "trellis" and endpoint_ok,
                    "gpu_required": True,
                    "license": "MIT (verify rasterization submodules)",
                    "notes": "Requires 16-24 GB CUDA GPU worker (GENERATIVE_3D_ENDPOINT_URL).",
                },
                {
                    "id": "sf3d",
                    "name": "Stability AI Stable Fast 3D",
                    "configured": provider == "sf3d" and endpoint_ok,
                    "gpu_required": True,
                    "license": "Stability AI Community License (<$1M revenue)",
                    "notes": "Requires 6-8 GB CUDA GPU worker (GENERATIVE_3D_ENDPOINT_URL).",
                },
                {
                    "id": "hunyuan3d",
                    "name": "Tencent Hunyuan3D",
                    "configured": False,
                    "gpu_required": True,
                    "license": "Tencent Community License (EU/UK/KR excluded)",
                    "notes": "Disabled due to geographic and commercial MAU restrictions.",
                },
                {
                    "id": "blender",
                    "name": "Blender Headless CLI",
                    "configured": blender.is_available(),
                    "gpu_required": False,
                    "license": "GPL-3.0 binary (subprocess isolated)",
                    "notes": "Set BLENDER_BIN when Blender is installed on the worker host.",
                },
            ],
        }

    def generate_remote_glb(
        self,
        prompt: str,
        output_path: str,
        *,
        provider: str | None = None,
    ) -> MediaRenderResult:
        """Invoke a configured remote text-to-3D provider (Tripo3D, Meshy, TRELLIS/SF3D)."""
        import time

        import httpx

        settings = get_settings()
        selected = (provider or settings.generative_3d_provider or "").strip().lower()
        out_file = Path(output_path)
        out_file.parent.mkdir(parents=True, exist_ok=True)

        if selected == "hunyuan3d":
            raise PermissionError(
                "Hunyuan3D is disabled due to Tencent Community License geographic restrictions."
            )

        if selected == "tripo3d":
            api_key = (settings.tripo_api_key or "").strip()
            if not api_key:
                raise RuntimeError("TRIPO_API_KEY is not configured.")
            headers = {"Authorization": f"Bearer {api_key}"}
            with httpx.Client(timeout=120.0) as client:
                create_resp = client.post(
                    "https://openapi.tripo3d.ai/v3/generation/text_to_3d",
                    headers=headers,
                    json={"prompt": prompt, "model_version": "v2.5-20250123", "pbr": True},
                )
                create_resp.raise_for_status()
                task_id = create_resp.json()["data"]["task_id"]
                glb_url: str | None = None
                for _ in range(45):
                    poll_resp = client.get(
                        f"https://openapi.tripo3d.ai/v3/generation/task/{task_id}",
                        headers=headers,
                    )
                    poll_resp.raise_for_status()
                    data = poll_resp.json()["data"]
                    if data.get("status") == "success":
                        output = data.get("output") or {}
                        glb_url = output.get("pbr_model") or output.get("model")
                        break
                    if data.get("status") in {"failed", "cancelled"}:
                        raise RuntimeError(f"Tripo3D task failed: {data}")
                    time.sleep(2.0)
                if not glb_url:
                    raise TimeoutError("Tripo3D generation timed out without GLB URL.")
                dl = client.get(glb_url)
                dl.raise_for_status()
                out_file.write_bytes(dl.content)
            return MediaRenderResult(
                output_key=str(out_file),
                mime_type="model/gltf-binary",
                duration_seconds=0.0,
                metadata={"engine": "tripo3d", "quality_tier": "ai_generated_mesh"},
            )

        if selected == "meshy":
            api_key = (settings.meshy_api_key or "").strip()
            if not api_key:
                raise RuntimeError("MESHY_API_KEY is not configured.")
            headers = {"Authorization": f"Bearer {api_key}"}
            with httpx.Client(timeout=120.0) as client:
                create_resp = client.post(
                    "https://api.meshy.ai/openapi/v2/text-to-3d",
                    headers=headers,
                    json={"mode": "preview", "prompt": prompt, "art_style": "realistic"},
                )
                create_resp.raise_for_status()
                task_id = create_resp.json()["result"]
                glb_url = None
                for _ in range(45):
                    poll_resp = client.get(
                        f"https://api.meshy.ai/openapi/v2/text-to-3d/{task_id}",
                        headers=headers,
                    )
                    poll_resp.raise_for_status()
                    data = poll_resp.json()
                    if data.get("status") == "SUCCEEDED":
                        glb_url = (data.get("model_urls") or {}).get("glb")
                        break
                    if data.get("status") in {"FAILED", "EXPIRED"}:
                        raise RuntimeError(f"Meshy task failed: {data}")
                    time.sleep(2.0)
                if not glb_url:
                    raise TimeoutError("Meshy generation timed out without GLB URL.")
                dl = client.get(glb_url)
                dl.raise_for_status()
                out_file.write_bytes(dl.content)
            return MediaRenderResult(
                output_key=str(out_file),
                mime_type="model/gltf-binary",
                duration_seconds=0.0,
                metadata={"engine": "meshy", "quality_tier": "ai_generated_mesh"},
            )

        if selected in {"trellis", "sf3d"}:
            endpoint = (settings.generative_3d_endpoint_url or "").strip().rstrip("/")
            if not endpoint:
                raise RuntimeError(
                    "GENERATIVE_3D_ENDPOINT_URL is not configured for remote GPU worker."
                )
            with httpx.Client(timeout=180.0) as client:
                resp = client.post(
                    f"{endpoint}/generate",
                    json={"prompt": prompt, "provider": selected, "format": "glb"},
                )
                resp.raise_for_status()
                ctype = resp.headers.get("content-type", "")
                if "gltf-binary" in ctype or "octet-stream" in ctype:
                    out_file.write_bytes(resp.content)
                else:
                    payload = resp.json()
                    glb_url = payload.get("glb_url")
                    if not glb_url:
                        raise RuntimeError(f"Worker response missing GLB payload: {payload}")
                    dl = client.get(glb_url)
                    dl.raise_for_status()
                    out_file.write_bytes(dl.content)
            return MediaRenderResult(
                output_key=str(out_file),
                mime_type="model/gltf-binary",
                duration_seconds=0.0,
                metadata={"engine": selected, "quality_tier": "ai_generated_mesh"},
            )

        raise RuntimeError(f"Remote 3D provider '{selected}' is not configured.")


def get_visual_engine_capabilities() -> dict[str, Any]:
    """Return real runtime capabilities across Manim, Remotion, FFmpeg, TTS, and 3D adapters."""
    settings = get_settings()
    ffmpeg_exe = resolve_ffmpeg_executable()
    manim_ok, manim_desc = resolve_manim_available()
    tts = MultiProviderTTSService().status()
    gen3d = Generative3DAdapter().capabilities()
    return {
        "pipeline_ready": bool(ffmpeg_exe),
        "stage": "prompt_03_active",
        "ffmpeg_available": bool(ffmpeg_exe),
        "manim_available": manim_ok,
        "manim_command": manim_desc,
        "remotion_mode": (
            "remotion_renderer"
            if settings.remotion_license_eligible
            else "permissive_python_compositor"
        ),
        "remotion_license_eligible": settings.remotion_license_eligible,
        "tts": tts,
        "generative_3d": gen3d,
        "planned_engines": [
            "Manim CE" if manim_ok else "Manim CE (missing)",
            "Permissive Compositor / Remotion Spec",
            "FFmpeg H.264/AAC" if ffmpeg_exe else "FFmpeg (missing)",
            f"TTS ({tts['provider']})"
            if tts["configured"]
            else f"TTS ({tts['provider']} unavailable)",
        ],
    }
