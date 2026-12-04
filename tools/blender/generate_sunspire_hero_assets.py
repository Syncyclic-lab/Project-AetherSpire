"""Headless Blender 5.2+ bpy generator for Project AetherSpire Sunspire Academy Hero Assets.

All models are built in standard Blender coordinates (+Z up, z=0 at base, +Y forward),
UV-mapped, vectorized-vertex-AO-baked via numpy, and exported with export_yup=True
and export_vertex_color="ACTIVE" for Godot 4.7.2.

Exports 5 bespoke hero .glb assets into --out-dir:
  1. sunspire_grand_tower.glb     — Crooked Wizard101/Ghibli academy spire (~16.5m tall)
  2. sunspire_conduit_fountain.glb— Octagonal carved stone arcane plaza basin (~4.6m wide)
  3. sunspire_banner_post.glb     — Wrought-iron academy banner standard (~4.3m tall)
  4. sunspire_grass_clump.glb     — Merged 9-blade curved painterly grass clump (MultiMesh)
  5. sunspire_flower_tuft.glb     — Merged leafy stems + 5 clustered blossoms (MultiMesh)
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
import numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(
    name: str,
    rgba: tuple[float, float, float, float],
    roughness: float = 0.86,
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
    """Materials aligned with StorybookStyleLibrary Mat_V4_* naming conventions."""
    return {
        "stone": make_mat("Mat_V4_Stone", (0.92, 0.88, 0.80, 1.0), 0.86),
        "basalt_trim": make_mat("Mat_V4_BasaltTrim", (0.70, 0.68, 0.76, 1.0), 0.86),
        "plaster": make_mat("Mat_V4_Plaster", (0.94, 0.90, 0.80, 1.0), 0.88),
        "wood": make_mat("Mat_V4_Wood", (0.72, 0.65, 0.58, 1.0), 0.88),
        "roof_shingles": make_mat("Mat_V4_RoofShingles", (0.46, 0.50, 0.64, 1.0), 0.76),
        "brass": make_mat("Mat_V4_Brass", (0.86, 0.64, 0.28, 1.0), 0.34, metallic=0.72),
        "steel": make_mat("Mat_V4_Steel", (0.36, 0.38, 0.44, 1.0), 0.40, metallic=0.65),
        "fabric_navy": make_mat("Mat_V4_FabricNavy", (0.98, 0.98, 0.98, 1.0), 0.88),
        "foliage_bright": make_mat("Mat_V4_FoliageBright", (0.90, 0.99, 0.68, 1.0), 0.88),
        "petal_cream": make_mat("Mat_V4_FurCream", (1.0, 0.96, 0.78, 1.0), 0.82),
        "glow_amber": make_mat(
            "Mat_V4_GlowAmber",
            (1.0, 0.76, 0.28, 1.0),
            0.22,
            emission=(1.0, 0.72, 0.24, 1.0),
            emission_strength=1.45,
        ),
        "glow_teal": make_mat(
            "Mat_V4_GlowTeal",
            (0.24, 0.86, 0.82, 1.0),
            0.20,
            emission=(0.20, 0.82, 0.80, 1.0),
            emission_strength=1.35,
        ),
    }


def assign_box_uvs(bm: bmesh.types.BMesh, scale: float = 0.5) -> None:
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


def assign_cyl_uvs(bm: bmesh.types.BMesh, z_min: float, z_max: float, u_rep: float = 3.0) -> None:
    uv_layer = bm.loops.layers.uv.verify()
    span = max(0.001, z_max - z_min)
    for face in bm.faces:
        for loop in face.loops:
            co = loop.vert.co
            ang = math.atan2(co.y, co.x)
            u = ((ang / (2.0 * math.pi)) + 0.5) * u_rep
            v = max(0.0, min(1.0, (co.z - z_min) / span))
            loop[uv_layer].uv = (u, v)


def ensure_obj_box_uvs(obj, scale: float = 0.5) -> None:
    if obj.type != "MESH" or len(obj.data.polygons) == 0:
        return
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if not bm.loops.layers.uv:
        assign_box_uvs(bm, scale=scale)
        bm.to_mesh(obj.data)
    bm.free()


def bake_vertex_ao(obj, floor_ao: float = 0.44) -> None:
    """Vectorized numpy vertex AO baked into active BYTE_COLOR CORNER attribute."""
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
    v_ao = np.clip(
        floor_ao
        + 0.34 * np.clip(nz * 0.5 + 0.5, 0.0, 1.0)
        + 0.24 * ((zs - z_min) / span),
        floor_ao,
        1.0,
    )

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
    mesh.color_attributes.active_color = attr


def finalize_obj(obj, mat=None, smooth: bool = True, uv_scale: float = 0.5, floor_ao: float = 0.44):
    if mat is not None and len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    ensure_obj_box_uvs(obj, scale=uv_scale)
    bake_vertex_ao(obj, floor_ao=floor_ao)
    return obj


def link_bm(name: str, bm: bmesh.types.BMesh, mat, smooth: bool = True, floor_ao: float = 0.44):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if not bm.loops.layers.uv:
        assign_box_uvs(bm, scale=0.5)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return finalize_obj(obj, mat=mat, smooth=smooth, floor_ao=floor_ao)


def make_box(
    name: str,
    loc: tuple[float, float, float],
    size: tuple[float, float, float],
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat=None,
    bevel: float = 0.03,
    smooth: bool = False,
    floor_ao: float = 0.44,
):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0.0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return finalize_obj(obj, mat=mat, smooth=smooth, floor_ao=floor_ao)


def make_prism(
    name: str,
    loc: tuple[float, float, float],
    r_bot: float,
    r_top: float,
    depth: float,
    verts: int = 8,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat=None,
    bevel: float = 0.025,
    smooth: bool = False,
    floor_ao: float = 0.44,
):
    bpy.ops.mesh.primitive_cone_add(
        vertices=verts,
        radius1=r_bot,
        radius2=r_top,
        depth=depth,
        location=loc,
        rotation=rot,
    )
    obj = bpy.context.active_object
    obj.name = name
    if bevel > 0.0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return finalize_obj(obj, mat=mat, smooth=smooth, floor_ao=floor_ao)


def make_torus(
    name: str,
    loc: tuple[float, float, float],
    major_r: float,
    minor_r: float,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat=None,
    major_segs: int = 24,
    minor_segs: int = 10,
):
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
    return finalize_obj(obj, mat=mat, smooth=True)


def make_swept_tube(
    name: str,
    points: list[tuple[float, float, float]],
    radii: list[float],
    segs: int,
    mat,
    ridges: float = 0.0,
    ridge_freq: float = 6.0,
    u_rep: float = 3.0,
    smooth: bool = True,
    subsurf: int = 0,
    floor_ao: float = 0.44,
):
    bm = bmesh.new()
    pts = [Vector(p) for p in points]
    n = len(pts)
    rings = []
    prev_up = Vector((1.0, 0.0, 0.0))
    for i in range(n):
        if i == 0:
            t_vec = pts[1] - pts[0]
        elif i == n - 1:
            t_vec = pts[-1] - pts[-2]
        else:
            t_vec = pts[i + 1] - pts[i - 1]
        t_vec = t_vec.normalized() if t_vec.length > 1e-5 else Vector((0.0, 0.0, 1.0))
        ref = prev_up if abs(t_vec.dot(prev_up)) < 0.92 else Vector((0.0, 1.0, 0.0))
        bn = t_vec.cross(ref).normalized()
        nm = bn.cross(t_vec).normalized()
        prev_up = nm
        r = max(0.004, radii[i])
        tf = i / max(1, n - 1)
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            mod_r = r * (1.0 + ridges * math.sin(ang * ridge_freq + tf * 8.0))
            pos = pts[i] + (nm * math.cos(ang) + bn * math.sin(ang)) * mod_r
            ring.append(bm.verts.new(pos))
        rings.append(ring)

    uv_layer = bm.loops.layers.uv.verify()
    for i in range(n - 1):
        v0 = i / max(1, n - 1)
        v1 = (i + 1) / max(1, n - 1)
        for s in range(segs):
            ns = (s + 1) % segs
            u0 = (s / segs) * u_rep
            u1 = ((s + 1) / segs) * u_rep
            f = bm.faces.new((rings[i][s], rings[i][ns], rings[i + 1][ns], rings[i + 1][s]))
            uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            for lp, uv in zip(f.loops, uvs):
                lp[uv_layer].uv = uv

    f_bot = bm.faces.new(tuple(reversed(rings[0])))
    f_top = bm.faces.new(tuple(rings[-1]))
    for f in (f_bot, f_top):
        for lp in f.loops:
            lp[uv_layer].uv = (0.5, 0.5)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if subsurf > 0:
        bpy.context.view_layer.objects.active = obj
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return finalize_obj(obj, mat=mat, smooth=smooth, floor_ao=floor_ao)


def make_sculpted_blob(
    name: str,
    loc: tuple[float, float, float],
    radius: float,
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
    wobble: float = 0.16,
    mat=None,
    subsurf: int = 1,
):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=radius)
    for v in bm.verts:
        d = 1.0 + wobble * math.sin(v.co.x * 3.7 + v.co.y * 2.9 + v.co.z * 3.3)
        v.co = Vector((v.co.x * scale[0] * d, v.co.y * scale[1] * d, v.co.z * scale[2] * d)) + Vector(loc)
    assign_box_uvs(bm, scale=0.8)
    obj = link_bm(name, bm, mat=mat, smooth=True)
    if subsurf > 0:
        bpy.context.view_layer.objects.active = obj
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bake_vertex_ao(obj)
    return obj


def make_crystal_obelisk(
    name: str,
    loc: tuple[float, float, float],
    radius: float,
    height: float,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat=None,
):
    bm = bmesh.new()
    sides = 6
    top = bm.verts.new((0.0, 0.0, height * 0.56))
    bot = bm.verts.new((0.0, 0.0, -height * 0.44))
    upper_ring = []
    lower_ring = []
    for i in range(sides):
        ang = (2.0 * math.pi * i) / sides
        r = radius * (1.0 if i % 2 == 0 else 0.88)
        upper_ring.append(bm.verts.new((math.cos(ang) * r * 0.82, math.sin(ang) * r * 0.82, height * 0.22)))
        lower_ring.append(bm.verts.new((math.cos(ang) * r, math.sin(ang) * r, -height * 0.14)))
    for i in range(sides):
        ni = (i + 1) % sides
        bm.faces.new((top, upper_ring[i], upper_ring[ni]))
        bm.faces.new((upper_ring[i], lower_ring[i], lower_ring[ni], upper_ring[ni]))
        bm.faces.new((bot, lower_ring[ni], lower_ring[i]))
    assign_box_uvs(bm, scale=1.2)
    obj = link_bm(name, bm, mat=mat, smooth=False, floor_ao=0.72)
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def _build_stained_glass_window(
    prefix: str,
    center_xy: tuple[float, float],
    z_base: float,
    yaw: float,
    width: float,
    height: float,
    pal: dict[str, object],
    amber_primary: bool = True,
) -> list:
    """Build an arched Gothic stained-glass window with stone/timber surround, glowing panes & mullions."""
    objs = []
    rot_m = Matrix.Rotation(yaw, 3, "Z")
    c_vec = Vector((center_xy[0], center_xy[1], z_base))

    def place(name: str, local: tuple[float, float, float], size: tuple[float, float, float], l_rot=(0.0, 0.0, 0.0), mat=None, bevel: float = 0.015):
        wp = c_vec + rot_m @ Vector(local)
        eul = Euler(l_rot, "XYZ").to_matrix()
        final_rot = (rot_m @ eul).to_euler("XYZ")
        return make_box(name, (wp.x, wp.y, wp.z), size, rot=(final_rot.x, final_rot.y, final_rot.z), mat=mat, bevel=bevel)

    # Outer frame pillars, sill & peaked Gothic arch lintel
    objs.append(place(f"{prefix}_Sill", (0.0, 0.08, -height * 0.48), (width + 0.34, 0.32, 0.18), mat=pal["basalt_trim"], bevel=0.025))
    objs.append(place(f"{prefix}_JambL", (-width * 0.52, 0.04, 0.0), (0.18, 0.24, height * 0.88), mat=pal["basalt_trim"]))
    objs.append(place(f"{prefix}_JambR", (width * 0.52, 0.04, 0.0), (0.18, 0.24, height * 0.88), mat=pal["basalt_trim"]))
    objs.append(place(f"{prefix}_ArchL", (-width * 0.27, 0.05, height * 0.48), (width * 0.66, 0.26, 0.18), l_rot=(0.0, math.radians(-32), 0.0), mat=pal["basalt_trim"]))
    objs.append(place(f"{prefix}_ArchR", (width * 0.27, 0.05, height * 0.48), (width * 0.66, 0.26, 0.18), l_rot=(0.0, math.radians(32), 0.0), mat=pal["basalt_trim"]))
    objs.append(place(f"{prefix}_Keystone", (0.0, 0.07, height * 0.60), (0.22, 0.28, 0.24), mat=pal["brass"]))

    main_glow = pal["glow_amber"] if amber_primary else pal["glow_teal"]
    acc_glow = pal["glow_teal"] if amber_primary else pal["glow_amber"]

    # Glowing stained glass lower + arched rose panes
    objs.append(place(f"{prefix}_PaneCenter", (0.0, 0.04, -height * 0.02), (width * 0.46, 0.08, height * 0.82), mat=main_glow, bevel=0.0))
    objs.append(place(f"{prefix}_PaneSideL", (-width * 0.34, 0.04, -height * 0.04), (width * 0.24, 0.08, height * 0.74), mat=acc_glow, bevel=0.0))
    objs.append(place(f"{prefix}_PaneSideR", (width * 0.34, 0.04, -height * 0.04), (width * 0.24, 0.08, height * 0.74), mat=acc_glow, bevel=0.0))
    objs.append(place(f"{prefix}_PaneRose", (0.0, 0.05, height * 0.42), (width * 0.36, 0.09, width * 0.36), l_rot=(0.0, math.radians(45), 0.0), mat=acc_glow, bevel=0.0))

    # Crisp dark iron mullions dividing stained glass panes
    for mx in (-width * 0.22, width * 0.22):
        objs.append(place(f"{prefix}_MullionV_{mx:.2f}", (mx, 0.09, -height * 0.02), (0.055, 0.06, height * 0.84), mat=pal["steel"], bevel=0.005))
    for mz in (-height * 0.22, height * 0.12, height * 0.30):
        objs.append(place(f"{prefix}_MullionH_{mz:.2f}", (0.0, 0.09, mz), (width * 0.90, 0.06, 0.055), mat=pal["steel"], bevel=0.005))

    return objs


# ==============================================================================
# 1. SUNSPIRE GRAND TOWER (~16.5m tall)
# ==============================================================================
def build_sunspire_grand_tower(pal: dict[str, object]) -> list:
    objs = []

    # 1. Stepped octagonal/dodecagonal carved stone plinth & foundation (z=0..1.12)
    objs.append(make_prism("Tower_BaseSkirt", (0.0, 0.0, 0.18), 3.12, 2.98, 0.36, verts=12, mat=pal["basalt_trim"], bevel=0.04, smooth=False))
    objs.append(make_prism("Tower_BasePlinth", (0.0, 0.0, 0.64), 2.86, 2.74, 0.56, verts=12, mat=pal["stone"], bevel=0.035, smooth=False))
    objs.append(make_prism("Tower_PlinthMolding", (0.0, 0.0, 1.00), 2.90, 2.62, 0.20, verts=12, mat=pal["basalt_trim"], bevel=0.03, smooth=False))

    # 2. Tapered crooked carved stone masonry shaft (z=1.0..7.85)
    shaft_pts = [
        (0.00, 0.00, 1.02),
        (0.05, -0.02, 2.80),
        (0.12, -0.04, 4.65),
        (0.16, -0.06, 6.40),
        (0.10, -0.04, 7.85),
    ]
    shaft_radii = [2.56, 2.40, 2.28, 2.18, 2.12]
    objs.append(make_swept_tube("Tower_MasonryShaft", shaft_pts, shaft_radii, 14, pal["stone"], u_rep=3.0, smooth=False))

    # Carved belt course stone rings wrapping the masonry
    objs.append(make_torus("Tower_BeltRingLow", (0.06, -0.02, 3.65), 2.36, 0.11, mat=pal["basalt_trim"], major_segs=18, minor_segs=8))
    objs.append(make_torus("Tower_BeltRingMid", (0.14, -0.05, 6.10), 2.22, 0.10, mat=pal["basalt_trim"], major_segs=18, minor_segs=8))

    # 4 Flared Stone Corner Buttresses (NE, NW, SW, SE)
    for bi, ang_deg in enumerate([42, 138, 222, 318]):
        ang = math.radians(ang_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        out_yaw = ang - math.pi * 0.5
        # Lower battered pier
        objs.append(make_box(f"Tower_ButtressLow_{bi}", (ca * 2.66, sa * 2.66, 1.85), (0.76, 0.92, 3.30), rot=(0.0, 0.0, out_yaw), mat=pal["basalt_trim"], bevel=0.04))
        # Mid step cap sloping downward outward (+Y local = outward)
        objs.append(make_box(f"Tower_ButtressCap_{bi}", (ca * 2.55, sa * 2.55, 3.62), (0.82, 0.94, 0.34), rot=(math.radians(-16), 0.0, out_yaw), mat=pal["stone"], bevel=0.03))
        # Upper slim pilaster
        objs.append(make_box(f"Tower_ButtressUp_{bi}", (ca * 2.34 + 0.06, sa * 2.34 - 0.02, 5.35), (0.56, 0.62, 3.30), rot=(0.0, 0.0, out_yaw), mat=pal["basalt_trim"], bevel=0.035))
        objs.append(make_box(f"Tower_ButtressTopCap_{bi}", (ca * 2.28 + 0.08, sa * 2.28 - 0.03, 7.12), (0.64, 0.70, 0.28), rot=(math.radians(-18), 0.0, out_yaw), mat=pal["stone"], bevel=0.03))

    # Grand Arched Entry Portal on +Y front face
    objs.append(make_box("Tower_EntryPorch", (0.0, 2.54, 1.48), (2.15, 0.74, 2.75), mat=pal["basalt_trim"], bevel=0.04))
    objs.append(make_box("Tower_EntryPediment", (0.0, 2.58, 3.02), (2.38, 0.84, 0.34), mat=pal["stone"], bevel=0.04))
    objs.append(make_box("Tower_EntryCapPeak", (0.0, 2.58, 3.34), (1.35, 0.80, 0.36), mat=pal["basalt_trim"], bevel=0.04))
    objs.append(make_box("Tower_EntryDoor", (0.0, 2.86, 1.24), (1.28, 0.20, 2.12), mat=pal["wood"], bevel=0.025))
    objs.append(make_box("Tower_EntryArchTop", (0.0, 2.86, 2.26), (0.94, 0.20, 0.88), rot=(0.0, math.radians(45), 0.0), mat=pal["wood"], bevel=0.02))
    objs.append(make_box("Tower_DoorBand1", (0.0, 2.97, 1.78), (1.18, 0.06, 0.09), mat=pal["steel"], bevel=0.008))
    objs.append(make_box("Tower_DoorBand2", (0.0, 2.97, 0.88), (1.18, 0.06, 0.09), mat=pal["steel"], bevel=0.008))
    objs.append(make_box("Tower_DoorDivider", (0.0, 2.97, 1.32), (0.07, 0.07, 2.15), mat=pal["steel"], bevel=0.008))
    # Overhanging entry lantern
    objs.append(make_box("Tower_PorchBracket", (0.0, 3.18, 3.30), (0.10, 0.72, 0.10), mat=pal["steel"], bevel=0.01))
    objs.append(make_box("Tower_PorchLanternCap", (0.0, 3.44, 3.16), (0.36, 0.36, 0.12), mat=pal["brass"], bevel=0.02))
    objs.append(make_box("Tower_PorchLanternGlow", (0.0, 3.44, 2.92), (0.26, 0.26, 0.36), mat=pal["glow_amber"], bevel=0.02))

    # Two arched lancet windows on lower stone shaft (East & West flanks)
    objs.extend(_build_stained_glass_window("Tower_LowWinE", (2.36, -0.02), 4.75, -math.pi * 0.5, 0.72, 1.55, pal, amber_primary=False))
    objs.extend(_build_stained_glass_window("Tower_LowWinW", (-2.24, -0.02), 4.75, math.pi * 0.5, 0.72, 1.55, pal, amber_primary=True))

    # 3. Corbel Brackets & Cantilevered Half-Timbered Upper Observatory Story (z=7.45..10.75)
    ox, oy = 0.10, -0.04
    for ci in range(12):
        ang = (2.0 * math.pi * ci) / 12.0
        ca, sa = math.cos(ang), math.sin(ang)
        objs.append(
            make_box(
                f"Tower_Corbel_{ci}",
                (ox + ca * 2.26, oy + sa * 2.26, 7.62),
                (0.24, 0.62, 0.42),
                rot=(math.radians(-26), 0.0, ang - math.pi * 0.5),
                mat=pal["wood"],
                bevel=0.02,
            )
        )

    objs.append(make_prism("Tower_JettyFloor", (ox, oy, 7.94), 2.52, 2.66, 0.28, verts=12, mat=pal["wood"], bevel=0.03, smooth=False))
    # Flared half-timbered upper story plaster drum (cantilevered slightly crooked!)
    obs_pts = [
        (ox, oy, 8.02),
        (ox + 0.06, oy - 0.03, 9.35),
        (ox + 0.14, oy - 0.06, 10.68),
    ]
    objs.append(make_swept_tube("Tower_UpperPlaster", obs_pts, [2.46, 2.64, 2.78], 12, pal["plaster"], u_rep=4.0, smooth=False))

    # Vertical & diagonal half-timber beams around upper observatory drum
    objs.append(make_torus("Tower_TimberSillBand", (ox + 0.03, oy - 0.01, 8.12), 2.52, 0.12, mat=pal["wood"], major_segs=16, minor_segs=6))
    objs.append(make_torus("Tower_TimberEaveBand", (ox + 0.14, oy - 0.06, 10.62), 2.82, 0.14, mat=pal["wood"], major_segs=16, minor_segs=6))
    for bi in range(8):
        ang = (2.0 * math.pi * bi) / 8.0 + math.pi / 8.0
        ca, sa = math.cos(ang), math.sin(ang)
        objs.append(
            make_box(
                f"Tower_UpperPost_{bi}",
                (ox + 0.07 + ca * 2.62, oy - 0.03 + sa * 2.62, 9.36),
                (0.24, 0.24, 2.62),
                rot=(math.radians(-7), 0.0, ang - math.pi * 0.5),
                mat=pal["wood"],
                bevel=0.02,
            )
        )
        # Diagonal decorative brace flanking cardinal windows
        ang2 = ang + 0.18
        objs.append(
            make_box(
                f"Tower_UpperBrace_{bi}",
                (ox + 0.07 + math.cos(ang2) * 2.58, oy - 0.03 + math.sin(ang2) * 2.58, 9.36),
                (0.14, 0.16, 1.45),
                rot=(0.0, math.radians(32 if bi % 2 == 0 else -32), ang2 - math.pi * 0.5),
                mat=pal["wood"],
                bevel=0.015,
            )
        )

    # 4 Arched Glowing Stained-Glass Windows on the Upper Observatory Story (+Y, -Y, +X, -X)
    win_specs = [
        ("WinN", (ox + 0.08, oy + 2.62), 0.0, True),
        ("WinE", (ox + 2.70, oy - 0.04), -math.pi * 0.5, False),
        ("WinS", (ox + 0.08, oy - 2.68), math.pi, True),
        ("WinW", (ox - 2.54, oy - 0.04), math.pi * 0.5, False),
    ]
    for wname, wxy, wyaw, is_amber in win_specs:
        objs.extend(_build_stained_glass_window(f"Tower_{wname}", wxy, 9.38, wyaw, 1.15, 1.95, pal, amber_primary=is_amber))

    # 4. Copper-Ribbed Tall Crooked Conical Spire Roof (z=10.55..15.25)
    spire_pts = [
        (ox + 0.14, oy - 0.06, 10.52),
        (ox + 0.18, oy - 0.08, 11.45),
        (ox + 0.28, oy - 0.14, 12.65),
        (ox + 0.42, oy - 0.22, 13.95),
        (ox + 0.52, oy - 0.28, 15.22),
    ]
    spire_radii = [3.26, 2.58, 1.78, 0.96, 0.20]
    objs.append(make_swept_tube("Tower_SpireRoof", spire_pts, spire_radii, 16, pal["roof_shingles"], ridges=0.03, ridge_freq=8.0, u_rep=4.0, smooth=False))

    # Two decorative flared shingle eave collars & brass bands
    objs.append(make_torus("Tower_SpireEaveRim", (ox + 0.14, oy - 0.06, 10.58), 3.22, 0.14, mat=pal["brass"], major_segs=20, minor_segs=8))
    objs.append(make_torus("Tower_SpireMidBand", (ox + 0.28, oy - 0.14, 12.65), 1.80, 0.09, mat=pal["brass"], major_segs=18, minor_segs=8))

    # 8 Copper-Brass Ribs curving up the crooked conical spire roof
    for ri in range(8):
        ang = (2.0 * math.pi * ri) / 8.0
        ca, sa = math.cos(ang), math.sin(ang)
        rib_pts = [
            (p[0] + ca * (r + 0.05), p[1] + sa * (r + 0.05), p[2])
            for p, r in zip(spire_pts, spire_radii)
        ]
        objs.append(make_swept_tube(f"Tower_SpireRib_{ri}", rib_pts, [0.085, 0.072, 0.060, 0.048, 0.036], 8, pal["brass"], u_rep=1.0, smooth=True))

    # Charming Spire Dormer Turret Window on +Y slope
    dx, dy, dz = ox + 0.20, oy + 2.05, 11.95
    objs.append(make_box("Tower_DormerBox", (dx, dy, dz), (1.02, 1.18, 1.05), mat=pal["plaster"], bevel=0.025))
    objs.append(make_box("Tower_DormerRoofL", (dx - 0.34, dy + 0.05, dz + 0.72), (0.82, 1.34, 0.14), rot=(0.0, math.radians(-42), 0.0), mat=pal["roof_shingles"], bevel=0.02))
    objs.append(make_box("Tower_DormerRoofR", (dx + 0.34, dy + 0.05, dz + 0.72), (0.82, 1.34, 0.14), rot=(0.0, math.radians(42), 0.0), mat=pal["roof_shingles"], bevel=0.02))
    objs.append(make_box("Tower_DormerWinFrame", (dx, dy + 0.56, dz - 0.02), (0.64, 0.14, 0.78), mat=pal["wood"], bevel=0.015))
    objs.append(make_box("Tower_DormerWinGlow", (dx, dy + 0.62, dz - 0.02), (0.46, 0.08, 0.62), mat=pal["glow_amber"], bevel=0.0))

    # 5. Ornate Brass Astrolabe Finial (z=15.20..16.70)
    ax, ay, az = ox + 0.52, oy - 0.28, 15.22
    objs.append(make_prism("Tower_FinialBase", (ax, ay, az + 0.16), 0.34, 0.16, 0.36, verts=12, mat=pal["brass"], bevel=0.02, smooth=True))
    objs.append(make_torus("Tower_AstrolabeRingOuter", (ax, ay, az + 0.76), 0.54, 0.045, rot=(math.radians(74), math.radians(18), 0.0), mat=pal["brass"], major_segs=24, minor_segs=8))
    objs.append(make_torus("Tower_AstrolabeRingInner", (ax, ay, az + 0.76), 0.40, 0.036, rot=(math.radians(-62), math.radians(32), math.radians(40)), mat=pal["brass"], major_segs=22, minor_segs=8))
    objs.append(make_torus("Tower_AstrolabeRingEq", (ax, ay, az + 0.76), 0.46, 0.030, rot=(math.radians(12), math.radians(-16), 0.0), mat=pal["brass"], major_segs=22, minor_segs=8))
    objs.append(make_crystal_obelisk("Tower_AstrolabeCore", (ax, ay, az + 0.76), 0.16, 0.46, mat=pal["glow_teal"]))
    objs.append(make_prism("Tower_FinialNeedle", (ax, ay, az + 1.38), 0.085, 0.012, 0.52, verts=10, mat=pal["brass"], bevel=0.008, smooth=True))

    # 6. Climbing Ivy Clusters up masonry & buttresses
    vine_paths = [
        [(-2.70, 0.65, 0.15), (-2.55, 1.05, 1.95), (-2.25, 1.35, 3.85), (-1.90, 1.48, 5.75), (-1.45, 1.72, 7.55)],
        [(2.62, 0.85, 0.15), (2.48, 1.18, 1.80), (2.18, 1.35, 3.45), (1.92, 1.38, 5.20)],
        [(-1.10, -2.55, 0.15), (-1.45, -2.25, 2.15), (-1.82, -1.85, 4.10), (-1.95, -1.35, 6.25)],
    ]
    for vi, vpts in enumerate(vine_paths):
        objs.append(make_swept_tube(f"Tower_IvyVine_{vi}", vpts, [0.09, 0.07, 0.06, 0.045, 0.03][: len(vpts)], 8, pal["wood"], smooth=True))
        for li, pt in enumerate(vpts[1:]):
            objs.append(
                make_sculpted_blob(
                    f"Tower_IvyLeaf_{vi}_{li}A",
                    (pt[0] * 1.03, pt[1] * 1.03, pt[2]),
                    0.46 - li * 0.04,
                    scale=(1.15, 0.95, 0.68),
                    wobble=0.26,
                    mat=pal["foliage_bright"],
                    subsurf=1,
                )
            )
            if li % 2 == 0:
                objs.append(
                    make_sculpted_blob(
                        f"Tower_IvyLeaf_{vi}_{li}B",
                        (pt[0] * 1.04 + 0.22, pt[1] * 1.02 - 0.16, pt[2] + 0.34),
                        0.34,
                        scale=(1.0, 1.1, 0.64),
                        wobble=0.28,
                        mat=pal["foliage_bright"],
                        subsurf=1,
                    )
                )

    return objs


# ==============================================================================
# 2. SUNSPIRE CONDUIT FOUNTAIN (~4.6m wide, z=0 at base)
# ==============================================================================
def build_sunspire_conduit_fountain(pal: dict[str, object]) -> list:
    objs = []

    # Stepped octagonal stone plaza plinth
    objs.append(make_prism("Fountain_Step1", (0.0, 0.0, 0.10), 2.32, 2.26, 0.20, verts=8, rot=(0.0, 0.0, math.pi / 8.0), mat=pal["basalt_trim"], bevel=0.03))
    objs.append(make_prism("Fountain_Step2", (0.0, 0.0, 0.28), 2.14, 2.08, 0.18, verts=8, rot=(0.0, 0.0, math.pi / 8.0), mat=pal["stone"], bevel=0.025))
    objs.append(make_prism("Fountain_BasinFloor", (0.0, 0.0, 0.41), 1.94, 1.92, 0.14, verts=8, rot=(0.0, 0.0, math.pi / 8.0), mat=pal["basalt_trim"], bevel=0.02))

    # Hollow octagonal stone rim wall built from 8 carved wall segments + 8 corner pilasters
    for i in range(8):
        ang = (2.0 * math.pi * i) / 8.0
        mid_ang = ang + math.pi / 8.0
        ca, sa = math.cos(mid_ang), math.sin(mid_ang)
        # Basin side wall
        objs.append(
            make_box(
                f"Fountain_Wall_{i}",
                (ca * 1.84, sa * 1.84, 0.64),
                (1.56, 0.32, 0.56),
                rot=(0.0, 0.0, mid_ang - math.pi * 0.5),
                mat=pal["stone"],
                bevel=0.025,
            )
        )
        # Flared top coping stone
        objs.append(
            make_box(
                f"Fountain_Coping_{i}",
                (ca * 1.86, sa * 1.86, 0.93),
                (1.68, 0.44, 0.14),
                rot=(0.0, 0.0, mid_ang - math.pi * 0.5),
                mat=pal["basalt_trim"],
                bevel=0.025,
            )
        )
        # Bronze rune inlay strip recessed on top of coping rim
        objs.append(
            make_box(
                f"Fountain_RuneRim_{i}",
                (ca * 1.86, sa * 1.86, 1.005),
                (1.52, 0.15, 0.045),
                rot=(0.0, 0.0, mid_ang - math.pi * 0.5),
                mat=pal["brass"],
                bevel=0.008,
            )
        )
        # Brass diamond rune medallion inset on outer wall
        objs.append(
            make_box(
                f"Fountain_Plaque_{i}",
                (ca * 2.01, sa * 2.01, 0.64),
                (0.24, 0.06, 0.24),
                rot=(0.0, math.radians(45), mid_ang - math.pi * 0.5),
                mat=pal["brass"],
                bevel=0.008,
            )
        )
        # Carved octagonal corner pier
        pa, psa = math.cos(ang), math.sin(ang)
        objs.append(
            make_box(
                f"Fountain_CornerPier_{i}",
                (pa * 1.98, psa * 1.98, 0.72),
                (0.38, 0.38, 0.72),
                rot=(0.0, 0.0, ang),
                mat=pal["basalt_trim"],
                bevel=0.025,
            )
        )
        objs.append(
            make_box(
                f"Fountain_CornerStud_{i}",
                (pa * 1.98, psa * 1.98, 1.11),
                (0.20, 0.20, 0.12),
                rot=(0.0, 0.0, ang + math.pi * 0.25),
                mat=pal["brass"],
                bevel=0.015,
            )
        )

    # Luminous turquoise arcane water surface with gentle concentric ripples
    bm_w = bmesh.new()
    rings_w = 6
    segs_w = 24
    r_max = 1.72
    center_v = bm_w.verts.new((0.0, 0.0, 0.80))
    ring_vs = []
    for ri in range(1, rings_w + 1):
        frac = ri / rings_w
        rad = r_max * frac
        ripple_z = 0.79 + 0.022 * math.cos(frac * math.pi * 3.5)
        rv = []
        for s in range(segs_w):
            ang = (2.0 * math.pi * s) / segs_w
            rv.append(bm_w.verts.new((math.cos(ang) * rad, math.sin(ang) * rad, ripple_z)))
        ring_vs.append(rv)
    for s in range(segs_w):
        ns = (s + 1) % segs_w
        bm_w.faces.new((center_v, ring_vs[0][s], ring_vs[0][ns]))
    for ri in range(rings_w - 1):
        for s in range(segs_w):
            ns = (s + 1) % segs_w
            bm_w.faces.new((ring_vs[ri][s], ring_vs[ri + 1][s], ring_vs[ri + 1][ns], ring_vs[ri][ns]))
    assign_box_uvs(bm_w, scale=0.6)
    objs.append(link_bm("Fountain_ArcaneWater", bm_w, mat=pal["glow_teal"], smooth=True, floor_ao=0.88))

    # Central carved arcane conduit pedestal + brass spouts + crystal core
    objs.append(make_prism("Fountain_CenterBase", (0.0, 0.0, 0.66), 0.68, 0.56, 0.56, verts=8, mat=pal["basalt_trim"], bevel=0.025))
    objs.append(make_prism("Fountain_CenterPillar", (0.0, 0.0, 1.24), 0.46, 0.36, 0.68, verts=8, mat=pal["stone"], bevel=0.02))
    objs.append(make_torus("Fountain_CenterBrassCollar", (0.0, 0.0, 1.56), 0.42, 0.055, mat=pal["brass"], major_segs=20, minor_segs=8))
    objs.append(make_prism("Fountain_CenterBowl", (0.0, 0.0, 1.66), 0.56, 0.42, 0.18, verts=8, mat=pal["basalt_trim"], bevel=0.02))
    for si in range(4):
        sang = (math.pi * 0.5) * si
        objs.append(
            make_box(
                f"Fountain_Spout_{si}",
                (math.cos(sang) * 0.52, math.sin(sang) * 0.52, 1.44),
                (0.14, 0.34, 0.10),
                rot=(math.radians(-18), 0.0, sang - math.pi * 0.5),
                mat=pal["brass"],
                bevel=0.015,
            )
        )
    objs.append(make_crystal_obelisk("Fountain_CenterCrystal", (0.0, 0.0, 2.22), 0.24, 0.88, mat=pal["glow_teal"]))
    objs.append(make_torus("Fountain_CenterHaloA", (0.0, 0.0, 2.22), 0.48, 0.028, rot=(math.radians(72), math.radians(22), 0.0), mat=pal["brass"]))
    objs.append(make_torus("Fountain_CenterHaloB", (0.0, 0.0, 2.22), 0.38, 0.024, rot=(math.radians(-68), math.radians(-24), 0.0), mat=pal["brass"]))

    # 4 Small Floating Crystal Monoliths Orbiting Above the Rim
    for mi in range(4):
        ang = math.radians(45 + 90 * mi)
        mx, my = math.cos(ang) * 1.78, math.sin(ang) * 1.78
        mz = 1.72 + (0.12 if mi % 2 == 0 else -0.06)
        objs.append(make_crystal_obelisk(f"Fountain_Crystal_{mi}", (mx, my, mz), 0.15, 0.72, rot=(0.0, 0.0, ang), mat=pal["glow_teal"]))
        objs.append(make_torus(f"Fountain_CrystalRing_{mi}", (mx, my, mz - 0.04), 0.24, 0.020, rot=(math.radians(22), math.radians(-18), ang), mat=pal["brass"], major_segs=18, minor_segs=6))

    return objs


# ==============================================================================
# 3. SUNSPIRE BANNER POST (~4.3m tall, z=0 at base)
# ==============================================================================
def build_sunspire_banner_post(pal: dict[str, object]) -> list:
    objs = []

    # Carved stone plinth
    objs.append(make_prism("Banner_PlinthBase", (0.0, 0.0, 0.16), 0.46, 0.40, 0.32, verts=8, mat=pal["basalt_trim"], bevel=0.03))
    objs.append(make_prism("Banner_SocketCollar", (0.0, 0.0, 0.38), 0.22, 0.14, 0.16, verts=12, mat=pal["brass"], bevel=0.015, smooth=True))

    # Tapered wrought-iron pole + decorative collars
    objs.append(make_prism("Banner_IronPole", (0.0, 0.0, 2.15), 0.072, 0.048, 3.60, verts=12, mat=pal["steel"], bevel=0.008, smooth=True))
    for cz in (1.25, 2.65, 3.55, 3.92):
        objs.append(make_torus(f"Banner_PoleCollar_{cz:.2f}", (0.0, 0.0, cz), 0.088, 0.024, mat=pal["brass"], major_segs=16, minor_segs=8))

    # Curved wrought-iron crossbar & scroll brackets
    bar_pts = [(-0.62, 0.0, 3.46), (-0.36, 0.0, 3.56), (0.0, 0.0, 3.58), (0.36, 0.0, 3.56), (0.62, 0.0, 3.46)]
    objs.append(make_swept_tube("Banner_Crossbar", bar_pts, [0.032, 0.038, 0.044, 0.038, 0.032], 10, pal["steel"], u_rep=2.0))
    for sx in (-0.64, 0.64):
        objs.append(make_prism(f"Banner_BarTip_{sx:.2f}", (sx, 0.0, 3.45), 0.055, 0.02, 0.14, verts=10, rot=(0.0, math.radians(90 if sx > 0 else -90), 0.0), mat=pal["brass"], bevel=0.01, smooth=True))
    # Scroll knee brackets
    for side in (-1.0, 1.0):
        scr_pts = [(0.0, 0.0, 3.12), (side * 0.16, 0.0, 3.24), (side * 0.26, 0.0, 3.44), (side * 0.34, 0.0, 3.54)]
        objs.append(make_swept_tube(f"Banner_Scroll_{side:.0f}", scr_pts, [0.024, 0.022, 0.020, 0.022], 8, pal["steel"], u_rep=1.0))

    # Ornate Brass Finial at pole top (z=3.95..4.35)
    objs.append(make_prism("Banner_FinialOrb", (0.0, 0.0, 4.02), 0.11, 0.09, 0.16, verts=12, mat=pal["brass"], bevel=0.02, smooth=True))
    objs.append(make_torus("Banner_FinialRing", (0.0, 0.0, 4.16), 0.13, 0.018, rot=(math.radians(90), 0.0, 0.0), mat=pal["brass"], major_segs=18, minor_segs=6))
    objs.append(make_prism("Banner_FinialSpear", (0.0, 0.0, 4.24), 0.065, 0.008, 0.34, verts=8, mat=pal["brass"], bevel=0.008, smooth=False))

    # Draped Navy-and-Gold Embroidered Swallowtail Pennant Cloth (front +Y offset slightly forward)
    bm_c = bmesh.new()
    nx, nz = 6, 12
    w_half = 0.44
    z_top, z_bot = 3.50, 1.38
    y_off = 0.068
    thick = 0.018
    front_grid = []
    back_grid = []
    uv_layer = bm_c.loops.layers.uv.verify()

    for iz in range(nz + 1):
        fz = iz / nz  # 0 at top, 1 at bottom
        z_base = z_top - fz * (z_top - z_bot)
        billow = 0.075 * math.sin(fz * math.pi * 1.65) * (0.25 + 0.75 * fz)
        f_row = []
        b_row = []
        for ix in range(nx + 1):
            fx = (ix / nx) * 2.0 - 1.0  # -1 .. +1
            x = fx * w_half * (1.0 - 0.06 * math.sin(fz * math.pi))
            # Swallowtail fork notch at bottom center
            fork = 0.42 * (1.0 - abs(fx)) * max(0.0, (fz - 0.65) / 0.35)
            z = z_base + fork
            y = y_off + billow + 0.02 * math.cos(fx * 2.2)
            f_row.append(bm_c.verts.new((x, y + thick * 0.5, z)))
            b_row.append(bm_c.verts.new((x, y - thick * 0.5, z)))
        front_grid.append(f_row)
        back_grid.append(b_row)

    for iz in range(nz):
        v0 = 1.0 - (iz / nz)
        v1 = 1.0 - ((iz + 1) / nz)
        for ix in range(nx):
            u0 = ix / nx
            u1 = (ix + 1) / nx
            ff = bm_c.faces.new((front_grid[iz][ix], front_grid[iz + 1][ix], front_grid[iz + 1][ix + 1], front_grid[iz][ix + 1]))
            for lp, uv in zip(ff.loops, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]):
                lp[uv_layer].uv = uv
            fb = bm_c.faces.new((back_grid[iz][ix + 1], back_grid[iz + 1][ix + 1], back_grid[iz + 1][ix], back_grid[iz][ix]))
            for lp, uv in zip(fb.loops, [(u1, v0), (u1, v1), (u0, v1), (u0, v0)]):
                lp[uv_layer].uv = uv

    # Close perimeter edges cleanly
    for iz in range(nz):
        bm_c.faces.new((back_grid[iz][0], back_grid[iz + 1][0], front_grid[iz + 1][0], front_grid[iz][0]))
        bm_c.faces.new((front_grid[iz][nx], front_grid[iz + 1][nx], back_grid[iz + 1][nx], back_grid[iz][nx]))
    for ix in range(nx):
        bm_c.faces.new((front_grid[0][ix], front_grid[0][ix + 1], back_grid[0][ix + 1], back_grid[0][ix]))
        bm_c.faces.new((back_grid[nz][ix], back_grid[nz][ix + 1], front_grid[nz][ix + 1], front_grid[nz][ix]))

    objs.append(link_bm("Banner_PennantCloth", bm_c, mat=pal["fabric_navy"], smooth=True))

    # Gold-brass embroidered trim & central Sunspire star crest
    for tx in (-0.42, 0.42):
        trim_pts = [(tx, y_off + 0.075 * math.sin((k / 4.0) * math.pi * 1.65) + 0.01, 3.50 - (k / 4.0) * 2.08) for k in range(5)]
        objs.append(make_swept_tube(f"Banner_GoldTrim_{tx:.2f}", trim_pts, [0.022] * 5, 6, pal["brass"], u_rep=1.0))
    # Brass diamond academy crest on front & back of cloth
    crest_y = y_off + 0.072
    objs.append(make_box("Banner_GoldCrest", (0.0, crest_y, 2.70), (0.34, 0.06, 0.34), rot=(0.0, math.radians(45), 0.0), mat=pal["brass"], bevel=0.01))
    objs.append(make_box("Banner_CrestCore", (0.0, crest_y + 0.01, 2.70), (0.14, 0.06, 0.14), rot=(0.0, math.radians(45), 0.0), mat=pal["glow_amber"], bevel=0.005))

    # Hanging brass loops along crossbar
    for lx in (-0.36, -0.14, 0.14, 0.36):
        objs.append(make_torus(f"Banner_Loop_{lx:.2f}", (lx, 0.03, 3.54), 0.048, 0.012, rot=(0.0, math.radians(90), 0.0), mat=pal["brass"], major_segs=12, minor_segs=6))

    return objs


# ==============================================================================
# 4. SUNSPIRE GRASS CLUMP (9 curved tapered 3D blades, merged single mesh)
# ==============================================================================
def _add_grass_blade_to_bmesh(
    bm: bmesh.types.BMesh,
    uv_layer,
    base_xy: tuple[float, float],
    yaw: float,
    height: float,
    width: float,
    bend: float,
    segs: int = 5,
) -> None:
    ca, sa = math.cos(yaw), math.sin(yaw)
    fwd = Vector((ca, sa, 0.0))
    side = Vector((-sa, ca, 0.0))
    bx, by = base_xy
    rings = []
    for i in range(segs):
        t = i / float(segs)
        # Graceful parabolic droop outward
        r_out = bend * (t * t)
        z = height * (t - 0.14 * (t * t * t))
        w = width * (1.0 - 0.78 * t)
        thick = width * 0.22 * (1.0 - 0.72 * t)
        center = Vector((bx, by, 0.0)) + fwd * r_out + Vector((0.0, 0.0, z))
        # Diamond cross-section for volumetric silhouette from every angle
        vl = bm.verts.new(center - side * (w * 0.5))
        vr = bm.verts.new(center + side * (w * 0.5))
        vt = bm.verts.new(center + Vector((0.0, 0.0, thick)) - fwd * (thick * 0.3))
        vb = bm.verts.new(center - Vector((0.0, 0.0, thick)) + fwd * (thick * 0.3))
        rings.append((vl, vt, vr, vb, t))

    tip = bm.verts.new(Vector((bx, by, 0.0)) + fwd * bend + Vector((0.0, 0.0, height * 0.86)))

    for i in range(segs - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        v0, v1 = r0[4], r1[4]
        for k in range(4):
            nk = (k + 1) % 4
            f = bm.faces.new((r0[k], r0[nk], r1[nk], r1[k]))
            u0, u1 = k / 4.0, (k + 1) / 4.0
            for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                lp[uv_layer].uv = uv

    last = rings[-1]
    for k in range(4):
        nk = (k + 1) % 4
        f = bm.faces.new((last[k], last[nk], tip))
        for lp in f.loops:
            lp[uv_layer].uv = (0.5, 1.0)
    # Cap root base
    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))


def build_sunspire_grass_clump(pal: dict[str, object]) -> list:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    # 9 organically fanned curved painterly grass blades
    blade_specs = [
        ((0.00, 0.00), 0.15, 0.72, 0.082, 0.28),
        ((0.05, 0.04), 1.05, 0.64, 0.078, 0.32),
        ((-0.05, 0.05), 2.15, 0.60, 0.075, 0.30),
        ((-0.06, -0.03), 3.10, 0.68, 0.080, 0.31),
        ((0.04, -0.06), 4.20, 0.56, 0.072, 0.34),
        ((0.09, -0.01), 5.35, 0.52, 0.068, 0.32),
        ((-0.10, 0.02), 2.65, 0.46, 0.064, 0.31),
        ((0.02, 0.09), 1.55, 0.50, 0.066, 0.30),
        ((-0.03, -0.09), 4.75, 0.44, 0.062, 0.29),
    ]
    for xy, yaw, h, w, bend in blade_specs:
        _add_grass_blade_to_bmesh(bm, uv_layer, xy, yaw, h, w, bend, segs=5)

    obj = link_bm("SunspireGrassClump", bm, mat=pal["foliage_bright"], smooth=True, floor_ao=0.38)
    return [obj]


# ==============================================================================
# 5. SUNSPIRE FLOWER TUFT (merged multi-material mesh: stems + petals + centers)
# ==============================================================================
def build_sunspire_flower_tuft(pal: dict[str, object]) -> list:
    parts = []

    # Basal foliage leaves & curved flower stems (Mat_V4_FoliageBright)
    bm_fol = bmesh.new()
    uv_fol = bm_fol.loops.layers.uv.verify()
    leaf_specs = [
        ((0.02, 0.01), 0.35, 0.28, 0.075, 0.20),
        ((-0.02, 0.03), 1.45, 0.26, 0.072, 0.21),
        ((-0.03, -0.02), 2.55, 0.30, 0.076, 0.22),
        ((0.01, -0.03), 3.65, 0.27, 0.070, 0.19),
        ((0.04, -0.01), 4.85, 0.24, 0.068, 0.20),
        ((-0.01, 0.04), 5.75, 0.25, 0.066, 0.18),
    ]
    for xy, yaw, h, w, bend in leaf_specs:
        _add_grass_blade_to_bmesh(bm_fol, uv_fol, xy, yaw, h, w, bend, segs=4)
    fol_obj = link_bm("Tuft_Leaves", bm_fol, mat=pal["foliage_bright"], smooth=True, floor_ao=0.45)
    parts.append(fol_obj)

    # 5 Clustered Wildflower Stems + Cupped Blossom Heads
    blossom_specs = [
        ((0.00, 0.00), (0.05, 0.03, 0.68), 0.140, (0.14, -0.08, 0.2)),
        ((0.04, 0.04), (0.18, 0.14, 0.58), 0.122, (0.32, -0.25, 1.1)),
        ((-0.04, 0.03), (-0.17, 0.13, 0.56), 0.118, (-0.28, -0.26, 2.2)),
        ((-0.03, -0.04), (-0.15, -0.17, 0.50), 0.110, (-0.26, 0.32, 3.4)),
        ((0.04, -0.03), (0.16, -0.15, 0.46), 0.105, (0.28, 0.30, 4.7)),
    ]

    for bi, (base_xy, tip_xyz, rad, tilt) in enumerate(blossom_specs):
        mid = ((base_xy[0] + tip_xyz[0]) * 0.45, (base_xy[1] + tip_xyz[1]) * 0.45, tip_xyz[2] * 0.54)
        parts.append(
            make_swept_tube(
                f"Tuft_Stem_{bi}",
                [(base_xy[0], base_xy[1], 0.0), mid, tip_xyz],
                [0.020, 0.015, 0.012],
                6,
                pal["foliage_bright"],
                u_rep=1.0,
                floor_ao=0.45,
            )
        )

        # Sculpted 6-petal cupped wildflower blossom (Mat_V4_FurCream)
        bm_p = bmesh.new()
        uv_p = bm_p.loops.layers.uv.verify()
        rot_b = Euler(tilt, "XYZ").to_matrix()
        t_vec = Vector(tip_xyz)
        for pi in range(6):
            pang = (2.0 * math.pi * pi) / 6.0
            dir_v = Vector((math.cos(pang), math.sin(pang), 0.26)).normalized()
            side_v = Vector((-math.sin(pang), math.cos(pang), 0.0))
            p0 = Vector((0.0, 0.0, 0.0)) + dir_v * (rad * 0.18)
            p1 = dir_v * (rad * 0.62) - side_v * (rad * 0.30) + Vector((0.0, 0.0, rad * 0.14))
            p2 = dir_v * (rad * 1.05) + Vector((0.0, 0.0, rad * 0.20))
            p3 = dir_v * (rad * 0.62) + side_v * (rad * 0.30) + Vector((0.0, 0.0, rad * 0.14))
            # Give petals gentle 3D underside for solid cull_back visibility
            p_thick = Vector((0.0, 0.0, -0.014))
            v0, v1, v2, v3 = [bm_p.verts.new(t_vec + rot_b @ p) for p in (p0, p1, p2, p3)]
            b0, b1, b2, b3 = [bm_p.verts.new(t_vec + rot_b @ (p + p_thick)) for p in (p0, p1, p2, p3)]
            f_top = bm_p.faces.new((v0, v1, v2, v3))
            f_bot = bm_p.faces.new((b3, b2, b1, b0))
            for f in (f_top, f_bot):
                for lp, uv in zip(f.loops, [(0.0, 0.0), (0.0, 0.5), (0.5, 1.0), (1.0, 0.5)]):
                    lp[uv_p].uv = uv
        parts.append(link_bm(f"Tuft_Petals_{bi}", bm_p, mat=pal["petal_cream"], smooth=True, floor_ao=0.72))

        # Golden amber glowing flower center dome (Mat_V4_GlowAmber)
        bm_c = bmesh.new()
        bmesh.ops.create_icosphere(bm_c, subdivisions=1, radius=rad * 0.36)
        for v in bm_c.verts:
            v.co = t_vec + rot_b @ Vector((v.co.x, v.co.y, v.co.z * 0.65 + rad * 0.06))
        assign_box_uvs(bm_c, scale=2.0)
        parts.append(link_bm(f"Tuft_Center_{bi}", bm_c, mat=pal["glow_amber"], smooth=True, floor_ao=0.88))

    # Merge all tuft parts into a single multi-material Mesh for MultiMeshInstance3D
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    merged = bpy.context.active_object
    merged.name = "SunspireFlowerTuft"
    bake_vertex_ao(merged, floor_ao=0.45)
    return [merged]


def group_by_material(
    objs: list,
    prefix: str,
    keep_separate_prefixes: tuple[str, ...] = (),
) -> list:
    """Batch meshes by material for clean scene trees & fast Godot rendering."""
    kept: list = []
    buckets: dict[str, list] = {}
    for obj in objs:
        if obj.type != "MESH":
            kept.append(obj)
            continue
        if any(obj.name.startswith(kp) for kp in keep_separate_prefixes):
            kept.append(obj)
            continue
        mat_name = obj.data.materials[0].name if len(obj.data.materials) > 0 else "Default"
        buckets.setdefault(mat_name, []).append(obj)

    result: list = list(kept)
    for mat_name, group in buckets.items():
        if len(group) == 1:
            result.append(group[0])
            continue
        bpy.ops.object.select_all(action="DESELECT")
        for g in group:
            g.select_set(True)
        bpy.context.view_layer.objects.active = group[0]
        bpy.ops.object.join()
        merged = bpy.context.active_object
        merged.name = f"{prefix}_{mat_name}"
        result.append(merged)
    return result


def export_glb(objs: list, out_path: Path) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    tris = 0
    for obj in objs:
        obj.select_set(True)
        if obj.type == "MESH":
            tris += sum(max(1, len(p.vertices) - 2) for p in obj.data.polygons)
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
    print(f"[sunspire-hero-assets] Exported {out_path.name} ({len(objs)} meshes, ~{tris} tris)")


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Export Sunspire Academy Alpha Hero Assets.")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)
    out_dir = Path(args.out_dir)

    assets = [
        ("sunspire_grand_tower.glb", build_sunspire_grand_tower, "Tower", ()),
        ("sunspire_conduit_fountain.glb", build_sunspire_conduit_fountain, "Fountain", ("Fountain_Crystal",)),
        ("sunspire_banner_post.glb", build_sunspire_banner_post, "Banner", ()),
        ("sunspire_grass_clump.glb", build_sunspire_grass_clump, "Grass", ()),
        ("sunspire_flower_tuft.glb", build_sunspire_flower_tuft, "Flower", ()),
    ]
    for fn, builder, prefix, keep_prefixes in assets:
        clear_scene()
        pal = init_palette()
        objs = builder(pal)
        if len(objs) > 1:
            objs = group_by_material(objs, prefix, keep_separate_prefixes=keep_prefixes)
        export_glb(objs, out_dir / fn)

    print(f"[sunspire-hero-assets] All {len(assets)} Sunspire hero assets exported successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
