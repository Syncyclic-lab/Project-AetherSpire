"""Headless Blender 5.2+ bpy generator for Project AetherSpire Inked-Storybook Supporting NPCs & Enemies.

Exports 5 high-poly, UV-mapped, vectorized-vertex-AO-baked .glb models into --out-dir:
  1. npc_merchant_pip_v4.glb     — Toad-Folk Peddler Merchant with reed sun-hat & overflowing potion pack
  2. npc_runesmith_korr_v4.glb   — Badger/Stonebeard Runesmith with leather apron, goggles & glowing rune-hammer
  3. enemy_briar_stalker_v4.glb  — Twisted Bark & Antler Woodland Stalker (also Boss Sylva base)
  4. enemy_cinder_sentinel_v4.glb— Clockwork Basalt & Brass Knight with 3D furnace gears & war-maul
  5. enemy_void_wraith_v4.glb    — Floating Astral Lantern Wraith with porcelain crown-mask & astrolabe rings
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
import numpy as np  # type: ignore[import-not-found]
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
        "toad_skin": make_mat("Mat_V4_MushroomSkin", (0.52, 0.66, 0.42, 1.0), 0.84),
        "toad_belly": make_mat("Mat_V4_FurCream", (0.86, 0.84, 0.70, 1.0), 0.88),
        "fabric_teal": make_mat("Mat_V4_FabricTeal", (0.98, 0.98, 0.98, 1.0), 0.88),
        "fabric_navy": make_mat("Mat_V4_FabricNavy", (0.98, 0.98, 0.98, 1.0), 0.88),
        "fabric_crimson": make_mat("Mat_V4_FabricCrimson", (0.98, 0.98, 0.98, 1.0), 0.86),
        "fabric_ochre": make_mat("Mat_V4_FabricOchre", (0.98, 0.98, 0.98, 1.0), 0.88),
        "fur_cream": make_mat("Mat_V4_FurCream", (0.96, 0.94, 0.88, 1.0), 0.92),
        "steel": make_mat("Mat_V4_Steel", (0.94, 0.96, 1.0, 1.0), 0.36),
        "basalt": make_mat("Mat_V4_Basalt", (0.34, 0.31, 0.38, 1.0), 0.82),
        "brass": make_mat("Mat_V4_Brass", (0.78, 0.60, 0.30, 1.0), 0.34),
        "leather": make_mat("Mat_V4_Leather", (0.96, 0.94, 0.92, 1.0), 0.78),
        "linen": make_mat("Mat_V4_Linen", (0.96, 0.94, 0.90, 1.0), 0.88),
        "wood": make_mat("Mat_V4_Wood", (0.36, 0.24, 0.14, 1.0), 0.86),
        "bark_dark": make_mat("Mat_V4_BarkDark", (0.28, 0.21, 0.16, 1.0), 0.90),
        "moss_leaf": make_mat("Mat_V4_MushroomCap", (0.86, 0.94, 0.78, 1.0), 0.88),
        "straw": make_mat("Mat_V4_Straw", (0.80, 0.72, 0.48, 1.0), 0.90),
        "skin_warm": make_mat("Mat_V4_SkinWarm", (0.86, 0.68, 0.54, 1.0), 0.82),
        "porcelain": make_mat("Mat_V4_Porcelain", (0.92, 0.88, 0.82, 1.0), 0.42),
        "ink_dark": make_mat("Mat_V4_InkDark", (0.12, 0.09, 0.09, 1.0), 0.65),
        "crystal_teal": make_mat("Mat_V4_CrystalTeal", (0.34, 0.78, 0.74, 1.0), 0.25),
        "glow_amber": make_mat("Mat_V4_GlowAmber", (1.0, 0.72, 0.26, 1.0), 0.2, emission=(1.0, 0.68, 0.22, 1.0), emission_strength=2.2),
        "glow_teal": make_mat("Mat_V4_GlowTeal", (0.34, 0.88, 0.80, 1.0), 0.2, emission=(0.30, 0.86, 0.78, 1.0), emission_strength=2.1),
        "glow_purple": make_mat("Mat_V4_GlowPurple", (0.76, 0.36, 0.96, 1.0), 0.2, emission=(0.74, 0.34, 0.96, 1.0), emission_strength=2.2),
    }


def assign_box_uvs(bm: bmesh.types.BMesh, scale: float = 1.0) -> None:
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            u, v = (co.x * scale, co.y * scale) if (az >= ax and az >= ay) else ((co.y * scale, co.z * scale) if ax >= ay else (co.x * scale, co.z * scale))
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
    v_ao = np.clip(floor_ao + 0.36 * np.clip(nz * 0.5 + 0.5, 0.0, 1.0) + 0.22 * ((zs - z_min) / span), floor_ao, 1.0)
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


def finalize(name: str, bm: bmesh.types.BMesh, mat, smooth: bool = True, subsurf: int = 1, solidify: float = 0.0, cyl_uv: tuple[float, float, float] | None = None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if cyl_uv is not None:
        assign_cyl_uvs(bm, cyl_uv[0], cyl_uv[1], cyl_uv[2])
    else:
        assign_box_uvs(bm, 1.2)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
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


def swept(name: str, points: list, radii: list[float], segs: int, mat, ridges: float = 0.0, ridge_freq: int = 6, cap: bool = True, subsurf: int = 1, ellip: tuple[float, float] = (1.0, 1.0)):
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
            ring.append(bm.verts.new(pts[i] + (nm * math.cos(ang) * ellip[0] + bn * math.sin(ang) * ellip[1]) * (r * rm)))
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


def box(name: str, loc, size, rot=(0.0, 0.0, 0.0), mat=None, bevel: float = 0.018, smooth: bool = True, subsurf: int = 1):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0.0:
        m = obj.modifiers.new("Bevel", "BEVEL")
        m.width = bevel
        m.segments = 2
        bpy.ops.object.modifier_apply(modifier=m.name)
    if subsurf > 0:
        sm = obj.modifiers.new("Subsurf", "SUBSURF")
        sm.levels = subsurf
        sm.render_levels = subsurf
        bpy.ops.object.modifier_apply(modifier=sm.name)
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


def sphere(name: str, loc, radius: float, scale=(1.0, 1.0, 1.0), rot=(0.0, 0.0, 0.0), mat=None, segs: int = 26, rings: int = 16):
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


def torus(name: str, loc, major_r: float, minor_r: float, rot=(0.0, 0.0, 0.0), mat=None, m_segs: int = 32, n_segs: int = 14):
    bpy.ops.mesh.primitive_torus_add(major_segments=m_segs, minor_segments=n_segs, major_radius=major_r, minor_radius=minor_r, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat is not None:
        obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    bake_vertex_ao(obj)
    return obj


def make_gear(name: str, loc, outer_r: float, inner_r: float, thickness: float, teeth: int, rot=(0.0, 0.0, 0.0), mat=None):
    bm = bmesh.new()
    segs = teeth * 4
    ht = thickness * 0.5
    fo, bo, fi, bi = [], [], [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        ro = outer_r if (i % 4) in (1, 2) else (outer_r * 0.80)
        cx, cy = math.cos(ang), math.sin(ang)
        fo.append(bm.verts.new((cx * ro, cy * ro, ht)))
        bo.append(bm.verts.new((cx * ro, cy * ro, -ht)))
        fi.append(bm.verts.new((cx * inner_r, cy * inner_r, ht)))
        bi.append(bm.verts.new((cx * inner_r, cy * inner_r, -ht)))
    for i in range(segs):
        ni = (i + 1) % segs
        bm.faces.new((fi[i], fo[i], fo[ni], fi[ni]))
        bm.faces.new((bi[ni], bo[ni], bo[i], bi[i]))
        bm.faces.new((fo[i], bo[i], bo[ni], fo[ni]))
        bm.faces.new((bi[i], fi[i], fi[ni], bi[ni]))
    obj = finalize(name, bm, mat, smooth=False, subsurf=0)
    obj.location = loc
    obj.rotation_euler = rot
    return obj


# -----------------------------------------------------------------------------
# 1. TOAD-FOLK PEDDLER MERCHANT (Merchant Pip / Tessa)
# -----------------------------------------------------------------------------
def build_merchant_pip(pal: dict) -> list:
    objs = []
    # Stout webbed amphibian boots & legs
    for side, sx in [("L", -0.17), ("R", 0.17)]:
        objs.append(box(f"Pip_Boot_{side}", (sx, 0.06, 0.06), (0.16, 0.26, 0.11), mat=pal["leather"], bevel=0.032))
        objs.append(swept(f"Pip_Leg_{side}", [(sx, 0.0, 0.10), (sx, 0.0, 0.36)], [0.095, 0.115], 18, pal["toad_skin"], subsurf=1))

    # Portly toad torso + cream belly + patched teal peddler waistcoat
    objs.append(sphere("Pip_Belly", (0.0, 0.06, 0.64), 0.36, scale=(1.05, 0.96, 1.08), mat=pal["toad_belly"]))
    objs.append(swept("Pip_Waistcoat", [(0.0, -0.02, 0.36), (0.0, -0.02, 0.66), (0.0, 0.0, 0.96)], [0.38, 0.40, 0.28], 28, pal["fabric_teal"], subsurf=2))
    objs.append(torus("Pip_Belt", (0.0, 0.0, 0.56), 0.39, 0.045, mat=pal["leather"]))
    objs.append(box("Pip_BeltBuckle", (0.0, 0.41, 0.56), (0.11, 0.04, 0.09), mat=pal["brass"], bevel=0.012, subsurf=0))

    # Broad smiling toad head with bulging golden eyes + wide woven reed sun-hat!
    hc = Vector((0.0, 0.04, 1.08))
    objs.append(sphere("Pip_Head", hc, 0.25, scale=(1.18, 1.02, 0.78), mat=pal["toad_skin"], segs=28, rings=18))
    for side, sx in [("L", -0.13), ("R", 0.13)]:
        objs.append(sphere(f"Pip_EyeBulge_{side}", hc + Vector((sx, 0.14, 0.13)), 0.072, mat=pal["toad_skin"]))
        objs.append(sphere(f"Pip_EyeGold_{side}", hc + Vector((sx, 0.19, 0.14)), 0.044, mat=pal["glow_amber"]))
        objs.append(sphere(f"Pip_Pupil_{side}", hc + Vector((sx, 0.22, 0.14)), 0.020, mat=pal["ink_dark"]))
    # Wide Woven Reed Peddler Hat
    objs.append(swept("Pip_HatCone", [hc + Vector((0.0, 0.0, 0.18)), hc + Vector((0.0, 0.0, 0.32)), hc + Vector((0.0, 0.0, 0.48))], [0.64, 0.36, 0.04], 36, pal["straw"], ridges=0.06, subsurf=2))
    objs.append(torus("Pip_HatBand", hc + Vector((0.0, 0.0, 0.28)), 0.32, 0.030, mat=pal["fabric_crimson"]))

    # Arms + Merchant Cane
    for side, sx in [("L", -1.0), ("R", 1.0)]:
        objs.append(swept(f"Pip_Arm_{side}", [(0.34 * sx, 0.0, 0.86), (0.44 * sx, 0.10, 0.68), (0.42 * sx, 0.20, 0.54)], [0.095, 0.082, 0.070], 18, pal["toad_skin"], subsurf=1))

    # Overflowing Wicker Peddler Backpack strapped with corked potion bottles, rolled rug & lantern!
    bp = Vector((0.0, -0.44, 0.78))
    objs.append(box("Pip_Backpack", bp, (0.58, 0.36, 0.64), mat=pal["straw"], bevel=0.06, subsurf=1))
    objs.append(swept("Pip_RolledRug", [bp + Vector((-0.34, 0.0, 0.36)), bp + Vector((0.34, 0.0, 0.36))], [0.11, 0.11], 18, pal["fabric_crimson"], subsurf=1))
    for pi, (px, pz, pm) in enumerate([(-0.22, 0.20, pal["glow_teal"]), (0.0, 0.24, pal["glow_amber"]), (0.22, 0.18, pal["glow_purple"])]):
        objs.append(sphere(f"Pip_PackPotion_{pi}", bp + Vector((px, -0.18, pz)), 0.072, mat=pm))
    objs.append(box("Pip_PackLantern", bp + Vector((0.34, -0.10, -0.05)), (0.14, 0.14, 0.22), mat=pal["glow_amber"], bevel=0.02, subsurf=0))
    return objs


# -----------------------------------------------------------------------------
# 2. STONEBEARD RUNESMITH ARTISAN (Forgesmith Korr / Artificer Cog)
# -----------------------------------------------------------------------------
def build_runesmith_korr(pal: dict) -> list:
    objs = []
    for side, sx in [("L", -0.18), ("R", 0.18)]:
        objs.append(box(f"Korr_Boot_{side}", (sx, 0.05, 0.065), (0.16, 0.28, 0.12), mat=pal["steel"], bevel=0.03))
        objs.append(swept(f"Korr_Leg_{side}", [(sx, 0.0, 0.12), (sx, 0.0, 0.58)], [0.095, 0.125], 20, pal["leather"], subsurf=1))

    # Burly Blacksmith Torso + Heavy Stitched Leather Smithing Apron
    objs.append(swept("Korr_Torso", [(0.0, 0.0, 0.52), (0.0, 0.0, 0.96), (0.0, 0.0, 1.32)], [0.30, 0.36, 0.32], 26, pal["steel"], subsurf=2, ellip=(1.15, 0.90)))
    objs.append(box("Korr_LeatherApron", (0.0, 0.24, 0.72), (0.48, 0.10, 0.88), mat=pal["leather"], bevel=0.03, subsurf=1))
    objs.append(torus("Korr_Belt", (0.0, 0.0, 0.68), 0.36, 0.048, mat=pal["leather"]))
    objs.append(box("Korr_BeltPlate", (0.0, 0.36, 0.68), (0.16, 0.05, 0.12), mat=pal["brass"], bevel=0.015, subsurf=0))

    # Sculpted Head, Thick Braided Beard & Brass Forge Goggles!
    hc = Vector((0.0, 0.04, 1.48))
    objs.append(sphere("Korr_Head", hc, 0.19, scale=(1.02, 1.0, 1.04), mat=pal["skin_warm"]))
    for bi, bx in enumerate([-0.10, -0.04, 0.04, 0.10]):
        objs.append(swept(f"Korr_BeardBraid_{bi}", [hc + Vector((bx, 0.15, -0.06)), hc + Vector((bx * 1.1, 0.17, -0.26)), hc + Vector((bx * 0.9, 0.14, -0.44))], [0.046, 0.038, 0.016], 12, pal["fur_cream"], ridges=0.14, subsurf=1))
    for side, sx in [("L", -0.075), ("R", 0.075)]:
        objs.append(torus(f"Korr_Goggle_{side}", hc + Vector((sx, 0.165, 0.10)), 0.052, 0.015, rot=(math.radians(82), 0.0, 0.0), mat=pal["brass"]))
        objs.append(sphere(f"Korr_Lens_{side}", hc + Vector((sx, 0.172, 0.10)), 0.040, scale=(1.0, 0.35, 1.0), mat=pal["glow_amber"]))

    # Muscular Forge Arms + Glowing Ember Rune-Hammer!
    objs.append(swept("Korr_Arm_R", [(0.36, 0.0, 1.24), (0.48, 0.10, 1.02), (0.46, 0.24, 0.88)], [0.115, 0.105, 0.095], 20, pal["skin_warm"], subsurf=2))
    objs.append(swept("Korr_Arm_L", [(-0.36, 0.0, 1.24), (-0.46, 0.08, 1.00), (-0.44, 0.18, 0.84)], [0.115, 0.105, 0.095], 20, pal["skin_warm"], subsurf=2))
    objs.append(swept("Korr_HammerShaft", [(0.46, 0.24, 0.42), (0.46, 0.24, 1.38)], [0.028, 0.034], 14, pal["wood"], subsurf=1))
    objs.append(box("Korr_HammerHead", (0.46, 0.24, 1.44), (0.24, 0.46, 0.24), mat=pal["steel"], bevel=0.03, subsurf=1))
    objs.append(box("Korr_HammerRune", (0.46, 0.24, 1.44), (0.26, 0.16, 0.14), mat=pal["glow_amber"], bevel=0.01, subsurf=0))
    return objs


# -----------------------------------------------------------------------------
# 3. BRIAR STALKER / SYLVA WOODLAND GUARDIAN ENEMY
# -----------------------------------------------------------------------------
def build_briar_stalker(pal: dict) -> list:
    objs = []
    # Twisted root legs
    for side, sx in [("L", -0.22), ("R", 0.22)]:
        objs.append(swept(f"Briar_Leg_{side}", [(sx * 1.1, 0.04, 0.02), (sx, -0.04, 0.44), (sx * 0.7, 0.0, 0.86)], [0.11, 0.095, 0.115], 18, pal["bark_dark"], ridges=0.18, subsurf=2))

    # Twisted Bark Torso + Glowing Spore Heart + Layered Moss-Leaf Cloak
    objs.append(swept("Briar_Torso", [(0.0, 0.0, 0.78), (0.0, 0.04, 1.22), (0.0, 0.0, 1.62)], [0.22, 0.34, 0.24], 24, pal["bark_dark"], ridges=0.16, subsurf=2))
    objs.append(sphere("Briar_SporeHeart", (0.0, 0.28, 1.24), 0.14, mat=pal["glow_teal"]))
    for li in range(14):
        ang = 2.0 * math.pi * li / 14.0
        p0 = Vector((math.cos(ang) * 0.24, math.sin(ang) * 0.22, 1.56))
        p1 = Vector((math.cos(ang) * 0.44, math.sin(ang) * 0.40, 1.24))
        p2 = Vector((math.cos(ang) * 0.52, math.sin(ang) * 0.48, 0.96))
        objs.append(swept(f"Briar_LeafMantle_{li:02d}", [p0, p1, p2], [0.08, 0.11, 0.02], 10, pal["moss_leaf"], subsurf=1, ellip=(1.0, 0.25)))

    # Hollow Bark Mask Head + Glowing Eyes + Branching Horned Antler Crown!
    hc = Vector((0.0, 0.06, 1.78))
    objs.append(sphere("Briar_Head", hc, 0.20, scale=(0.90, 1.08, 1.18), mat=pal["bark_dark"]))
    objs.append(sphere("Briar_Eye_L", hc + Vector((-0.075, 0.18, 0.03)), 0.034, mat=pal["glow_amber"]))
    objs.append(sphere("Briar_Eye_R", hc + Vector((0.075, 0.18, 0.03)), 0.034, mat=pal["glow_amber"]))
    for side, sx in [("L", -1.0), ("R", 1.0)]:
        ant1 = [hc + Vector((0.12 * sx, 0.0, 0.14)), hc + Vector((0.32 * sx, -0.04, 0.38)), hc + Vector((0.46 * sx, 0.04, 0.64))]
        ant2 = [hc + Vector((0.28 * sx, -0.02, 0.34)), hc + Vector((0.18 * sx, 0.12, 0.56))]
        objs.append(swept(f"Briar_AntlerMain_{side}", ant1, [0.052, 0.036, 0.010], 12, pal["wood"], ridges=0.14, subsurf=1))
        objs.append(swept(f"Briar_AntlerFork_{side}", ant2, [0.032, 0.008], 10, pal["wood"], subsurf=1))

    # Long Twisted Clawed Vine Arms
    for side, sx in [("L", -1.0), ("R", 1.0)]:
        objs.append(swept(f"Briar_Arm_{side}", [(0.34 * sx, 0.0, 1.50), (0.58 * sx, 0.14, 1.16), (0.64 * sx, 0.36, 0.80)], [0.10, 0.088, 0.072], 16, pal["bark_dark"], ridges=0.18, subsurf=2))
        for ci, coff in enumerate([-0.05, 0.0, 0.05]):
            objs.append(swept(f"Briar_Claw_{side}_{ci}", [(0.64 * sx + coff, 0.36, 0.78), (0.66 * sx + coff * 1.4, 0.50, 0.62)], [0.022, 0.005], 8, pal["wood"], subsurf=1))
    return objs


# -----------------------------------------------------------------------------
# 4. CLOCKWORK CINDER SENTINEL / CHRONOS & IGNIS-IX BOSS BASE
# -----------------------------------------------------------------------------
def build_cinder_sentinel(pal: dict) -> list:
    objs = []
    # Heavy Basalt & Brass Armored Legs
    for side, sx in [("L", -0.28), ("R", 0.28)]:
        objs.append(box(f"Cinder_Boot_{side}", (sx, 0.08, 0.10), (0.24, 0.38, 0.18), mat=pal["basalt"], bevel=0.03))
        objs.append(swept(f"Cinder_Leg_{side}", [(sx, 0.0, 0.16), (sx, 0.02, 0.58), (sx, 0.0, 0.96)], [0.13, 0.16, 0.17], 20, pal["steel"], subsurf=1))
        objs.append(make_gear(f"Cinder_KneeGear_{side}", (sx + (0.16 if sx > 0 else -0.16), 0.04, 0.56), 0.11, 0.045, 0.035, 10, rot=(0.0, math.radians(90), 0.0), mat=pal["brass"]))

    # Massive Basalt Furnace Torso + 3D Interlocking Furnace Gears + Glowing Ember Core!
    objs.append(box("Cinder_Torso", (0.0, 0.0, 1.44), (0.94, 0.68, 0.94), mat=pal["basalt"], bevel=0.08, subsurf=1))
    objs.append(sphere("Cinder_FurnaceCore", (0.0, 0.30, 1.44), 0.24, mat=pal["glow_amber"]))
    objs.append(make_gear("Cinder_ChestGear1", (0.0, 0.36, 1.44), 0.26, 0.12, 0.036, 14, rot=(math.radians(90), 0.0, 0.0), mat=pal["brass"]))
    objs.append(make_gear("Cinder_ChestGear2", (0.28, 0.35, 1.62), 0.14, 0.05, 0.032, 10, rot=(math.radians(90), 0.0, math.radians(18)), mat=pal["steel"]))

    # Armored Furnace Helm + Glowing Visor Slit + Spiked Pauldrons
    objs.append(box("Cinder_Head", (0.0, 0.04, 2.10), (0.44, 0.44, 0.44), mat=pal["steel"], bevel=0.05, subsurf=1))
    objs.append(box("Cinder_Visor", (0.0, 0.26, 2.12), (0.30, 0.06, 0.08), mat=pal["glow_amber"], bevel=0.01, subsurf=0))
    for side, sx in [("L", -0.68), ("R", 0.68)]:
        objs.append(sphere(f"Cinder_Pauldron_{side}", (sx, 0.0, 1.76), 0.32, scale=(1.15, 1.05, 0.85), mat=pal["brass"]))
        objs.append(swept(f"Cinder_Arm_{side}", [(sx, 0.0, 1.64), (sx * 1.18, 0.14, 1.24), (sx * 1.15, 0.32, 0.92)], [0.14, 0.13, 0.15], 20, pal["basalt"], subsurf=1))

    # Heavy Runic War-Maul held in Right Gauntlet!
    objs.append(swept("Cinder_MaulShaft", [(0.78, 0.32, 0.12), (0.78, 0.32, 1.96)], [0.042, 0.048], 16, pal["steel"], subsurf=1))
    objs.append(box("Cinder_MaulHead", (0.78, 0.32, 2.04), (0.36, 0.68, 0.38), mat=pal["basalt"], bevel=0.04, subsurf=1))
    objs.append(box("Cinder_MaulGlow", (0.78, 0.32, 2.04), (0.39, 0.24, 0.22), mat=pal["glow_amber"], bevel=0.015, subsurf=0))
    return objs


# -----------------------------------------------------------------------------
# 5. ASTRAL VOID WRAITH / FINAL BOSS MALAKOR BASE
# -----------------------------------------------------------------------------
def build_void_wraith(pal: dict) -> list:
    objs = []
    # Floating Tattered Indigo-and-Crimson Shroud (48-seg fluted robe hovering above ground!)
    bm_sh = bmesh.new()
    segs = 48
    sh_rings = []
    for z, rad, pl in [(0.22, 0.56, 0.065), (0.68, 0.42, 0.040), (1.18, 0.30, 0.020), (1.62, 0.24, 0.008)]:
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            r = rad + math.sin(ang * 9.0) * pl
            z_tat = z + (0.14 * math.sin(ang * 7.0) if z < 0.3 else 0.0)
            ring.append(bm_sh.verts.new((math.cos(ang) * r, math.sin(ang) * r * 0.92, z_tat)))
        sh_rings.append(ring)
    for ri in range(len(sh_rings) - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm_sh.faces.new((sh_rings[ri][s], sh_rings[ri][ns], sh_rings[ri + 1][ns], sh_rings[ri + 1][s]))
    objs.append(finalize("Wraith_Shroud", bm_sh, pal["fabric_navy"], smooth=True, subsurf=2, solidify=0.02, cyl_uv=(0.12, 1.62, 2.0)))
    objs.append(torus("Wraith_CrimsonMantle", (0.0, 0.0, 1.56), 0.34, 0.078, mat=pal["fabric_crimson"]))

    # Cracked Porcelain Horned Crown-Mask + Glowing Astral Eyes!
    hc = Vector((0.0, 0.04, 1.84))
    objs.append(sphere("Wraith_PorcelainMask", hc, 0.19, scale=(0.88, 0.96, 1.24), mat=pal["porcelain"]))
    objs.append(sphere("Wraith_Eye_L", hc + Vector((-0.068, 0.16, 0.03)), 0.030, mat=pal["glow_purple"]))
    objs.append(sphere("Wraith_Eye_R", hc + Vector((0.068, 0.16, 0.03)), 0.030, mat=pal["glow_purple"]))
    for side, sx in [("L", -1.0), ("R", 1.0)]:
        horn = [hc + Vector((0.10 * sx, 0.0, 0.16)), hc + Vector((0.22 * sx, -0.04, 0.36)), hc + Vector((0.16 * sx, 0.02, 0.56))]
        objs.append(swept(f"Wraith_CrownHorn_{side}", horn, [0.042, 0.028, 0.006], 12, pal["brass"], subsurf=1))

    # Twin Orbiting Engraved Golden Astrolabe Rings behind Back
    objs.append(torus("Wraith_AstroOuter", (0.0, -0.36, 1.66), 0.78, 0.026, rot=(math.radians(90), 0.0, 0.0), mat=pal["brass"]))
    objs.append(torus("Wraith_AstroInner", (0.0, -0.36, 1.66), 0.58, 0.018, rot=(math.radians(78), math.radians(22), 0.0), mat=pal["glow_purple"]))

    # Spectral Sleeved Arms & Fractured Starlight Sceptre
    for side, sx in [("L", -1.0), ("R", 1.0)]:
        objs.append(swept(f"Wraith_Arm_{side}", [(0.30 * sx, 0.0, 1.52), (0.48 * sx, 0.16, 1.28), (0.52 * sx, 0.34, 1.12)], [0.085, 0.11, 0.14], 18, pal["fabric_navy"], subsurf=1))
    objs.append(swept("Wraith_SceptreShaft", [(0.54, 0.34, 0.24), (0.54, 0.34, 2.02)], [0.024, 0.032], 14, pal["brass"], subsurf=1))
    objs.append(sphere("Wraith_SceptreOrb", (0.54, 0.34, 2.16), 0.13, mat=pal["glow_purple"]))
    objs.append(torus("Wraith_SceptreRing", (0.54, 0.34, 2.16), 0.22, 0.016, rot=(math.radians(72), math.radians(20), 0.0), mat=pal["brass"]))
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
    print(f"[storybook-cast] Exported RIGGED {out_path.name} ({archetype}, ~{tris} tris, 8 NLA anims)")


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Export v4 Inked-Storybook Supporting NPCs & Enemies.")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)
    out_dir = Path(args.out_dir)

    cast = [
        ("npc_merchant_pip_v4.glb", build_merchant_pip, "stout"),
        ("npc_runesmith_korr_v4.glb", build_runesmith_korr, "stout"),
        ("enemy_briar_stalker_v4.glb", build_briar_stalker, "tall"),
        ("enemy_cinder_sentinel_v4.glb", build_cinder_sentinel, "tall"),
        ("enemy_void_wraith_v4.glb", build_void_wraith, "floating"),
    ]
    for fn, builder, arch in cast:
        clear_scene()
        pal = init_palette()
        objs = builder(pal)
        export_glb(objs, out_dir / fn, archetype=arch)

    print(f"[storybook-cast] All {len(cast)} supporting NPC & enemy models exported successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
