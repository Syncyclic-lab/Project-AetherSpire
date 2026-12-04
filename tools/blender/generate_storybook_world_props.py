"""Headless Blender 5.2+ bpy generator for Project AetherSpire Inked-Storybook World Ambiance Props.

Exports 6 rich landscape & architectural ambiance .glb models into --out-dir:
  1. gnarled_fantasy_tree.glb          — Twisted storybook oak with flaring roots & painterly canopy puffs
  2. giant_glow_mushroom_cluster.glb   — Giant toadstool tree + 3 glowing smaller caps + mossy boulder
  3. mossy_boulder_cliff.glb           — Layered faceted cliff outcrop with mossy terraced top
  4. storybook_lamp_post.glb           — Curved wrought-iron fantasy street lamp with hanging warm lantern
  5. floating_sky_island.glb           — Iconic hovering craggy sky-island with pines, vines & glowing crystal
  6. stone_garden_wall_arch.glb        — Low carved cobblestone balustrade wall with end pillars & lanterns
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
import numpy as np  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name: str, rgba: tuple[float, float, float, float], roughness: float = 0.88, emission=None, emission_strength: float = 0.0):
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
        "bark": make_mat("Mat_V4_Wood", (0.34, 0.24, 0.16, 1.0), 0.90),
        "foliage_sage": make_mat("Mat_V4_FoliageBright", (0.76, 0.88, 0.56, 1.0), 0.90),
        "foliage_deep": make_mat("Mat_V4_FoliageBright", (0.58, 0.76, 0.48, 1.0), 0.90),
        "mush_cap": make_mat("Mat_V4_MushroomCap", (0.98, 0.98, 0.92, 1.0), 0.86),
        "mush_stalk": make_mat("Mat_V4_FurCream", (0.86, 0.82, 0.70, 1.0), 0.88),
        "mush_gill": make_mat("Mat_V4_MushroomGill", (0.26, 0.18, 0.14, 1.0), 0.92),
        "stone": make_mat("Mat_V4_Stone", (0.76, 0.74, 0.70, 1.0), 0.86),
        "natural_rock": make_mat("Mat_V4_NaturalRock", (0.84, 0.82, 0.78, 1.0), 0.90),
        "cliff_dark": make_mat("Mat_V4_NaturalRock", (0.64, 0.62, 0.64, 1.0), 0.90),
        "iron": make_mat("Mat_V4_Steel", (0.32, 0.34, 0.38, 1.0), 0.42),
        "brass": make_mat("Mat_V4_Brass", (0.78, 0.62, 0.30, 1.0), 0.36),
        "glow_amber": make_mat("Mat_V4_GlowAmber", (1.0, 0.80, 0.38, 1.0), 0.2, emission=(1.0, 0.78, 0.34, 1.0), emission_strength=2.4),
        "glow_teal": make_mat("Mat_V4_GlowTeal", (0.38, 0.88, 0.82, 1.0), 0.2, emission=(0.34, 0.86, 0.80, 1.0), emission_strength=2.2),
    }


def bake_vertex_ao(obj, floor_ao: float = 0.44) -> None:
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
    v_ao = np.clip(floor_ao + 0.34 * np.clip(nz * 0.5 + 0.5, 0.0, 1.0) + 0.22 * ((zs - z_min) / span), floor_ao, 1.0)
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


def swept(name: str, points: list, radii: list[float], segs: int, mat, ridges: float = 0.0, subsurf: int = 1):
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
        r = max(0.003, radii[i])
        tf = i / max(1, n - 1)
        ring = [bm.verts.new(pts[i] + (nm * math.cos(2 * math.pi * s / segs) + bn * math.sin(2 * math.pi * s / segs)) * (r * (1.0 + ridges * math.sin(2 * math.pi * s / segs * 5.0 + tf * 10.0)))) for s in range(segs)]
        rings.append(ring)
    for i in range(n - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][ns], rings[i + 1][ns], rings[i + 1][s]))
    bm.faces.new(tuple(reversed(rings[0])))
    bm.faces.new(tuple(rings[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    bpy.context.view_layer.objects.active = obj
    if subsurf > 0:
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
        bpy.ops.object.modifier_apply(modifier=mod.name)
    for p in obj.data.polygons:
        p.use_smooth = True
    bake_vertex_ao(obj)
    return obj


def sculpted_blob(name: str, loc, radius: float, scale=(1.0, 1.0, 1.0), wobble: float = 0.14, mat=None, subsurf: int = 1):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=radius)
    for v in bm.verts:
        d = 1.0 + wobble * math.sin(v.co.x * 3.1 + v.co.y * 2.7 + v.co.z * 2.3)
        v.co = Vector((v.co.x * scale[0] * d, v.co.y * scale[1] * d, v.co.z * scale[2] * d)) + Vector(loc)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    bpy.context.view_layer.objects.active = obj
    if subsurf > 0:
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
        bpy.ops.object.modifier_apply(modifier=mod.name)
    for p in obj.data.polygons:
        p.use_smooth = True
    bake_vertex_ao(obj)
    return obj


def box(name: str, loc, size, rot=(0.0, 0.0, 0.0), mat=None, bevel: float = 0.04):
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
    obj.data.materials.append(mat)
    bake_vertex_ao(obj)
    return obj


def faceted_crag(name: str, loc, radius: float, scale=(1.0, 1.0, 1.0), mat=None, seed_off: float = 0.0):
    """Angular faceted storybook rock crag with flat-ish planes & stratified steps (NOT a round sphere)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=radius)
    for v in bm.verts:
        nx, ny, nz = v.co.x / max(radius, 0.01), v.co.y / max(radius, 0.01), v.co.z / max(radius, 0.01)
        # Flatten top slightly for terraced cliff feel and chisel angular ledges
        strata = 0.18 * math.sin(nz * 7.5 + seed_off) + 0.14 * math.cos(nx * 4.2 - ny * 3.8 + seed_off)
        step_z = min(v.co.z, radius * 0.72)
        d = 1.0 + strata
        v.co = Vector((v.co.x * scale[0] * d, v.co.y * scale[1] * d, step_z * scale[2] * (0.94 + 0.10 * strata))) + Vector(loc)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = False  # Crisp painterly rock facets!
    bake_vertex_ao(obj)
    return obj


# 1. GNARLED FANTASY TREE (Multi-cluster ruffled storybook foliage, NOT 3 smooth balloons!)
def build_gnarled_tree(pal: dict) -> list:
    objs = []
    objs.append(swept("Tree_Trunk", [(0.0, 0.0, -0.2), (0.20, 0.08, 1.4), (-0.14, 0.16, 2.8), (0.08, -0.05, 4.3)], [0.74, 0.44, 0.32, 0.20], 16, pal["bark"], ridges=0.18, subsurf=1))
    for ri in range(5):
        ang = ri * (2.0 * math.pi / 5.0) + 0.25
        objs.append(swept(f"Tree_Root_{ri}", [(math.cos(ang) * 0.32, math.sin(ang) * 0.32, 0.72), (math.cos(ang) * 1.05, math.sin(ang) * 1.05, 0.20), (math.cos(ang) * 1.60, math.sin(ang) * 1.60, -0.18)], [0.24, 0.15, 0.06], 10, pal["bark"], subsurf=1))
    boughs = [
        ((0.0, 0.0, 3.3), (1.45, 0.85, 4.7), (2.35, 1.15, 5.25), 1.05),
        ((0.0, 0.0, 3.5), (-1.55, 0.65, 4.9), (-2.25, 0.95, 5.45), 1.02),
        ((0.0, 0.0, 3.7), (0.35, -1.55, 5.0), (0.55, -2.25, 5.55), 0.98),
        ((0.0, 0.0, 3.8), (-0.75, -1.25, 4.8), (-1.45, -1.65, 5.15), 0.92),
        ((0.0, 0.0, 4.0), (-0.30, 0.20, 5.4), (0.12, 0.22, 6.25), 1.18),
    ]
    for bi, (p0, p1, p2, r_leaf) in enumerate(boughs):
        objs.append(swept(f"Tree_Bough_{bi}", [p0, p1, p2], [0.20, 0.13, 0.06], 10, pal["bark"], subsurf=1))
        # 4 overlapping ruffled foliage tufts per bough (20 clusters total!)
        offsets = [
            (0.0, 0.0, 0.15, 1.0, pal["foliage_sage"]),
            (0.62, 0.38, -0.10, 0.74, pal["foliage_deep"]),
            (-0.56, 0.42, 0.22, 0.68, pal["foliage_sage"]),
            (0.10, -0.58, 0.32, 0.72, pal["foliage_deep"]),
        ]
        for oi, (ox, oy, oz, sc, mat_l) in enumerate(offsets):
            objs.append(sculpted_blob(f"Tree_Canopy_{bi}_{oi}", (p2[0] + ox, p2[1] + oy, p2[2] + oz), r_leaf * sc, scale=(1.18, 1.08, 0.76), wobble=0.22, mat=mat_l, subsurf=1))
    return objs


# 2. GIANT GLOW MUSHROOM CLUSTER
def build_giant_mushroom_cluster(pal: dict) -> list:
    objs = []
    objs.append(faceted_crag("Mush_BaseRock", (0.0, 0.0, 0.25), 1.35, scale=(1.3, 1.1, 0.45), mat=pal["natural_rock"], seed_off=1.2))
    objs.append(swept("Mush_MainStalk", [(0.0, 0.0, 0.15), (0.25, 0.10, 1.8), (-0.10, 0.22, 3.5)], [0.42, 0.30, 0.24], 16, pal["mush_stalk"], subsurf=1))
    objs.append(sculpted_blob("Mush_MainCap", (-0.10, 0.22, 3.75), 1.75, scale=(1.15, 1.05, 0.42), wobble=0.14, mat=pal["mush_cap"], subsurf=1))
    objs.append(sculpted_blob("Mush_MainGill", (-0.10, 0.22, 3.48), 1.42, scale=(1.08, 1.0, 0.16), wobble=0.06, mat=pal["mush_gill"], subsurf=0))
    for si, (sx, sy, sh, sr, gm) in enumerate([(1.05, 0.55, 1.35, 0.58, pal["glow_teal"]), (-0.95, 0.65, 1.15, 0.48, pal["glow_amber"]), (0.35, -0.95, 0.95, 0.42, pal["glow_teal"])]):
        objs.append(swept(f"Mush_SubStalk_{si}", [(sx * 0.6, sy * 0.6, 0.15), (sx, sy, sh)], [0.14, 0.09], 12, pal["mush_stalk"], subsurf=1))
        objs.append(sculpted_blob(f"Mush_SubCap_{si}", (sx, sy, sh + 0.12), sr, scale=(1.1, 1.05, 0.48), wobble=0.10, mat=gm, subsurf=1))
    return objs


# 3. MOSSY BOULDER CLIFF OUTCROP (Angular faceted natural rock crags, NO brick spheres!)
def build_mossy_boulder_cliff(pal: dict) -> list:
    objs = []
    objs.append(faceted_crag("Cliff_Core", (0.0, 0.0, 1.6), 2.55, scale=(1.35, 0.95, 1.15), mat=pal["cliff_dark"], seed_off=0.4))
    objs.append(faceted_crag("Cliff_ShoulderL", (-2.25, 0.45, 0.95), 1.65, scale=(1.20, 1.05, 0.88), mat=pal["natural_rock"], seed_off=2.1))
    objs.append(faceted_crag("Cliff_ShoulderR", (2.15, -0.35, 1.15), 1.75, scale=(1.15, 0.95, 0.96), mat=pal["natural_rock"], seed_off=3.8))
    objs.append(faceted_crag("Cliff_BaseSpur", (0.45, 1.45, 0.55), 1.15, scale=(1.25, 0.90, 0.62), mat=pal["natural_rock"], seed_off=5.1))
    # Overhanging terraced mossy turf & foliage shrubs on top
    objs.append(sculpted_blob("Cliff_MossTop", (0.0, 0.0, 3.65), 1.95, scale=(1.32, 0.94, 0.24), wobble=0.18, mat=pal["foliage_sage"], subsurf=1))
    objs.append(sculpted_blob("Cliff_ShrubL", (-1.65, 0.35, 2.25), 0.92, scale=(1.15, 1.0, 0.52), wobble=0.22, mat=pal["foliage_deep"], subsurf=1))
    objs.append(sculpted_blob("Cliff_ShrubR", (1.60, -0.20, 2.55), 0.85, scale=(1.10, 0.95, 0.50), wobble=0.22, mat=pal["foliage_sage"], subsurf=1))
    return objs


# 4. STORYBOOK LAMP POST
def build_storybook_lamp_post(pal: dict) -> list:
    objs = []
    objs.append(box("Lamp_Plinth", (0.0, 0.0, 0.28), (0.58, 0.58, 0.56), mat=pal["stone"], bevel=0.05))
    objs.append(swept("Lamp_Post", [(0.0, 0.0, 0.50), (0.0, 0.0, 2.2), (0.0, 0.06, 3.4), (0.0, 0.52, 3.85), (0.0, 0.88, 3.55)], [0.095, 0.065, 0.055, 0.045, 0.024], 14, pal["iron"], subsurf=1))
    lp = Vector((0.0, 0.88, 3.18))
    objs.append(box("Lamp_Cap", lp + Vector((0.0, 0.0, 0.24)), (0.38, 0.38, 0.12), mat=pal["brass"], bevel=0.02))
    objs.append(box("Lamp_Glass", lp, (0.28, 0.28, 0.38), mat=pal["glow_amber"], bevel=0.03))
    objs.append(box("Lamp_Base", lp + Vector((0.0, 0.0, -0.22)), (0.32, 0.32, 0.08), mat=pal["brass"], bevel=0.02))
    return objs


# 5. FLOATING SKY ISLAND (Craggy natural rock spire + crystal + meadow + miniature trees & ruin arch)
def build_floating_sky_island(pal: dict) -> list:
    objs = []
    # Jagged tapered natural rock spire underside (NOT bricks!)
    objs.append(swept("Island_RockCone", [(0.0, 0.0, -6.2), (0.45, -0.35, -3.4), (-0.25, 0.25, -1.2), (0.0, 0.0, 0.0)], [0.35, 1.75, 3.35, 4.55], 10, pal["natural_rock"], ridges=0.28, subsurf=0))
    objs.append(faceted_crag("Island_SideCragL", (-2.6, 0.5, -1.4), 1.65, scale=(1.1, 1.0, 1.2), mat=pal["cliff_dark"], seed_off=1.7))
    objs.append(faceted_crag("Island_SideCragR", (2.4, -0.7, -1.8), 1.50, scale=(1.0, 1.1, 1.3), mat=pal["cliff_dark"], seed_off=4.2))
    objs.append(sculpted_blob("Island_GrassTop", (0.0, 0.0, 0.45), 4.35, scale=(1.12, 1.04, 0.26), wobble=0.14, mat=pal["foliage_sage"], subsurf=1))
    objs.append(sculpted_blob("Island_CrystalCore", (0.0, 0.0, -6.6), 0.72, scale=(0.65, 0.65, 1.65), wobble=0.05, mat=pal["glow_teal"], subsurf=0))
    # Tiny stone ruin arch perched on the island
    objs.append(box("Island_RuinPillarL", (-0.85, -0.9, 1.55), (0.42, 0.42, 1.8), mat=pal["stone"], bevel=0.04))
    objs.append(box("Island_RuinPillarR", (0.85, -0.9, 1.55), (0.42, 0.42, 1.8), mat=pal["stone"], bevel=0.04))
    objs.append(box("Island_RuinLintel", (0.0, -0.9, 2.55), (2.25, 0.48, 0.36), mat=pal["stone"], bevel=0.04))
    # 3 Miniature multi-puff gnarled trees
    for ti, (tx, ty, ts) in enumerate([(-1.55, 0.95, 1.0), (1.75, -0.35, 0.88), (0.25, 1.65, 0.74)]):
        objs.append(swept(f"Island_TreeTrunk_{ti}", [(tx, ty, 0.75), (tx + 0.18, ty, 2.2 * ts + 0.75)], [0.22 * ts, 0.11 * ts], 10, pal["bark"], subsurf=1))
        objs.append(sculpted_blob(f"Island_TreeCanopy_{ti}_A", (tx + 0.18, ty, 2.4 * ts + 0.85), 1.05 * ts, scale=(1.15, 1.05, 0.82), wobble=0.20, mat=pal["foliage_deep"] if ti == 1 else pal["foliage_sage"], subsurf=1))
        objs.append(sculpted_blob(f"Island_TreeCanopy_{ti}_B", (tx - 0.25, ty + 0.25, 2.7 * ts + 0.95), 0.75 * ts, scale=(1.1, 1.0, 0.85), wobble=0.20, mat=pal["foliage_sage"], subsurf=1))
    return objs


# 6. STONE GARDEN WALL & LANTERN PILLARS
def build_stone_garden_wall(pal: dict) -> list:
    objs = []
    objs.append(box("Wall_Base", (0.0, 0.0, 0.55), (5.2, 0.56, 1.10), mat=pal["stone"], bevel=0.05))
    objs.append(box("Wall_Cap", (0.0, 0.0, 1.16), (5.35, 0.68, 0.18), mat=pal["cliff_dark"], bevel=0.04))
    for side, sx in [("L", -2.75), ("R", 2.75)]:
        objs.append(box(f"Wall_Pillar_{side}", (sx, 0.0, 0.92), (0.86, 0.86, 1.84), mat=pal["stone"], bevel=0.05))
        objs.append(box(f"Wall_PillarCap_{side}", (sx, 0.0, 1.92), (1.02, 1.02, 0.20), mat=pal["cliff_dark"], bevel=0.04))
        objs.append(box(f"Wall_Lantern_{side}", (sx, 0.0, 2.22), (0.30, 0.30, 0.38), mat=pal["glow_amber"], bevel=0.03))
    return objs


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
    print(f"[storybook-world-props] Exported {out_path.name} ({len(objs)} meshes, ~{tris} tris)")


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Export v4 Inked-Storybook World Ambiance Props.")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)
    out_dir = Path(args.out_dir)

    props = [
        ("gnarled_fantasy_tree.glb", build_gnarled_tree),
        ("giant_glow_mushroom_cluster.glb", build_giant_mushroom_cluster),
        ("mossy_boulder_cliff.glb", build_mossy_boulder_cliff),
        ("storybook_lamp_post.glb", build_storybook_lamp_post),
        ("floating_sky_island.glb", build_floating_sky_island),
        ("stone_garden_wall_arch.glb", build_stone_garden_wall),
    ]
    for fn, builder in props:
        clear_scene()
        pal = init_palette()
        objs = builder(pal)
        export_glb(objs, out_dir / fn)

    print(f"[storybook-world-props] All {len(props)} environment ambiance props exported successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
