"""High-detail multi-mesh glTF 2.0 (.glb) procedural & CAD/organic geometry builder via trimesh."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial

from app.schemas.dynamic_learning import DynamicSceneSpec, SceneComponentSpec


def _hex_to_rgba(hex_color: str, opacity: float = 1.0) -> list[int]:
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) == 3:
        cleaned = "".join(c * 2 for c in cleaned)
    if len(cleaned) != 6:
        return [148, 163, 184, int(round(opacity * 255))]
    try:
        r = int(cleaned[0:2], 16)
        g = int(cleaned[2:4], 16)
        b = int(cleaned[4:6], 16)
    except ValueError:
        return [148, 163, 184, int(round(opacity * 255))]
    a = max(12, min(255, int(round(opacity * 255))))
    return [r, g, b, a]


def _hex_to_rgb_float(hex_color: str | None) -> list[float]:
    if not hex_color:
        return [0.0, 0.0, 0.0]
    rgba = _hex_to_rgba(hex_color, 1.0)
    return [rgba[0] / 255.0, rgba[1] / 255.0, rgba[2] / 255.0]


def _euler_transform(pos: list[float], rot: list[float], scale: list[float]) -> np.ndarray:
    rx, ry, rz = (float(rot[0]), float(rot[1]), float(rot[2]))
    mat_r = trimesh.transformations.euler_matrix(rx, ry, rz, axes="sxyz")
    mat_s = np.diag([float(scale[0]), float(scale[1]), float(scale[2]), 1.0])
    mat = mat_r @ mat_s
    mat[:3, 3] = [float(pos[0]), float(pos[1]), float(pos[2])]
    return mat


def _build_lathe_profile(params: dict[str, Any], arc_deg: float = 360.0) -> trimesh.Trimesh:
    raw_pts = params.get("profile")
    if isinstance(raw_pts, list) and len(raw_pts) >= 2:
        pts = np.array([[max(0.01, float(p[0])), float(p[1])] for p in raw_pts], dtype=float)
    else:
        r0 = float(params.get("radius_bottom", params.get("radius", 1.1)))
        r1 = float(params.get("radius_top", r0 * 0.72))
        h = float(params.get("height", 2.0))
        pts = np.array(
            [
                [max(0.02, r0), -h / 2],
                [max(0.02, (r0 + r1) * 0.54), 0.0],
                [max(0.02, r1), h / 2],
            ],
            dtype=float,
        )

    wall = float(params.get("wall_thickness", 0.0))
    sections = max(24, min(64, int(params.get("segments", 42))))
    theta = math.radians(max(45.0, min(360.0, arc_deg)))

    if wall > 0.0 or theta < math.radians(359.0):
        wt = wall if wall > 0.01 else max(0.05, float(pts[:, 0].mean()) * 0.09)
        outer = pts
        inner = pts[::-1].copy()
        inner[:, 0] = np.maximum(0.01, inner[:, 0] - wt)
        closed_loop = np.vstack([outer, inner])
        return trimesh.creation.revolve(closed_loop, angle=theta, sections=sections)
    # Closed solid lathe from center axis
    bottom_cap = np.array([[0.0, pts[0, 1]]])
    top_cap = np.array([[0.0, pts[-1, 1]]])
    solid_pts = np.vstack([bottom_cap, pts, top_cap])
    return trimesh.creation.revolve(solid_pts, angle=theta, sections=sections)


def _build_radial_blades(params: dict[str, Any]) -> trimesh.Trimesh:
    blade_count = max(6, min(36, int(params.get("blade_count", 18))))
    hub_r = float(params.get("hub_radius", 0.38))
    tip_r = max(hub_r + 0.15, float(params.get("tip_radius", 1.35)))
    chord = float(params.get("chord", 0.28))
    thickness = float(params.get("blade_thickness", 0.045))
    pitch_rad = math.radians(float(params.get("pitch_deg", 32.0)))
    axial_len = float(params.get("hub_length", chord * 1.15))

    hub = trimesh.creation.cylinder(radius=hub_r, height=axial_len, sections=32)
    cone = trimesh.creation.cone(radius=hub_r * 0.85, height=axial_len * 0.65, sections=32)
    cone.apply_translation([0.0, 0.0, axial_len * 0.55])
    parts: list[trimesh.Trimesh] = [hub, cone]

    blade_span = tip_r - hub_r * 0.85
    for idx in range(blade_count):
        ang = (2.0 * math.pi * idx) / blade_count
        blade = trimesh.creation.box(extents=[blade_span, thickness, chord])
        blade.apply_translation([hub_r * 0.85 + blade_span * 0.5, 0.0, 0.0])
        twist = trimesh.transformations.rotation_matrix(pitch_rad, [1.0, 0.0, 0.0])
        blade.apply_transform(twist)
        rot_z = trimesh.transformations.rotation_matrix(ang, [0.0, 0.0, 1.0])
        blade.apply_transform(rot_z)
        parts.append(blade)

    return trimesh.util.concatenate(parts)


def _build_gear_wheel(params: dict[str, Any]) -> trimesh.Trimesh:
    teeth = max(8, min(48, int(params.get("teeth", 20))))
    pitch_r = float(params.get("radius", 1.1))
    tooth_h = float(params.get("tooth_depth", pitch_r * 0.14))
    thickness = float(params.get("thickness", 0.34))
    bore_r = float(params.get("bore_radius", pitch_r * 0.28))

    # Build polygonal toothed gear contour
    pts_per_tooth = 4
    n_pts = teeth * pts_per_tooth
    poly_2d: list[list[float]] = []
    r_root = max(bore_r + 0.08, pitch_r - tooth_h * 0.5)
    r_tip = pitch_r + tooth_h * 0.55
    for i in range(n_pts):
        ang = (2.0 * math.pi * i) / n_pts
        phase = i % pts_per_tooth
        r = r_tip if phase in (1, 2) else r_root
        poly_2d.append([r * math.cos(ang), r * math.sin(ang)])

    try:
        from shapely.geometry import Point, Polygon

        outer_poly = Polygon(poly_2d)
        inner_hole = Point(0, 0).buffer(max(0.05, bore_r), resolution=24)
        diff = outer_poly.difference(inner_hole)
        mesh = trimesh.creation.extrude_polygon(diff, height=thickness)
        mesh.apply_translation([0.0, 0.0, -thickness * 0.5])
        return mesh
    except Exception:
        outer_cyl = trimesh.creation.annulus(
            r_min=max(0.05, bore_r), r_max=r_root, height=thickness, sections=36
        )
        parts = [outer_cyl]
        for t in range(teeth):
            ang = (2.0 * math.pi * t) / teeth
            tooth = trimesh.creation.box(
                extents=[tooth_h * 1.1, (2 * math.pi * pitch_r) / (teeth * 2.2), thickness * 0.96]
            )
            tooth.apply_translation([r_root + tooth_h * 0.4, 0.0, 0.0])
            tooth.apply_transform(trimesh.transformations.rotation_matrix(ang, [0, 0, 1]))
            parts.append(tooth)
        return trimesh.util.concatenate(parts)


def _build_swept_tube(params: dict[str, Any]) -> trimesh.Trimesh:
    raw_pts = params.get("points")
    if isinstance(raw_pts, list) and len(raw_pts) >= 2:
        ctrl = np.array([[float(p[0]), float(p[1]), float(p[2])] for p in raw_pts], dtype=float)
    else:
        ctrl = np.array(
            [[-0.8, -0.5, 0.0], [-0.3, 0.8, 0.2], [0.5, 1.0, 0.0], [0.9, -0.2, -0.2]],
            dtype=float,
        )
    radius = float(params.get("tube_radius", 0.16))
    # Smooth subdivision interpolation along waypoints
    dense: list[np.ndarray] = []
    for i in range(len(ctrl) - 1):
        for s in np.linspace(0.0, 1.0, 10, endpoint=(i == len(ctrl) - 2)):
            dense.append((1.0 - s) * ctrl[i] + s * ctrl[i + 1])
    path = np.array(dense, dtype=float)

    parts: list[trimesh.Trimesh] = []
    for i in range(len(path) - 1):
        p0, p1 = path[i], path[i + 1]
        seg_vec = p1 - p0
        seg_len = float(np.linalg.norm(seg_vec))
        if seg_len < 1e-4:
            continue
        cyl = trimesh.creation.cylinder(radius=radius, height=seg_len, sections=16)
        direction = seg_vec / seg_len
        z_axis = np.array([0.0, 0.0, 1.0])
        if not np.allclose(direction, z_axis):
            rot = trimesh.geometry.align_vectors(z_axis, direction)
            cyl.apply_transform(rot)
        cyl.apply_translation((p0 + p1) * 0.5)
        parts.append(cyl)
        sph = trimesh.creation.icosphere(subdivisions=2, radius=radius * 0.99)
        sph.apply_translation(p1)
        parts.append(sph)
    return trimesh.util.concatenate(parts) if parts else trimesh.creation.icosphere(radius=radius)


def _build_organic_chamber(params: dict[str, Any]) -> trimesh.Trimesh:
    rx = float(params.get("radius_x", params.get("radius", 0.9)))
    ry = float(params.get("radius_y", rx * 1.25))
    rz = float(params.get("radius_z", rx * 0.95))
    taper = float(params.get("taper", 0.35))
    mesh = trimesh.creation.icosphere(subdivisions=3, radius=1.0)
    verts = mesh.vertices.copy()
    # Taper bottom apex like a cardiac ventricle or organic organ chamber
    y_norm = verts[:, 1]
    taper_scale = np.where(y_norm < 0.0, 1.0 + y_norm * taper, 1.0 - y_norm * 0.12)
    verts[:, 0] *= rx * taper_scale
    verts[:, 1] *= ry
    verts[:, 2] *= rz * taper_scale
    mesh.vertices = verts
    return mesh


def _build_helix_strand(params: dict[str, Any]) -> trimesh.Trimesh:
    radius = float(params.get("radius", 0.85))
    height = float(params.get("height", 4.6))
    turns = float(params.get("turns", 2.0))
    steps = max(20, int(turns * 18))
    parts: list[trimesh.Trimesh] = []
    for strand_phase in (0.0, math.pi):
        prev: np.ndarray | None = None
        for i in range(steps + 1):
            frac = i / steps
            ang = frac * turns * 2.0 * math.pi + strand_phase
            pt = np.array([radius * math.cos(ang), (frac - 0.5) * height, radius * math.sin(ang)])
            if prev is not None:
                vec = pt - prev
                dist = float(np.linalg.norm(vec))
                seg = trimesh.creation.cylinder(radius=0.075, height=dist, sections=10)
                seg.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], vec / dist))
                seg.apply_translation((prev + pt) * 0.5)
                parts.append(seg)
            prev = pt
    # Add complementary base-pair rungs
    for idx in range(0, steps + 1, 3):
        frac = idx / steps
        ang = frac * turns * 2.0 * math.pi
        p1 = np.array([radius * math.cos(ang), (frac - 0.5) * height, radius * math.sin(ang)])
        p2 = np.array(
            [
                radius * math.cos(ang + math.pi),
                (frac - 0.5) * height,
                radius * math.sin(ang + math.pi),
            ]
        )
        vec = p2 - p1
        dist = float(np.linalg.norm(vec))
        if dist > 1e-4:
            rung = trimesh.creation.cylinder(radius=0.045, height=dist, sections=8)
            rung.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], vec / dist))
            rung.apply_translation((p1 + p2) * 0.5)
            parts.append(rung)
    return trimesh.util.concatenate(parts)


def _build_component_trimesh(comp: SceneComponentSpec) -> trimesh.Trimesh:
    p = comp.geometry_params or {}
    s = comp.shape
    if s == "lathe_profile":
        return _build_lathe_profile(p, arc_deg=360.0)
    if s == "cutaway_shell":
        return _build_lathe_profile(p, arc_deg=float(p.get("arc_deg", 230.0)))
    if s == "radial_blades":
        return _build_radial_blades(p)
    if s == "gear_wheel":
        return _build_gear_wheel(p)
    if s == "bearing_ring":
        outer = trimesh.creation.annulus(
            r_min=float(p.get("inner_radius", 0.55)),
            r_max=float(p.get("outer_radius", 0.85)),
            height=float(p.get("width", 0.22)),
            sections=32,
        )
        balls = [outer]
        mid_r = (float(p.get("inner_radius", 0.55)) + float(p.get("outer_radius", 0.85))) * 0.5
        ball_r = max(
            0.04, (float(p.get("outer_radius", 0.85)) - float(p.get("inner_radius", 0.55))) * 0.35
        )
        for i in range(10):
            ang = 2 * math.pi * i / 10
            b = trimesh.creation.icosphere(subdivisions=1, radius=ball_r)
            b.apply_translation([mid_r * math.cos(ang), mid_r * math.sin(ang), 0.0])
            balls.append(b)
        return trimesh.util.concatenate(balls)
    if s in {"swept_tube", "curve_tube", "airflow_streamlines"}:
        return _build_swept_tube(p)
    if s == "organic_chamber":
        return _build_organic_chamber(p)
    if s == "helix_strand":
        return _build_helix_strand(p)
    if s in {"accretion_disk", "gravitational_lens", "torus", "orbital_ring"}:
        return trimesh.creation.annulus(
            r_min=max(0.2, float(p.get("inner_radius", float(p.get("radius", 1.8)) * 0.72))),
            r_max=float(p.get("outer_radius", float(p.get("radius", 2.0)))),
            height=float(p.get("tube", 0.14)) * 1.4,
            sections=48,
        )
    if s in {"polar_jet", "cone", "cone_frustum"}:
        r_b = float(p.get("radius", p.get("radius_bottom", 0.7)))
        r_t = 0.02 if s in {"cone", "polar_jet"} else float(p.get("radius_top", 0.4))
        h = float(p.get("height", 1.8))
        return trimesh.creation.cone(radius=max(r_b, r_t), height=h, sections=32)
    if s == "cylinder":
        return trimesh.creation.cylinder(
            radius=float(p.get("radius_bottom", p.get("radius_top", p.get("radius", 0.7)))),
            height=float(p.get("height", 1.8)),
            sections=32,
        )
    if s == "box":
        return trimesh.creation.box(
            extents=[
                float(p.get("width", 1.1)),
                float(p.get("height", 1.1)),
                float(p.get("depth", 1.1)),
            ]
        )
    if s in {"parametric_wave", "parametric_surface"}:
        pts = np.array(
            [[-3.2 + 0.25 * i, 0.7 * math.sin(0.65 * i), 0.0] for i in range(26)],
            dtype=float,
        )
        return _build_swept_tube({"points": pts.tolist(), "tube_radius": 0.08})
    if s == "bar_array":
        parts = []
        bars = max(3, min(10, int(p.get("bars", 6))))
        spacing = float(p.get("spacing", 0.55))
        for i in range(bars):
            bh = max(0.3, 1.8 / (i + 1))
            box = trimesh.creation.box(extents=[0.32, bh, 0.32])
            box.apply_translation([(i - bars * 0.5) * spacing, bh * 0.5, 0.0])
            parts.append(box)
        return trimesh.util.concatenate(parts)
    return trimesh.creation.icosphere(subdivisions=3, radius=float(p.get("radius", 0.85)))


class ProceduralGLBMeshBuilder:
    """Compiles a validated DynamicSceneSpec into a multi-mesh binary glTF 2.0 (.glb) file."""

    @staticmethod
    def build_glb_bytes(spec: DynamicSceneSpec) -> tuple[bytes, dict[str, Any]]:
        scene = trimesh.Scene()
        total_verts = 0
        total_faces = 0
        watertight_count = 0

        for comp in spec.components:
            mesh = _build_component_trimesh(comp)
            rgba = _hex_to_rgba(comp.color, comp.opacity)
            emissive_rgb = _hex_to_rgb_float(comp.emissive)
            mat = PBRMaterial(
                name=f"mat_{comp.id}",
                baseColorFactor=[
                    rgba[0] / 255.0,
                    rgba[1] / 255.0,
                    rgba[2] / 255.0,
                    rgba[3] / 255.0,
                ],
                metallicFactor=float(comp.metalness),
                roughnessFactor=float(comp.roughness),
                emissiveFactor=[v * float(comp.emissive_intensity) for v in emissive_rgb],
                alphaMode="BLEND" if comp.opacity < 0.98 else "OPAQUE",
            )
            mesh.visual = trimesh.visual.TextureVisuals(material=mat)
            transform = _euler_transform(comp.position, comp.rotation, comp.scale)
            scene.add_geometry(
                mesh,
                node_name=comp.id,
                geom_name=comp.name[:48],
                transform=transform,
            )
            total_verts += len(mesh.vertices)
            total_faces += len(mesh.faces)
            if mesh.is_watertight:
                watertight_count += 1

        glb_bytes = bytes(scene.export(file_type="glb"))
        stats = {
            "format": "glb",
            "components_count": len(spec.components),
            "vertex_count": int(total_verts),
            "total_vertices": int(total_verts),
            "face_count": int(total_faces),
            "total_faces": int(total_faces),
            "watertight_components": int(watertight_count),
            "glb_bytes": len(glb_bytes),
        }
        return glb_bytes, stats
