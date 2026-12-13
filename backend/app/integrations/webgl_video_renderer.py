"""Headless Edge/Chromium Three.js WebGL renderer for documentary 3D video scenes."""

from __future__ import annotations

import json
import logging
import math
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from app.integrations.media_pipeline import (
    MediaRenderResult,
    SubprocessFFmpegMuxer,
    _aspect_resolution,
)

logger = logging.getLogger(__name__)


def _find_repo_paths() -> tuple[Path, Path]:
    backend_dir = Path(__file__).resolve().parents[2]
    repo_root = backend_dir.parent
    script_path = backend_dir / "scripts" / "render_3d_frames.mjs"
    pw_path = repo_root / "frontend" / "node_modules" / "playwright" / "index.js"
    return script_path, pw_path


class HeadlessWebGLVideoRenderer:
    """Renders Three.js PBR/GLSL 3D animations to MP4 using headless Edge WebGL."""

    def __init__(self) -> None:
        self.muxer = SubprocessFFmpegMuxer()
        self.node_exe = shutil.which("node")
        self.script_path, self.pw_path = _find_repo_paths()

    def is_available(self) -> bool:
        return bool(self.node_exe and self.script_path.exists() and self.pw_path.exists())

    def render_3d_scene_clip(
        self,
        *,
        scene_spec: dict[str, Any],
        output_path: str,
        title: str,
        subtitle: str = "",
        badge_text: str = "LEARNVERSE 3D VISUALIZATION",
        formula: str | None = None,
        camera_shot: str = "orbit_slow",
        animation_mode: str = "orbit",
        focus_component_id: str | None = None,
        cutaway: bool = False,
        exploded_factor: float = 0.0,
        aspect_ratio: str = "16:9",
        duration_seconds: float = 5.0,
        render_fps: int = 12,
        target_fps: int = 24,
    ) -> MediaRenderResult:
        if not self.muxer.is_available():
            raise RuntimeError("FFmpeg is required to encode WebGL 3D scene frames.")

        width, height = _aspect_resolution(aspect_ratio)
        if not self.is_available():
            return self._render_mplot3d_fallback(
                scene_spec=scene_spec,
                output_path=output_path,
                title=title,
                width=width,
                height=height,
                duration_seconds=duration_seconds,
                exploded_factor=exploded_factor,
                target_fps=target_fps,
            )

        with tempfile.TemporaryDirectory(prefix="lv_webgl3d_") as tmpdir:
            tmp = Path(tmpdir)
            frames_dir = tmp / "frames"
            cfg_path = tmp / "render_cfg.json"
            payload = {
                "scene_spec": scene_spec,
                "width": width,
                "height": height,
                "fps": render_fps,
                "duration_seconds": duration_seconds,
                "title": title[:110],
                "subtitle": subtitle[:180],
                "badge_text": badge_text[:60],
                "formula": (formula or "")[:90],
                "camera_shot": camera_shot,
                "animation_mode": animation_mode,
                "focus_component_id": focus_component_id,
                "cutaway": cutaway,
                "exploded_factor": exploded_factor,
                "out_dir": str(frames_dir),
            }
            cfg_path.write_text(json.dumps(payload), encoding="utf-8")

            proc = subprocess.run(
                [str(self.node_exe), str(self.script_path), str(cfg_path)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=120,
                shell=False,
                check=False,
            )
            jpgs = sorted(frames_dir.glob("frame_*.jpg"))
            pngs = sorted(frames_dir.glob("frame_*.png"))
            frames_found = jpgs or pngs
            frame_pattern = "frame_%04d.jpg" if jpgs else "frame_%04d.png"
            if proc.returncode != 0 or not frames_found:
                logger.warning(
                    "Headless WebGL script failed (exit %s), falling back to Matplotlib 3D: %s",
                    proc.returncode,
                    (proc.stderr or "")[-400:],
                )
                return self._render_mplot3d_fallback(
                    scene_spec=scene_spec,
                    output_path=output_path,
                    title=title,
                    width=width,
                    height=height,
                    duration_seconds=duration_seconds,
                    exploded_factor=exploded_factor,
                    target_fps=target_fps,
                )

            eff_fps = max(1.0, len(frames_found) / max(0.5, duration_seconds))
            self.muxer._run(
                [
                    "-framerate",
                    f"{eff_fps:.3f}",
                    "-i",
                    str(frames_dir / frame_pattern),
                    "-vf",
                    f"fps={target_fps},format=yuv420p",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "ultrafast",
                    "-crf",
                    "21",
                    "-t",
                    f"{duration_seconds:.2f}",
                    "-movflags",
                    "+faststart",
                    str(output_path),
                ]
            )

        dur = self.muxer.probe_duration(output_path) or duration_seconds
        return MediaRenderResult(
            output_key=str(output_path),
            mime_type="video/mp4",
            duration_seconds=dur,
            metadata={
                "engine": "threejs_headless_webgl",
                "camera_shot": camera_shot,
                "cutaway": cutaway,
                "exploded_factor": exploded_factor,
            },
        )

    def _render_mplot3d_fallback(
        self,
        *,
        scene_spec: dict[str, Any],
        output_path: str,
        title: str,
        width: int,
        height: int,
        duration_seconds: float,
        exploded_factor: float,
        target_fps: int,
    ) -> MediaRenderResult:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt  # noqa: E402
        from mpl_toolkits.mplot3d import Axes3D  # noqa: F401,E402

        fps_step = 8
        total_frames = max(12, int(round(duration_seconds * fps_step)))
        components = list(scene_spec.get("components") or [])

        with tempfile.TemporaryDirectory(prefix="lv_mplot3d_") as tmpdir:
            tmp = Path(tmpdir)
            dpi = 100
            for idx in range(total_frames):
                prog = idx / max(1, total_frames - 1)
                fig = plt.figure(figsize=(width / dpi, height / dpi), dpi=dpi, facecolor="#0B1220")
                ax = fig.add_subplot(111, projection="3d", facecolor="#0B1220")
                for c in components[:20]:
                    pos = c.get("position") or [0, 0, 0]
                    off = c.get("exploded_offset") or [0, 0, 0]
                    cx = float(pos[0]) + float(off[0]) * exploded_factor
                    cy = float(pos[2]) + float(off[2]) * exploded_factor
                    cz = float(pos[1]) + float(off[1]) * exploded_factor
                    col = str(c.get("color") or "#38BDF8")
                    ax.scatter([cx], [cy], [cz], s=320, color=col, alpha=0.88, edgecolors="#F8FAFC")
                ax.view_init(elev=22 + 8 * math.sin(prog * math.pi), azim=30 + prog * 70)
                ax.set_title(title[:64], color="#F8FAFC", fontsize=14, pad=12)
                ax.tick_params(colors="#64748B")
                fig.savefig(tmp / f"frame_{idx:04d}.png", facecolor="#0B1220")
                plt.close(fig)

            self.muxer._run(
                [
                    "-framerate",
                    str(fps_step),
                    "-i",
                    str(tmp / "frame_%04d.png"),
                    "-vf",
                    f"fps={target_fps},format=yuv420p",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "fast",
                    "-crf",
                    "22",
                    "-t",
                    f"{duration_seconds:.2f}",
                    str(output_path),
                ]
            )

        return MediaRenderResult(
            output_key=str(output_path),
            mime_type="video/mp4",
            duration_seconds=self.muxer.probe_duration(output_path) or duration_seconds,
            metadata={"engine": "matplotlib_3d_fallback"},
        )
