"""Headless Blender 5.2+ bpy generator for Project AetherSpire v3 High-Definition Character Models.

Produces 3 richly sculpted, UV-mapped, vertex-AO-baked stylized Modern Wizard101 character models:
  1. wizard_hero_v3.glb             — High-Def Archmage Hero (front + 3rd-person back silhouette)
  2. wizard_companion_elara_v3.glb  — High-Def Youthful Student Wizard (Scholar Elara)
  3. arcane_golem_v3.glb            — High-Def Chiseled Runestone Sentinel

Standard Blender coordinates (+Z up, z=0 at feet, +Y forward) exported with export_yup=True
so every model imports upright (+Y up, -Z forward) in Godot 4.7.2.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(
    name: str,
    rgba: tuple[float, float, float, float],
    roughness: float = 0.52,
    metallic: float = 0.0,
    emission: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
):
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        if emission is not None and emission_strength > 0.0:
            bsdf.inputs["Emission Color"].default_value = emission
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def init_palette() -> dict[str, object]:
    return {
        "robe_purple": make_mat("Mat_Char_Robe_Purple", (0.96, 0.92, 1.0, 1.0), 0.58),
        "robe_azure": make_mat("Mat_Char_Robe_Azure", (0.94, 0.98, 1.0, 1.0), 0.54),
        "starry": make_mat("Mat_Char_Starry", (0.95, 0.95, 1.0, 1.0), 0.45),
        "leather": make_mat("Mat_Char_Leather", (0.95, 0.92, 0.90, 1.0), 0.62),
        "gold": make_mat("Mat_Char_Gold", (1.0, 0.96, 0.88, 1.0), 0.24, metallic=0.72),
        "parchment": make_mat("Mat_Char_Parchment", (1.0, 0.98, 0.94, 1.0), 0.72),
        "runestone": make_mat("Mat_Char_Runestone", (0.96, 0.94, 1.0, 1.0), 0.66),
        "runestone_dark": make_mat("Mat_Char_Runestone_Dark", (0.58, 0.54, 0.68, 1.0), 0.68),
        "skin_warm": make_mat("Mat_Char_Skin", (0.94, 0.74, 0.60, 1.0), 0.56),
        "skin_elara": make_mat("Mat_Char_Skin_Elara", (0.96, 0.78, 0.66, 1.0), 0.54),
        "hair_silver": make_mat("Mat_Char_Hair_Silver", (0.86, 0.85, 0.94, 1.0), 0.58),
        "hair_auburn": make_mat("Mat_Char_Hair_Auburn", (0.48, 0.19, 0.11, 1.0), 0.52),
        "eye_white": make_mat("Mat_Char_Eye_White", (0.98, 0.98, 1.0, 1.0), 0.15),
        "eye_iris_blue": make_mat("Mat_Char_Eye_IrisBlue", (0.20, 0.66, 0.94, 1.0), 0.15),
        "eye_iris_emerald": make_mat("Mat_Char_Eye_IrisEmerald", (0.16, 0.78, 0.58, 1.0), 0.15),
        "eye_pupil": make_mat("Mat_Char_Eye_Pupil", (0.06, 0.04, 0.10, 1.0), 0.10),
        "lip_warm": make_mat("Mat_Char_Lip", (0.76, 0.42, 0.40, 1.0), 0.48),
        "wood_gnarled": make_mat("Mat_Char_Wood_Gnarled", (0.32, 0.19, 0.11, 1.0), 0.66),
        "cloth_white": make_mat("Mat_Char_Cloth_White", (0.94, 0.92, 0.96, 1.0), 0.62),
        "feather_gold": make_mat("Mat_Char_Feather_Gold", (0.98, 0.64, 0.18, 1.0), 0.48),
        "glow_purple": make_mat("Mat_Glow_Purple", (0.86, 0.36, 1.0, 1.0), 0.15, emission=(0.86, 0.34, 1.0, 1.0), emission_strength=2.4),
        "glow_cyan": make_mat("Mat_Glow_Cyan", (0.28, 0.92, 1.0, 1.0), 0.15, emission=(0.26, 0.90, 1.0, 1.0), emission_strength=2.4),
        "glow_gold": make_mat("Mat_Glow_Gold", (1.0, 0.84, 0.30, 1.0), 0.16, emission=(1.0, 0.82, 0.28, 1.0), emission_strength=2.3),
        "glow_magenta": make_mat("Mat_Glow_Magenta", (1.0, 0.28, 0.66, 1.0), 0.15, emission=(1.0, 0.26, 0.64, 1.0), emission_strength=2.3),
    }


def assign_box_uvs(bm: bmesh.types.BMesh, scale: float = 1.0) -> None:
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            loop[uv_layer].uv = (u, v)


def assign_cylindrical_uvs(bm: bmesh.types.BMesh, z_min: float, z_max: float, u_repeat: float = 2.0) -> None:
    """Cylindrical UV wrap with v=0 at z_min (hem) and v=1 at z_max (top)."""
    uv_layer = bm.loops.layers.uv.verify()
    span = max(0.001, z_max - z_min)
    for face in bm.faces:
        for loop in face.loops:
            co = loop.vert.co
            ang = math.atan2(co.y, co.x)
            u = ((ang / (2.0 * math.pi)) + 0.5) * u_repeat
            v = max(0.0, min(1.0, (co.z - z_min) / span))
            loop[uv_layer].uv = (u, v)


def bake_vertex_ao(obj) -> None:
    """Bake stylized vertical + normal-crevice AO into Blender 5.2 Color attribute."""
    if obj.type != "MESH" or len(obj.data.vertices) == 0:
        return
    mesh = obj.data
    zs = [v.co.z for v in mesh.vertices]
    z_min, z_max = min(zs), max(zs)
    span = max(0.001, z_max - z_min)

    color_attr = mesh.color_attributes.get("Color")
    if color_attr is None:
        color_attr = mesh.color_attributes.new(name="Color", type="BYTE_COLOR", domain="CORNER")

    for poly in mesh.polygons:
        for loop_idx in poly.loop_indices:
            v = mesh.vertices[mesh.loops[loop_idx].vertex_index]
            h_frac = (v.co.z - z_min) / span
            up_dot = max(0.0, min(1.0, v.normal.z * 0.5 + 0.5))
            ao = max(0.32, min(1.0, 0.45 + 0.35 * up_dot + 0.22 * h_frac))
            color_attr.data[loop_idx].color = (ao, ao, ao, 1.0)


def finalize_mesh(
    name: str,
    bm: bmesh.types.BMesh,
    mat,
    smooth: bool = True,
    subsurf: int = 0,
    cyl_uv: tuple[float, float, float] | None = None,
    box_uv_scale: float = 1.2,
):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if cyl_uv is not None:
        assign_cylindrical_uvs(bm, cyl_uv[0], cyl_uv[1], cyl_uv[2])
    else:
        assign_box_uvs(bm, box_uv_scale)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = smooth
    if subsurf > 0:
        mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bake_vertex_ao(obj)
    return obj


def make_swept_tube(
    name: str,
    points: list[tuple[float, float, float]],
    radii: list[float],
    segs: int,
    mat,
    twist_ridges: float = 0.0,
    ridge_freq: int = 5,
    cap_ends: bool = True,
    subsurf: int = 0,
):
    """Build an organic swept curved tube along 3D spine points (hair locks, gnarled staves, arms, ribbons)."""
    bm = bmesh.new()
    pts = [Vector(p) for p in points]
    rings = []
    n_pts = len(pts)

    prev_up = Vector((0.0, 0.0, 1.0))
    for i in range(n_pts):
        if i == 0:
            tangent = (pts[1] - pts[0]).normalized()
        elif i == n_pts - 1:
            tangent = (pts[-1] - pts[-2]).normalized()
        else:
            tangent = (pts[i + 1] - pts[i - 1]).normalized()
        if tangent.length < 1e-5:
            tangent = Vector((0.0, 0.0, 1.0))
        ref = prev_up if abs(tangent.dot(prev_up)) < 0.92 else Vector((1.0, 0.0, 0.0))
        binorm = tangent.cross(ref).normalized()
        norm = binorm.cross(tangent).normalized()
        prev_up = norm

        r = max(0.002, radii[i])
        t_frac = i / max(1, n_pts - 1)
        ring = []
        for s in range(segs):
            ang = (2.0 * math.pi * s) / segs
            rad_mod = 1.0 + twist_ridges * math.sin(ang * ridge_freq + t_frac * math.pi * 4.0)
            offset = (norm * math.cos(ang) + binorm * math.sin(ang)) * (r * rad_mod)
            ring.append(bm.verts.new(pts[i] + offset))
        rings.append(ring)

    for i in range(n_pts - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][ns], rings[i + 1][ns], rings[i + 1][s]))
    if cap_ends:
        bm.faces.new(tuple(reversed(rings[0])))
        bm.faces.new(tuple(rings[-1]))

    zs = [p.z for p in pts]
    return finalize_mesh(name, bm, mat, smooth=True, subsurf=subsurf, cyl_uv=(min(zs), max(zs), 1.5))


def make_bevel_box(name: str, loc, size, rot=(0.0, 0.0, 0.0), mat=None, bevel: float = 0.015, smooth: bool = False):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0.0:
        mod = obj.modifiers.new(name="Bevel", type="BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if mat is not None:
        obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = smooth
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    assign_box_uvs(bm, 1.4)
    bm.to_mesh(obj.data)
    bm.free()
    bake_vertex_ao(obj)
    return obj


def make_torus(name: str, loc, major_r: float, minor_r: float, rot=(0.0, 0.0, 0.0), mat=None, major_segs: int = 32, minor_segs: int = 12):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=major_segs,
        minor_segments=minor_segs,
        major_radius=major_r,
        minor_radius=minor_r,
        location=loc,
        rotation=rot,
    )
    obj = bpy.context.active_object
    obj.name = name
    if mat is not None:
        obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    bake_vertex_ao(obj)
    return obj


def make_sphere(name: str, loc, radius: float, scale=(1.0, 1.0, 1.0), rot=(0.0, 0.0, 0.0), mat=None, segs: int = 22, rings: int = 14):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=radius, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    if mat is not None:
        obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    bake_vertex_ao(obj)
    return obj


def make_crystal(name: str, loc, radius: float, height: float, rot=(0.0, 0.0, 0.0), mat=None):
    bm = bmesh.new()
    sides = 8
    top = bm.verts.new((0.0, 0.0, height * 0.56))
    bot = bm.verts.new((0.0, 0.0, -height * 0.44))
    upper_ring = []
    lower_ring = []
    for i in range(sides):
        ang = (2.0 * math.pi * i) / sides
        r_u = radius * (0.95 if i % 2 == 0 else 0.85)
        r_l = radius * (1.02 if i % 2 == 0 else 0.90)
        upper_ring.append(bm.verts.new((math.cos(ang) * r_u, math.sin(ang) * r_u, height * 0.22)))
        lower_ring.append(bm.verts.new((math.cos(ang) * r_l, math.sin(ang) * r_l, -height * 0.14)))
    for i in range(sides):
        nxt = (i + 1) % sides
        bm.faces.new((top, upper_ring[i], upper_ring[nxt]))
        bm.faces.new((upper_ring[i], lower_ring[i], lower_ring[nxt], upper_ring[nxt]))
        bm.faces.new((bot, lower_ring[nxt], lower_ring[i]))
    obj = finalize_mesh(name, bm, mat, smooth=False)
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def make_articulated_hand(
    prefix: str,
    wrist_pos: Vector,
    rot_deg: tuple[float, float, float],
    is_right: bool,
    is_gripping: bool,
    skin_mat,
    glove_mat,
) -> list:
    """Build a true sculpted 5-fingered cartoon hand (palm + thumb + 4 curled fingers)."""
    objs = []
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix()
    sign = 1.0 if is_right else -1.0

    def to_world(local_v: Vector) -> tuple[float, float, float]:
        w = wrist_pos + (rot_m @ local_v)
        return (w.x, w.y, w.z)

    # Sculpted palm + wrist cuff
    palm = make_sphere(f"{prefix}_Palm", to_world(Vector((0.0, 0.045, 0.0))), 0.048, scale=(1.05, 1.15, 0.62), rot=[math.radians(a) for a in rot_deg], mat=glove_mat)
    objs.append(palm)

    # 4 articulated fingers (index, middle, ring, pinky)
    finger_specs = [
        (-0.032 * sign, 0.088, 0.013, 0.056),
        (-0.010 * sign, 0.094, 0.0135, 0.062),
        (0.012 * sign, 0.090, 0.013, 0.056),
        (0.032 * sign, 0.082, 0.011, 0.044),
    ]
    for idx, (fx, fy, fr, flen) in enumerate(finger_specs):
        curl_z = -0.042 if is_gripping else 0.012
        curl_y = 0.025 if is_gripping else flen
        p0 = to_world(Vector((fx, fy * 0.72, 0.0)))
        p1 = to_world(Vector((fx, fy + flen * 0.45, curl_z * 0.35)))
        p2 = to_world(Vector((fx, fy + curl_y, curl_z)))
        objs.append(make_swept_tube(f"{prefix}_Finger_{idx}", [p0, p1, p2], [fr, fr * 0.90, fr * 0.72], 8, skin_mat))

    # Articulated thumb
    t_p0 = to_world(Vector((-0.044 * sign, 0.032, -0.008)))
    t_p1 = to_world(Vector((-0.064 * sign, 0.062, -0.018 if is_gripping else 0.004)))
    t_p2 = to_world(Vector((-0.050 * sign, 0.086, -0.032 if is_gripping else 0.014)))
    objs.append(make_swept_tube(f"{prefix}_Thumb", [t_p0, t_p1, t_p2], [0.015, 0.013, 0.010], 8, skin_mat))
    return objs


def make_stylized_head(
    prefix: str,
    center: Vector,
    is_bearded: bool,
    pal: dict,
    iris_mat,
) -> list:
    """Sculpted cartoon head with tapered chin, cheeks, layered eyes with catchlights, brows & hair/beard."""
    objs = []
    skin = pal["skin_warm"] if is_bearded else pal["skin_elara"]

    # Sculpted ovoid head with tapered chin & cheekbone definition via bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=0.165)
    for v in bm.verts:
        # Elongate vertically slightly, taper jaw/chin cleanly
        v.co.z *= 1.12
        v.co.x *= 0.94
        if v.co.z < -0.02:
            t = min(1.0, (-v.co.z - 0.02) / 0.16)
            v.co.x *= (1.0 - 0.30 * t)
            if v.co.y > 0.0:
                v.co.y *= (1.0 + 0.08 * t)
        # Subtle brow ridge & cheek fullness
        if 0.01 < v.co.z < 0.06 and v.co.y > 0.08:
            v.co.y += 0.012
        v.co += center
    objs.append(finalize_mesh(f"{prefix}_HeadMesh", bm, skin, smooth=True, subsurf=1))

    # Sculpted ears
    for side, sx in [("L", -0.155), ("R", 0.155)]:
        objs.append(make_sphere(f"{prefix}_Ear_{side}", center + Vector((sx, -0.01, -0.01)), 0.034, scale=(0.45, 0.78, 1.15), mat=skin))

    # Sculpted nose
    nose_scale = (0.85, 1.35, 0.95) if is_bearded else (0.70, 1.15, 0.75)
    objs.append(make_sphere(f"{prefix}_Nose", center + Vector((0.0, 0.168, -0.012)), 0.028 if is_bearded else 0.022, scale=nose_scale, mat=skin))

    # Layered expressive cartoon eyes (sclera + colored iris + pupil + bright white specular catchlight!)
    eye_scale = 1.0 if is_bearded else 1.24
    for side, sx in [("L", -0.058), ("R", 0.058)]:
        ep = center + Vector((sx, 0.140, 0.028))
        objs.append(make_sphere(f"{prefix}_EyeWhite_{side}", ep, 0.026 * eye_scale, scale=(1.05, 0.65, 1.12), mat=pal["eye_white"], segs=16, rings=10))
        objs.append(make_sphere(f"{prefix}_EyeIris_{side}", ep + Vector((0.0, 0.014 * eye_scale, 0.0)), 0.017 * eye_scale, scale=(1.0, 0.45, 1.10), mat=iris_mat, segs=14, rings=8))
        objs.append(make_sphere(f"{prefix}_EyePupil_{side}", ep + Vector((0.0, 0.019 * eye_scale, 0.0)), 0.009 * eye_scale, scale=(1.0, 0.40, 1.05), mat=pal["eye_pupil"], segs=12, rings=8))
        objs.append(make_sphere(f"{prefix}_EyeCatch_{side}", ep + Vector((0.006 * eye_scale, 0.022 * eye_scale, 0.007 * eye_scale)), 0.0045 * eye_scale, mat=pal["eye_white"], segs=8, rings=6))

    if is_bearded:
        hair = pal["hair_silver"]
        # Expressive bushy silver eyebrows
        for side, sx in [("L", -0.062), ("R", 0.062)]:
            b_pts = [
                center + Vector((sx * 0.45, 0.155, 0.062)),
                center + Vector((sx * 1.02, 0.152, 0.074)),
                center + Vector((sx * 1.55, 0.125, 0.064)),
            ]
            objs.append(make_swept_tube(f"{prefix}_Brow_{side}", b_pts, [0.015, 0.018, 0.007], 8, hair))

        # Sculpted curled mustache plumes
        for side, sx in [("L", -1.0), ("R", 1.0)]:
            m_pts = [
                center + Vector((0.01 * sx, 0.165, -0.048)),
                center + Vector((0.065 * sx, 0.162, -0.056)),
                center + Vector((0.125 * sx, 0.135, -0.072)),
                center + Vector((0.152 * sx, 0.115, -0.055)),
            ]
            objs.append(make_swept_tube(f"{prefix}_Mustache_{side}", m_pts, [0.024, 0.026, 0.016, 0.006], 10, hair))

        # 7 individually sculpted flowing silver beard locks (NOT a plain cone!)
        beard_locks = [
            (0.0, 0.145, -0.065, 0.0, 0.155, -0.24, 0.0, 0.115, -0.40, 0.052),
            (-0.048, 0.135, -0.060, -0.068, 0.138, -0.21, -0.055, 0.105, -0.35, 0.042),
            (0.048, 0.135, -0.060, 0.068, 0.138, -0.21, 0.055, 0.105, -0.35, 0.042),
            (-0.092, 0.105, -0.050, -0.112, 0.102, -0.18, -0.095, 0.080, -0.29, 0.034),
            (0.092, 0.105, -0.050, 0.112, 0.102, -0.18, 0.095, 0.080, -0.29, 0.034),
            (-0.125, 0.060, -0.030, -0.142, 0.045, -0.13, -0.128, 0.030, -0.22, 0.028),
            (0.125, 0.060, -0.030, 0.142, 0.045, -0.13, 0.128, 0.030, -0.22, 0.028),
        ]
        for idx, (x0, y0, z0, x1, y1, z1, x2, y2, z2, r0) in enumerate(beard_locks):
            pts = [center + Vector((x0, y0, z0)), center + Vector((x1, y1, z1)), center + Vector((x2, y2, z2))]
            objs.append(make_swept_tube(f"{prefix}_BeardLock_{idx}", pts, [r0, r0 * 0.78, 0.008], 10, hair))

        # Back hair tufts peeking beneath hat brim
        for idx, ang_deg in enumerate([-150, -120, 120, 150, 180]):
            ang = math.radians(ang_deg)
            p0 = center + Vector((math.sin(ang) * 0.14, math.cos(ang) * 0.14, 0.05))
            p1 = center + Vector((math.sin(ang) * 0.165, math.cos(ang) * 0.165, -0.06))
            p2 = center + Vector((math.sin(ang) * 0.18, math.cos(ang) * 0.18, -0.15))
            objs.append(make_swept_tube(f"{prefix}_BackHair_{idx}", [p0, p1, p2], [0.034, 0.028, 0.008], 8, hair))
    else:
        hair = pal["hair_auburn"]
        # Clean expressive eyebrows, upper lash line & gentle smile
        for side, sx in [("L", -0.058), ("R", 0.058)]:
            b_pts = [
                center + Vector((sx * 0.55, 0.152, 0.068)),
                center + Vector((sx * 1.05, 0.150, 0.076)),
                center + Vector((sx * 1.50, 0.128, 0.066)),
            ]
            objs.append(make_swept_tube(f"{prefix}_Brow_{side}", b_pts, [0.008, 0.009, 0.004], 6, hair))
            lash_pts = [
                center + Vector((sx * 0.65, 0.152, 0.048)),
                center + Vector((sx * 1.05, 0.154, 0.052)),
                center + Vector((sx * 1.42, 0.138, 0.042)),
            ]
            objs.append(make_swept_tube(f"{prefix}_Lash_{side}", lash_pts, [0.005, 0.006, 0.004], 6, pal["eye_pupil"]))

        smile_pts = [
            center + Vector((-0.034, 0.152, -0.068)),
            center + Vector((0.0, 0.162, -0.076)),
            center + Vector((0.034, 0.152, -0.068)),
        ]
        objs.append(make_swept_tube(f"{prefix}_Smile", smile_pts, [0.006, 0.009, 0.006], 8, pal["lip_warm"]))

        # Sculpted chestnut hair cap + parted bangs + twin sweeping side braids with gold hair clasps
        objs.append(make_sphere(f"{prefix}_HairCap", center + Vector((0.0, -0.025, 0.045)), 0.174, scale=(1.02, 1.06, 1.02), mat=hair))
        for side, sx in [("L", -1.0), ("R", 1.0)]:
            bang_pts = [
                center + Vector((0.02 * sx, 0.140, 0.120)),
                center + Vector((0.095 * sx, 0.142, 0.088)),
                center + Vector((0.148 * sx, 0.105, 0.015)),
            ]
            objs.append(make_swept_tube(f"{prefix}_Bang_{side}", bang_pts, [0.034, 0.030, 0.012], 10, hair))

            # Sweeping side braid resting over front shoulder
            braid_pts = [
                center + Vector((0.152 * sx, 0.01, 0.02)),
                center + Vector((0.185 * sx, 0.035, -0.10)),
                center + Vector((0.195 * sx, 0.095, -0.24)),
                center + Vector((0.175 * sx, 0.145, -0.38)),
                center + Vector((0.160 * sx, 0.155, -0.46)),
            ]
            objs.append(make_swept_tube(f"{prefix}_Braid_{side}", braid_pts, [0.042, 0.038, 0.032, 0.024, 0.008], 10, hair, twist_ridges=0.16, ridge_freq=4))
            objs.append(make_torus(f"{prefix}_BraidClasp_{side}", center + Vector((0.175 * sx, 0.145, -0.38)), 0.028, 0.008, mat=pal["gold"]))

    return objs


def make_hd_crooked_hat(
    prefix: str,
    base_loc: Vector,
    brim_r: float,
    crown_r: float,
    height: float,
    hat_mat,
    starry_mat,
    band_mat,
    gold_mat,
    gem_mat,
    flop_x: float = 0.24,
    flop_y: float = -0.28,
    tilt_rad: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> list:
    """High-definition organically creased crooked wizard hat with 3D gold rim piping & starry underside."""
    objs = []
    rot_m = Euler(tilt_rad, "XYZ").to_matrix()

    def tf(v: Vector) -> Vector:
        return base_loc + (rot_m @ v)

    # 1. Scalloped wavy brim with thick curled edge & raised gold cord piping
    bm = bmesh.new()
    segs = 40
    rings_def = [
        (crown_r * 0.86, 0.02, 0.00),
        (crown_r * 1.18, -0.005, 0.015),
        (brim_r * 0.72, -0.028, 0.028),
        (brim_r * 0.92, 0.010, 0.042),
        (brim_r, 0.042, 0.052),
    ]
    top_rings, bot_rings = [], []
    rim_pipe_pts = []
    for ri, (rad, z_off, w_amp) in enumerate(rings_def):
        rt, rb = [], []
        thick = 0.022 if ri < 4 else 0.012
        for s in range(segs):
            ang = (2.0 * math.pi * s) / segs
            wave = math.sin(ang * 3.0 + 0.4) * w_amp + math.cos(ang * 2.0) * (w_amp * 0.45)
            scallop = 1.0 + (0.045 * math.sin(ang * 6.0) if ri >= 3 else 0.0)
            rx = rad * scallop * 1.04
            ry = rad * scallop * 1.10
            p = Vector((math.cos(ang) * rx, math.sin(ang) * ry, z_off + wave))
            rt.append(bm.verts.new(tf(p + Vector((0.0, 0.0, thick)))))
            rb.append(bm.verts.new(tf(p - Vector((0.0, 0.0, thick)))))
            if ri == len(rings_def) - 1:
                rim_pipe_pts.append(tuple(tf(p)))
        top_rings.append(rt)
        bot_rings.append(rb)

    for ri in range(len(rings_def) - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((top_rings[ri][s], top_rings[ri + 1][s], top_rings[ri + 1][ns], top_rings[ri][ns]))
            bm.faces.new((bot_rings[ri][ns], bot_rings[ri + 1][ns], bot_rings[ri + 1][s], bot_rings[ri][s]))
    for s in range(segs):
        ns = (s + 1) % segs
        bm.faces.new((top_rings[-1][s], bot_rings[-1][s], bot_rings[-1][ns], top_rings[-1][ns]))
        bm.faces.new((top_rings[0][ns], bot_rings[0][ns], bot_rings[0][s], top_rings[0][s]))
    objs.append(finalize_mesh(f"{prefix}_Brim", bm, hat_mat, smooth=True, subsurf=1, cyl_uv=(base_loc.z - 0.1, base_loc.z + 0.15, 2.0)))

    # 3D Raised Gold Cord Piping around entire outer hat brim!
    rim_pipe_pts.append(rim_pipe_pts[0])
    objs.append(make_swept_tube(f"{prefix}_GoldRimPiping", rim_pipe_pts, [0.015] * len(rim_pipe_pts), 8, gold_mat, cap_ends=False))

    # 2. Organically wrinkled/creased bent crown cone
    bm_c = bmesh.new()
    slices = 14
    c_segs = 28
    c_rings = []
    for si in range(slices + 1):
        t = si / slices
        rad = max(0.012, crown_r * (1.0 - t * 0.95))
        # Pronounced cartoon cloth folds/wrinkles around the bend
        wrinkle = 1.0 + 0.11 * math.sin(t * math.pi * 5.0) * (1.0 - t * 0.4)
        rad *= wrinkle
        cx = (t ** 1.75) * flop_x
        cy = (t ** 1.65) * flop_y
        cz = t * height - (t ** 3.1) * (height * 0.22)
        ring = []
        for s in range(c_segs):
            ang = (2.0 * math.pi * s) / c_segs
            p = Vector((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad, cz))
            ring.append(bm_c.verts.new(tf(p)))
        c_rings.append(ring)

    for si in range(slices):
        for s in range(c_segs):
            ns = (s + 1) % c_segs
            bm_c.faces.new((c_rings[si][s], c_rings[si][ns], c_rings[si + 1][ns], c_rings[si + 1][s]))
    bm_c.faces.new(tuple(c_rings[-1]))
    objs.append(finalize_mesh(f"{prefix}_Crown", bm_c, hat_mat, smooth=True, subsurf=1, cyl_uv=(base_loc.z, base_loc.z + height, 2.0)))

    # 3. Pleated hatband + ornate gold buckle frame + glowing diamond gem
    objs.append(make_torus(f"{prefix}_Band", tf(Vector((0.0, 0.0, 0.072))), crown_r * 0.98, 0.034, rot=tilt_rad, mat=band_mat))
    objs.append(make_torus(f"{prefix}_BandGoldPipe", tf(Vector((0.0, 0.0, 0.102))), crown_r * 0.95, 0.011, rot=tilt_rad, mat=gold_mat))
    objs.append(make_bevel_box(f"{prefix}_Buckle", tf(Vector((0.0, crown_r * 1.02, 0.082))), (0.105, 0.036, 0.095), rot=tilt_rad, mat=gold_mat, bevel=0.014, smooth=True))
    objs.append(make_crystal(f"{prefix}_Gem", tf(Vector((0.0, crown_r * 1.07, 0.084))), 0.036, 0.082, rot=(math.radians(90) + tilt_rad[0], tilt_rad[1], tilt_rad[2]), mat=gem_mat))

    return objs


def build_wizard_hero_v3(pal: dict) -> list:
    """High-Definition Archmage Hero v3 (front + 3rd-person back silhouette)."""
    objs = []

    # 1. Detailed Curled-Toe Leather Boots with Soles, Brass Toe-Caps & Gold Buckles
    for side, sx in [("L", -0.175), ("R", 0.175)]:
        objs.append(make_bevel_box(f"Hero_BootSole_{side}", (sx, 0.06, 0.025), (0.155, 0.30, 0.045), mat=pal["runestone_dark"], bevel=0.012))
        objs.append(make_bevel_box(f"Hero_BootVamp_{side}", (sx, 0.05, 0.105), (0.145, 0.27, 0.14), mat=pal["leather"], bevel=0.042, smooth=True))
        toe_pts = [(sx, 0.17, 0.07), (sx, 0.25, 0.09), (sx, 0.30, 0.15)]
        objs.append(make_swept_tube(f"Hero_BootCurl_{side}", toe_pts, [0.056, 0.036, 0.012], 10, pal["leather"]))
        objs.append(make_sphere(f"Hero_BootBrassCap_{side}", (sx, 0.30, 0.155), 0.022, mat=pal["gold"]))
        objs.append(make_torus(f"Hero_BootCuff_{side}", (sx, 0.01, 0.19), 0.082, 0.026, mat=pal["gold"]))
        objs.append(make_bevel_box(f"Hero_BootBuckle_{side}", (sx + (0.075 if sx > 0 else -0.075), 0.04, 0.16), (0.024, 0.05, 0.045), mat=pal["gold"], bevel=0.006))

    # 2. Inner Starry Celestial Undertunic (visible at V-split front)
    bm_in = bmesh.new()
    segs = 28
    in_prof = [(0.10, 0.45), (0.50, 0.34), (0.94, 0.22), (1.32, 0.24)]
    in_rings = [[bm_in.verts.new((math.cos(2 * math.pi * s / segs) * r * 1.05, math.sin(2 * math.pi * s / segs) * r * 0.90, z)) for s in range(segs)] for z, r in in_prof]
    for ri in range(len(in_rings) - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm_in.faces.new((in_rings[ri][s], in_rings[ri][ns], in_rings[ri + 1][ns], in_rings[ri + 1][s]))
    bm_in.faces.new(tuple(reversed(in_rings[0])))
    bm_in.faces.new(tuple(in_rings[-1]))
    objs.append(finalize_mesh("Hero_StarryUndertunic", bm_in, pal["starry"], smooth=True, subsurf=1, cyl_uv=(0.10, 1.32, 2.0)))

    # 3. Outer Open-Split Pleated Embroidered Royal-Purple Coat (cylindrical UVs map gold hem border!)
    bm_coat = bmesh.new()
    coat_segs = 32
    coat_prof = [
        (0.09, 0.58, 0.042),
        (0.36, 0.49, 0.032),
        (0.68, 0.38, 0.020),
        (0.95, 0.25, 0.008),
        (1.22, 0.28, 0.005),
        (1.38, 0.24, 0.003),
    ]
    # Leave a dramatic V-split opening in the front (+Y around pi/2)
    coat_rings = []
    lapel_l_pts, lapel_r_pts = [], []
    for z, rad, pleat in coat_prof:
        open_half = 0.26 if z < 0.95 else 0.14
        ring = []
        for s in range(coat_segs):
            frac = s / (coat_segs - 1)
            # Sweep from front-right (pi/2 - open_half) around back to front-left (pi/2 + open_half)
            ang = (math.pi * 0.5 - open_half) - frac * (2.0 * math.pi - 2.0 * open_half)
            r = rad + math.sin(ang * 10.0) * pleat
            p = Vector((math.cos(ang) * r * 1.08, math.sin(ang) * r * 0.94, z))
            ring.append(bm_coat.verts.new(p))
            if s == 0:
                lapel_r_pts.append(tuple(p))
            elif s == coat_segs - 1:
                lapel_l_pts.append(tuple(p))
        coat_rings.append(ring)

    for ri in range(len(coat_rings) - 1):
        for s in range(coat_segs - 1):
            bm_coat.faces.new((coat_rings[ri][s], coat_rings[ri + 1][s], coat_rings[ri + 1][s + 1], coat_rings[ri][s + 1]))
    objs.append(finalize_mesh("Hero_OuterCoat", bm_coat, pal["robe_purple"], smooth=True, subsurf=1, cyl_uv=(0.09, 1.38, 2.0)))

    # 3D Raised Gold Braided Lapel Piping running down both front coat openings!
    objs.append(make_swept_tube("Hero_GoldLapel_R", lapel_r_pts, [0.024] * len(lapel_r_pts), 8, pal["gold"], twist_ridges=0.14))
    objs.append(make_swept_tube("Hero_GoldLapel_L", lapel_l_pts, [0.024] * len(lapel_l_pts), 8, pal["gold"], twist_ridges=0.14))

    # 4. Detailed Stitched Leather Belt, Runic Buckle, Leather Satchel, 2 Glowing Potion Vials & Gold Chains
    objs.append(make_torus("Hero_Belt", (0.0, 0.0, 0.95), 0.265, 0.044, mat=pal["leather"]))
    objs.append(make_torus("Hero_BeltGoldUpper", (0.0, 0.0, 0.992), 0.262, 0.011, mat=pal["gold"]))
    objs.append(make_torus("Hero_BeltGoldLower", (0.0, 0.0, 0.908), 0.262, 0.011, mat=pal["gold"]))
    objs.append(make_bevel_box("Hero_BeltBuckle", (0.0, 0.295, 0.95), (0.135, 0.042, 0.115), mat=pal["gold"], bevel=0.016, smooth=True))
    objs.append(make_crystal("Hero_BeltGem", (0.0, 0.322, 0.95), 0.032, 0.072, rot=(math.radians(90), 0.0, 0.0), mat=pal["glow_cyan"]))

    # Sculpted Spell Satchel on Left Hip
    objs.append(make_bevel_box("Hero_SatchelBody", (-0.30, 0.08, 0.80), (0.12, 0.14, 0.18), rot=(0.0, math.radians(14), math.radians(-16)), mat=pal["leather"], bevel=0.028, smooth=True))
    objs.append(make_bevel_box("Hero_SatchelFlap", (-0.32, 0.09, 0.87), (0.13, 0.15, 0.07), rot=(0.0, math.radians(22), math.radians(-16)), mat=pal["leather"], bevel=0.020, smooth=True))
    objs.append(make_bevel_box("Hero_SatchelClasp", (-0.37, 0.11, 0.82), (0.025, 0.045, 0.045), mat=pal["gold"], bevel=0.006))

    # 2 Glowing Corked Mana & Health Potion Vials on Right Hip!
    for v_idx, (vx, vy, vz, v_mat) in enumerate([
        (0.30, 0.11, 0.78, pal["glow_cyan"]),
        (0.33, -0.02, 0.80, pal["glow_magenta"]),
    ]):
        objs.append(make_torus(f"Hero_VialRing_{v_idx}", (vx * 0.92, vy, vz + 0.11), 0.028, 0.007, rot=(math.radians(90), 0.0, 0.0), mat=pal["gold"]))
        objs.append(make_sphere(f"Hero_VialBulb_{v_idx}", (vx, vy, vz), 0.048, scale=(1.0, 1.0, 1.15), mat=v_mat))
        objs.append(make_swept_tube(f"Hero_VialNeck_{v_idx}", [(vx, vy, vz + 0.045), (vx, vy, vz + 0.095)], [0.020, 0.022], 10, pal["gold"]))
        objs.append(make_sphere(f"Hero_VialCork_{v_idx}", (vx, vy, vz + 0.105), 0.018, mat=pal["leather"]))

    # Draped Gold Waist Chain
    chain_pts = [(-0.24, 0.16, 0.91), (-0.12, 0.29, 0.82), (0.0, 0.31, 0.79), (0.12, 0.29, 0.82), (0.24, 0.16, 0.91)]
    objs.append(make_swept_tube("Hero_WaistChain", chain_pts, [0.012] * len(chain_pts), 8, pal["gold"], twist_ridges=0.22))

    # 5. Sculpted Flowing Layered Back Cape + Dual Embroidered Scarf Tails (Heroic 3rd-Person Silhouette!)
    bm_cape = bmesh.new()
    c_cols, c_rows = 16, 10
    c_grid = []
    for r in range(c_rows):
        t = r / (c_rows - 1)  # 0 at shoulders -> 1 at bottom hem
        z = 1.35 - t * 1.12
        y_back = -0.22 - t * 0.34 - (t ** 2) * 0.16
        half_w = 0.28 + t * 0.34
        row_v = []
        for c in range(c_cols):
            u = (c / (c_cols - 1)) * 2.0 - 1.0  # -1..+1
            x = u * half_w
            fold_y = math.sin(u * math.pi * 3.0) * (0.045 * t)
            curve_y = (u * u) * 0.12
            row_v.append(bm_cape.verts.new((x, y_back + fold_y + curve_y, z)))
        c_grid.append(row_v)
    for r in range(c_rows - 1):
        for c in range(c_cols - 1):
            bm_cape.faces.new((c_grid[r][c], c_grid[r + 1][c], c_grid[r + 1][c + 1], c_grid[r][c + 1]))
    # Solidify slightly by extruding
    cape_obj = finalize_mesh("Hero_FlowingCape", bm_cape, pal["robe_purple"], smooth=True, subsurf=1, cyl_uv=(0.20, 1.35, 1.5))
    solid = cape_obj.modifiers.new(name="Solidify", type="SOLIDIFY")
    solid.thickness = 0.025
    bpy.context.view_layer.objects.active = cape_obj
    bpy.ops.object.modifier_apply(modifier=solid.name)
    bake_vertex_ao(cape_obj)
    objs.append(cape_obj)

    # Dual Wind-Swept Turquoise & Gold Scarf Tails over Cape
    for side, sx in [("L", -1.0), ("R", 1.0)]:
        s_pts = [
            (0.08 * sx, -0.22, 1.34),
            (0.16 * sx, -0.34, 1.12),
            (0.24 * sx, -0.46, 0.86),
            (0.28 * sx, -0.56, 0.62),
        ]
        objs.append(make_swept_tube(f"Hero_ScarfTail_{side}", s_pts, [0.055, 0.062, 0.056, 0.022], 10, pal["robe_azure"]))
        objs.append(make_torus(f"Hero_ScarfGoldBand_{side}", (0.26 * sx, -0.51, 0.72), 0.046, 0.010, mat=pal["gold"]))

    # 6. Ornate Scalloped Turquoise Shoulder Mantle + High Arcane Collar + Jeweled Pauldrons + Chest Brooch
    bm_m = bmesh.new()
    m_segs = 32
    m_rings = []
    for z, rad, scallop in [(1.10, 0.44, 0.045), (1.24, 0.34, 0.018), (1.37, 0.20, 0.0)]:
        ring = []
        for s in range(m_segs):
            ang = (2.0 * math.pi * s) / m_segs
            r = rad + math.sin(ang * 8.0) * scallop
            ring.append(bm_m.verts.new((math.cos(ang) * r * 1.12, math.sin(ang) * r * 0.90, z)))
        m_rings.append(ring)
    for ri in range(len(m_rings) - 1):
        for s in range(m_segs):
            ns = (s + 1) % m_segs
            bm_m.faces.new((m_rings[ri][s], m_rings[ri][ns], m_rings[ri + 1][ns], m_rings[ri + 1][s]))
    objs.append(finalize_mesh("Hero_Mantle", bm_m, pal["robe_azure"], smooth=True, subsurf=1, cyl_uv=(1.08, 1.37, 2.0)))

    # High Dramatic Flared Wizard Collar
    bm_col = bmesh.new()
    col_segs = 20
    col_rings = []
    for z, rad in [(1.35, 0.17), (1.46, 0.22), (1.54, 0.25)]:
        ring = []
        for s in range(col_segs):
            frac = s / (col_segs - 1)
            # Open in front (+Y), wraps around sides & back
            ang = math.radians(45) - frac * math.radians(270)
            ring.append(bm_col.verts.new((math.cos(ang) * rad, math.sin(ang) * rad - 0.02, z)))
        col_rings.append(ring)
    for ri in range(len(col_rings) - 1):
        for s in range(col_segs - 1):
            bm_col.faces.new((col_rings[ri][s], col_rings[ri + 1][s], col_rings[ri + 1][s + 1], col_rings[ri][s + 1]))
    col_obj = finalize_mesh("Hero_HighCollar", bm_col, pal["robe_azure"], smooth=True, subsurf=1, cyl_uv=(1.35, 1.54, 1.5))
    solid_c = col_obj.modifiers.new(name="Solidify", type="SOLIDIFY")
    solid_c.thickness = 0.022
    bpy.context.view_layer.objects.active = col_obj
    bpy.ops.object.modifier_apply(modifier=solid_c.name)
    bake_vertex_ao(col_obj)
    objs.append(col_obj)

    # Ornate Chest Clasp Brooch & Layered Jeweled Pauldrons
    objs.append(make_torus("Hero_ChestBrooch", (0.0, 0.27, 1.29), 0.068, 0.018, rot=(math.radians(78), 0.0, 0.0), mat=pal["gold"]))
    objs.append(make_crystal("Hero_BroochGem", (0.0, 0.29, 1.29), 0.036, 0.082, rot=(math.radians(78), 0.0, 0.0), mat=pal["glow_cyan"]))

    for side, sx in [("L", -0.37), ("R", 0.37)]:
        tilt = math.radians(24 if sx > 0 else -24)
        objs.append(make_sphere(f"Hero_PauldronUpper_{side}", (sx, 0.0, 1.33), 0.145, scale=(1.22, 1.02, 0.65), rot=(0.0, tilt, 0.0), mat=pal["robe_purple"]))
        objs.append(make_torus(f"Hero_PauldronRim_{side}", (sx, 0.0, 1.30), 0.148, 0.020, rot=(0.0, tilt, 0.0), mat=pal["gold"]))
        objs.append(make_crystal(f"Hero_PauldronGem_{side}", (sx + (0.09 if sx > 0 else -0.09), 0.02, 1.34), 0.032, 0.076, rot=(0.0, math.radians(90), 0.0), mat=pal["glow_cyan"]))

    # 7. Articulated Bell-Sleeved Arms & 5-Fingered Gloved Hands
    # Right arm extending to grip the twisted staff
    r_arm_pts = [(0.34, 0.02, 1.28), (0.45, 0.14, 1.14), (0.49, 0.30, 1.03)]
    objs.append(make_swept_tube("Hero_Sleeve_R", r_arm_pts, [0.095, 0.115, 0.165], 16, pal["robe_purple"], subsurf=1))
    objs.append(make_torus("Hero_CuffGold_R", (0.49, 0.30, 1.03), 0.162, 0.020, rot=(math.radians(56), math.radians(-18), 0.0), mat=pal["gold"]))
    objs.extend(make_articulated_hand("Hero_Hand_R", Vector((0.49, 0.32, 1.01)), (12.0, -18.0, -8.0), True, True, pal["skin_warm"], pal["leather"]))

    # Left arm posed open beneath floating grimoire
    l_arm_pts = [(-0.34, 0.02, 1.28), (-0.44, 0.14, 1.15), (-0.48, 0.30, 1.06)]
    objs.append(make_swept_tube("Hero_Sleeve_L", l_arm_pts, [0.095, 0.115, 0.160], 16, pal["robe_purple"], subsurf=1))
    objs.append(make_torus("Hero_CuffGold_L", (-0.48, 0.30, 1.06), 0.156, 0.020, rot=(math.radians(62), math.radians(18), 0.0), mat=pal["gold"]))
    objs.extend(make_articulated_hand("Hero_Hand_L", Vector((-0.49, 0.32, 1.05)), (24.0, 22.0, 14.0), False, False, pal["skin_warm"], pal["leather"]))

    # 8. Sculpted Expressive Head & Multi-Lock Beard
    objs.extend(make_stylized_head("Hero", Vector((0.0, 0.02, 1.54)), True, pal, pal["eye_iris_blue"]))

    # 9. High-Def Creased Crooked Wizard Hat
    objs.extend(
        make_hd_crooked_hat(
            "Hero_Hat",
            base_loc=Vector((0.0, 0.01, 1.66)),
            brim_r=0.52,
            crown_r=0.225,
            height=0.72,
            hat_mat=pal["robe_purple"],
            starry_mat=pal["starry"],
            band_mat=pal["robe_azure"],
            gold_mat=pal["gold"],
            gem_mat=pal["glow_purple"],
            flop_x=0.25,
            flop_y=-0.28,
        )
    )

    # 10. Masterwork Gnarled S-Curved Forked Rune Staff
    s_pts = [
        (0.56, 0.12, 0.04),
        (0.53, 0.24, 0.52),
        (0.51, 0.37, 1.00),
        (0.54, 0.48, 1.48),
        (0.52, 0.56, 1.88),
    ]
    objs.append(make_swept_tube("Hero_Staff_GnarledShaft", s_pts, [0.026, 0.032, 0.036, 0.040, 0.048], 14, pal["wood_gnarled"], twist_ridges=0.14, ridge_freq=5))
    objs.append(make_swept_tube("Hero_Staff_LeatherGrip", [(0.52, 0.31, 0.80), (0.51, 0.37, 1.00), (0.52, 0.42, 1.18)], [0.042, 0.044, 0.042], 12, pal["leather"]))
    for rp in [(0.52, 0.31, 0.80), (0.52, 0.42, 1.18), (0.54, 0.52, 1.68), (0.52, 0.56, 1.86)]:
        objs.append(make_torus(f"Hero_StaffGoldBand_{rp[2]:.2f}", rp, 0.052, 0.013, rot=(math.radians(16), 0.0, 0.0), mat=pal["gold"]))

    # Sculpted Curved Gothic Cradle Wings + Floating Crystal + Twin Astrolabe Rings
    tip = Vector((0.52, 0.56, 1.88))
    wing_l = [tip, tip + Vector((-0.12, 0.05, 0.10)), tip + Vector((-0.18, 0.08, 0.28)), tip + Vector((-0.09, 0.06, 0.42))]
    wing_r = [tip, tip + Vector((0.12, 0.05, 0.10)), tip + Vector((0.18, 0.08, 0.28)), tip + Vector((0.09, 0.06, 0.42))]
    objs.append(make_swept_tube("Hero_StaffWing_L", wing_l, [0.038, 0.032, 0.024, 0.010], 10, pal["gold"]))
    objs.append(make_swept_tube("Hero_StaffWing_R", wing_r, [0.038, 0.032, 0.024, 0.010], 10, pal["gold"]))
    c_pos = tip + Vector((0.0, 0.06, 0.25))
    objs.append(make_crystal("Hero_StaffCrystal", c_pos, 0.095, 0.26, mat=pal["glow_purple"]))
    objs.append(make_torus("Hero_StaffAstro1", c_pos, 0.19, 0.014, rot=(math.radians(68), math.radians(24), 0.0), mat=pal["glow_gold"]))
    objs.append(make_torus("Hero_StaffAstro2", c_pos, 0.145, 0.011, rot=(math.radians(108), math.radians(-32), 0.0), mat=pal["gold"]))

    # 11. Illuminated Floating Grimoire with Painted Magic-Circle Pages
    gp = Vector((-0.68, 0.50, 1.24))
    objs.append(make_bevel_box("Hero_GrimoireSpine", gp, (0.04, 0.28, 0.036), rot=(math.radians(-16), 0.0, math.radians(18)), mat=pal["gold"], bevel=0.008))
    objs.append(make_bevel_box("Hero_GrimoireCoverL", gp + Vector((-0.11, 0.01, 0.01)), (0.21, 0.28, 0.022), rot=(math.radians(-16), math.radians(20), math.radians(18)), mat=pal["starry"], bevel=0.006))
    objs.append(make_bevel_box("Hero_GrimoireCoverR", gp + Vector((0.11, -0.01, 0.01)), (0.21, 0.28, 0.022), rot=(math.radians(-16), math.radians(-20), math.radians(18)), mat=pal["starry"], bevel=0.006))
    # UV-mapped parchment pages
    for side, sx, tilt_y in [("L", -0.10, 18), ("R", 0.10, -18)]:
        bm_p = bmesh.new()
        uv_l = bm_p.loops.layers.uv.verify()
        v0 = bm_p.verts.new((-0.095, -0.125, 0.0))
        v1 = bm_p.verts.new((0.095, -0.125, 0.0))
        v2 = bm_p.verts.new((0.095, 0.125, 0.0))
        v3 = bm_p.verts.new((-0.095, 0.125, 0.0))
        f = bm_p.faces.new((v0, v1, v2, v3))
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        for loop, uv in zip(f.loops, uvs):
            loop[uv_l].uv = uv
        bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
        pmesh = bpy.data.meshes.new(f"Hero_GrimoirePage_{side}")
        bm_p.to_mesh(pmesh)
        bm_p.free()
        pobj = bpy.data.objects.new(f"Hero_GrimoirePage_{side}", pmesh)
        bpy.context.collection.objects.link(pobj)
        pobj.data.materials.append(pal["parchment"])
        pobj.location = gp + Vector((sx, 0.0, 0.036))
        pobj.rotation_euler = (math.radians(-16), math.radians(tilt_y), math.radians(18))
        bake_vertex_ao(pobj)
        objs.append(pobj)
    objs.append(make_crystal("Hero_GrimoireRuneFloat", gp + Vector((0.0, 0.02, 0.14)), 0.032, 0.075, mat=pal["glow_gold"]))

    return objs


def build_companion_elara_v3(pal: dict) -> list:
    """High-Definition Youthful Wizard101 Student Wizard (Scholar Elara v3, ~1.76m tall)."""
    objs = []

    # 1. Knee-High Laced Adventure Boots
    for side, sx in [("L", -0.135), ("R", 0.135)]:
        objs.append(make_bevel_box(f"Elara_BootSole_{side}", (sx, 0.04, 0.022), (0.125, 0.24, 0.04), mat=pal["runestone_dark"], bevel=0.01))
        objs.append(make_bevel_box(f"Elara_BootFoot_{side}", (sx, 0.04, 0.085), (0.115, 0.22, 0.105), mat=pal["leather"], bevel=0.035, smooth=True))
        objs.append(make_swept_tube(f"Elara_BootShaft_{side}", [(sx, 0.0, 0.10), (sx, 0.0, 0.36)], [0.064, 0.078], 14, pal["leather"]))
        objs.append(make_torus(f"Elara_BootCuff_{side}", (sx, 0.0, 0.37), 0.080, 0.018, mat=pal["gold"]))

    # 2. Starry Indigo Underskirt + Pleated Azure-Gold Embroidered Overskirt + Tailored Bodice
    bm_us = bmesh.new()
    segs = 28
    us_rings = [[bm_us.verts.new((math.cos(2 * math.pi * s / segs) * r, math.sin(2 * math.pi * s / segs) * r * 0.94, z)) for s in range(segs)] for z, r in [(0.34, 0.48), (0.64, 0.34), (0.92, 0.18)]]
    for ri in range(len(us_rings) - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm_us.faces.new((us_rings[ri][s], us_rings[ri][ns], us_rings[ri + 1][ns], us_rings[ri + 1][s]))
    objs.append(finalize_mesh("Elara_StarryUnderskirt", bm_us, pal["starry"], smooth=True, subsurf=1, cyl_uv=(0.34, 0.92, 2.0)))

    bm_sk = bmesh.new()
    sk_prof = [(0.42, 0.50, 0.036), (0.68, 0.36, 0.022), (0.94, 0.185, 0.006), (1.14, 0.215, 0.004), (1.28, 0.18, 0.002)]
    sk_rings = []
    for z, rad, pl in sk_prof:
        sk_rings.append([bm_sk.verts.new((math.cos(2 * math.pi * s / segs) * (rad + math.sin(2 * math.pi * s / segs * 10.0) * pl) * 1.05, math.sin(2 * math.pi * s / segs) * (rad + math.sin(2 * math.pi * s / segs * 10.0) * pl) * 0.90, z)) for s in range(segs)])
    for ri in range(len(sk_rings) - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm_sk.faces.new((sk_rings[ri][s], sk_rings[ri][ns], sk_rings[ri + 1][ns], sk_rings[ri + 1][s]))
    objs.append(finalize_mesh("Elara_EmbroideredTunic", bm_sk, pal["robe_azure"], smooth=True, subsurf=1, cyl_uv=(0.42, 1.28, 2.0)))

    # 3. Gold Filigree Corset Belt, Brass Compass & Scroll Tube
    objs.append(make_torus("Elara_CorsetBelt", (0.0, 0.0, 0.94), 0.198, 0.042, mat=pal["leather"]))
    objs.append(make_torus("Elara_BeltGoldTrim", (0.0, 0.0, 0.98), 0.196, 0.012, mat=pal["gold"]))
    objs.append(make_bevel_box("Elara_BeltClasp", (0.0, 0.228, 0.94), (0.10, 0.034, 0.095), mat=pal["gold"], bevel=0.012, smooth=True))
    objs.append(make_crystal("Elara_BeltGem", (0.0, 0.250, 0.94), 0.026, 0.062, rot=(math.radians(90), 0.0, 0.0), mat=pal["glow_gold"]))
    # Hanging Scroll Tube on hip
    objs.append(make_swept_tube("Elara_ScrollCase", [(-0.24, 0.02, 0.88), (-0.28, -0.06, 0.72)], [0.032, 0.032], 12, pal["leather"]))
    objs.append(make_torus("Elara_ScrollCap", (-0.24, 0.02, 0.88), 0.035, 0.009, mat=pal["gold"]))

    # 4. Crisp White-Gold Scholar Collar & Short Flowing Capelet
    objs.append(make_torus("Elara_WhiteCollar", (0.0, 0.0, 1.28), 0.195, 0.036, mat=pal["cloth_white"]))
    objs.append(make_torus("Elara_CollarGold", (0.0, 0.0, 1.25), 0.215, 0.012, mat=pal["gold"]))
    objs.append(make_crystal("Elara_CollarBrooch", (0.0, 0.22, 1.25), 0.028, 0.068, rot=(math.radians(82), 0.0, 0.0), mat=pal["glow_cyan"]))

    # 5. Puffed-to-Bell Sleeves with Ruffled White Cuffs & Articulated 5-Fingered Hands
    r_arm = [(0.24, 0.01, 1.22), (0.34, 0.12, 1.08), (0.40, 0.27, 0.98)]
    objs.append(make_swept_tube("Elara_Sleeve_R", r_arm, [0.088, 0.072, 0.118], 14, pal["robe_azure"], subsurf=1))
    objs.append(make_torus("Elara_RuffleCuff_R", (0.40, 0.27, 0.98), 0.115, 0.022, rot=(math.radians(56), math.radians(-18), 0.0), mat=pal["cloth_white"]))
    objs.extend(make_articulated_hand("Elara_Hand_R", Vector((0.40, 0.29, 0.96)), (12.0, -14.0, -6.0), True, True, pal["skin_elara"], pal["skin_elara"]))

    l_arm = [(-0.24, 0.01, 1.22), (-0.33, 0.10, 1.07), (-0.36, 0.22, 0.94)]
    objs.append(make_swept_tube("Elara_Sleeve_L", l_arm, [0.088, 0.072, 0.115], 14, pal["robe_azure"], subsurf=1))
    objs.append(make_torus("Elara_RuffleCuff_L", (-0.36, 0.22, 0.94), 0.112, 0.022, rot=(math.radians(52), math.radians(16), 0.0), mat=pal["cloth_white"]))
    objs.extend(make_articulated_hand("Elara_Hand_L", Vector((-0.36, 0.24, 0.92)), (18.0, 12.0, 12.0), False, False, pal["skin_elara"], pal["skin_elara"]))

    # 6. Sculpted Youthful Expressive Head (Beardless, Emerald Eyes, Braids!)
    objs.extend(make_stylized_head("Elara", Vector((0.0, 0.02, 1.44)), False, pal, pal["eye_iris_emerald"]))

    # 7. Stylish Tilted Sapphire Scholar Hat with Phoenix-Gold Feather Plume!
    hat_base = Vector((0.01, -0.02, 1.61))
    objs.extend(
        make_hd_crooked_hat(
            "Elara_Hat",
            base_loc=hat_base,
            brim_r=0.45,
            crown_r=0.20,
            height=0.60,
            hat_mat=pal["robe_azure"],
            starry_mat=pal["starry"],
            band_mat=pal["leather"],
            gold_mat=pal["gold"],
            gem_mat=pal["glow_gold"],
            flop_x=-0.20,
            flop_y=-0.24,
            tilt_rad=(math.radians(8), math.radians(7), 0.0),
        )
    )
    # Curved Phoenix-Gold Feather Plume tucked into hatband
    feather_pts = [
        hat_base + Vector((-0.20, 0.04, 0.09)),
        hat_base + Vector((-0.30, -0.02, 0.24)),
        hat_base + Vector((-0.34, -0.10, 0.42)),
        hat_base + Vector((-0.26, -0.18, 0.54)),
    ]
    objs.append(make_swept_tube("Elara_FeatherPlume", feather_pts, [0.016, 0.048, 0.036, 0.006], 10, pal["feather_gold"]))

    # 8. Crystal Lantern Astrolabe Staff
    st_pts = [(0.46, 0.14, 0.04), (0.43, 0.26, 0.65), (0.42, 0.34, 1.25), (0.44, 0.40, 1.72)]
    objs.append(make_swept_tube("Elara_StaffShaft", st_pts, [0.022, 0.026, 0.028, 0.034], 12, pal["wood_gnarled"]))
    ltip = Vector((0.44, 0.40, 1.72))
    # Hooked shepherd-lantern crook holding glowing golden star-lantern
    crook = [ltip, ltip + Vector((0.0, 0.05, 0.16)), ltip + Vector((0.0, 0.16, 0.24)), ltip + Vector((0.0, 0.24, 0.14))]
    objs.append(make_swept_tube("Elara_StaffCrook", crook, [0.028, 0.024, 0.020, 0.012], 10, pal["gold"]))
    lan_pos = ltip + Vector((0.0, 0.24, 0.0))
    objs.append(make_crystal("Elara_LanternCore", lan_pos, 0.085, 0.22, mat=pal["glow_gold"]))
    objs.append(make_torus("Elara_LanternCage1", lan_pos, 0.125, 0.012, rot=(math.radians(90), 0.0, 0.0), mat=pal["gold"]))
    objs.append(make_torus("Elara_LanternCage2", lan_pos, 0.125, 0.012, rot=(math.radians(90), 0.0, math.radians(90)), mat=pal["gold"]))

    return objs


def build_arcane_golem_v3(pal: dict) -> list:
    """High-Definition Chiseled Runestone Sentinel Enemy v3 (~2.35m tall)."""
    objs = []

    # 1. Floating Runestone Spire Pelvis + Glowing Hover Rings + Armored Hip Tassets
    objs.append(make_torus("Golem_HoverRingOuter", (0.0, 0.0, 0.20), 0.64, 0.022, mat=pal["glow_cyan"]))
    objs.append(make_torus("Golem_HoverRingInner", (0.0, 0.0, 0.34), 0.42, 0.016, mat=pal["glow_purple"]))
    objs.append(make_crystal("Golem_LowerSpire", (0.0, 0.0, 0.68), 0.34, 0.72, mat=pal["runestone_dark"]))

    for idx, ang_deg in enumerate([0, 90, 180, 270]):
        ang = math.radians(ang_deg)
        tx, ty = math.sin(ang) * 0.42, math.cos(ang) * 0.34
        objs.append(make_bevel_box(f"Golem_HipTasset_{idx}", (tx, ty, 0.84), (0.34, 0.12, 0.42), rot=(math.radians(14 if ang_deg == 0 else -14 if ang_deg == 180 else 0), math.radians(-14 if ang_deg == 90 else 14 if ang_deg == 270 else 0), ang), mat=pal["runestone"], bevel=0.025))
        objs.append(make_bevel_box(f"Golem_TassetTrim_{idx}", (tx, ty, 0.65), (0.36, 0.14, 0.06), rot=(0.0, 0.0, ang), mat=pal["gold"], bevel=0.012))

    # 2. Split Multi-Plate Stone Chest Carapace around Pulsing Crystal Heart & Energy Rings
    objs.append(make_crystal("Golem_HeartCore", (0.0, 0.06, 1.38), 0.28, 0.62, mat=pal["glow_cyan"]))
    objs.append(make_torus("Golem_HeartRing1", (0.0, 0.06, 1.38), 0.36, 0.020, rot=(math.radians(65), math.radians(24), 0.0), mat=pal["glow_purple"]))
    objs.append(make_torus("Golem_HeartRing2", (0.0, 0.06, 1.38), 0.32, 0.016, rot=(math.radians(115), math.radians(-28), 0.0), mat=pal["glow_gold"]))

    # Left, Right & Back Chiseled Armored Ribs framing the glowing heart
    for side, sx in [("L", -0.44), ("R", 0.44)]:
        objs.append(make_bevel_box(f"Golem_ChestPlate_{side}", (sx, 0.10, 1.42), (0.46, 0.64, 0.78), rot=(0.0, math.radians(14 if sx > 0 else -14), math.radians(-12 if sx > 0 else 12)), mat=pal["runestone"], bevel=0.045))
        objs.append(make_bevel_box(f"Golem_ChestGoldRim_{side}", (sx * 0.72, 0.38, 1.42), (0.08, 0.12, 0.72), rot=(0.0, math.radians(14 if sx > 0 else -14), 0.0), mat=pal["gold"], bevel=0.015))
    objs.append(make_bevel_box("Golem_BackSpine", (0.0, -0.34, 1.44), (0.68, 0.32, 0.88), mat=pal["runestone_dark"], bevel=0.04))

    # 3. Ornate Crested Ancient War-Mask Helm + Glowing Visor Eyes + Floating Crystal Diadem
    objs.append(make_bevel_box("Golem_HelmCore", (0.0, 0.06, 2.04), (0.44, 0.46, 0.48), mat=pal["runestone_dark"], bevel=0.048))
    objs.append(make_bevel_box("Golem_HelmBrow", (0.0, 0.24, 2.18), (0.50, 0.22, 0.14), rot=(math.radians(14), 0.0, 0.0), mat=pal["gold"], bevel=0.02))
    for side, sx in [("L", -0.22), ("R", 0.22)]:
        objs.append(make_bevel_box(f"Golem_CheekGuard_{side}", (sx, 0.16, 1.94), (0.14, 0.30, 0.32), rot=(0.0, math.radians(12 if sx > 0 else -12), 0.0), mat=pal["runestone"], bevel=0.025))
    objs.append(make_bevel_box("Golem_VisorEye_L", (-0.11, 0.29, 2.06), (0.12, 0.05, 0.065), rot=(0.0, math.radians(-12), 0.0), mat=pal["glow_cyan"]))
    objs.append(make_bevel_box("Golem_VisorEye_R", (0.11, 0.29, 2.06), (0.12, 0.05, 0.065), rot=(0.0, math.radians(12), 0.0), mat=pal["glow_cyan"]))
    objs.append(make_crystal("Golem_CrownDiadem", (0.0, 0.08, 2.48), 0.14, 0.38, mat=pal["glow_purple"]))

    # 4. Multi-Layered Gold-Riveted Shoulder Pauldrons
    for side, sx in [("L", -0.88), ("R", 0.88)]:
        tilt = math.radians(22 if sx > 0 else -22)
        objs.append(make_bevel_box(f"Golem_PauldronMain_{side}", (sx, 0.02, 1.66), (0.62, 0.64, 0.48), rot=(0.0, tilt, 0.0), mat=pal["runestone"], bevel=0.055))
        objs.append(make_bevel_box(f"Golem_PauldronUpper_{side}", (sx * 0.94, 0.02, 1.92), (0.46, 0.48, 0.16), rot=(0.0, tilt, 0.0), mat=pal["gold"], bevel=0.024))
        objs.append(make_crystal(f"Golem_PauldronGem_{side}", (sx * 1.18, 0.04, 1.68), 0.09, 0.24, rot=(0.0, math.radians(90), 0.0), mat=pal["glow_cyan"]))

    # 5. Articulated Floating Stone Arms, Elbow Orbs, Chiseled Forearms & 4-Fingered Rune Hands!
    for side, sx in [("L", -1.0), ("R", 1.0)]:
        objs.append(make_sphere(f"Golem_ElbowOrb_{side}", (1.02 * sx, 0.08, 1.24), 0.11, mat=pal["glow_cyan"]))
        objs.append(make_bevel_box(f"Golem_Forearm_{side}", (1.08 * sx, 0.24, 0.94), (0.36, 0.46, 0.48), rot=(math.radians(-18), 0.0, math.radians(-10 * sx)), mat=pal["runestone"], bevel=0.045))
        objs.append(make_torus(f"Golem_WristRing_{side}", (1.08 * sx, 0.34, 0.72), 0.22, 0.024, rot=(math.radians(-18), 0.0, 0.0), mat=pal["gold"]))
        # 4 Sculpted Armored Stone Fingers per hand!
        for fi, fx_off in enumerate([-0.11, -0.04, 0.04, 0.11]):
            f_pts = [
                (1.08 * sx + fx_off, 0.38, 0.68),
                (1.08 * sx + fx_off, 0.46, 0.56),
                (1.06 * sx + fx_off * 0.85, 0.42, 0.46),
            ]
            objs.append(make_swept_tube(f"Golem_Finger_{side}_{fi}", f_pts, [0.036, 0.032, 0.022], 8, pal["runestone_dark"]))
        # Armored Thumb
        t_pts = [(0.92 * sx, 0.36, 0.68), (0.86 * sx, 0.46, 0.60), (0.90 * sx, 0.48, 0.52)]
        objs.append(make_swept_tube(f"Golem_Thumb_{side}", t_pts, [0.040, 0.034, 0.024], 8, pal["runestone_dark"]))

    # 6. Ornate Engraved Golden Celestial Astrolabe Halo + Floating Rune Tablets behind Back
    objs.append(make_torus("Golem_AstrolabeOuter", (0.0, -0.52, 1.66), 0.82, 0.034, rot=(math.radians(90), 0.0, 0.0), mat=pal["gold"]))
    objs.append(make_torus("Golem_AstrolabeInner", (0.0, -0.52, 1.66), 0.64, 0.018, rot=(math.radians(90), 0.0, 0.0), mat=pal["glow_gold"]))
    for idx, ang_deg in enumerate([-55, 0, 55, 125, -125]):
        ang = math.radians(ang_deg)
        rx, rz = math.sin(ang) * 0.94, 1.66 + math.cos(ang) * 0.94
        objs.append(make_bevel_box(f"Golem_RuneTablet_{idx}", (rx, -0.52, rz), (0.18, 0.06, 0.28), rot=(0.0, ang, 0.0), mat=pal["runestone"], bevel=0.015))

    return objs


def export_glb(objs: list, out_path: Path) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    total_tris = 0
    for obj in objs:
        obj.select_set(True)
        if obj.type == "MESH":
            total_tris += sum(max(1, len(p.vertices) - 2) for p in obj.data.polygons)
    bpy.context.view_layer.objects.active = objs[0]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        use_selection=True,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_vertex_color="ACTIVE",
    )
    print(f"[hd-characters] Exported {out_path.name} ({len(objs)} meshes, ~{total_tris} tris)")


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Export v3 High-Definition Character Models.")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)
    out_dir = Path(args.out_dir)

    models = [
        ("wizard_hero_v3.glb", build_wizard_hero_v3),
        ("wizard_companion_elara_v3.glb", build_companion_elara_v3),
        ("arcane_golem_v3.glb", build_arcane_golem_v3),
    ]

    for filename, builder in models:
        clear_scene()
        pal = init_palette()
        objs = builder(pal)
        export_glb(objs, out_dir / filename)

    print(f"[hd-characters] All {len(models)} HD character models exported successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
