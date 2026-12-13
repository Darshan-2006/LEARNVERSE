"""Automated visual quality inspection & frame verification for 3D GLB assets and MP4 videos."""

from __future__ import annotations

import io
import logging
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
import trimesh
from PIL import Image

from app.integrations.media_pipeline import SubprocessFFmpegMuxer

logger = logging.getLogger(__name__)


class VisualQualityAuditService:
    """Inspects generated 3D GLB meshes and rendered MP4 frames for defects and sync."""

    @staticmethod
    def inspect_glb_bytes(glb_bytes: bytes) -> dict[str, Any]:
        if not glb_bytes or len(glb_bytes) < 64:
            return {
                "passed": False,
                "reason": "empty_glb_payload",
                "size_bytes": len(glb_bytes or b""),
            }
        try:
            loaded = trimesh.load(io.BytesIO(glb_bytes), file_type="glb")
            if isinstance(loaded, trimesh.Scene):
                geoms = [g for g in loaded.geometry.values() if isinstance(g, trimesh.Trimesh)]
            elif isinstance(loaded, trimesh.Trimesh):
                geoms = [loaded]
            else:
                geoms = []
            mesh_count = len(geoms)
            vertex_count = int(sum(len(g.vertices) for g in geoms))
            face_count = int(sum(len(g.faces) for g in geoms))
            extents = (
                [round(float(v), 4) for v in loaded.extents]
                if getattr(loaded, "extents", None) is not None
                else [0.0, 0.0, 0.0]
            )
            passed = mesh_count >= 1 and vertex_count >= 120 and face_count >= 60
            return {
                "passed": passed,
                "size_bytes": len(glb_bytes),
                "mesh_count": mesh_count,
                "vertex_count": vertex_count,
                "face_count": face_count,
                "bounding_box_extents": extents,
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "passed": False,
                "reason": f"glb_parse_error: {exc}",
                "size_bytes": len(glb_bytes),
            }

    @staticmethod
    def inspect_rendered_video(
        video_path: Path,
        *,
        expected_duration: float,
        frames_out_dir: Path,
        require_audio: bool = False,
    ) -> tuple[dict[str, Any], list[Path]]:
        """Extract 4 video frames, check variance and diversity, and verify duration sync."""
        muxer = SubprocessFFmpegMuxer()
        probe = muxer.probe_streams(video_path)
        actual_dur = float(probe.get("duration_seconds") or 0.0)
        has_video = bool(probe.get("has_video"))
        has_audio = bool(probe.get("has_audio"))

        frames_out_dir.mkdir(parents=True, exist_ok=True)
        extracted_paths: list[Path] = []
        frame_metrics: list[dict[str, Any]] = []
        arrays: list[np.ndarray] = []

        if muxer.ffmpeg_exe and has_video and actual_dur > 0.2:
            sample_fracs = (0.10, 0.35, 0.62, 0.86)
            for idx, frac in enumerate(sample_fracs):
                ts = max(0.05, min(max(0.1, actual_dur - 0.15), actual_dur * frac))
                out_png = frames_out_dir / f"qa_frame_{idx + 1}.png"
                proc = subprocess.run(
                    [
                        muxer.ffmpeg_exe,
                        "-y",
                        "-ss",
                        f"{ts:.2f}",
                        "-i",
                        str(video_path),
                        "-frames:v",
                        "1",
                        "-q:v",
                        "2",
                        str(out_png),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=30,
                    shell=False,
                    check=False,
                )
                if proc.returncode == 0 and out_png.exists() and out_png.stat().st_size > 1000:
                    extracted_paths.append(out_png)
                    img = Image.open(out_png).convert("RGB")
                    arr = np.asarray(img, dtype=np.float32)
                    arrays.append(arr)
                    mean_luma = float(np.mean(arr))
                    std_luma = float(np.std(arr))
                    frame_metrics.append(
                        {
                            "frame_index": idx + 1,
                            "timestamp_seconds": round(ts, 2),
                            "resolution": [img.width, img.height],
                            "mean_luma": round(mean_luma, 2),
                            "stddev_luma": round(std_luma, 2),
                            "non_blank": std_luma >= 8.5,
                        }
                    )

        inter_frame_diffs: list[float] = []
        for i in range(1, len(arrays)):
            diff = float(np.mean(np.abs(arrays[i] - arrays[i - 1])))
            inter_frame_diffs.append(round(diff, 2))

        non_blank_all = bool(frame_metrics) and all(m["non_blank"] for m in frame_metrics)
        visual_diversity_ok = len(inter_frame_diffs) == 0 or max(inter_frame_diffs) >= 2.0
        duration_delta = (
            round(abs(actual_dur - expected_duration), 3) if expected_duration > 0 else 0.0
        )
        duration_sync_ok = expected_duration <= 0 or duration_delta <= max(
            2.0, expected_duration * 0.2
        )
        audio_ok = (not require_audio) or has_audio

        passed = bool(
            probe.get("valid")
            and non_blank_all
            and visual_diversity_ok
            and duration_sync_ok
            and audio_ok
            and len(extracted_paths) >= 3
        )

        report = {
            "passed": passed,
            "has_video": has_video,
            "has_audio": has_audio,
            "actual_duration_seconds": actual_dur,
            "expected_duration_seconds": round(expected_duration, 2),
            "duration_delta_seconds": duration_delta,
            "duration_sync_ok": duration_sync_ok,
            "frames_extracted": len(extracted_paths),
            "non_blank_all": non_blank_all,
            "inter_frame_diffs": inter_frame_diffs,
            "visual_diversity_ok": visual_diversity_ok,
            "frame_metrics": frame_metrics,
        }
        return report, extracted_paths
