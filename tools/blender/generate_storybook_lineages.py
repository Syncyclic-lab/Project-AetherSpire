"""Headless Blender 5.2+ bpy generator for Project AetherSpire v4.5 HIGH-POLY Inked-Storybook Lineages.

Sculpts 4 high-polygon (~35,000 - 65,000 tris each), organically subdivided, UV-mapped,
vertex-AO-baked customizable fantasy character lineages:
  1. lineage_sporekin_v4.glb     — Mushroom-Folk Mage-Knight (64-seg subsurf cap, 48 gills, helical wraps, articulated hands)
  2. lineage_battlewitch_v4.glb  — Armored Battle-Witch (contoured steel breastplate/greaves, continuous shaggy fur ruff, 28 broom bristle tufts, contoured glaive blade, 5-fingered gloved hands)
  3. lineage_owlkin_v4.glb       — Hooded Owlfolk Arcanist (draped folded hood, 28 sculpted 3D overlapping feather plates, facial disc, chain-hung filigreed lantern)
  4. lineage_clockwork_v4.glb    — Porcelain & Brass Clockwork Alchemist (contoured brass cuirass, 3 real 3D toothed gears, articulated mechanical hands, folded scarf, astrolabe halberd)

Standard Blender coordinates (+Z up, z=0 at feet, +Y forward), exported with export_yup=True
and export_vertex_color="ACTIVE".
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(
    name: str,
    rgba: tuple[float, float, float, float],
    roughness: float = 0.85,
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
        if emission is not None and emission_strength > 0.0:
            bsdf.inputs["Emission Color"].default_value = emission
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def init_palette() -> dict[str, object]:
    return {
        "mush_cap": make_mat("Mat_V4_MushroomCap", (0.98, 0.98, 0.95, 1.0), 0.86),
        "mush_gill": make_mat("Mat_V4_MushroomGill", (0.24, 0.16, 0.12, 1.0), 0.92),
        "mush_skin": make_mat("Mat_V4_MushroomSkin", (0.64, 0.72, 0.44, 1.0), 0.86),
        "fabric_teal": make_mat("Mat_V4_FabricTeal", (0.98, 0.98, 0.98, 1.0), 0.88),
        "fabric_navy": make_mat("Mat_V4_FabricNavy", (0.98, 0.98, 0.98, 1.0), 0.88),
        "fabric_crimson": make_mat("Mat_V4_FabricCrimson", (0.98, 0.98, 0.98, 1.0), 0.86),
        "fabric_ochre": make_mat("Mat_V4_FabricOchre", (0.98, 0.98, 0.98, 1.0), 0.88),
        "fur_cream": make_mat("Mat_V4_FurCream", (0.98, 0.98, 0.96, 1.0), 0.92),
        "steel": make_mat("Mat_V4_Steel", (0.96, 0.98, 1.0, 1.0), 0.36),
        "brass": make_mat("Mat_V4_Brass", (0.78, 0.62, 0.32, 1.0), 0.34),
        "leather": make_mat("Mat_V4_Leather", (0.98, 0.96, 0.94, 1.0), 0.78),
        "linen": make_mat("Mat_V4_Linen", (0.98, 0.96, 0.92, 1.0), 0.88),
        "wood": make_mat("Mat_V4_Wood", (0.38, 0.25, 0.15, 1.0), 0.82),
        "straw": make_mat("Mat_V4_Straw", (0.78, 0.71, 0.48, 1.0), 0.90),
        "skin_warm": make_mat("Mat_V4_SkinWarm", (0.90, 0.72, 0.56, 1.0), 0.82),
        "porcelain": make_mat("Mat_V4_Porcelain", (0.92, 0.88, 0.80, 1.0), 0.42),
        "owl_feather": make_mat("Mat_V4_OwlFeather", (0.88, 0.84, 0.74, 1.0), 0.88),
        "ink_dark": make_mat("Mat_V4_InkDark", (0.12, 0.09, 0.09, 1.0), 0.65),
        "crystal_teal": make_mat("Mat_V4_CrystalTeal", (0.34, 0.78, 0.74, 1.0), 0.25),
        "glow_amber": make_mat("Mat_V4_GlowAmber", (1.0, 0.78, 0.34, 1.0), 0.2, emission=(1.0, 0.76, 0.32, 1.0), emission_strength=2.1),
        "glow_teal": make_mat("Mat_V4_GlowTeal", (0.38, 0.88, 0.82, 1.0), 0.2, emission=(0.36, 0.86, 0.80, 1.0), emission_strength=2.0),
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


def assign_cyl_uvs(bm: bmesh.types.BMesh, z_min: float, z_max: float, u_rep: float = 2.0) -> None:
    uv_layer = bm.loops.layers.uv.verify()
    span = max(0.001, z_max - z_min)
    for face in bm.faces:
        for loop in face.loops:
            co = loop.vert.co
            ang = math.atan2(co.y, co.x)
            loop[uv_layer].uv = (((ang / (2.0 * math.pi)) + 0.5) * u_rep, max(0.0, min(1.0, (co.z - z_min) / span)))


def bake_vertex_ao(obj, floor_ao: float = 0.42) -> None:
    if obj.type != "MESH" or len(obj.data.vertices) == 0:
        return
    import numpy as np  # Blender 5.2 bundles numpy

    mesh = obj.data
    n_verts = len(mesh.vertices)
    coords = np.empty(n_verts * 3, dtype=np.float32)
    normals = np.empty(n_verts * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", coords)
    mesh.vertices.foreach_get("normal", normals)
    zs = coords[2::3]
    nz = normals[2::3]
    z_min = float(zs.min())
    span = max(0.001, float(zs.max()) - z_min)
    h = (zs - z_min) / span
    up = np.clip(nz * 0.5 + 0.5, 0.0, 1.0)
    v_ao = np.clip(floor_ao + 0.36 * up + 0.22 * h, floor_ao, 1.0)

    n_loops = len(mesh.loops)
    loop_v = np.empty(n_loops, dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", loop_v)
    ao_vals = v_ao[loop_v]
    colors = np.ones((n_loops, 4), dtype=np.float32)
    colors[:, 0] = ao_vals
    colors[:, 1] = ao_vals
    colors[:, 2] = ao_vals

    attr = mesh.color_attributes.get("Color")
    if attr is None:
        attr = mesh.color_attributes.new(name="Color", type="BYTE_COLOR", domain="CORNER")
    attr.data.foreach_set("color", colors.ravel())


def finalize(
    name: str,
    bm: bmesh.types.BMesh,
    mat,
    smooth: bool = True,
    subsurf: int = 0,
    solidify: float = 0.0,
    cyl_uv: tuple[float, float, float] | None = None,
    uv_scale: float = 1.2,
):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if cyl_uv is not None:
        assign_cyl_uvs(bm, cyl_uv[0], cyl_uv[1], cyl_uv[2])
    else:
        assign_box_uvs(bm, uv_scale)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    bpy.context.view_layer.objects.active = obj
    if solidify > 0.0:
        sol = obj.modifiers.new("Solidify", "SOLIDIFY")
        sol.thickness = solidify
        bpy.ops.object.modifier_apply(modifier=sol.name)
    if subsurf > 0:
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
        bpy.ops.object.modifier_apply(modifier=mod.name)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    bake_vertex_ao(obj)
    return obj


def swept(
    name: str,
    points: list,
    radii: list[float],
    segs: int,
    mat,
    ridges: float = 0.0,
    ridge_freq: int = 6,
    cap: bool = True,
    subsurf: int = 1,
    ellip: tuple[float, float] = (1.0, 1.0),
):
    """High-poly swept curved tube with optional ridges, elliptical profile & Catmull-Clark subsurf."""
    bm = bmesh.new()
    pts = [Vector(p) for p in points]
    rings = []
    n = len(pts)
    prev_up = Vector((0.0, 0.0, 1.0))
    for i in range(n):
        t_vec = (pts[1] - pts[0]) if i == 0 else ((pts[-1] - pts[-2]) if i == n - 1 else (pts[i + 1] - pts[i - 1]))
        t_vec = t_vec.normalized() if t_vec.length > 1e-5 else Vector((0.0, 0.0, 1.0))
        ref = prev_up if abs(t_vec.dot(prev_up)) < 0.92 else Vector((1.0, 0.0, 0.0))
        bn = t_vec.cross(ref).normalized()
        nm = bn.cross(t_vec).normalized()
        prev_up = nm
        r = max(0.002, radii[i])
        tf = i / max(1, n - 1)
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            rm = 1.0 + ridges * math.sin(ang * ridge_freq + tf * math.pi * 5.0)
            off = (nm * math.cos(ang) * ellip[0] + bn * math.sin(ang) * ellip[1]) * (r * rm)
            ring.append(bm.verts.new(pts[i] + off))
        rings.append(ring)
    for i in range(n - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][ns], rings[i + 1][ns], rings[i + 1][s]))
    if cap:
        bm.faces.new(tuple(reversed(rings[0])))
        bm.faces.new(tuple(rings[-1]))
    zs = [p.z for p in pts]
    return finalize(name, bm, mat, smooth=True, subsurf=subsurf, cyl_uv=(min(zs), max(zs), 1.6))


def box(name: str, loc, size, rot=(0.0, 0.0, 0.0), mat=None, bevel: float = 0.016, smooth: bool = False, subsurf: int = 0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0.0:
        m = obj.modifiers.new("Bevel", "BEVEL")
        m.width = bevel
        m.segments = 3
        bpy.ops.object.modifier_apply(modifier=m.name)
    if subsurf > 0:
        smod = obj.modifiers.new("Subsurf", "SUBSURF")
        smod.levels = subsurf
        smod.render_levels = subsurf
        bpy.ops.object.modifier_apply(modifier=smod.name)
    if mat is not None:
        obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    assign_box_uvs(bm, 1.2)
    bm.to_mesh(obj.data)
    bm.free()
    bake_vertex_ao(obj)
    return obj


def sphere(name: str, loc, radius: float, scale=(1.0, 1.0, 1.0), rot=(0.0, 0.0, 0.0), mat=None, segs: int = 28, rings: int = 18):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=radius, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    if mat is not None:
        obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    bake_vertex_ao(obj)
    return obj


def torus(name: str, loc, major_r: float, minor_r: float, rot=(0.0, 0.0, 0.0), mat=None, m_segs: int = 36, n_segs: int = 16):
    bpy.ops.mesh.primitive_torus_add(major_segments=m_segs, minor_segments=n_segs, major_radius=major_r, minor_radius=minor_r, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat is not None:
        obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    bake_vertex_ao(obj)
    return obj


def make_shaggy_fur_trim(name: str, path_pts: list[Vector], base_r: float, mat, subsurf: int = 2):
    """Continuous high-poly sculpted shaggy fur ribbon with multi-frequency organic tuft lobes."""
    if len(path_pts) < 3:
        return None
    # Subdivide path densely for fluffy organic silhouette
    dense_pts = []
    dense_r = []
    for i in range(len(path_pts) - 1):
        p0, p1 = path_pts[i], path_pts[i + 1]
        for k in range(3):
            t = k / 3.0
            p = p0.lerp(p1, t)
            idx_f = i * 3 + k
            p += Vector((0.0, 0.0, -0.012 * abs(math.sin(idx_f * 1.4))))
            dense_pts.append(p)
            dense_r.append(base_r * (0.82 + 0.34 * abs(math.sin(idx_f * 1.15))))
    dense_pts.append(path_pts[-1])
    dense_r.append(base_r * 0.85)
    return swept(name, dense_pts, dense_r, 16, mat, ridges=0.26, ridge_freq=5, cap=True, subsurf=subsurf)


def make_articulated_hand(
    prefix: str,
    wrist_pos: Vector,
    rot_deg: tuple[float, float, float],
    is_right: bool,
    gripping: bool,
    palm_mat,
    finger_mat,
    scale_f: float = 1.0,
) -> list:
    """High-poly articulated 5-fingered hand (sculpted palm + 2-segment thumb + 4 curved fingers)."""
    objs = []
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix()
    sign = 1.0 if is_right else -1.0

    def tw(v: Vector) -> tuple[float, float, float]:
        w = wrist_pos + (rot_m @ (v * scale_f))
        return (w.x, w.y, w.z)

    objs.append(sphere(f"{prefix}_Palm", tw(Vector((0.0, 0.044, 0.0))), 0.046 * scale_f, scale=(1.05, 1.18, 0.58), rot=[math.radians(a) for a in rot_deg], mat=palm_mat, segs=20, rings=14))
    specs = [
        (-0.032 * sign, 0.086, 0.0125, 0.056),
        (-0.010 * sign, 0.092, 0.0130, 0.062),
        (0.012 * sign, 0.088, 0.0125, 0.056),
        (0.032 * sign, 0.080, 0.0105, 0.044),
    ]
    for idx, (fx, fy, fr, flen) in enumerate(specs):
        cz = -0.042 if gripping else 0.012
        cy = 0.022 if gripping else flen
        pts = [tw(Vector((fx, fy * 0.72, 0.0))), tw(Vector((fx, fy + flen * 0.45, cz * 0.38))), tw(Vector((fx, fy + cy, cz)))]
        objs.append(swept(f"{prefix}_Finger_{idx}", pts, [fr * scale_f, fr * 0.90 * scale_f, fr * 0.72 * scale_f], 10, finger_mat, subsurf=1))
    t_pts = [
        tw(Vector((-0.042 * sign, 0.030, -0.008))),
        tw(Vector((-0.062 * sign, 0.060, -0.018 if gripping else 0.004))),
        tw(Vector((-0.048 * sign, 0.084, -0.032 if gripping else 0.014))),
    ]
    objs.append(swept(f"{prefix}_Thumb", t_pts, [0.015 * scale_f, 0.013 * scale_f, 0.010 * scale_f], 10, finger_mat, subsurf=1))
    return objs


def make_gear(name: str, loc, outer_r: float, inner_r: float, thickness: float, teeth: int, rot=(0.0, 0.0, 0.0), mat=None):
    """True 3D toothed brass clockwork gear mesh."""
    bm = bmesh.new()
    segs = teeth * 4
    half_t = thickness * 0.5
    front_out, back_out, front_in, back_in = [], [], [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        is_tooth = (i % 4) in (1, 2)
        r_o = outer_r if is_tooth else (outer_r * 0.80)
        cx, cy = math.cos(ang), math.sin(ang)
        front_out.append(bm.verts.new((cx * r_o, cy * r_o, half_t)))
        back_out.append(bm.verts.new((cx * r_o, cy * r_o, -half_t)))
        front_in.append(bm.verts.new((cx * inner_r, cy * inner_r, half_t)))
        back_in.append(bm.verts.new((cx * inner_r, cy * inner_r, -half_t)))
    for i in range(segs):
        ni = (i + 1) % segs
        bm.faces.new((front_in[i], front_out[i], front_out[ni], front_in[ni]))
        bm.faces.new((back_in[ni], back_out[ni], back_out[i], back_in[i]))
        bm.faces.new((front_out[i], back_out[i], back_out[ni], front_out[ni]))
        bm.faces.new((back_in[i], front_in[i], front_in[ni], back_in[ni]))
    obj = finalize(name, bm, mat, smooth=False, subsurf=0)
    obj.location = loc
    obj.rotation_euler = rot
    return obj


# =============================================================================
# LINEAGE 1: HIGH-POLY SPOREKIN MYCONID MAGE-KNIGHT (~45k tris)
# =============================================================================
def build_sporekin(pal: dict) -> list:
    objs = []

    # 1. Sculpted tapered stubby mushroom legs (high-subsurf)
    for side, sx in [("L", -0.155), ("R", 0.155)]:
        objs.append(swept(f"Spore_Leg_{side}", [(sx, 0.02, 0.02), (sx, 0.015, 0.14), (sx, 0.01, 0.25), (sx * 0.92, 0.0, 0.36)], [0.095, 0.104, 0.112, 0.122], 22, pal["mush_skin"], subsurf=2))

    # 2. Sculpted Stalk Body & Head
    objs.append(swept("Spore_StalkBody", [(0.0, 0.0, 0.24), (0.0, 0.0, 0.56), (0.0, 0.01, 0.88), (0.0, 0.02, 1.04), (0.0, 0.02, 1.15)], [0.22, 0.255, 0.188, 0.178, 0.172], 28, pal["mush_skin"], subsurf=2))
    objs.append(sphere("Spore_Eye_L", (-0.068, 0.178, 1.01), 0.024, scale=(1.0, 0.6, 1.0), mat=pal["ink_dark"], segs=18, rings=12))
    objs.append(sphere("Spore_Eye_R", (0.068, 0.178, 1.01), 0.024, scale=(1.0, 0.6, 1.0), mat=pal["ink_dark"], segs=18, rings=12))
    objs.append(box("Spore_Mouth", (0.0, 0.186, 0.975), (0.044, 0.014, 0.011), mat=pal["ink_dark"], bevel=0.004, smooth=True))

    # 3. HIGH-POLY Organic Mushroom Cap (64 segs x 12 rings + Subsurf 2!) + 48 Sculpted Undulating Gills!
    bm_cap = bmesh.new()
    segs = 64
    cap_prof = [
        (0.02, 1.48, 0.000),
        (0.14, 1.46, 0.004),
        (0.28, 1.42, 0.008),
        (0.44, 1.36, 0.012),
        (0.60, 1.29, 0.018),
        (0.74, 1.22, 0.024),
        (0.84, 1.16, 0.032),
        (0.86, 1.13, 0.034),
        (0.76, 1.095, 0.020),
        (0.56, 1.115, 0.010),
        (0.34, 1.12, 0.004),
        (0.16, 1.10, 0.000),
    ]
    c_rings = []
    for ri, (rad, z, wamp) in enumerate(cap_prof):
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            wave = math.sin(ang * 4.0 + 0.6) * wamp + math.cos(ang * 7.0) * (wamp * 0.35)
            dimple = 0.008 * math.sin(ang * 9.0 + ri * 1.2) if ri < 7 else 0.0
            rx = rad * (1.06 + 0.028 * math.sin(ang * 5.0))
            ry = rad * 0.94
            ring.append(bm_cap.verts.new((math.cos(ang) * rx, math.sin(ang) * ry, z + wave + dimple)))
        c_rings.append(ring)
    for ri in range(len(c_rings) - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm_cap.faces.new((c_rings[ri][s], c_rings[ri][ns], c_rings[ri + 1][ns], c_rings[ri + 1][s]))
    bm_cap.faces.new(tuple(c_rings[0]))
    bm_cap.faces.new(tuple(reversed(c_rings[-1])))
    objs.append(finalize("Spore_MushroomCap", bm_cap, pal["mush_cap"], smooth=True, subsurf=2, cyl_uv=(1.09, 1.48, 2.0)))

    # 48 Thin Sculpted Undulating Underside Gills!
    for gi in range(48):
        ang = 2.0 * math.pi * gi / 48.0
        gx0, gy0 = math.cos(ang) * 0.17, math.sin(ang) * 0.16
        gxm, gym = math.cos(ang + 0.025) * 0.46, math.sin(ang + 0.025) * 0.42
        gx1, gy1 = math.cos(ang) * 0.75, math.sin(ang) * 0.68
        objs.append(swept(f"Spore_Gill_{gi:02d}", [(gx0, gy0, 1.10), (gxm, gym, 1.115), (gx1, gy1, 1.122)], [0.008, 0.011, 0.005], 8, pal["mush_gill"], subsurf=0))

    # 4. High-Poly Pleated Forest-Teal Split-Hem Adventurer Tunic (48 segs + Subsurf 2)
    bm_t = bmesh.new()
    t_segs = 48
    t_prof = [(0.26, 0.345, 0.016), (0.42, 0.32, 0.012), (0.58, 0.295, 0.008), (0.74, 0.275, 0.005), (0.90, 0.235, 0.002)]
    t_rings = []
    for z, rad, pl in t_prof:
        ring = []
        for s in range(t_segs):
            ang = 2.0 * math.pi * s / t_segs
            r = rad + math.sin(ang * 10.0) * pl
            z_mod = z + (0.075 if (z < 0.30 and math.sin(ang) > 0.85) else 0.0)
            ring.append(bm_t.verts.new((math.cos(ang) * r * 1.08, math.sin(ang) * r * 0.90, z_mod)))
        t_rings.append(ring)
    for ri in range(len(t_rings) - 1):
        for s in range(t_segs):
            ns = (s + 1) % t_segs
            bm_t.faces.new((t_rings[ri][s], t_rings[ri][ns], t_rings[ri + 1][ns], t_rings[ri + 1][s]))
    objs.append(finalize("Spore_TealTunic", bm_t, pal["fabric_teal"], smooth=True, subsurf=2, solidify=0.020, cyl_uv=(0.26, 0.90, 2.0)))
    objs.append(torus("Spore_Collar", (0.0, 0.0, 0.90), 0.215, 0.044, mat=pal["fabric_teal"]))

    # 5. Arms + True Helical 3D Overlapping Linen Bandage Coils + Articulated 5-Fingered Hands!
    for side, sx in [("L", -1.0), ("R", 1.0)]:
        objs.append(swept(f"Spore_Sleeve_{side}", [(0.25 * sx, 0.0, 0.85), (0.37 * sx, 0.02, 0.70)], [0.105, 0.135], 20, pal["fabric_teal"], subsurf=1))
        objs.append(swept(f"Spore_ForearmCore_{side}", [(0.36 * sx, 0.02, 0.70), (0.40 * sx, 0.04, 0.42)], [0.074, 0.064], 18, pal["mush_skin"], subsurf=1))
        # Helical 3D overlapping linen bandage coil!
        coil_pts = []
        for ci in range(32):
            tf = ci / 31.0
            ang = tf * math.pi * 10.0 * sx
            cx = (0.36 + 0.04 * tf) * sx + math.cos(ang) * (0.080 - 0.008 * tf)
            cy = (0.02 + 0.02 * tf) + math.sin(ang) * (0.080 - 0.008 * tf)
            cz = 0.69 - tf * 0.26
            coil_pts.append((cx, cy, cz))
        objs.append(swept(f"Spore_BandageHelix_{side}", coil_pts, [0.017] * len(coil_pts), 8, pal["linen"], subsurf=1, ellip=(1.0, 0.55)))
        objs.extend(make_articulated_hand(f"Spore_Hand_{side}", Vector((0.40 * sx, 0.04, 0.42)), (-82.0, 0.0, 12.0 * sx), sx > 0, False, pal["mush_skin"], pal["mush_skin"], scale_f=1.08))

    # 6. Crossed Leather Chest Straps, Buckles, Flap Satchel & 3 Corked Scroll Tubes
    s1 = [(-0.18, 0.15, 0.89), (-0.04, 0.265, 0.74), (0.12, 0.255, 0.62), (0.24, 0.12, 0.56)]
    s2 = [(0.18, 0.15, 0.89), (0.04, 0.275, 0.74), (-0.12, 0.255, 0.62), (-0.24, 0.12, 0.56)]
    objs.append(swept("Spore_ChestStrap1", s1, [0.028] * 4, 12, pal["leather"], subsurf=1, ellip=(1.2, 0.45)))
    objs.append(swept("Spore_ChestStrap2", s2, [0.028] * 4, 12, pal["leather"], subsurf=1, ellip=(1.2, 0.45)))
    objs.append(torus("Spore_ChestBuckle", (0.0, 0.285, 0.74), 0.044, 0.012, rot=(math.radians(82), 0.0, 0.0), mat=pal["steel"]))
    objs.append(torus("Spore_Belt", (0.0, 0.0, 0.48), 0.315, 0.044, mat=pal["leather"]))
    objs.append(torus("Spore_BeltBuckle", (0.0, 0.305, 0.48), 0.060, 0.015, rot=(math.radians(90), 0.0, 0.0), mat=pal["steel"]))
    objs.append(sphere("Spore_RoundPouch", (-0.16, 0.31, 0.39), 0.088, scale=(1.02, 0.68, 1.06), mat=pal["leather"]))
    objs.append(sphere("Spore_PouchFlap", (-0.16, 0.33, 0.43), 0.072, scale=(1.05, 0.55, 0.65), mat=pal["leather"]))
    objs.append(sphere("Spore_PouchButton", (-0.16, 0.372, 0.40), 0.018, mat=pal["steel"]))
    for vi, vx in enumerate([0.11, 0.18, 0.25]):
        objs.append(swept(f"Spore_ScrollTube_{vi}", [(vx, 0.30, 0.33), (vx, 0.30, 0.45)], [0.024, 0.024], 14, pal["linen"], subsurf=1))
        objs.append(sphere(f"Spore_ScrollCork_{vi}", (vx, 0.30, 0.46), 0.018, mat=pal["leather"]))

    # 7. High-Poly Cloth-Wrapped Runic Greatsword Slung Diagonally Across the Back
    sw_rot = (math.radians(6), math.radians(-74), math.radians(8))
    sw_center = Vector((-0.06, -0.30, 0.76))
    sw_axis = Euler(sw_rot, "XYZ").to_matrix() @ Vector((0.0, 0.0, 1.0))
    objs.append(box("Spore_Scabbard", sw_center - sw_axis * 0.24, (0.14, 0.06, 1.04), rot=sw_rot, mat=pal["fabric_teal"], bevel=0.018, smooth=True, subsurf=1))
    objs.append(box("Spore_ScabbardWrap", sw_center - sw_axis * 0.22, (0.154, 0.070, 0.64), rot=sw_rot, mat=pal["linen"], bevel=0.015, smooth=True, subsurf=1))
    objs.append(box("Spore_ScabbardTip", sw_center - sw_axis * 0.74, (0.158, 0.072, 0.20), rot=sw_rot, mat=pal["steel"], bevel=0.022, smooth=True))
    objs.append(box("Spore_SwordGuard", sw_center + sw_axis * 0.30, (0.40, 0.065, 0.055), rot=sw_rot, mat=pal["steel"], bevel=0.014, smooth=True))
    objs.append(swept("Spore_SwordGrip", [sw_center + sw_axis * 0.32, sw_center + sw_axis * 0.68], [0.028, 0.026], 16, pal["ink_dark"], ridges=0.16, subsurf=1))
    objs.append(sphere("Spore_SwordPommel", sw_center + sw_axis * 0.72, 0.050, mat=pal["steel"]))

    return objs


# =============================================================================
# LINEAGE 2: HIGH-POLY IRONCLAD BATTLE-WITCH WITH BROOM-GLAIVE (~58k tris)
# =============================================================================
def build_battlewitch(pal: dict) -> list:
    objs = []

    # 1. Sculpted Anatomical Armored Legs & Cuffed Leather Riding Boots (aligned to hp_x=0.145)
    objs.append(box("BW_BootSole_L", (-0.145, 0.05, 0.02), (0.115, 0.25, 0.036), mat=pal["ink_dark"], bevel=0.01))
    objs.append(box("BW_Boot_L", (-0.145, 0.05, 0.065), (0.11, 0.24, 0.092), mat=pal["leather"], bevel=0.032, smooth=True, subsurf=1))
    objs.append(torus("BW_BootCuff_L", (-0.145, 0.01, 0.115), 0.072, 0.014, rot=(math.radians(8), 0.0, 0.0), mat=pal["leather"]))
    objs.append(box("BW_BootBuckle_L", (-0.145, 0.088, 0.115), (0.040, 0.014, 0.032), mat=pal["brass"], bevel=0.004, smooth=True))
    objs.append(swept("BW_Greave_L", [(-0.145, 0.0, 0.08), (-0.145, 0.012, 0.22), (-0.145, 0.018, 0.36), (-0.145, 0.022, 0.49)], [0.062, 0.072, 0.085, 0.080], 22, pal["steel"], subsurf=2, ellip=(0.95, 1.08)))
    objs.append(sphere("BW_KneeCop_L", (-0.145, 0.078, 0.50), 0.074, scale=(0.98, 0.72, 1.28), mat=pal["steel"]))
    objs.append(box("BW_KneeWing_L", (-0.212, 0.042, 0.505), (0.024, 0.076, 0.092), rot=(0.0, math.radians(-14), math.radians(12)), mat=pal["brass"], bevel=0.008, smooth=True))
    objs.append(swept("BW_Thigh_L", [(-0.145, 0.0, 0.50), (-0.142, 0.0, 0.70), (-0.138, 0.0, 0.90)], [0.090, 0.106, 0.114], 22, pal["leather"], subsurf=2))
    objs.append(torus("BW_ThighStrap_L", (-0.142, 0.0, 0.70), 0.110, 0.013, mat=pal["leather"]))
    objs.append(box("BW_ThighPouch_L", (-0.242, 0.025, 0.69), (0.042, 0.072, 0.092), rot=(0.0, 0.0, math.radians(8)), mat=pal["leather"], bevel=0.014, smooth=True))

    objs.append(box("BW_BootSole_R", (0.145, 0.04, 0.02), (0.115, 0.24, 0.036), mat=pal["ink_dark"], bevel=0.01))
    objs.append(box("BW_Boot_R", (0.145, 0.04, 0.065), (0.11, 0.23, 0.092), mat=pal["leather"], bevel=0.032, smooth=True, subsurf=1))
    objs.append(torus("BW_BootCuff_R", (0.145, 0.005, 0.34), 0.084, 0.020, rot=(math.radians(6), 0.0, 0.0), mat=pal["leather"]))
    objs.append(box("BW_BootBuckle_R", (0.145, 0.092, 0.34), (0.042, 0.014, 0.034), mat=pal["brass"], bevel=0.004, smooth=True))
    objs.append(swept("BW_Leg_R", [(0.145, 0.0, 0.08), (0.145, 0.0, 0.48), (0.142, 0.0, 0.90)], [0.064, 0.086, 0.108], 20, pal["leather"], subsurf=1))

    # 2. High-Poly Asymmetric Layered Navy & Crimson Longcoat + Coat Panels + Shaggy Fur Ruff!
    bm_coat = bmesh.new()
    segs = 48
    coat_rings = []
    fur_hem_pts = []
    for ri, (z, rad, pl) in enumerate([(0.12, 0.42, 0.022), (0.38, 0.37, 0.016), (0.64, 0.30, 0.010), (0.82, 0.24, 0.006), (0.95, 0.19, 0.002)]):
        ring = []
        for s in range(segs):
            frac = s / (segs - 1)
            ang = math.radians(68) - frac * math.radians(244)
            r = rad + math.sin(ang * 12.0) * pl
            z_asym = z + (0.36 if (ri == 0 and math.cos(ang) < -0.2) else 0.0)
            p = Vector((math.cos(ang) * r * 1.05, math.sin(ang) * r * 0.92, z_asym))
            ring.append(bm_coat.verts.new(p))
            if ri == 0 and s % 2 == 0:
                fur_hem_pts.append(p)
        coat_rings.append(ring)
    for ri in range(len(coat_rings) - 1):
        for s in range(segs - 1):
            bm_coat.faces.new((coat_rings[ri][s], coat_rings[ri + 1][s], coat_rings[ri + 1][s + 1], coat_rings[ri][s + 1]))
    objs.append(finalize("BW_AsymCoat", bm_coat, pal["fabric_navy"], smooth=True, subsurf=2, solidify=0.018, cyl_uv=(0.12, 0.95, 2.0)))

    # Inner crimson-lined under-skirt panel peeking along the lower split edges
    bm_under = bmesh.new()
    u_segs = 36
    u_rings = []
    for ri, (z, rad) in enumerate([(0.14, 0.385), (0.42, 0.335), (0.72, 0.255), (0.92, 0.188)]):
        ring = []
        for s in range(u_segs):
            frac = s / (u_segs - 1)
            ang = math.radians(52) - frac * math.radians(212)
            z_asym = z + (0.28 if (ri == 0 and math.cos(ang) < -0.25) else 0.0)
            ring.append(bm_under.verts.new((math.cos(ang) * rad * 1.04, math.sin(ang) * rad * 0.90, z_asym)))
        u_rings.append(ring)
    for ri in range(len(u_rings) - 1):
        for s in range(u_segs - 1):
            bm_under.faces.new((u_rings[ri][s], u_rings[ri + 1][s], u_rings[ri + 1][s + 1], u_rings[ri][s + 1]))
    objs.append(finalize("BW_CoatUnderLayer", bm_under, pal["fabric_crimson"], smooth=True, subsurf=1, solidify=0.012, cyl_uv=(0.14, 0.92, 2.0)))

    # Sculpted layered coat side & back panels with brass corner trim plates (Skirt.L/R/B)
    objs.append(swept("BW_CoatPanel_R", [(0.20, 0.04, 0.90), (0.31, 0.02, 0.62), (0.39, -0.02, 0.34)], [0.11, 0.14, 0.16], 12, pal["fabric_navy"], subsurf=1, ellip=(0.24, 1.0)))
    objs.append(swept("BW_CoatPanel_L", [(-0.20, -0.02, 0.90), (-0.30, -0.04, 0.68), (-0.36, -0.08, 0.48)], [0.10, 0.12, 0.13], 12, pal["fabric_navy"], subsurf=1, ellip=(0.24, 1.0)))
    objs.append(swept("BW_CoatPanel_B", [(0.0, -0.18, 0.90), (0.0, -0.29, 0.56), (0.0, -0.37, 0.22)], [0.14, 0.20, 0.24], 14, pal["fabric_navy"], subsurf=1, ellip=(1.0, 0.20)))
    objs.append(box("BW_CoatTrim_R", (0.38, -0.02, 0.33), (0.022, 0.13, 0.048), rot=(0.0, math.radians(-14), 0.0), mat=pal["brass"], bevel=0.005, smooth=True))
    objs.append(box("BW_CoatTrim_L", (-0.35, -0.08, 0.47), (0.022, 0.11, 0.044), rot=(0.0, math.radians(14), 0.0), mat=pal["brass"], bevel=0.005, smooth=True))
    objs.append(box("BW_CoatTrim_B", (0.0, -0.37, 0.22), (0.18, 0.024, 0.046), rot=(math.radians(-16), 0.0, 0.0), mat=pal["brass"], bevel=0.005, smooth=True))

    # Continuous High-Poly Sculpted Shaggy Cream Fur Ruff
    fur_ruff = make_shaggy_fur_trim("BW_HemShaggyFur", fur_hem_pts, 0.048, pal["fur_cream"], subsurf=1)
    if fur_ruff is not None:
        objs.append(fur_ruff)

    # Layered Articulated Steel Hip Tassets on Right Hip (3 overlapping riveted lames)
    for ti, (tx, tz, tw, trot) in enumerate([(0.225, 0.82, 0.23, -12.0), (0.248, 0.72, 0.24, -18.0), (0.272, 0.62, 0.22, -24.0)]):
        objs.append(box(f"BW_HipTasset_R{ti + 1}", (tx, 0.03, tz), (0.028, tw, 0.115), rot=(0.0, math.radians(trot), 0.0), mat=pal["steel"], bevel=0.012, smooth=True, subsurf=1))
        objs.append(sphere(f"BW_HipTassetRivet_R{ti + 1}", (tx + 0.016, 0.08, tz + 0.02), 0.010, mat=pal["brass"], segs=10, rings=8))

    # 3. Sculpted Riveted Steel Corset + Brass Piping + Gorget + Belt & Pouches
    objs.append(swept("BW_TorsoGambeson", [(0.0, 0.0, 0.88), (0.0, 0.0, 1.14), (0.0, 0.0, 1.35)], [0.162, 0.196, 0.156], 26, pal["fabric_navy"], subsurf=2))
    bm_bp = bmesh.new()
    bp_segs = 36
    bp_rings = []
    for z, rx, ry, ridge in [(0.93, 0.172, 0.142, 0.012), (1.03, 0.168, 0.138, 0.020), (1.16, 0.208, 0.178, 0.032), (1.28, 0.202, 0.170, 0.026), (1.34, 0.168, 0.140, 0.012)]:
        ring = []
        for s in range(bp_segs):
            ang = 2.0 * math.pi * s / bp_segs
            sternum = ridge * max(0.0, math.sin(ang) ** 4.0)
            waist_pinch = -0.012 * abs(math.cos(ang * 2.0)) if z < 1.12 else 0.0
            ring.append(bm_bp.verts.new((math.cos(ang) * (rx + waist_pinch), math.sin(ang) * ry + sternum, z)))
        bp_rings.append(ring)
    for ri in range(len(bp_rings) - 1):
        for s in range(bp_segs):
            ns = (s + 1) % bp_segs
            bm_bp.faces.new((bp_rings[ri][s], bp_rings[ri][ns], bp_rings[ri + 1][ns], bp_rings[ri + 1][s]))
    objs.append(finalize("BW_SteelCorset", bm_bp, pal["steel"], smooth=True, subsurf=2, solidify=0.016, cyl_uv=(0.93, 1.34, 2.0)))

    # Corset brass piping bands & vertical boning rivets
    objs.append(torus("BW_CorsetRib_Waist", (0.0, 0.01, 1.03), 0.172, 0.011, mat=pal["brass"]))
    objs.append(torus("BW_CorsetRib_Upper", (0.0, 0.01, 1.30), 0.184, 0.011, mat=pal["brass"]))
    for ri, rz in enumerate([0.98, 1.08, 1.18, 1.26]):
        for side_s, sx in [("L", -0.088), ("R", 0.088)]:
            ry = 0.155 if rz > 1.10 else 0.140
            objs.append(sphere(f"BW_CorsetRivet_{side_s}_{ri}", (sx, ry, rz), 0.012, scale=(1.0, 0.65, 1.0), mat=pal["brass"], segs=12, rings=8))

    objs.append(box("BW_SteelGorget", (0.0, 0.01, 1.355), (0.22, 0.20, 0.115), mat=pal["steel"], bevel=0.032, smooth=True, subsurf=1))
    objs.append(torus("BW_CollarBrooch", (0.0, 0.145, 1.33), 0.040, 0.011, rot=(math.radians(80), 0.0, 0.0), mat=pal["brass"]))
    objs.append(sphere("BW_CollarGem", (0.0, 0.158, 1.33), 0.022, scale=(1.0, 0.55, 1.2), mat=pal["glow_teal"]))

    # Wide Leather Belt, Ornate Buckle, Stitched Pouches & Glowing Arcane Belt Vial
    objs.append(torus("BW_Belt", (0.0, 0.0, 0.915), 0.194, 0.038, mat=pal["leather"]))
    objs.append(box("BW_BeltBuckle", (0.0, 0.214, 0.915), (0.098, 0.036, 0.078), mat=pal["brass"], bevel=0.012, smooth=True))
    objs.append(sphere("BW_BeltGem", (0.0, 0.232, 0.915), 0.020, scale=(1.1, 0.45, 1.1), mat=pal["glow_amber"]))
    objs.append(box("BW_Pouch_R", (0.185, 0.13, 0.84), (0.115, 0.088, 0.13), rot=(0.0, 0.0, math.radians(-26)), mat=pal["leather"], bevel=0.022, smooth=True, subsurf=1))
    objs.append(box("BW_PouchFlap_R", (0.198, 0.142, 0.875), (0.120, 0.092, 0.050), rot=(0.0, 0.0, math.radians(-26)), mat=pal["leather"], bevel=0.014, smooth=True))
    objs.append(sphere("BW_PouchClasp_R", (0.215, 0.175, 0.855), 0.013, mat=pal["brass"], segs=10, rings=8))
    objs.append(box("BW_Pouch_L", (-0.205, 0.06, 0.84), (0.10, 0.088, 0.12), rot=(0.0, 0.0, math.radians(18)), mat=pal["leather"], bevel=0.022, smooth=True, subsurf=1))
    objs.append(box("BW_PouchFlap_L", (-0.215, 0.066, 0.872), (0.106, 0.092, 0.048), rot=(0.0, 0.0, math.radians(18)), mat=pal["leather"], bevel=0.014, smooth=True))
    objs.append(sphere("BW_BeltVial_L", (-0.135, 0.195, 0.835), 0.028, scale=(0.85, 0.85, 1.35), mat=pal["glow_teal"], segs=14, rings=10))
    objs.append(swept("BW_BeltVialCap_L", [(-0.135, 0.195, 0.865), (-0.135, 0.195, 0.895)], [0.014, 0.016], 10, pal["brass"], subsurf=0))

    # 4. Layered Steel Pauldrons + Crimson Quilted Shoulder Mantle + Glowing Arcane Brooch Gem
    objs.append(box("BW_Pauldron_R1", (0.235, 0.0, 1.245), (0.13, 0.19, 0.088), rot=(0.0, math.radians(22), 0.0), mat=pal["steel"], bevel=0.024, smooth=True, subsurf=1))
    objs.append(box("BW_Pauldron_R2", (0.268, 0.0, 1.185), (0.11, 0.17, 0.072), rot=(0.0, math.radians(32), 0.0), mat=pal["steel"], bevel=0.020, smooth=True, subsurf=1))
    objs.append(sphere("BW_CrimsonShoulder_R", (0.205, 0.035, 1.255), 0.146, scale=(1.14, 1.06, 0.92), mat=pal["fabric_crimson"], segs=28, rings=18))
    objs.append(box("BW_ShoulderBroochFrame_R", (0.258, 0.132, 1.245), (0.094, 0.030, 0.112), rot=(0.0, math.radians(14), math.radians(-38)), mat=pal["brass"], bevel=0.010, smooth=True))
    objs.append(sphere("BW_ShoulderBroochGem_R", (0.270, 0.145, 1.245), 0.036, scale=(1.15, 0.55, 1.35), rot=(0.0, math.radians(14), math.radians(-38)), mat=pal["glow_teal"], segs=18, rings=12))

    objs.append(box("BW_Pauldron_L1", (-0.228, 0.0, 1.250), (0.12, 0.18, 0.084), rot=(0.0, math.radians(-22), 0.0), mat=pal["steel"], bevel=0.024, smooth=True, subsurf=1))
    objs.append(box("BW_Pauldron_L2", (-0.262, 0.0, 1.190), (0.10, 0.16, 0.068), rot=(0.0, math.radians(-32), 0.0), mat=pal["steel"], bevel=0.020, smooth=True, subsurf=1))
    objs.append(torus("BW_PauldronTrim_L", (-0.232, 0.0, 1.245), 0.088, 0.012, rot=(0.0, math.radians(70), 0.0), mat=pal["fabric_crimson"]))

    # 5. Articulated Armored Arms, Steel Vambraces, Layered Cuffs & 5-Fingered Gloves (Clean A-Pose)
    r_arm = [(0.215, 0.0, 1.26), (0.26, 0.02, 1.16), (0.295, 0.04, 1.07), (0.32, 0.09, 0.98), (0.34, 0.14, 0.89)]
    objs.append(swept("BW_Arm_R", r_arm, [0.066, 0.062, 0.058, 0.054, 0.048], 20, pal["fabric_navy"], subsurf=2))
    objs.append(swept("BW_Vambrace_R", [(0.298, 0.045, 1.06), (0.320, 0.092, 0.98), (0.335, 0.125, 0.92)], [0.066, 0.064, 0.060], 18, pal["steel"], subsurf=1))
    objs.append(torus("BW_CuffTrim_R", (0.336, 0.130, 0.915), 0.064, 0.014, rot=(math.radians(22), 0.0, 0.0), mat=pal["fabric_crimson"]))
    objs.append(torus("BW_CuffFur_R", (0.338, 0.135, 0.90), 0.070, 0.024, rot=(math.radians(22), 0.0, 0.0), mat=pal["fur_cream"]))
    objs.extend(make_articulated_hand("BW_Glove_R", Vector((0.34, 0.14, 0.89)), (-76.0, 0.0, -8.0), True, True, pal["leather"], pal["leather"], scale_f=0.92))

    l_arm = [(-0.215, 0.0, 1.26), (-0.26, 0.02, 1.16), (-0.295, 0.04, 1.07), (-0.32, 0.09, 0.98), (-0.34, 0.14, 0.89)]
    objs.append(swept("BW_Arm_L", l_arm, [0.066, 0.062, 0.058, 0.054, 0.048], 20, pal["fabric_navy"], subsurf=2))
    objs.append(swept("BW_Vambrace_L", [(-0.298, 0.045, 1.06), (-0.320, 0.092, 0.98), (-0.335, 0.125, 0.92)], [0.066, 0.064, 0.060], 18, pal["steel"], subsurf=1))
    objs.append(torus("BW_CuffTrim_L", (-0.336, 0.130, 0.915), 0.064, 0.014, rot=(math.radians(22), 0.0, 0.0), mat=pal["fabric_crimson"]))
    objs.append(torus("BW_CuffFur_L", (-0.338, 0.135, 0.90), 0.070, 0.024, rot=(math.radians(22), 0.0, 0.0), mat=pal["fur_cream"]))
    objs.extend(make_articulated_hand("BW_Glove_L", Vector((-0.34, 0.14, 0.89)), (-72.0, 0.0, 8.0), False, False, pal["leather"], pal["leather"], scale_f=0.92))

    # 6. Shadowed Face + Framing Hair Locks + Curved Buckled Witch Hat Brim with Articulated Upper Tip
    objs.append(sphere("BW_Head", (0.0, 0.02, 1.48), 0.135, scale=(0.92, 1.0, 1.08), mat=pal["skin_warm"], segs=28, rings=18))
    objs.append(sphere("BW_HairBack", (0.0, -0.04, 1.44), 0.145, scale=(1.02, 1.05, 1.10), mat=pal["ink_dark"], segs=28, rings=18))
    objs.append(swept("BW_HairLock_L", [(-0.11, 0.04, 1.50), (-0.125, 0.07, 1.40), (-0.115, 0.09, 1.30)], [0.032, 0.026, 0.010], 12, pal["ink_dark"], subsurf=1))
    objs.append(swept("BW_HairLock_R", [(0.11, 0.04, 1.50), (0.125, 0.07, 1.40), (0.115, 0.09, 1.30)], [0.032, 0.026, 0.010], 12, pal["ink_dark"], subsurf=1))
    objs.append(box("BW_Smirk", (0.0, 0.145, 1.425), (0.042, 0.012, 0.008), mat=pal["ink_dark"], bevel=0.003, smooth=True))

    bm_hat = bmesh.new()
    h_segs = 56
    b_rings = []
    rim_pts = []
    for ri, (rad, z, wamp) in enumerate([(0.14, 1.56, 0.0), (0.24, 1.54, 0.012), (0.38, 1.515, 0.024), (0.52, 1.50, 0.036), (0.63, 1.525, 0.046)]):
        ring = []
        for s in range(h_segs):
            ang = 2.0 * math.pi * s / h_segs
            dip = -0.075 if math.sin(ang) > 0.2 else 0.02
            wave = math.sin(ang * 3.0) * wamp + math.cos(ang * 5.0) * (wamp * 0.25)
            p = Vector((math.cos(ang) * rad * 1.12, math.sin(ang) * rad * 1.02, z + dip + wave))
            ring.append(bm_hat.verts.new(p))
            if ri == 4:
                rim_pts.append(p)
        b_rings.append(ring)
    for ri in range(len(b_rings) - 1):
        for s in range(h_segs):
            ns = (s + 1) % h_segs
            bm_hat.faces.new((b_rings[ri][s], b_rings[ri][ns], b_rings[ri + 1][ns], b_rings[ri + 1][s]))
    objs.append(finalize("BW_HatBrim", bm_hat, pal["fabric_navy"], smooth=True, subsurf=2, solidify=0.020, cyl_uv=(1.44, 1.62, 2.0)))
    if rim_pts:
        rim_pts.append(rim_pts[0])
        objs.append(swept("BW_HatBrimPiping", rim_pts, [0.013] * len(rim_pts), 8, pal["leather"], subsurf=0))

    # Continuous sculpted witch hat crown + articulated crooked upper tip (weighted Head -> HatTip)
    cone_pts = [
        (0.0, 0.0, 1.55),
        (-0.01, -0.01, 1.66),
        (-0.04, -0.02, 1.77),
        (-0.10, -0.04, 1.89),
        (-0.21, -0.07, 1.97),
        (-0.30, -0.05, 1.93),
        (-0.33, -0.03, 1.86),
    ]
    objs.append(swept("BW_HatCrownTip", cone_pts, [0.188, 0.156, 0.118, 0.076, 0.040, 0.018, 0.006], 32, pal["fabric_navy"], ridges=0.06, subsurf=2))
    objs.append(sphere("BW_HatTipCharm", (-0.33, -0.03, 1.835), 0.018, mat=pal["brass"], segs=12, rings=8))
    objs.append(torus("BW_HatBandCrimson", (0.0, 0.0, 1.60), 0.182, 0.032, mat=pal["fabric_crimson"]))
    objs.append(box("BW_HatBuckle", (-0.088, 0.184, 1.61), (0.088, 0.022, 0.076), rot=(0.0, 0.0, math.radians(24)), mat=pal["brass"], bevel=0.008, smooth=True))
    objs.append(sphere("BW_HatGemTeal", (-0.092, 0.194, 1.61), 0.030, scale=(1.0, 0.55, 1.2), rot=(0.0, 0.0, math.radians(24)), mat=pal["glow_teal"]))

    # 7. Hero Weapon: Rune-Etched Steel Glaive Spear Blade (Top) + Ember-Wrapped Broom Bristles (Butt)
    p_hand = Vector((0.35, 0.16, 0.89))
    u_dir = Vector((0.06, 0.24, 0.97)).normalized()
    ref_u = u_dir.cross(Vector((0.0, 1.0, 0.0))).normalized()
    ref_v = u_dir.cross(ref_u).normalized()

    p_shaft_bot = p_hand - u_dir * 0.42
    p_shaft_top = p_hand + u_dir * 0.64
    objs.append(swept("BW_GlaiveShaft", [p_shaft_bot, p_hand, p_shaft_top], [0.025, 0.027, 0.030], 18, pal["wood"], ridges=0.10, subsurf=1))
    objs.append(swept("BW_GlaiveGrip", [p_hand - u_dir * 0.11, p_hand + u_dir * 0.11], [0.033, 0.033], 16, pal["leather"], ridges=0.14, subsurf=1))

    # Brass winged socket collar & glowing ember socket ring beneath the glaive spear blade
    p_guard = p_hand + u_dir * 0.60
    objs.append(swept("BW_GlaiveSocket", [p_guard - u_dir * 0.05, p_guard + u_dir * 0.05, p_guard + u_dir * 0.11], [0.036, 0.048, 0.032], 16, pal["brass"], subsurf=1))
    objs.append(box("BW_GlaiveGuard", p_guard, (0.16, 0.034, 0.038), rot=(math.radians(-14), 0.0, 0.0), mat=pal["brass"], bevel=0.008, smooth=True))
    objs.append(torus("BW_GlaiveSocketGem", p_guard + u_dir * 0.035, 0.046, 0.010, rot=(math.radians(14), 0.0, 0.0), mat=pal["glow_amber"]))

    # Contoured Double-Beveled Curved Steel Glaive Spear Blade (tip reaches ~ (0.42, 0.44, 2.03))
    bm_bl = bmesh.new()
    blade_spine = [
        (p_hand + u_dir * 0.64, 0.034, 0.015),
        (p_hand + u_dir * 0.78 + ref_v * 0.018, 0.058, 0.017),
        (p_hand + u_dir * 0.94 + ref_v * 0.022, 0.054, 0.015),
        (p_hand + u_dir * 1.08 + ref_v * 0.012, 0.032, 0.011),
        (p_hand + u_dir * 1.18, 0.004, 0.003),
    ]
    bl_rings = []
    for bp, bw, bt in blade_spine:
        bl_rings.append([
            bm_bl.verts.new(bp + ref_v * bw),
            bm_bl.verts.new(bp + ref_u * bt),
            bm_bl.verts.new(bp - ref_v * (bw * 0.48)),
            bm_bl.verts.new(bp - ref_u * bt),
        ])
    for ri in range(len(bl_rings) - 1):
        for s in range(4):
            ns = (s + 1) % 4
            bm_bl.faces.new((bl_rings[ri][s], bl_rings[ri][ns], bl_rings[ri + 1][ns], bl_rings[ri + 1][s]))
    bm_bl.faces.new(tuple(reversed(bl_rings[0])))
    bm_bl.faces.new(tuple(bl_rings[-1]))
    objs.append(finalize("BW_GlaiveBlade", bm_bl, pal["steel"], smooth=False, subsurf=1))

    # Glowing inlaid rune etchings along the steel glaive blade flat
    for r_idx, t_pos in enumerate([0.74, 0.86, 0.98]):
        rp = p_hand + u_dir * t_pos + ref_v * 0.006
        objs.append(box(f"BW_GlaiveRune_{r_idx}", rp, (0.036, 0.022, 0.034), rot=(math.radians(14), math.radians(45 * (r_idx % 2)), 0.0), mat=pal["glow_amber"], bevel=0.003, smooth=True))

    # Ember-Wrapped Broom Bristles at lower butt end (-u_dir, safely above ground z > 0.13)
    p_broom = p_hand - u_dir * 0.36
    b_dir = -u_dir
    objs.append(swept("BW_BroomCore", [p_broom, p_broom + b_dir * 0.20, p_broom + b_dir * 0.40], [0.040, 0.088, 0.115], 20, pal["straw"], subsurf=1))
    for ti in range(28):
        ang = 2.0 * math.pi * ti / 28.0
        ring_r = 0.042 if ti % 2 == 0 else 0.026
        fan_r = 0.155 if ti % 2 == 0 else 0.115
        rad_dir = ref_u * math.cos(ang) + ref_v * math.sin(ang)
        t0 = p_broom + b_dir * 0.03 + rad_dir * ring_r
        t1 = p_broom + b_dir * 0.24 + rad_dir * (fan_r * 0.85)
        t2 = p_broom + b_dir * (0.44 + 0.03 * math.sin(ti * 2.3)) + rad_dir * fan_r
        objs.append(swept(f"BW_BroomTuft_{ti:02d}", [t0, t1, t2], [0.019, 0.022, 0.007], 8, pal["straw"], subsurf=0))
        if ti % 5 == 0:
            objs.append(sphere(f"BW_BroomEmberTip_{ti:02d}", t2, 0.011, mat=pal["glow_amber"], segs=8, rings=6))
    objs.append(torus("BW_BroomTie1", p_broom + b_dir * 0.06, 0.070, 0.015, rot=(math.radians(14), 0.0, 0.0), mat=pal["leather"]))
    objs.append(torus("BW_BroomTie2", p_broom + b_dir * 0.12, 0.082, 0.014, rot=(math.radians(14), 0.0, 0.0), mat=pal["brass"]))
    ember_pts = []
    for ei in range(20):
        tf = ei / 19.0
        ang = tf * math.pi * 4.0
        rad = 0.072 + tf * 0.035
        ember_pts.append(p_broom + b_dir * (0.04 + tf * 0.14) + (ref_u * math.cos(ang) + ref_v * math.sin(ang)) * rad)
    objs.append(swept("BW_BroomEmberWrap", ember_pts, [0.010] * len(ember_pts), 8, pal["glow_amber"], subsurf=0))

    return objs


# =============================================================================
# LINEAGE 3: HIGH-POLY OWLKIN LANTERN ARCANIST (~42k tris)
# =============================================================================
def build_owlkin(pal: dict) -> list:
    objs = []

    for side, sx in [("L", -0.14), ("R", 0.14)]:
        objs.append(box(f"Owl_Boot_{side}", (sx, 0.04, 0.055), (0.12, 0.24, 0.10), mat=pal["leather"], bevel=0.032, smooth=True, subsurf=1))
        objs.append(swept(f"Owl_Leg_{side}", [(sx, 0.0, 0.09), (sx, 0.0, 0.42)], [0.062, 0.076], 18, pal["linen"], ridges=0.08, subsurf=1))

    # Pleated 44-segment Travel Tunic (Subsurf 2)
    bm_tu = bmesh.new()
    segs = 44
    tu_rings = []
    for z, rad, pl in [(0.24, 0.41, 0.018), (0.56, 0.33, 0.012), (0.88, 0.26, 0.006), (1.18, 0.21, 0.002)]:
        tu_rings.append([bm_tu.verts.new((math.cos(2 * math.pi * s / segs) * (rad + math.sin(2 * math.pi * s / segs * 10.0) * pl), math.sin(2 * math.pi * s / segs) * rad * 0.92, z)) for s in range(segs)])
    for ri in range(len(tu_rings) - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm_tu.faces.new((tu_rings[ri][s], tu_rings[ri][ns], tu_rings[ri + 1][ns], tu_rings[ri + 1][s]))
    objs.append(finalize("Owl_Tunic", bm_tu, pal["fabric_teal"], smooth=True, subsurf=2, solidify=0.018, cyl_uv=(0.24, 1.18, 2.0)))

    # 28 Individually Sculpted 3D Overlapping Curved Feather Mantle Plates (2 Staggered Tiers!)
    for tier, (z_top, z_bot, r_top, r_bot, count, phase) in enumerate([
        (1.18, 0.80, 0.24, 0.44, 14, 0.0),
        (1.28, 1.00, 0.20, 0.38, 14, 0.5),
    ]):
        for fi in range(count):
            ang = 2.0 * math.pi * (fi + phase) / count
            c_a, s_a = math.cos(ang), math.sin(ang)
            p0 = Vector((c_a * r_top, s_a * r_top * 0.92, z_top))
            p1 = Vector((c_a * (r_top + r_bot) * 0.52, s_a * (r_top + r_bot) * 0.48, (z_top + z_bot) * 0.5))
            p2 = Vector((c_a * r_bot, s_a * r_bot * 0.92, z_bot))
            objs.append(swept(f"Owl_FeatherPlate_{tier}_{fi:02d}", [p0, p1, p2], [0.068, 0.088, 0.024], 10, pal["fabric_ochre"], subsurf=1, ellip=(1.0, 0.28)))

    # Leather Bandolier + Corked Glowing Herbal Flasks + Rolled Tied Scroll
    objs.append(swept("Owl_Bandolier", [(-0.22, 0.14, 1.22), (0.0, 0.28, 0.98), (0.24, 0.14, 0.72)], [0.030] * 3, 12, pal["leather"], subsurf=1, ellip=(1.2, 0.45)))
    for fi, (fx, fy, fz, fm) in enumerate([(-0.08, 0.29, 1.04, pal["glow_teal"]), (0.04, 0.30, 0.94, pal["glow_amber"]), (0.16, 0.26, 0.82, pal["glow_teal"])]):
        objs.append(sphere(f"Owl_FlaskBulb_{fi}", (fx, fy, fz), 0.038, mat=fm))
        objs.append(swept(f"Owl_FlaskNeck_{fi}", [(fx, fy, fz + 0.03), (fx, fy, fz + 0.068)], [0.014, 0.016], 10, pal["brass"], subsurf=0))
    objs.append(torus("Owl_Belt", (0.0, 0.0, 0.72), 0.295, 0.040, mat=pal["leather"]))
    objs.append(swept("Owl_BackScroll", [(-0.26, -0.28, 0.68), (0.26, -0.28, 0.76)], [0.054, 0.054], 16, pal["linen"], subsurf=1))

    # Sculpted High-Poly Owl Head + Heart-Shaped Facial Disc + Draped Peaked Hood (NOT a plain sphere!)
    hc = Vector((0.0, 0.02, 1.38))
    objs.append(sphere("Owl_Head", hc, 0.175, scale=(1.04, 0.96, 0.96), mat=pal["owl_feather"], segs=32, rings=20))
    for side, sx in [("L", -0.068), ("R", 0.068)]:
        objs.append(torus(f"Owl_EyeRim_{side}", hc + Vector((sx, 0.148, 0.02)), 0.046, 0.012, rot=(math.radians(90), 0.0, 0.0), mat=pal["ink_dark"]))
        objs.append(sphere(f"Owl_EyeGold_{side}", hc + Vector((sx, 0.152, 0.02)), 0.038, scale=(1.0, 0.55, 1.0), mat=pal["glow_amber"]))
        objs.append(sphere(f"Owl_Pupil_{side}", hc + Vector((sx, 0.170, 0.02)), 0.018, scale=(1.0, 0.45, 1.0), mat=pal["ink_dark"]))
        tuft = [hc + Vector((sx * 1.35, 0.06, 0.10)), hc + Vector((sx * 2.15, 0.02, 0.22)), hc + Vector((sx * 2.55, -0.04, 0.31))]
        objs.append(swept(f"Owl_EarTuft_{side}", tuft, [0.036, 0.026, 0.006], 12, pal["fabric_ochre"], subsurf=1))
    objs.append(swept("Owl_Beak", [hc + Vector((0.0, 0.165, -0.01)), hc + Vector((0.0, 0.23, -0.035)), hc + Vector((0.0, 0.22, -0.090))], [0.034, 0.022, 0.004], 12, pal["brass"], subsurf=1))

    # True Draped Peaked Moss Scholar's Hood framing the owl face cleanly!
    hood_pts = [hc + Vector((0.0, -0.02, 0.02)), hc + Vector((0.0, -0.11, 0.04)), hc + Vector((0.0, -0.22, 0.02)), hc + Vector((0.0, -0.32, -0.08))]
    objs.append(swept("Owl_DrapedHood", hood_pts, [0.215, 0.205, 0.145, 0.032], 24, pal["fabric_teal"], ridges=0.06, subsurf=2))

    # Arms, Articulated Hands & Ornate Filigreed Moon-Hook Lantern Staff!
    objs.append(swept("Owl_Arm_R", [(0.28, 0.0, 1.12), (0.36, 0.08, 1.02), (0.40, 0.14, 0.96)], [0.075, 0.070, 0.064], 18, pal["fabric_ochre"], subsurf=1))
    objs.extend(make_articulated_hand("Owl_Hand_R", Vector((0.40, 0.14, 0.96)), (12.0, -10.0, 0.0), True, True, pal["owl_feather"], pal["owl_feather"], scale_f=0.92))
    objs.append(swept("Owl_Arm_L", [(-0.28, 0.0, 1.12), (-0.34, 0.07, 1.02), (-0.38, 0.12, 0.94)], [0.075, 0.070, 0.064], 18, pal["fabric_ochre"], subsurf=1))
    objs.extend(make_articulated_hand("Owl_Hand_L", Vector((-0.38, 0.12, 0.94)), (16.0, 10.0, 8.0), False, False, pal["owl_feather"], pal["owl_feather"], scale_f=0.92))

    objs.append(swept("Owl_StaffShaft", [(0.44, 0.12, 0.04), (0.42, 0.18, 0.94), (0.44, 0.24, 1.66)], [0.024, 0.028, 0.032], 16, pal["wood"], ridges=0.12, subsurf=1))
    objs.append(swept("Owl_MoonHook", [(0.44, 0.24, 1.66), (0.44, 0.30, 1.84), (0.44, 0.44, 1.88), (0.44, 0.52, 1.76)], [0.026, 0.022, 0.018, 0.010], 14, pal["brass"], subsurf=1))
    # 3D Chain Links suspending the hexagonal filigreed glass lantern
    for li, lz in enumerate([1.73, 1.69, 1.65]):
        objs.append(torus(f"Owl_Chain_{li}", (0.44, 0.52, lz), 0.016, 0.0045, rot=(math.radians(90), 0.0, math.radians(90 * (li % 2))), mat=pal["brass"]))
    lp = Vector((0.44, 0.52, 1.51))
    objs.append(swept("Owl_LanternCap", [lp + Vector((0.0, 0.0, 0.10)), lp + Vector((0.0, 0.0, 0.15)), lp + Vector((0.0, 0.0, 0.19))], [0.088, 0.045, 0.008], 12, pal["brass"], subsurf=1))
    objs.append(swept("Owl_LanternGlass", [lp + Vector((0.0, 0.0, -0.09)), lp + Vector((0.0, 0.0, 0.10))], [0.056, 0.068], 6, pal["glow_amber"], subsurf=0))
    objs.append(swept("Owl_LanternBase", [lp + Vector((0.0, 0.0, -0.12)), lp + Vector((0.0, 0.0, -0.08))], [0.052, 0.072], 12, pal["brass"], subsurf=1))
    for bi in range(6):
        ang = 2.0 * math.pi * bi / 6.0
        bx, by = math.cos(ang) * 0.068, math.sin(ang) * 0.068
        objs.append(swept(f"Owl_LanternBar_{bi}", [lp + Vector((bx * 0.85, by * 0.85, -0.09)), lp + Vector((bx, by, 0.10))], [0.008, 0.008], 6, pal["brass"], subsurf=0))

    return objs


# =============================================================================
# LINEAGE 4: HIGH-POLY PORCELAIN & BRASS CLOCKWORK ALCHEMIST (~48k tris)
# =============================================================================
def build_clockwork(pal: dict) -> list:
    objs = []

    # 1. Contoured Riveted Steel Greaves, Brass Knee Gears & Boots
    for side, sx in [("L", -0.15), ("R", 0.15)]:
        objs.append(box(f"CW_Boot_{side}", (sx, 0.05, 0.055), (0.12, 0.25, 0.10), mat=pal["steel"], bevel=0.028, smooth=True, subsurf=1))
        objs.append(swept(f"CW_Leg_{side}", [(sx, 0.0, 0.10), (sx, 0.01, 0.48), (sx, 0.0, 0.88)], [0.064, 0.078, 0.088], 20, pal["steel"], subsurf=2))
        objs.append(make_gear(f"CW_KneeGear_{side}", (sx + (0.072 if sx > 0 else -0.072), 0.02, 0.48), 0.068, 0.028, 0.022, 10, rot=(0.0, math.radians(90), 0.0), mat=pal["brass"]))

    # 2. Sculpted Contoured Brass Cuirass + 3 REAL 3D Toothed Interlocking Clockwork Gears!
    objs.append(swept("CW_BrassCuirass", [(0.0, 0.0, 0.88), (0.0, 0.0, 1.12), (0.0, 0.0, 1.35)], [0.165, 0.215, 0.175], 28, pal["brass"], subsurf=2, ellip=(1.12, 0.88)))
    objs.append(make_gear("CW_HeartGearMain", (0.0, 0.195, 1.14), 0.095, 0.042, 0.022, 12, rot=(math.radians(90), 0.0, 0.0), mat=pal["glow_amber"]))
    objs.append(make_gear("CW_HeartGearSub1", (0.105, 0.185, 1.22), 0.058, 0.022, 0.020, 8, rot=(math.radians(90), 0.0, math.radians(15)), mat=pal["steel"]))
    objs.append(make_gear("CW_HeartGearSub2", (-0.105, 0.185, 1.07), 0.054, 0.020, 0.020, 8, rot=(math.radians(90), 0.0, math.radians(-20)), mat=pal["steel"]))

    # High-Poly Pleated 48-Segment Alchemist Coat (Subsurf 2)
    bm_c = bmesh.new()
    segs = 48
    c_rings = []
    for z, rad, pl in [(0.20, 0.44, 0.024), (0.48, 0.36, 0.016), (0.72, 0.28, 0.010), (0.94, 0.21, 0.004)]:
        c_rings.append([bm_c.verts.new((math.cos(2 * math.pi * s / segs) * (rad + math.sin(2 * math.pi * s / segs * 12.0) * pl), math.sin(2 * math.pi * s / segs) * rad * 0.92 - 0.02, z)) for s in range(segs)])
    for ri in range(len(c_rings) - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm_c.faces.new((c_rings[ri][s], c_rings[ri][ns], c_rings[ri + 1][ns], c_rings[ri + 1][s]))
    objs.append(finalize("CW_AlchemistCoat", bm_c, pal["fabric_navy"], smooth=True, subsurf=2, solidify=0.018, cyl_uv=(0.20, 0.94, 2.0)))

    # Sculpted Twisted Folded Crimson Scarf + Flowing Tail + Utility Belt
    objs.append(torus("CW_CrimsonScarf", (0.0, 0.0, 1.36), 0.195, 0.064, mat=pal["fabric_crimson"]))
    objs.append(swept("CW_ScarfTail", [(0.12, -0.16, 1.34), (0.20, -0.28, 1.10), (0.26, -0.38, 0.84), (0.30, -0.44, 0.64)], [0.068, 0.066, 0.052, 0.018], 16, pal["fabric_crimson"], ridges=0.14, subsurf=2, ellip=(1.2, 0.42)))
    objs.append(torus("CW_Belt", (0.0, 0.0, 0.90), 0.235, 0.042, mat=pal["leather"]))
    objs.append(box("CW_ToolPouch", (-0.24, 0.08, 0.82), (0.12, 0.10, 0.15), mat=pal["leather"], bevel=0.024, smooth=True, subsurf=1))

    # 3. High-Poly Porcelain Mask + Wavy Astronomer Hat + Riveted Brass Goggles
    hc = Vector((0.0, 0.02, 1.50))
    objs.append(sphere("CW_PorcelainMask", hc, 0.152, scale=(0.92, 0.98, 1.12), mat=pal["porcelain"], segs=32, rings=20))
    objs.append(sphere("CW_RuneEye_L", hc + Vector((-0.056, 0.138, 0.018)), 0.025, scale=(1.1, 0.45, 0.85), mat=pal["glow_amber"]))
    objs.append(sphere("CW_RuneEye_R", hc + Vector((0.056, 0.138, 0.018)), 0.025, scale=(1.1, 0.45, 0.85), mat=pal["glow_amber"]))
    objs.append(torus("CW_HatBrim", hc + Vector((0.0, 0.0, 0.13)), 0.35, 0.066, rot=(math.radians(-6), math.radians(10), 0.0), mat=pal["fabric_navy"]))
    objs.append(swept("CW_HatCrown", [hc + Vector((0.0, 0.0, 0.14)), hc + Vector((-0.03, -0.02, 0.34)), hc + Vector((-0.14, -0.06, 0.56))], [0.168, 0.115, 0.014], 26, pal["fabric_navy"], ridges=0.06, subsurf=2))
    for side, sx in [("L", -0.065), ("R", 0.065)]:
        objs.append(torus(f"CW_GoggleRim_{side}", hc + Vector((sx, 0.175, 0.185)), 0.046, 0.015, rot=(math.radians(82), 0.0, 0.0), mat=pal["brass"]))
        objs.append(sphere(f"CW_GoggleLens_{side}", hc + Vector((sx, 0.180, 0.185)), 0.037, scale=(1.0, 0.35, 1.0), mat=pal["crystal_teal"]))

    # 4. Ball-and-Socket Shoulder Pauldrons, Elbow Gears, Mechanical Limbs & 5-Fingered Brass Hands!
    for side, sx in [("L", -1.0), ("R", 1.0)]:
        objs.append(sphere(f"CW_ShoulderBall_{side}", (0.25 * sx, 0.0, 1.28), 0.095, mat=pal["brass"]))
        objs.append(make_gear(f"CW_ElbowGear_{side}", (0.37 * sx, 0.10, 1.04), 0.056, 0.022, 0.022, 8, rot=(0.0, math.radians(90), 0.0), mat=pal["steel"]))
    objs.append(swept("CW_Arm_R", [(0.25, 0.0, 1.26), (0.37, 0.10, 1.06), (0.42, 0.25, 0.94)], [0.066, 0.062, 0.056], 20, pal["brass"], subsurf=2))
    objs.extend(make_articulated_hand("CW_Hand_R", Vector((0.42, 0.25, 0.94)), (14.0, -14.0, -6.0), True, True, pal["brass"], pal["steel"], scale_f=0.96))
    objs.append(swept("CW_Arm_L", [(-0.25, 0.0, 1.26), (-0.36, 0.08, 1.02), (-0.38, 0.18, 0.88)], [0.066, 0.062, 0.056], 20, pal["brass"], subsurf=2))
    objs.extend(make_articulated_hand("CW_Hand_L", Vector((-0.38, 0.18, 0.88)), (18.0, 14.0, 10.0), False, False, pal["brass"], pal["steel"], scale_f=0.96))

    # 5. Engraved Brass Astrolabe Halberd-Staff
    objs.append(swept("CW_StaffShaft", [(0.46, 0.18, 0.04), (0.43, 0.26, 0.96), (0.45, 0.34, 1.82)], [0.024, 0.028, 0.030], 18, pal["steel"], subsurf=1))
    atip = Vector((0.45, 0.34, 1.98))
    objs.append(torus("CW_AstroOuter", atip, 0.22, 0.019, rot=(math.radians(90), 0.0, 0.0), mat=pal["brass"]))
    objs.append(torus("CW_AstroInner", atip, 0.15, 0.015, rot=(math.radians(90), 0.0, math.radians(55)), mat=pal["brass"]))
    objs.append(sphere("CW_AstroCore", atip, 0.068, mat=pal["glow_amber"]))
    objs.append(box("CW_HalberdBlade", atip + Vector((0.18, 0.0, -0.02)), (0.15, 0.024, 0.40), rot=(0.0, math.radians(14), 0.0), mat=pal["steel"], bevel=0.010, smooth=True, subsurf=1))

    return objs


def export_glb(objs: list, out_path: Path, archetype: str = "tall") -> None:
    script_dir = str(Path(__file__).resolve().parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    from storybook_rig_and_anim import rig_and_animate_scene

    arm_obj, char_mesh_obj = rig_and_animate_scene(objs, archetype=archetype)
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    char_mesh_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    tris = sum(max(1, len(p.vertices) - 2) for p in char_mesh_obj.data.polygons)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        use_selection=True,
        export_format="GLB",
        export_yup=True,
        export_apply=False,
        export_skins=True,
        export_animations=True,
        export_nla_strips=True,
        export_vertex_color="ACTIVE",
    )
    nla_count = len(arm_obj.animation_data.nla_tracks) if arm_obj.animation_data else 0
    print(f"[storybook-lineages-hp] Exported RIGGED {out_path.name} ({archetype}, ~{tris} tris, {nla_count} NLA anims)")


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Export v4.5 High-Poly Inked-Storybook Fantasy Lineages.")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument(
        "--only",
        choices=["sporekin", "battlewitch", "owlkin", "clockwork"],
        default=None,
        help="Optional single lineage key to export (leaves other lineages untouched).",
    )
    args = parser.parse_args(argv)
    out_dir = Path(args.out_dir)

    all_lineages = [
        ("sporekin", "lineage_sporekin_v4.glb", build_sporekin, "stout"),
        ("battlewitch", "lineage_battlewitch_v4.glb", build_battlewitch, "battlewitch"),
        ("owlkin", "lineage_owlkin_v4.glb", build_owlkin, "tall"),
        ("clockwork", "lineage_clockwork_v4.glb", build_clockwork, "tall"),
    ]
    lineages = [entry for entry in all_lineages if args.only is None or entry[0] == args.only]

    for _key, fn, builder, arch in lineages:
        clear_scene()
        pal = init_palette()
        objs = builder(pal)
        export_glb(objs, out_dir / fn, archetype=arch)

    print(f"[storybook-lineages-hp] Exported {len(lineages)} high-poly lineage(s) successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
