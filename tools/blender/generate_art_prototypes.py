"""Headless Blender 5.2+ bpy generator for Project AetherSpire Modern Wizard101 3D Art Prototypes.

All models are built in standard Blender coordinates (+Z up, z=0 at base/feet, +Y forward)
and exported with export_yup=True so they import upright (+Y up, -Z forward) in Godot 4.7.2.

Outputs 5 .glb showcase prototypes into --out-dir:
  1. wizard_hero_v2.glb
  2. gear_tiers_showcase.glb
  3. storybook_cottage_tower.glb
  4. rune_archway_and_props_v2.glb
  5. arcane_golem_v2.glb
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
    roughness: float = 0.55,
    metallic: float = 0.0,
    emission: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
):
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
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
        "robe_purple": make_mat("Mat_Robe_Purple", (0.42, 0.13, 0.58, 1.0), 0.62),
        "robe_indigo": make_mat("Mat_Robe_Indigo", (0.16, 0.18, 0.46, 1.0), 0.62),
        "hat_violet": make_mat("Mat_Hat_Violet", (0.48, 0.16, 0.68, 1.0), 0.58),
        "hat_brown": make_mat("Mat_Hat_Brown", (0.42, 0.30, 0.20, 1.0), 0.72),
        "hat_mythic": make_mat("Mat_Hat_Mythic", (0.28, 0.10, 0.54, 1.0), 0.45),
        "mantle_teal": make_mat("Mat_Mantle_Teal", (0.12, 0.62, 0.84, 1.0), 0.55),
        "trim_gold": make_mat("Mat_Trim_Gold", (0.95, 0.74, 0.22, 1.0), 0.28, metallic=0.65),
        "leather_brown": make_mat("Mat_Leather_Brown", (0.32, 0.17, 0.09, 1.0), 0.68),
        "boots_dark": make_mat("Mat_Boots_Dark", (0.24, 0.12, 0.28, 1.0), 0.58),
        "skin_warm": make_mat("Mat_Skin_Warm", (0.92, 0.72, 0.58, 1.0), 0.58),
        "hair_silver": make_mat("Mat_Hair_Silver", (0.86, 0.84, 0.92, 1.0), 0.64),
        "eye_dark": make_mat("Mat_Eye_Dark", (0.10, 0.07, 0.16, 1.0), 0.20),
        "wood_dark": make_mat("Mat_Wood_Dark", (0.24, 0.14, 0.08, 1.0), 0.72),
        "wood_planks": make_mat("Mat_Wood_Planks", (0.50, 0.31, 0.16, 1.0), 0.68),
        "plaster_cream": make_mat("Mat_Plaster_Cream", (0.90, 0.84, 0.72, 1.0), 0.78),
        "roof_purple": make_mat("Mat_Roof_Shingles_Purple", (0.44, 0.18, 0.62, 1.0), 0.60),
        "roof_teal": make_mat("Mat_Roof_Shingles_Teal", (0.16, 0.52, 0.64, 1.0), 0.58),
        "stone_carved": make_mat("Mat_Stone_Carved", (0.58, 0.54, 0.66, 1.0), 0.72),
        "stone_dark": make_mat("Mat_Stone_Dark", (0.36, 0.32, 0.44, 1.0), 0.74),
        "metal_brass": make_mat("Mat_Metal_Brass", (0.82, 0.64, 0.24, 1.0), 0.30, metallic=0.75),
        "metal_iron": make_mat("Mat_Metal_Iron", (0.24, 0.25, 0.30, 1.0), 0.42, metallic=0.70),
        "banner_purple": make_mat("Mat_Banner_Purple", (0.52, 0.16, 0.66, 1.0), 0.65),
        "parchment": make_mat("Mat_Parchment", (0.94, 0.88, 0.74, 1.0), 0.76),
        "glow_window": make_mat("Mat_Glow_Window", (1.0, 0.82, 0.38, 1.0), 0.2, emission=(1.0, 0.78, 0.32, 1.0), emission_strength=2.2),
        "glow_purple": make_mat("Mat_Glow_Purple", (0.82, 0.34, 1.0, 1.0), 0.15, emission=(0.82, 0.30, 1.0, 1.0), emission_strength=2.6),
        "glow_cyan": make_mat("Mat_Glow_Cyan", (0.30, 0.88, 1.0, 1.0), 0.15, emission=(0.28, 0.88, 1.0, 1.0), emission_strength=2.5),
        "glow_amber": make_mat("Mat_Glow_Amber", (1.0, 0.58, 0.16, 1.0), 0.18, emission=(1.0, 0.56, 0.14, 1.0), emission_strength=2.4),
        "glow_gold": make_mat("Mat_Glow_Gold", (1.0, 0.84, 0.32, 1.0), 0.18, emission=(1.0, 0.82, 0.28, 1.0), emission_strength=2.2),
    }


def set_smooth(obj, smooth: bool = True) -> None:
    if obj.type != "MESH":
        return
    for poly in obj.data.polygons:
        poly.use_smooth = smooth


def add_bevel(obj, width: float = 0.03, segments: int = 2) -> None:
    mod = obj.modifiers.new(name="Bevel", type="BEVEL")
    mod.width = width
    mod.segments = segments
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def add_subsurf(obj, levels: int = 1) -> None:
    mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    mod.levels = levels
    mod.render_levels = levels
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def link_mesh(name: str, mesh_data, mat=None, smooth: bool = True):
    obj = bpy.data.objects.new(name, mesh_data)
    bpy.context.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    set_smooth(obj, smooth)
    return obj


def make_box(name: str, loc, size, rot=(0.0, 0.0, 0.0), mat=None, bevel: float = 0.0, smooth: bool = False):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0.0:
        add_bevel(obj, width=bevel, segments=2)
    if mat is not None:
        obj.data.materials.append(mat)
    set_smooth(obj, smooth)
    return obj


def make_cyl(name: str, loc, radius: float, depth: float, verts: int = 18, rot=(0.0, 0.0, 0.0), mat=None, smooth: bool = True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat is not None:
        obj.data.materials.append(mat)
    set_smooth(obj, smooth)
    return obj


def make_cone(name: str, loc, r1: float, r2: float, depth: float, verts: int = 18, rot=(0.0, 0.0, 0.0), mat=None, smooth: bool = True):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat is not None:
        obj.data.materials.append(mat)
    set_smooth(obj, smooth)
    return obj


def make_sphere(name: str, loc, radius: float, scale=(1.0, 1.0, 1.0), rot=(0.0, 0.0, 0.0), mat=None, smooth: bool = True, segs: int = 18, rings: int = 12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=radius, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    if mat is not None:
        obj.data.materials.append(mat)
    set_smooth(obj, smooth)
    return obj


def make_torus(name: str, loc, major_r: float, minor_r: float, rot=(0.0, 0.0, 0.0), mat=None, major_segs: int = 28, minor_segs: int = 10):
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
    set_smooth(obj, True)
    return obj


def make_crystal(name: str, loc, radius: float, height: float, rot=(0.0, 0.0, 0.0), mat=None):
    bm = bmesh.new()
    sides = 6
    top = bm.verts.new((0.0, 0.0, height * 0.55))
    bot = bm.verts.new((0.0, 0.0, -height * 0.45))
    mid_ring = []
    for i in range(sides):
        ang = (2.0 * math.pi * i) / sides
        r = radius * (1.0 if i % 2 == 0 else 0.88)
        mid_ring.append(bm.verts.new((math.cos(ang) * r, math.sin(ang) * r, height * 0.05)))
    for i in range(sides):
        nxt = (i + 1) % sides
        bm.faces.new((top, mid_ring[i], mid_ring[nxt]))
        bm.faces.new((bot, mid_ring[nxt], mid_ring[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = link_mesh(name, mesh, mat=mat, smooth=False)
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def make_bent_wizard_hat(
    name: str,
    base_loc: tuple[float, float, float],
    brim_r: float,
    crown_r: float,
    height: float,
    hat_mat,
    band_mat,
    gem_mat,
    flop_x: float = 0.20,
    flop_y: float = -0.24,
) -> list:
    """Build a sculpted cartoon crooked wizard hat with wavy curled brim & bent cone."""
    objs = []
    bx, by, bz = base_loc

    # 1. Wavy curled brim (ring with radial + vertical organic wave)
    bm = bmesh.new()
    segs = 28
    rings = [
        (crown_r * 0.88, 0.02, 0.00),
        (crown_r * 1.15, 0.00, 0.015),
        (brim_r * 0.85, -0.025, 0.032),
        (brim_r, 0.035, 0.045),
    ]
    ring_verts_top = []
    ring_verts_bot = []
    for ri, (rad, z_off, wave_amp) in enumerate(rings):
        rt = []
        rb = []
        thick = 0.026 if ri < 3 else 0.014
        for s in range(segs):
            ang = (2.0 * math.pi * s) / segs
            wave = math.sin(ang * 3.0 + 0.5) * wave_amp + math.cos(ang * 2.0) * (wave_amp * 0.5)
            # Slight oval front-back elongation
            rx = rad * (1.04 if abs(math.cos(ang)) > 0.5 else 1.0)
            ry = rad * 1.08
            x = math.cos(ang) * rx
            y = math.sin(ang) * ry
            rt.append(bm.verts.new((x, y, z_off + wave + thick)))
            rb.append(bm.verts.new((x, y, z_off + wave - thick)))
        ring_verts_top.append(rt)
        ring_verts_bot.append(rb)

    for ri in range(len(rings) - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((ring_verts_top[ri][s], ring_verts_top[ri + 1][s], ring_verts_top[ri + 1][ns], ring_verts_top[ri][ns]))
            bm.faces.new((ring_verts_bot[ri][ns], ring_verts_bot[ri + 1][ns], ring_verts_bot[ri + 1][s], ring_verts_bot[ri][s]))
    # Outer lip & inner closure
    for s in range(segs):
        ns = (s + 1) % segs
        bm.faces.new((ring_verts_top[-1][s], ring_verts_bot[-1][s], ring_verts_bot[-1][ns], ring_verts_top[-1][ns]))
        bm.faces.new((ring_verts_top[0][ns], ring_verts_bot[0][ns], ring_verts_bot[0][s], ring_verts_top[0][s]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    brim_mesh = bpy.data.meshes.new(f"{name}_Brim")
    bm.to_mesh(brim_mesh)
    bm.free()
    brim_obj = link_mesh(f"{name}_Brim", brim_mesh, mat=hat_mat, smooth=True)
    brim_obj.location = (bx, by, bz)
    add_subsurf(brim_obj, 1)
    objs.append(brim_obj)

    # 2. Bent multi-segment wizard crown with expressive double flop
    bm = bmesh.new()
    slices = 10
    c_segs = 22
    slice_rings = []
    for si in range(slices + 1):
        t = si / slices
        rad = max(0.015, crown_r * (1.0 - t * 0.94))
        # Subtle cartoon pinch/wrinkle mid-cone
        rad *= 1.0 + 0.06 * math.sin(t * math.pi * 3.0)
        cx = (t ** 1.8) * flop_x
        cy = (t ** 1.7) * flop_y
        cz = t * height - (t ** 3.2) * (height * 0.18)
        ring = []
        for s in range(c_segs):
            ang = (2.0 * math.pi * s) / c_segs
            ring.append(bm.verts.new((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad, cz)))
        slice_rings.append(ring)

    for si in range(slices):
        for s in range(c_segs):
            ns = (s + 1) % c_segs
            bm.faces.new((slice_rings[si][s], slice_rings[si][ns], slice_rings[si + 1][ns], slice_rings[si + 1][s]))
    bm.faces.new(tuple(slice_rings[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    crown_mesh = bpy.data.meshes.new(f"{name}_Crown")
    bm.to_mesh(crown_mesh)
    bm.free()
    crown_obj = link_mesh(f"{name}_Crown", crown_mesh, mat=hat_mat, smooth=True)
    crown_obj.location = (bx, by, bz + 0.01)
    add_subsurf(crown_obj, 1)
    objs.append(crown_obj)

    # 3. Hatband + Gold Buckle + Glowing Diamond Gem
    band = make_torus(f"{name}_Band", (bx, by, bz + 0.075), crown_r * 0.96, 0.032, mat=band_mat)
    objs.append(band)
    buckle = make_box(f"{name}_Buckle", (bx, by + crown_r * 0.98, bz + 0.085), (0.095, 0.035, 0.085), mat=band_mat, bevel=0.012, smooth=True)
    objs.append(buckle)
    gem = make_crystal(f"{name}_Gem", (bx, by + crown_r * 1.02, bz + 0.088), 0.032, 0.075, rot=(math.radians(90), 0.0, 0.0), mat=gem_mat)
    objs.append(gem)

    return objs


def make_flared_pleated_robe(name: str, mat_robe, mat_gold) -> list:
    """Sculpted flared wizard robe skirt + torso + gold hem trim."""
    objs = []
    bm = bmesh.new()
    segs = 28
    profiles = [
        (0.08, 0.56, 0.035),
        (0.32, 0.48, 0.028),
        (0.62, 0.36, 0.018),
        (0.92, 0.24, 0.008),
        (1.18, 0.27, 0.004),
        (1.36, 0.23, 0.002),
    ]
    rings = []
    for z, rad, pleat in profiles:
        ring = []
        for s in range(segs):
            ang = (2.0 * math.pi * s) / segs
            r = rad + math.sin(ang * 8.0) * pleat
            # Slightly narrower front-back at waist/chest
            rx = r * 1.08
            ry = r * 0.92
            ring.append(bm.verts.new((math.cos(ang) * rx, math.sin(ang) * ry, z)))
        rings.append(ring)

    for ri in range(len(rings) - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((rings[ri][s], rings[ri][ns], rings[ri + 1][ns], rings[ri + 1][s]))
    bm.faces.new(tuple(reversed(rings[0])))
    bm.faces.new(tuple(rings[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    robe_obj = link_mesh(name, mesh, mat=mat_robe, smooth=True)
    add_subsurf(robe_obj, 1)
    objs.append(robe_obj)

    # Gold hem trim ring & front vertical gold filigree panel
    hem = make_torus(f"{name}_GoldHem", (0.0, 0.0, 0.10), 0.56, 0.024, mat=mat_gold)
    hem.scale = (1.08, 0.92, 1.0)
    bpy.context.view_layer.objects.active = hem
    bpy.ops.object.transform_apply(scale=True)
    objs.append(hem)

    tabard_trim = make_box(f"{name}_FrontTrim", (0.0, 0.34, 0.56), (0.14, 0.05, 0.88), rot=(math.radians(-14), 0.0, 0.0), mat=mat_gold, bevel=0.01, smooth=True)
    objs.append(tabard_trim)
    return objs


def build_wizard_hero(pal: dict) -> list:
    objs = []

    # 1. Curled-toe wizard boots (left & right)
    for side, sx in [("L", -0.17), ("R", 0.17)]:
        boot_base = make_box(f"Hero_Boots_{side}", (sx, 0.06, 0.08), (0.14, 0.28, 0.14), mat=pal["boots_dark"], bevel=0.04, smooth=True)
        toe_curl = make_cone(f"Hero_BootToe_{side}", (sx, 0.24, 0.11), 0.062, 0.015, 0.14, rot=(math.radians(-68), 0.0, 0.0), mat=pal["boots_dark"])
        cuff = make_torus(f"Hero_BootCuff_{side}", (sx, 0.02, 0.15), 0.075, 0.025, mat=pal["trim_gold"])
        objs.extend([boot_base, toe_curl, cuff])

    # 2. Layered flared wizard robe + belt + hip spell pouch
    objs.extend(make_flared_pleated_robe("Hero_Robe", pal["robe_purple"], pal["trim_gold"]))
    belt = make_torus("Hero_Belt", (0.0, 0.0, 0.92), 0.255, 0.036, mat=pal["leather_brown"])
    belt_buckle = make_box("Hero_BeltBuckle", (0.0, 0.27, 0.92), (0.11, 0.04, 0.095), mat=pal["trim_gold"], bevel=0.012, smooth=True)
    pouch = make_box("Hero_SpellPouch", (-0.26, 0.10, 0.82), (0.11, 0.09, 0.14), rot=(0.0, math.radians(14), math.radians(-18)), mat=pal["leather_brown"], bevel=0.025, smooth=True)
    objs.extend([belt, belt_buckle, pouch])

    # 3. Sculpted Turquoise & Gold Shoulder Mantle + High Collar + Flowing Scarf Tails
    mantle = make_cone("Hero_Mantle_Body", (0.0, 0.0, 1.24), 0.42, 0.21, 0.28, verts=22, mat=pal["mantle_teal"])
    mantle_trim = make_torus("Hero_Mantle_Trim", (0.0, 0.0, 1.11), 0.42, 0.022, mat=pal["trim_gold"])
    collar = make_cone("Hero_Mantle_Collar", (0.0, -0.04, 1.40), 0.17, 0.24, 0.16, verts=18, mat=pal["mantle_teal"])
    objs.extend([mantle, mantle_trim, collar])

    for side, sx in [("L", -0.34), ("R", 0.34)]:
        pauldron = make_sphere(f"Hero_Pauldron_{side}", (sx, 0.0, 1.29), 0.13, scale=(1.15, 0.95, 0.72), mat=pal["robe_purple"])
        pauldron_rim = make_torus(f"Hero_PauldronTrim_{side}", (sx, 0.0, 1.26), 0.125, 0.018, rot=(0.0, math.radians(18 if sx > 0 else -18), 0.0), mat=pal["trim_gold"])
        objs.extend([pauldron, pauldron_rim])

    # Flowing dual scarf tails behind back (dynamic third-person silhouette!)
    for idx, (sx, ang_z) in enumerate([(-0.10, -14), (0.09, 16)]):
        scarf = make_box(
            f"Hero_ScarfTail_{idx}",
            (sx, -0.34, 0.96),
            (0.11, 0.03, 0.56),
            rot=(math.radians(26), math.radians(ang_z * 0.4), math.radians(ang_z)),
            mat=pal["mantle_teal"],
            bevel=0.01,
            smooth=True,
        )
        objs.append(scarf)

    # 4. Wide Bell-Sleeved Arms & Hands (Right arm holds staff, Left arm channels grimoire)
    # Right arm extending forward-right
    r_sleeve = make_cone("Hero_Sleeve_R", (0.42, 0.16, 1.12), 0.16, 0.085, 0.42, rot=(math.radians(52), math.radians(-26), 0.0), mat=pal["robe_purple"])
    r_cuff = make_torus("Hero_Cuff_R", (0.48, 0.32, 0.99), 0.15, 0.018, rot=(math.radians(52), math.radians(-26), 0.0), mat=pal["trim_gold"])
    r_hand = make_sphere("Hero_Hand_R", (0.49, 0.36, 0.97), 0.068, mat=pal["skin_warm"])
    # Left arm angled forward-left
    l_sleeve = make_cone("Hero_Sleeve_L", (-0.40, 0.16, 1.14), 0.15, 0.085, 0.40, rot=(math.radians(58), math.radians(24), 0.0), mat=pal["robe_purple"])
    l_cuff = make_torus("Hero_Cuff_L", (-0.45, 0.31, 1.03), 0.14, 0.018, rot=(math.radians(58), math.radians(24), 0.0), mat=pal["trim_gold"])
    l_hand = make_sphere("Hero_Hand_L", (-0.46, 0.36, 1.02), 0.065, mat=pal["skin_warm"])
    objs.extend([r_sleeve, r_cuff, r_hand, l_sleeve, l_cuff, l_hand])

    # 5. Stylized Cartoon Head + Expressive Eyes + Wizard Beard
    head = make_sphere("Hero_Head", (0.0, 0.02, 1.50), 0.175, scale=(0.94, 1.02, 1.05), mat=pal["skin_warm"])
    nose = make_sphere("Hero_Nose", (0.0, 0.20, 1.49), 0.034, scale=(0.9, 1.25, 0.9), mat=pal["skin_warm"])
    eye_l = make_sphere("Hero_Eye_L", (-0.065, 0.165, 1.53), 0.024, mat=pal["eye_dark"])
    eye_r = make_sphere("Hero_Eye_R", (0.065, 0.165, 1.53), 0.024, mat=pal["eye_dark"])
    beard = make_cone("Hero_Beard", (0.0, 0.13, 1.32), 0.125, 0.025, 0.28, verts=14, rot=(math.radians(168), 0.0, 0.0), mat=pal["hair_silver"])
    stache_l = make_cone("Hero_Stache_L", (-0.06, 0.19, 1.44), 0.036, 0.010, 0.11, rot=(0.0, math.radians(-105), math.radians(18)), mat=pal["hair_silver"])
    stache_r = make_cone("Hero_Stache_R", (0.06, 0.19, 1.44), 0.036, 0.010, 0.11, rot=(0.0, math.radians(105), math.radians(-18)), mat=pal["hair_silver"])
    objs.extend([head, nose, eye_l, eye_r, beard, stache_l, stache_r])

    # 6. Signature Crooked Wizard Hat
    objs.extend(
        make_bent_wizard_hat(
            "Hero_Hat",
            base_loc=(0.0, 0.0, 1.60),
            brim_r=0.48,
            crown_r=0.22,
            height=0.66,
            hat_mat=pal["hat_violet"],
            band_mat=pal["trim_gold"],
            gem_mat=pal["glow_purple"],
            flop_x=0.22,
            flop_y=-0.26,
        )
    )

    # 7. Ornate Forked Arcane Rune Staff (held in Right Hand, angled forward)
    staff_base = Vector((0.50, 0.38, 1.05))
    staff_rot = (math.radians(24), math.radians(-8), 0.0)
    shaft = make_cone("Hero_Staff_Shaft", staff_base, 0.028, 0.042, 1.85, verts=12, rot=staff_rot, mat=pal["wood_dark"])
    objs.append(shaft)
    # Spiral gold bands + forked prongs at tip
    staff_dir = Euler(staff_rot, "XYZ").to_matrix() @ Vector((0.0, 0.0, 1.0))
    for offset in [-0.35, 0.15, 0.55, 0.85]:
        ring_pos = staff_base + staff_dir * offset
        objs.append(make_torus(f"Hero_StaffRing_{offset:.2f}", ring_pos, 0.046, 0.012, rot=staff_rot, mat=pal["trim_gold"]))

    tip_center = staff_base + staff_dir * 0.96
    prong_l = make_cone("Hero_StaffProng_L", tip_center + Vector((-0.09, 0.04, 0.12)), 0.032, 0.012, 0.34, rot=(math.radians(24), math.radians(-28), 0.0), mat=pal["metal_brass"])
    prong_r = make_cone("Hero_StaffProng_R", tip_center + Vector((0.09, 0.04, 0.12)), 0.032, 0.012, 0.34, rot=(math.radians(24), math.radians(28), 0.0), mat=pal["metal_brass"])
    orb_crystal = make_crystal("Hero_StaffCrystal", tip_center + staff_dir * 0.22, 0.085, 0.22, rot=staff_rot, mat=pal["glow_purple"])
    halo_ring = make_torus("Hero_StaffHalo", tip_center + staff_dir * 0.22, 0.16, 0.014, rot=(math.radians(65), math.radians(15), 0.0), mat=pal["glow_gold"])
    objs.extend([prong_l, prong_r, orb_crystal, halo_ring])

    # 8. Floating Open Grimoire beside Left Hand
    g_pos = Vector((-0.64, 0.48, 1.18))
    cover_l = make_box("Hero_Grimoire_CoverL", g_pos + Vector((-0.09, 0.0, 0.0)), (0.18, 0.24, 0.022), rot=(math.radians(-18), math.radians(22), math.radians(16)), mat=pal["robe_indigo"], bevel=0.005)
    cover_r = make_box("Hero_Grimoire_CoverR", g_pos + Vector((0.09, 0.0, 0.0)), (0.18, 0.24, 0.022), rot=(math.radians(-18), math.radians(-22), math.radians(16)), mat=pal["robe_indigo"], bevel=0.005)
    pages_l = make_box("Hero_Grimoire_PagesL", g_pos + Vector((-0.08, 0.01, 0.025)), (0.16, 0.21, 0.018), rot=(math.radians(-18), math.radians(18), math.radians(16)), mat=pal["parchment"], bevel=0.004)
    pages_r = make_box("Hero_Grimoire_PagesR", g_pos + Vector((0.08, 0.01, 0.025)), (0.16, 0.21, 0.018), rot=(math.radians(-18), math.radians(-18), math.radians(16)), mat=pal["parchment"], bevel=0.004)
    rune_glow = make_box("Hero_Grimoire_Rune", g_pos + Vector((0.0, 0.02, 0.045)), (0.12, 0.04, 0.01), rot=(math.radians(-18), 0.0, math.radians(16)), mat=pal["glow_gold"])
    objs.extend([cover_l, cover_r, pages_l, pages_r, rune_glow])

    return objs


def build_gear_tiers_showcase(pal: dict) -> list:
    """3-Tier Gear Progression Showcase (Apprentice -> Adept -> Mythic) on carved pedestals."""
    objs = []
    tiers = [
        ("Apprentice", -2.5, pal["hat_brown"], pal["leather_brown"], pal["glow_amber"], pal["wood_planks"], 0),
        ("Adept", 0.0, pal["hat_violet"], pal["trim_gold"], pal["glow_cyan"], pal["metal_brass"], 1),
        ("Mythic", 2.5, pal["hat_mythic"], pal["trim_gold"], pal["glow_purple"], pal["trim_gold"], 2),
    ]

    for label, x0, hat_mat, band_mat, gem_mat, staff_mat, tier_idx in tiers:
        # Carved stepped stone pedestal
        objs.append(make_box(f"Pedestal_{label}_Base", (x0, 0.0, 0.14), (1.35, 1.35, 0.28), mat=pal["stone_dark"], bevel=0.04))
        objs.append(make_box(f"Pedestal_{label}_Body", (x0, 0.0, 0.56), (1.05, 1.05, 0.60), mat=pal["stone_carved"], bevel=0.04))
        objs.append(make_box(f"Pedestal_{label}_Cap", (x0, 0.0, 0.92), (1.26, 1.26, 0.16), mat=pal["stone_dark"], bevel=0.035))

        # Tier Wizard Hat hovering above pedestal
        objs.extend(
            make_bent_wizard_hat(
                f"TierHat_{label}",
                base_loc=(x0, 0.0, 1.32 + tier_idx * 0.08),
                brim_r=0.44 + tier_idx * 0.06,
                crown_r=0.20 + tier_idx * 0.02,
                height=0.58 + tier_idx * 0.12,
                hat_mat=hat_mat,
                band_mat=band_mat,
                gem_mat=gem_mat,
                flop_x=0.18 + tier_idx * 0.04,
                flop_y=-0.20,
            )
        )

        # Tier Staff standing beside pedestal
        sx = x0 - 0.68
        objs.append(make_cone(f"TierStaff_{label}_Shaft", (sx, 0.0, 1.05), 0.032, 0.045, 2.05, mat=staff_mat))
        if tier_idx == 0:
            # Apprentice: bound raw amber crystal
            objs.append(make_crystal(f"TierStaff_{label}_Amber", (sx, 0.0, 2.18), 0.08, 0.24, mat=pal["glow_amber"]))
            objs.append(make_torus(f"TierStaff_{label}_Wrap", (sx, 0.0, 2.04), 0.055, 0.015, mat=pal["leather_brown"]))
        elif tier_idx == 1:
            # Adept: silver-brass astrolabe rings + cyan core
            objs.append(make_torus(f"TierStaff_{label}_Astro1", (sx, 0.0, 2.24), 0.20, 0.018, rot=(math.radians(90), 0.0, 0.0), mat=pal["metal_brass"]))
            objs.append(make_torus(f"TierStaff_{label}_Astro2", (sx, 0.0, 2.24), 0.16, 0.015, rot=(math.radians(90), 0.0, math.radians(60)), mat=pal["trim_gold"]))
            objs.append(make_crystal(f"TierStaff_{label}_Core", (sx, 0.0, 2.24), 0.075, 0.18, mat=pal["glow_cyan"]))
        else:
            # Mythic: celestial twin rings + radiant violet crystal + orbiting miniature planets around hat
            objs.append(make_torus(f"TierStaff_{label}_Ring1", (sx, 0.0, 2.30), 0.24, 0.020, rot=(math.radians(72), math.radians(24), 0.0), mat=pal["glow_gold"]))
            objs.append(make_torus(f"TierStaff_{label}_Ring2", (sx, 0.0, 2.30), 0.18, 0.016, rot=(math.radians(108), math.radians(-30), 0.0), mat=pal["trim_gold"]))
            objs.append(make_crystal(f"TierStaff_{label}_Core", (sx, 0.0, 2.30), 0.10, 0.28, mat=pal["glow_purple"]))
            # Orbiting celestial ring & mini-planets around Mythic hat
            objs.append(make_torus(f"Mythic_Orbit", (x0, 0.0, 1.92), 0.52, 0.012, rot=(math.radians(16), math.radians(-12), 0.0), mat=pal["glow_gold"]))
            objs.append(make_sphere(f"Mythic_Planet1", (x0 + 0.50, 0.12, 1.98), 0.065, mat=pal["glow_cyan"]))
            objs.append(make_sphere(f"Mythic_Planet2", (x0 - 0.44, -0.22, 1.88), 0.055, mat=pal["glow_amber"]))

    return objs


def build_storybook_cottage_tower(pal: dict) -> list:
    """Whimsical Wizard101 half-timbered crooked cottage + flanking shingled spire tower."""
    objs = []

    # 1. Cottage Stone Foundation & Flared Half-Timbered Body
    objs.append(make_box("Cottage_Foundation", (0.0, 0.0, 0.35), (4.6, 4.0, 0.70), mat=pal["stone_dark"], bevel=0.05))
    objs.append(make_box("Cottage_LowerWall", (0.0, 0.0, 1.65), (4.3, 3.7, 1.95), mat=pal["plaster_cream"], bevel=0.04))

    # Overhanging flared upper story (storybook Wizard101 silhouette!)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        if v.co.z > 0:
            v.co.x *= 4.95
            v.co.y *= 4.35
            v.co.z = 1.95
        else:
            v.co.x *= 4.45
            v.co.y *= 3.85
            v.co.z = 0.0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    upper_mesh = bpy.data.meshes.new("Cottage_UpperWall")
    bm.to_mesh(upper_mesh)
    bm.free()
    upper = link_mesh("Cottage_UpperWall", upper_mesh, mat=pal["plaster_cream"], smooth=False)
    upper.location = (0.0, 0.0, 2.55)
    add_bevel(upper, 0.04, 2)
    objs.append(upper)

    # Dark Half-Timbered Beams (corners, horizontal floor divider, diagonal braces)
    for sx in [-2.18, 2.18]:
        for sy in [-1.88, 1.88]:
            objs.append(make_box(f"Beam_Lower_{sx:.1f}_{sy:.1f}", (sx, sy, 1.65), (0.22, 0.22, 2.05), mat=pal["wood_dark"], bevel=0.02))
    for sx in [-2.36, 2.36]:
        for sy in [-2.06, 2.06]:
            objs.append(make_box(f"Beam_Upper_{sx:.1f}_{sy:.1f}", (sx, sy, 3.55), (0.24, 0.24, 2.05), rot=(0.0, math.radians(6 if sx > 0 else -6), 0.0), mat=pal["wood_dark"], bevel=0.02))
    objs.append(make_box("Beam_FloorBand_F", (0.0, 1.96, 2.60), (4.65, 0.22, 0.24), mat=pal["wood_dark"], bevel=0.02))
    objs.append(make_box("Beam_FloorBand_B", (0.0, -1.96, 2.60), (4.65, 0.22, 0.24), mat=pal["wood_dark"], bevel=0.02))
    # Diagonal braces on front facade
    objs.append(make_box("Beam_Diag_L", (-1.55, 2.04, 3.52), (0.16, 0.16, 1.75), rot=(0.0, math.radians(-32), 0.0), mat=pal["wood_dark"], bevel=0.015))
    objs.append(make_box("Beam_Diag_R", (1.55, 2.04, 3.52), (0.16, 0.16, 1.75), rot=(0.0, math.radians(32), 0.0), mat=pal["wood_dark"], bevel=0.015))

    # 2. Steep Crooked Pitched Roof + Front/Back Triangular Gable Plaster Walls
    bm_g = bmesh.new()
    v_fl = bm_g.verts.new((-2.42, 2.12, 4.45))
    v_fr = bm_g.verts.new((2.42, 2.12, 4.45))
    v_ft = bm_g.verts.new((0.0, 2.12, 6.72))
    v_bl = bm_g.verts.new((-2.42, -2.12, 4.45))
    v_br = bm_g.verts.new((2.42, -2.12, 4.45))
    v_bt = bm_g.verts.new((0.0, -2.12, 6.72))
    bm_g.faces.new((v_fl, v_fr, v_ft))
    bm_g.faces.new((v_br, v_bl, v_bt))
    bm_g.faces.new((v_fl, v_ft, v_bt, v_bl))
    bm_g.faces.new((v_fr, v_br, v_bt, v_ft))
    bm_g.faces.new((v_fl, v_bl, v_br, v_fr))
    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
    gable_mesh = bpy.data.meshes.new("Cottage_GableWall")
    bm_g.to_mesh(gable_mesh)
    bm_g.free()
    objs.append(link_mesh("Cottage_GableWall", gable_mesh, mat=pal["plaster_cream"], smooth=False))

    roof_l = make_box("Cottage_RoofL", (-1.45, 0.0, 5.55), (3.45, 4.95, 0.26), rot=(0.0, math.radians(-48), 0.0), mat=pal["roof_purple"], bevel=0.03)
    roof_r = make_box("Cottage_RoofR", (1.45, 0.0, 5.55), (3.45, 4.95, 0.26), rot=(0.0, math.radians(48), 0.0), mat=pal["roof_purple"], bevel=0.03)
    ridge = make_box("Cottage_RidgeBeam", (0.0, 0.0, 6.82), (0.30, 5.25, 0.30), mat=pal["wood_dark"], bevel=0.03)
    objs.extend([roof_l, roof_r, ridge])

    # 3D scalloped shingle strip ledges on both roof slopes for crisp cartoon depth
    for row in range(4):
        frac = row / 3.5
        rx = 2.45 - frac * 1.95
        rz = 4.45 + frac * 2.15
        objs.append(make_box(f"ShingleRow_L_{row}", (-rx, 0.0, rz), (0.42, 4.98, 0.10), rot=(0.0, math.radians(-48), 0.0), mat=pal["roof_purple"], bevel=0.02))
        objs.append(make_box(f"ShingleRow_R_{row}", (rx, 0.0, rz), (0.42, 4.98, 0.10), rot=(0.0, math.radians(48), 0.0), mat=pal["roof_purple"], bevel=0.02))

    # Crooked Stone Chimney
    objs.append(make_box("Cottage_Chimney", (-1.55, -0.85, 6.75), (0.72, 0.72, 2.25), rot=(math.radians(5), math.radians(-6), 0.0), mat=pal["stone_carved"], bevel=0.04))
    objs.append(make_box("Cottage_ChimneyCap", (-1.68, -0.76, 7.88), (0.94, 0.94, 0.20), rot=(math.radians(5), math.radians(-6), 0.0), mat=pal["stone_dark"], bevel=0.03))

    # 3. Arched Oak Door, Glowing Mullioned Windows, Purple Banner & Potion Sign
    objs.append(make_box("Cottage_DoorFrame", (0.0, 1.92, 1.38), (1.35, 0.22, 2.00), mat=pal["wood_dark"], bevel=0.03))
    objs.append(make_box("Cottage_Door", (0.0, 1.95, 1.35), (1.08, 0.16, 1.82), mat=pal["wood_planks"], bevel=0.02))
    objs.append(make_box("Cottage_DoorStrap1", (0.0, 2.04, 1.75), (1.02, 0.04, 0.08), mat=pal["metal_iron"]))
    objs.append(make_box("Cottage_DoorStrap2", (0.0, 2.04, 1.00), (1.02, 0.04, 0.08), mat=pal["metal_iron"]))

    # Glowing upper arched window with cross mullions
    objs.append(make_box("Cottage_WinFrame", (0.0, 2.08, 3.65), (1.28, 0.20, 1.32), mat=pal["wood_dark"], bevel=0.025))
    objs.append(make_box("Cottage_WinGlow", (0.0, 2.12, 3.65), (1.02, 0.10, 1.08), mat=pal["glow_window"]))
    objs.append(make_box("Cottage_WinMullionV", (0.0, 2.18, 3.65), (0.08, 0.06, 1.12), mat=pal["wood_dark"]))
    objs.append(make_box("Cottage_WinMullionH", (0.0, 2.18, 3.65), (1.08, 0.06, 0.08), mat=pal["wood_dark"]))

    # Hanging Purple Gold-Trimmed Wizard Banner
    objs.append(make_box("Cottage_BannerPole", (1.42, 2.18, 2.40), (0.95, 0.08, 0.08), mat=pal["metal_brass"]))
    objs.append(make_box("Cottage_BannerCloth", (1.42, 2.20, 1.65), (0.76, 0.05, 1.45), mat=pal["banner_purple"], bevel=0.01))
    objs.append(make_box("Cottage_BannerTrim", (1.42, 2.23, 1.02), (0.78, 0.04, 0.10), mat=pal["trim_gold"]))

    # Wrought-iron bracket + Glowing Potion Sign
    objs.append(make_box("Cottage_SignArm", (-2.65, 1.75, 2.45), (0.95, 0.08, 0.08), mat=pal["metal_iron"]))
    objs.append(make_box("Cottage_SignBoard", (-2.85, 1.75, 1.98), (0.68, 0.10, 0.68), mat=pal["wood_dark"], bevel=0.02))
    objs.append(make_sphere("Cottage_SignFlask", (-2.85, 1.75, 1.95), 0.18, scale=(1.0, 0.45, 1.15), mat=pal["glow_cyan"]))

    # 4. Flanking Whimsical Storybook Wizard Spire Tower (attached on right-back)
    tx, ty = 3.65, -0.75
    objs.append(make_cyl("Spire_BaseRing", (tx, ty, 0.45), 1.72, 0.90, verts=16, mat=pal["stone_dark"], smooth=False))
    objs.append(make_cone("Spire_Shaft", (tx, ty, 3.45), 1.55, 1.28, 5.20, verts=18, mat=pal["plaster_cream"]))
    objs.append(make_torus("Spire_TimberCollar", (tx, ty, 5.95), 1.38, 0.14, mat=pal["wood_dark"]))
    # Glowing tall Gothic tower window
    objs.append(make_box("Spire_WinFrame", (tx, ty + 1.36, 3.95), (0.76, 0.22, 1.72), mat=pal["wood_dark"], bevel=0.02))
    objs.append(make_box("Spire_WinGlow", (tx, ty + 1.42, 3.95), (0.52, 0.10, 1.48), mat=pal["glow_window"]))
    # Crooked conical witch-hat roof + brass spire finial
    objs.append(make_cone("Spire_Roof", (tx + 0.10, ty - 0.08, 7.85), 1.88, 0.08, 3.85, verts=20, rot=(math.radians(-4), math.radians(5), 0.0), mat=pal["roof_teal"]))
    objs.append(make_sphere("Spire_FinialBall", (tx + 0.24, ty - 0.18, 9.82), 0.16, mat=pal["trim_gold"]))
    objs.append(make_cone("Spire_FinialTip", (tx + 0.27, ty - 0.20, 10.22), 0.08, 0.01, 0.65, mat=pal["trim_gold"]))

    return objs


def build_rune_archway_and_props(pal: dict) -> list:
    """True multi-block curved rune stone archway + detailed wood crate, barrel & crystal cluster."""
    objs = []

    # 1. Carved Stone Rune Archway (13+ individually beveled stone blocks!)
    for side, sx in [("L", -1.65), ("R", 1.65)]:
        objs.append(make_box(f"Arch_Plinth_{side}", (sx, 0.0, 0.22), (1.12, 1.12, 0.44), mat=pal["stone_dark"], bevel=0.05))
        for b in range(4):
            z = 0.78 + b * 0.64
            w_var = 0.88 if b % 2 == 0 else 0.82
            objs.append(make_box(f"Arch_Pillar_{side}_{b}", (sx, 0.0, z), (w_var, 0.86, 0.58), mat=pal["stone_carved"], bevel=0.05))

    # 9 Curved Arch Voussoir Wedges forming a true semicircular arch
    arch_center_z = 3.02
    arch_r = 1.65
    num_stones = 9
    for i in range(num_stones):
        frac = i / (num_stones - 1)
        ang = math.radians(180.0 * frac) # 0 (right) -> 180 (left)
        vx = math.cos(ang) * arch_r
        vz = arch_center_z + math.sin(ang) * arch_r
        is_keystone = (i == num_stones // 2)
        sw = 0.72 if is_keystone else 0.54
        sh = 0.92 if is_keystone else 0.68
        sd = 0.98 if is_keystone else 0.86
        mat = pal["stone_dark"] if is_keystone else pal["stone_carved"]
        stone = make_box(f"Arch_Voussoir_{i}", (vx, 0.0, vz), (sw, sd, sh), rot=(0.0, ang - math.radians(90), 0.0), mat=mat, bevel=0.05)
        objs.append(stone)
        if is_keystone:
            # Glowing carved arcane rune inlaid on front & back of keystone
            objs.append(make_crystal("Arch_KeystoneRune_F", (0.0, 0.48, vz), 0.14, 0.36, rot=(math.radians(90), 0.0, 0.0), mat=pal["glow_purple"]))
            objs.append(make_crystal("Arch_KeystoneRune_B", (0.0, -0.48, vz), 0.14, 0.36, rot=(math.radians(90), 0.0, 0.0), mat=pal["glow_purple"]))

    # 2. Detailed Timber-Framed Crate (beside right pillar)
    cx, cy = 2.75, 0.65
    objs.append(make_box("Prop_Crate_Core", (cx, cy, 0.52), (0.94, 0.94, 0.94), mat=pal["wood_planks"], bevel=0.02))
    # Corner framing posts & top/bottom rails
    for dx in [-0.46, 0.46]:
        for dy in [-0.46, 0.46]:
            objs.append(make_box(f"Prop_Crate_Post_{dx:.1f}_{dy:.1f}", (cx + dx, cy + dy, 0.52), (0.14, 0.14, 1.04), mat=pal["wood_dark"], bevel=0.018))
    for dz in [0.08, 0.96]:
        objs.append(make_box(f"Prop_Crate_RailX_{dz:.1f}", (cx, cy + 0.47, dz), (1.04, 0.12, 0.14), mat=pal["wood_dark"], bevel=0.015))
        objs.append(make_box(f"Prop_Crate_RailY_{dz:.1f}", (cx + 0.47, cy, dz), (0.12, 1.04, 0.14), mat=pal["wood_dark"], bevel=0.015))
    # Diagonal cross-braces
    objs.append(make_box("Prop_Crate_DiagF", (cx, cy + 0.48, 0.52), (0.12, 0.08, 1.15), rot=(0.0, math.radians(45), 0.0), mat=pal["wood_dark"], bevel=0.012))

    # 3. Lathed Bulging Wooden Barrel with 3 Iron Hoops (beside left pillar)
    bx, by = -2.65, 0.85
    bm = bmesh.new()
    b_segs = 18
    b_profiles = [(0.0, 0.34), (0.20, 0.41), (0.50, 0.45), (0.80, 0.41), (1.00, 0.34)]
    b_rings = []
    for bz, br in b_profiles:
        b_rings.append([bm.verts.new((math.cos(2 * math.pi * s / b_segs) * br, math.sin(2 * math.pi * s / b_segs) * br, bz)) for s in range(b_segs)])
    for ri in range(len(b_rings) - 1):
        for s in range(b_segs):
            ns = (s + 1) % b_segs
            bm.faces.new((b_rings[ri][s], b_rings[ri][ns], b_rings[ri + 1][ns], b_rings[ri + 1][s]))
    bm.faces.new(tuple(reversed(b_rings[0])))
    bm.faces.new(tuple(b_rings[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    barrel_mesh = bpy.data.meshes.new("Prop_Barrel_Body")
    bm.to_mesh(barrel_mesh)
    bm.free()
    barrel = link_mesh("Prop_Barrel_Body", barrel_mesh, mat=pal["wood_planks"], smooth=True)
    barrel.location = (bx, by, 0.0)
    objs.append(barrel)
    for hz, hr in [(0.14, 0.39), (0.50, 0.455), (0.86, 0.39)]:
        objs.append(make_torus(f"Prop_Barrel_Hoop_{hz:.2f}", (bx, by, hz), hr, 0.022, mat=pal["metal_iron"]))

    # 4. Arcane Crystal Cluster (near left-front)
    kx, ky = -3.35, -0.45
    objs.append(make_box("Prop_CrystalBase", (kx, ky, 0.14), (0.95, 0.85, 0.28), mat=pal["stone_dark"], bevel=0.06))
    objs.append(make_crystal("Prop_Crystal_Main", (kx, ky, 0.88), 0.24, 1.35, rot=(math.radians(6), math.radians(-8), 0.0), mat=pal["glow_purple"]))
    objs.append(make_crystal("Prop_Crystal_Sub1", (kx + 0.28, ky + 0.15, 0.58), 0.16, 0.82, rot=(math.radians(18), math.radians(24), 0.0), mat=pal["glow_cyan"]))
    objs.append(make_crystal("Prop_Crystal_Sub2", (kx - 0.26, ky - 0.12, 0.52), 0.14, 0.72, rot=(math.radians(-16), math.radians(-22), 0.0), mat=pal["glow_purple"]))

    return objs


def build_arcane_golem(pal: dict) -> list:
    """Stylized floating-stone Arcane Golem enemy construct (~2.2m tall)."""
    objs = []

    # Hovering Rune Pedestal Ring & Stone Pelvis
    objs.append(make_torus("Golem_HoverRune", (0.0, 0.0, 0.24), 0.55, 0.025, mat=pal["glow_cyan"]))
    objs.append(make_cone("Golem_Pelvis", (0.0, 0.0, 0.68), 0.22, 0.42, 0.52, verts=8, mat=pal["stone_dark"], smooth=False))

    # Massive Armored Torso with Recessed Glowing Arcane Core
    objs.append(make_box("Golem_Torso", (0.0, 0.0, 1.32), (1.02, 0.72, 0.88), mat=pal["stone_carved"], bevel=0.08))
    objs.append(make_crystal("Golem_ChestCore", (0.0, 0.36, 1.32), 0.22, 0.50, rot=(math.radians(90), 0.0, 0.0), mat=pal["glow_cyan"]))
    objs.append(make_torus("Golem_CoreRing", (0.0, 0.36, 1.32), 0.28, 0.032, rot=(math.radians(90), 0.0, 0.0), mat=pal["trim_gold"]))

    # Carved Rune-Mask Head + Glowing Visor Eyes + Crown Crest
    objs.append(make_box("Golem_Head", (0.0, 0.04, 1.98), (0.48, 0.46, 0.46), mat=pal["stone_dark"], bevel=0.06))
    objs.append(make_box("Golem_EyeL", (-0.11, 0.27, 2.00), (0.12, 0.05, 0.07), mat=pal["glow_cyan"]))
    objs.append(make_box("Golem_EyeR", (0.11, 0.27, 2.00), (0.12, 0.05, 0.07), mat=pal["glow_cyan"]))
    objs.append(make_crystal("Golem_CrownCrest", (0.0, 0.04, 2.34), 0.12, 0.34, mat=pal["glow_purple"]))

    # Orbiting Golden Rune Halo behind shoulders
    objs.append(make_torus("Golem_BackHalo", (0.0, -0.44, 1.62), 0.68, 0.028, rot=(math.radians(90), 0.0, 0.0), mat=pal["trim_gold"]))

    # Massive Floating Stone Pauldrons & Armored Rune Gauntlets
    for side, sx in [("L", -0.82), ("R", 0.82)]:
        objs.append(make_box(f"Golem_Pauldron_{side}", (sx, 0.0, 1.58), (0.56, 0.58, 0.52), rot=(0.0, math.radians(16 if sx > 0 else -16), 0.0), mat=pal["stone_carved"], bevel=0.06))
        objs.append(make_box(f"Golem_PauldronTrim_{side}", (sx, 0.0, 1.84), (0.44, 0.44, 0.08), rot=(0.0, math.radians(16 if sx > 0 else -16), 0.0), mat=pal["trim_gold"], bevel=0.02))
        objs.append(make_box(f"Golem_Gauntlet_{side}", (sx * 1.15, 0.24, 0.92), (0.42, 0.52, 0.54), rot=(math.radians(-12), 0.0, 0.0), mat=pal["stone_dark"], bevel=0.06))
        objs.append(make_crystal(f"Golem_KnuckleRune_{side}", (sx * 1.15, 0.50, 0.92), 0.08, 0.22, rot=(math.radians(90), 0.0, 0.0), mat=pal["glow_purple"]))

    return objs


def export_glb(objs: list, out_path: Path) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        use_selection=True,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
    )
    print(f"[art-prototypes] Exported {out_path.name} ({len(objs)} meshes)")


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Export Modern Wizard101 3D prototype models.")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)
    out_dir = Path(args.out_dir)

    prototypes = [
        ("wizard_hero_v2.glb", build_wizard_hero),
        ("gear_tiers_showcase.glb", build_gear_tiers_showcase),
        ("storybook_cottage_tower.glb", build_storybook_cottage_tower),
        ("rune_archway_and_props_v2.glb", build_rune_archway_and_props),
        ("arcane_golem_v2.glb", build_arcane_golem),
    ]

    for filename, builder in prototypes:
        clear_scene()
        pal = init_palette()
        objs = builder(pal)
        export_glb(objs, out_dir / filename)

    print(f"[art-prototypes] All {len(prototypes)} prototype models exported successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
