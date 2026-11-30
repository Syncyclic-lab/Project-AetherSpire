"""Headless Blender 5.2+ bpy generator for Project AetherSpire destructible props.

Builds stylized intact props, LOD0-LOD2 decimation meshes, and pre-fractured
shard collections, exporting `<prop>_intact.glb` and `<prop>_fractured.glb`.

Usage:
  blender --background --factory-startup --python tools/blender/generate_fracture_pair.py -- --prop wood_crate --out-dir game/assets/props
"""

from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def create_material(name: str, rgba: tuple[float, float, float, float], roughness: float = 0.65):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def build_wood_crate() -> list:
    objs = []
    wood_mat = create_material("Wood_Stylized", (0.46, 0.28, 0.14, 1.0), 0.72)
    trim_mat = create_material("Wood_Trim", (0.28, 0.18, 0.10, 1.0), 0.55)

    bpy.ops.mesh.primitive_cube_add(size=1.1, location=(0.0, 0.55, 0.0))
    body = bpy.context.active_object
    body.name = "CrateCore"
    body.data.materials.append(wood_mat)
    bevel = body.modifiers.new(name="Bevel", type="BEVEL")
    bevel.width = 0.04
    bevel.segments = 2
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    objs.append(body)

    # Stylized top & bottom reinforcement bands
    for z_off, tag in [(0.14, "BandBottom"), (0.96, "BandTop")]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, z_off, 0.0))
        band = bpy.context.active_object
        band.name = tag
        band.scale = (1.16, 0.14, 1.16)
        bpy.ops.object.transform_apply(scale=True)
        band.data.materials.append(trim_mat)
        objs.append(band)

    return objs


def build_masonry_archway() -> list:
    objs = []
    stone_mat = create_material("Stone_Stylized", (0.48, 0.46, 0.56, 1.0), 0.70)

    for x_off, tag in [(-1.45, "LeftPillar"), (1.45, "RightPillar")]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_off, 1.6, 0.0))
        pillar = bpy.context.active_object
        pillar.name = tag
        pillar.scale = (0.75, 3.2, 0.75)
        bpy.ops.object.transform_apply(scale=True)
        pillar.data.materials.append(stone_mat)
        bevel = pillar.modifiers.new(name="Bevel", type="BEVEL")
        bevel.width = 0.05
        bevel.segments = 2
        bpy.ops.object.modifier_apply(modifier=bevel.name)
        objs.append(pillar)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 3.4, 0.0))
    lintel = bpy.context.active_object
    lintel.name = "KeystoneLintel"
    lintel.scale = (3.6, 0.8, 0.85)
    bpy.ops.object.transform_apply(scale=True)
    lintel.data.materials.append(stone_mat)
    bevel = lintel.modifiers.new(name="Bevel", type="BEVEL")
    bevel.width = 0.06
    bevel.segments = 2
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    objs.append(lintel)
    return objs


def build_arcane_crystal_seal() -> list:
    crystal_mat = create_material("ArcaneCrystal", (0.52, 0.22, 0.92, 1.0), 0.18)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.68, location=(0.0, 1.2, 0.0))
    crystal = bpy.context.active_object
    crystal.name = "CrystalSeal"
    crystal.scale = (0.85, 1.85, 0.85)
    bpy.ops.object.transform_apply(scale=True)
    crystal.data.materials.append(crystal_mat)
    return [crystal]


def join_objects(objs: list, name: str):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = name
    return joined


def generate_lods(base_obj, ratios: tuple[float, float] = (0.6, 0.3)) -> list:
    lods = []
    for idx, ratio in enumerate(ratios, start=1):
        dup = base_obj.copy()
        dup.data = base_obj.data.copy()
        dup.name = f"{base_obj.name}_LOD{idx}"
        bpy.context.collection.objects.link(dup)
        dec = dup.modifiers.new(name="Decimate", type="DECIMATE")
        dec.ratio = ratio
        bpy.context.view_layer.objects.active = dup
        bpy.ops.object.modifier_apply(modifier=dec.name)
        lods.append(dup)
    return lods


def fracture_into_shards(source_obj, shard_count: int = 8, seed: int = 42) -> list:
    """Create deterministic pre-fractured rigid-body shards via bmesh bisect."""
    rng = random.Random(seed)
    shards = [source_obj.copy()]
    shards[0].data = source_obj.data.copy()
    shards[0].name = f"{source_obj.name}_Shard_00"
    bpy.context.collection.objects.link(shards[0])

    cuts = max(1, int(math.ceil(math.log2(shard_count))))
    for _ in range(cuts):
        next_batch = []
        for piece in shards:
            if len(shards) + len(next_batch) >= shard_count:
                next_batch.append(piece)
                continue
            bm_pos = bmesh.new()
            bm_pos.from_mesh(piece.data)
            bm_neg = bm_pos.copy()

            center = sum((v.co for v in bm_pos.verts), start=piece.location * 0.0) / max(len(bm_pos.verts), 1)
            normal = (
                rng.uniform(-1.0, 1.0),
                rng.uniform(-1.0, 1.0),
                rng.uniform(-1.0, 1.0),
            )
            norm_len = math.sqrt(sum(c * c for c in normal)) or 1.0
            normal_vec = (normal[0] / norm_len, normal[1] / norm_len, normal[2] / norm_len)

            bmesh.ops.bisect_plane(
                bm_pos,
                geom=bm_pos.verts[:] + bm_pos.edges[:] + bm_pos.faces[:],
                plane_co=center,
                plane_no=normal_vec,
                clear_inner=True,
                clear_outer=False,
            )
            bmesh.ops.holes_fill(bm_pos, edges=[e for e in bm_pos.edges if e.is_boundary])

            bmesh.ops.bisect_plane(
                bm_neg,
                geom=bm_neg.verts[:] + bm_neg.edges[:] + bm_neg.faces[:],
                plane_co=center,
                plane_no=normal_vec,
                clear_inner=False,
                clear_outer=True,
            )
            bmesh.ops.holes_fill(bm_neg, edges=[e for e in bm_neg.edges if e.is_boundary])

            if len(bm_pos.verts) >= 4 and len(bm_neg.verts) >= 4:
                bm_pos.to_mesh(piece.data)
                piece.data.update()
                bm_pos.free()

                other = piece.copy()
                other.data = bpy.data.meshes.new(f"{piece.name}_split")
                bm_neg.to_mesh(other.data)
                other.data.update()
                bm_neg.free()
                bpy.context.collection.objects.link(other)
                next_batch.extend([piece, other])
            else:
                bm_pos.free()
                bm_neg.free()
                next_batch.append(piece)
        shards = next_batch

    for idx, shard in enumerate(shards):
        shard.name = f"{source_obj.name}_Shard_{idx:02d}"
    return shards


def export_selected_glb(objs: list, out_path: Path) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        use_selection=True,
        export_format="GLB",
        export_apply=True,
    )


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Generate intact + fractured GLB pairs.")
    parser.add_argument(
        "--prop",
        required=True,
        choices=["wood_crate", "masonry_archway", "arcane_crystal_seal"],
    )
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)

    clear_scene()
    builders = {
        "wood_crate": (build_wood_crate, 8),
        "masonry_archway": (build_masonry_archway, 14),
        "arcane_crystal_seal": (build_arcane_crystal_seal, 10),
    }
    builder_fn, shard_count = builders[args.prop]
    raw_objs = builder_fn()
    intact_lod0 = join_objects(raw_objs, f"{args.prop}_LOD0")
    lods = generate_lods(intact_lod0)

    out_dir = Path(args.out_dir)
    export_selected_glb([intact_lod0] + lods, out_dir / f"{args.prop}_intact.glb")

    for lod in lods:
        bpy.data.objects.remove(lod, do_unlink=True)

    shards = fracture_into_shards(intact_lod0, shard_count=shard_count)
    export_selected_glb(shards, out_dir / f"{args.prop}_fractured.glb")
    print(f"[blender] Exported {args.prop}_intact.glb & {args.prop}_fractured.glb ({len(shards)} shards)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
