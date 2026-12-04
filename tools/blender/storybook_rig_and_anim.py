"""Shared Blender 5.2+ skeletal rigging & 8-clip Bezier animation module for Project AetherSpire.

Converts any collection of sculpted character meshes (+Z up, +Y forward, z=0 at feet) into:
  1. A hierarchical Armature ('CharacterArmature' -> Godot Skeleton3D)
  2. A single cleanly skinned CharacterMesh with smooth anatomical vertex-group weights
     (rigid weights for hats/heads and held weapons, smooth blends across torso/limbs/cloaks)
  3. 8 fluid, Bezier-eased skeletal Action clips pushed to NLA tracks (-> Godot AnimationPlayer):
     Idle, Walk, Run, Jump, Dash, Cast, HitReact, Defeat
"""

from __future__ import annotations

import math

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

# Role IDs stored in temporary integer vertex attribute before joining meshes
ROLE_AUTO = 0
ROLE_HEAD = 1
ROLE_WEAPON_R = 2
ROLE_CLOAK = 3
ROLE_CHEST = 4
ROLE_ARM_L = 5
ROLE_ARM_R = 6
ROLE_LEG_L = 7
ROLE_LEG_R = 8

BONE_NAMES = [
    "Root",
    "Pelvis",
    "Spine",
    "Chest",
    "Neck",
    "Head",
    "UpperArm.L",
    "Forearm.L",
    "Hand.L",
    "UpperArm.R",
    "Forearm.R",
    "Hand.R",
    "Weapon.R",
    "Thigh.L",
    "Shin.L",
    "Foot.L",
    "Thigh.R",
    "Shin.R",
    "Foot.R",
    "Cloak",
]


def _classify_mesh_role(name: str) -> int:
    lo = name.lower()
    # Back-mounted scabbards/swords/packs stay rigid on Chest
    if any(k in lo for k in ("scabbard", "sheath", "spore_sword", "greatsword", "back_sword", "backblade", "backpack", "pack", "gear", "cog")):
        return ROLE_CHEST
    # Held right-hand weapons stay rigid on Weapon.R
    if any(k in lo for k in ("staff", "glaive", "broom", "hammer", "maul", "sceptre", "lantern", "crook", "chain", "halberd", "blade", "bristle", "astro")):
        return ROLE_WEAPON_R
    # Head & hat accessories stay rigid on Head
    if any(k in lo for k in ("hat", "cap", "gill", "head", "face", "eye", "beak", "hood", "mask", "beard", "goggle", "antler", "horn", "crown", "halo")):
        return ROLE_HEAD
    # Cloak, cape, scarf, feather mantle sway from Chest -> Cloak
    if any(k in lo for k in ("cloak", "cape", "scarf", "tail", "mantle", "feather")):
        return ROLE_CLOAK
    # Explicit left/right limbs
    if any(k in lo for k in ("arm", "sleeve", "glove", "hand", "bandage", "pauldron", "claw")):
        if lo.endswith("_l") or "_l_" in lo or "left" in lo:
            return ROLE_ARM_L
        if lo.endswith("_r") or "_r_" in lo or "right" in lo:
            return ROLE_ARM_R
    if any(k in lo for k in ("leg", "boot", "greave", "thigh", "knee", "foot", "shin")):
        if lo.endswith("_l") or "_l_" in lo or "left" in lo:
            return ROLE_LEG_L
        if lo.endswith("_r") or "_r_" in lo or "right" in lo:
            return ROLE_LEG_R
    return ROLE_AUTO


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if abs(edge1 - edge0) < 1e-6:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _compute_bounds(mesh_objs: list) -> tuple[float, float, float]:
    z_min = 1e9
    z_max = -1e9
    x_max = 0.25
    for obj in mesh_objs:
        mw = obj.matrix_world
        for corner in obj.bound_box:
            wc = mw @ Vector(corner)
            z_min = min(z_min, wc.z)
            z_max = max(z_max, wc.z)
            x_max = max(x_max, abs(wc.x))
    if z_min > z_max:
        return 0.0, 1.8, 0.4
    return z_min, z_max, x_max


def _create_armature(h: float, archetype: str):
    if archetype == "stout":
        j = {
            "pelvis": 0.34 * h,
            "spine": 0.45 * h,
            "chest": 0.56 * h,
            "neck": 0.65 * h,
            "head_top": 0.90 * h,
            "sh_x": 0.22 * h,
            "sh_z": 0.56 * h,
            "el_z": 0.45 * h,
            "wr_z": 0.34 * h,
            "hp_x": 0.12 * h,
            "kn_z": 0.18 * h,
            "an_z": 0.05 * h,
        }
    elif archetype == "floating":
        j = {
            "pelvis": 0.44 * h,
            "spine": 0.56 * h,
            "chest": 0.70 * h,
            "neck": 0.79 * h,
            "head_top": 0.95 * h,
            "sh_x": 0.18 * h,
            "sh_z": 0.70 * h,
            "el_z": 0.57 * h,
            "wr_z": 0.46 * h,
            "hp_x": 0.09 * h,
            "kn_z": 0.24 * h,
            "an_z": 0.08 * h,
        }
    else:  # "tall"
        j = {
            "pelvis": 0.46 * h,
            "spine": 0.56 * h,
            "chest": 0.69 * h,
            "neck": 0.78 * h,
            "head_top": 0.94 * h,
            "sh_x": 0.17 * h,
            "sh_z": 0.71 * h,
            "el_z": 0.58 * h,
            "wr_z": 0.46 * h,
            "hp_x": 0.09 * h,
            "kn_z": 0.24 * h,
            "an_z": 0.05 * h,
        }

    arm_data = bpy.data.armatures.new("CharacterArmatureData")
    arm_obj = bpy.data.objects.new("CharacterArmature", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    eb = arm_data.edit_bones

    def add_bone(name: str, head: tuple, tail: tuple, parent_name: str | None = None, connected: bool = False):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.roll = 0.0
        if parent_name is not None:
            b.parent = eb[parent_name]
            b.use_connect = connected
        return b

    # Spine chain (all pointing +Z: negative X rotation leans FORWARD +Y)
    add_bone("Root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.12 * h))
    add_bone("Pelvis", (0.0, 0.0, j["pelvis"]), (0.0, 0.0, j["spine"]), "Root", False)
    add_bone("Spine", (0.0, 0.0, j["spine"]), (0.0, 0.0, j["chest"]), "Pelvis", True)
    add_bone("Chest", (0.0, 0.0, j["chest"]), (0.0, 0.0, j["neck"]), "Spine", True)
    add_bone("Neck", (0.0, 0.0, j["neck"]), (0.0, 0.0, j["neck"] + 0.06 * h), "Chest", True)
    add_bone("Head", (0.0, 0.0, j["neck"] + 0.06 * h), (0.0, 0.0, j["head_top"]), "Neck", True)

    # Arms (pointing -Z: positive X rotation swings FORWARD +Y, Forearm +X bends elbow forward)
    sx = j["sh_x"]
    add_bone("UpperArm.L", (-sx, 0.0, j["sh_z"]), (-sx * 1.12, 0.0, j["el_z"]), "Chest", False)
    add_bone("Forearm.L", (-sx * 1.12, 0.0, j["el_z"]), (-sx * 1.18, 0.02 * h, j["wr_z"]), "UpperArm.L", True)
    add_bone("Hand.L", (-sx * 1.18, 0.02 * h, j["wr_z"]), (-sx * 1.20, 0.03 * h, j["wr_z"] - 0.08 * h), "Forearm.L", True)

    add_bone("UpperArm.R", (sx, 0.0, j["sh_z"]), (sx * 1.12, 0.0, j["el_z"]), "Chest", False)
    add_bone("Forearm.R", (sx * 1.12, 0.0, j["el_z"]), (sx * 1.18, 0.02 * h, j["wr_z"]), "UpperArm.R", True)
    add_bone("Hand.R", (sx * 1.18, 0.02 * h, j["wr_z"]), (sx * 1.20, 0.03 * h, j["wr_z"] - 0.08 * h), "Forearm.R", True)
    add_bone("Weapon.R", (sx * 1.20, 0.04 * h, j["wr_z"]), (sx * 1.20, 0.04 * h, j["wr_z"] + 0.25 * h), "Hand.R", False)

    # Legs (pointing -Z: positive X rotation swings leg FORWARD +Y, Shin -X bends knee back!)
    hx = j["hp_x"]
    add_bone("Thigh.L", (-hx, 0.0, j["pelvis"]), (-hx, 0.0, j["kn_z"]), "Pelvis", False)
    add_bone("Shin.L", (-hx, 0.0, j["kn_z"]), (-hx, 0.0, j["an_z"]), "Thigh.L", True)
    add_bone("Foot.L", (-hx, 0.0, j["an_z"]), (-hx, 0.08 * h, 0.0), "Shin.L", True)

    add_bone("Thigh.R", (hx, 0.0, j["pelvis"]), (hx, 0.0, j["kn_z"]), "Pelvis", False)
    add_bone("Shin.R", (hx, 0.0, j["kn_z"]), (hx, 0.0, j["an_z"]), "Thigh.R", True)
    add_bone("Foot.R", (hx, 0.0, j["an_z"]), (hx, 0.08 * h, 0.0), "Shin.R", True)

    # Secondary Cloak/Cape bone behind Chest (pointing down-back: negative X flares further back)
    add_bone("Cloak", (0.0, -0.09 * h, j["chest"]), (0.0, -0.15 * h, j["pelvis"] * 0.45), "Chest", False)

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj, j


def _join_and_skin(mesh_objs: list, arm_obj, j: dict, h: float):
    # Apply transforms and store per-vertex role before joining
    for obj in mesh_objs:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

        role = _classify_mesh_role(obj.name)
        mesh = obj.data
        attr = mesh.attributes.get("_rig_role")
        if attr is None:
            attr = mesh.attributes.new(name="_rig_role", type="INT", domain="POINT")
        n_v = len(mesh.vertices)
        attr.data.foreach_set("value", [role] * n_v)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in mesh_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    if len(mesh_objs) > 1:
        bpy.ops.object.join()

    char_mesh_obj = bpy.context.active_object
    char_mesh_obj.name = "CharacterMesh"
    mesh = char_mesh_obj.data

    # Create vertex groups matching all bones
    vgroups = {bn: char_mesh_obj.vertex_groups.new(name=bn) for bn in BONE_NAMES}

    n_verts = len(mesh.vertices)
    roles = [ROLE_AUTO] * n_verts
    role_attr = mesh.attributes.get("_rig_role")
    if role_attr is not None:
        role_attr.data.foreach_get("value", roles)
        mesh.attributes.remove(role_attr)

    pelvis_z = j["pelvis"]
    spine_z = j["spine"]
    chest_z = j["chest"]
    neck_z = j["neck"]
    sh_x = j["sh_x"]
    sh_z = j["sh_z"]
    el_z = j["el_z"]
    wr_z = j["wr_z"]
    kn_z = j["kn_z"]
    an_z = j["an_z"]
    blend = 0.065 * h

    def assign(vi: int, weights: dict[str, float]) -> None:
        total = sum(v for v in weights.values() if v > 1e-4)
        if total <= 1e-4:
            vgroups["Pelvis"].add([vi], 1.0, "REPLACE")
            return
        for bn, w in weights.items():
            if w > 1e-4:
                vgroups[bn].add([vi], w / total, "REPLACE")

    for vi, vert in enumerate(mesh.vertices):
        x, y, z = vert.co.x, vert.co.y, vert.co.z
        role = roles[vi]

        if role == ROLE_HEAD:
            assign(vi, {"Head": 1.0})
            continue
        if role == ROLE_WEAPON_R:
            assign(vi, {"Weapon.R": 1.0})
            continue
        if role == ROLE_CHEST:
            assign(vi, {"Chest": 1.0})
            continue
        if role == ROLE_CLOAK:
            t = _smoothstep(chest_z, pelvis_z * 0.4, z)
            assign(vi, {"Chest": 1.0 - t * 0.85, "Cloak": t * 0.85})
            continue

        # Left/Right arms (explicit or spatial outer-upper zone)
        if role == ROLE_ARM_L or (role == ROLE_AUTO and x < -sh_x * 0.82 and z >= wr_z - 0.10 * h and z <= neck_z):
            t_el = _smoothstep(el_z + blend, el_z - blend, z)
            t_wr = _smoothstep(wr_z + blend * 0.7, wr_z - blend * 0.7, z)
            w_up = 1.0 - t_el
            w_fo = t_el * (1.0 - t_wr)
            w_ha = t_wr
            # Slight shoulder blend into Chest near the body
            t_sh = _smoothstep(-sh_x * 0.72, -sh_x * 1.05, x)
            assign(vi, {"Chest": (1.0 - t_sh) * 0.35, "UpperArm.L": w_up * (0.65 + 0.35 * t_sh), "Forearm.L": w_fo, "Hand.L": w_ha})
            continue

        if role == ROLE_ARM_R or (role == ROLE_AUTO and x > sh_x * 0.82 and z >= wr_z - 0.10 * h and z <= neck_z):
            t_el = _smoothstep(el_z + blend, el_z - blend, z)
            t_wr = _smoothstep(wr_z + blend * 0.7, wr_z - blend * 0.7, z)
            w_up = 1.0 - t_el
            w_fo = t_el * (1.0 - t_wr)
            w_ha = t_wr
            t_sh = _smoothstep(sh_x * 0.72, sh_x * 1.05, x)
            assign(vi, {"Chest": (1.0 - t_sh) * 0.35, "UpperArm.R": w_up * (0.65 + 0.35 * t_sh), "Forearm.R": w_fo, "Hand.R": w_ha})
            continue

        # Left/Right legs (explicit or spatial below pelvis)
        if role == ROLE_LEG_L or role == ROLE_LEG_R or (role == ROLE_AUTO and z < pelvis_z):
            side = ".L" if (role == ROLE_LEG_L or (role == ROLE_AUTO and x < 0.0)) else ".R"
            t_pelv = _smoothstep(pelvis_z + blend * 0.5, pelvis_z - blend * 1.2, z)
            t_kn = _smoothstep(kn_z + blend, kn_z - blend, z)
            t_an = _smoothstep(an_z + blend * 0.6, an_z - blend * 0.6, z)
            w_th = t_pelv * (1.0 - t_kn)
            w_sh = t_kn * (1.0 - t_an)
            w_ft = t_an
            assign(vi, {"Pelvis": 1.0 - t_pelv, "Thigh" + side: w_th, "Shin" + side: w_sh, "Foot" + side: w_ft})
            continue

        # Upper head zone fallback
        if z > neck_z + 0.03 * h:
            t_hd = _smoothstep(neck_z, neck_z + 0.08 * h, z)
            assign(vi, {"Neck": 1.0 - t_hd, "Head": t_hd})
            continue

        # Torso vertical spine chain blend (Pelvis -> Spine -> Chest -> Neck)
        if z < spine_z:
            t = _smoothstep(pelvis_z, spine_z, z)
            assign(vi, {"Pelvis": 1.0 - t, "Spine": t})
        elif z < chest_z:
            t = _smoothstep(spine_z, chest_z, z)
            assign(vi, {"Spine": 1.0 - t, "Chest": t})
        else:
            t = _smoothstep(chest_z, neck_z, z)
            assign(vi, {"Chest": 1.0 - t, "Neck": t})

    # Parent mesh to armature and bind ARMATURE modifier
    char_mesh_obj.parent = arm_obj
    mod = char_mesh_obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    return char_mesh_obj


def _bake_animations(arm_obj, h: float) -> None:
    bpy.context.scene.render.fps = 30
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")

    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"

    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()

    def reset_pose() -> None:
        for pb in arm_obj.pose.bones:
            pb.location = (0.0, 0.0, 0.0)
            pb.rotation_euler = (0.0, 0.0, 0.0)
            pb.scale = (1.0, 1.0, 1.0)

    def build_clip(name: str, end_frame: int, keyframes: list[tuple[int, tuple[float, float, float], dict[str, tuple[float, float, float]]]]) -> None:
        act = bpy.data.actions.new(name=name)
        arm_obj.animation_data.action = act
        reset_pose()

        # Track which bones are animated in this clip so we key neutral (0,0,0) on all of them
        used_bones: set[str] = {"Pelvis"}
        for _, _, rots in keyframes:
            used_bones.update(rots.keys())

        for frame, pelv_loc, rots in keyframes:
            bpy.context.scene.frame_set(frame)
            reset_pose()
            pb_pelv = arm_obj.pose.bones["Pelvis"]
            pb_pelv.location = (pelv_loc[0] * h, pelv_loc[1] * h, pelv_loc[2] * h)
            pb_pelv.keyframe_insert(data_path="location", frame=frame)
            for bn in used_bones:
                pb = arm_obj.pose.bones.get(bn)
                if pb is None:
                    continue
                deg = rots.get(bn, (0.0, 0.0, 0.0))
                pb.rotation_euler = Euler((math.radians(deg[0]), math.radians(deg[1]), math.radians(deg[2])), "XYZ")
                pb.keyframe_insert(data_path="rotation_euler", frame=frame)

        # Push action to an NLA track for glTF 2.0 multi-clip export
        track = arm_obj.animation_data.nla_tracks.new()
        track.name = name
        strip = track.strips.new(name, 1, act)
        strip.action_frame_start = 1
        strip.action_frame_end = end_frame

    # 1. Idle (2.4s loop, frames 1..72) — gentle breathing, soft weight shift & weapon sway
    build_clip("Idle", 72, [
        (1,  (0.0, 0.0, 0.0),    {"Spine": (-2, 0, 0), "Chest": (1, 0, 0), "Head": (1, 0, 0), "UpperArm.L": (4, 0, -4), "Forearm.L": (12, 0, 0), "UpperArm.R": (6, 0, 4), "Forearm.R": (16, 0, 0), "Weapon.R": (2, 0, 0), "Cloak": (-4, 0, 0)}),
        (24, (0.0, 0.012, 0.0),  {"Spine": (2, 2, 0),  "Chest": (3, 2, 0), "Head": (-2, -3, 2), "UpperArm.L": (7, 0, -6), "Forearm.L": (16, 0, 0), "UpperArm.R": (10, 0, 6), "Forearm.R": (20, 0, 0), "Weapon.R": (5, 2, 0), "Cloak": (-7, 0, 2)}),
        (48, (0.0, -0.008, 0.0), {"Spine": (-3, -2, 0),"Chest": (0, -2, 0),"Head": (2, 3, -2), "UpperArm.L": (2, 0, -3), "Forearm.L": (10, 0, 0), "UpperArm.R": (4, 0, 3), "Forearm.R": (14, 0, 0), "Weapon.R": (0, -2, 0), "Cloak": (-2, 0, -2)}),
        (72, (0.0, 0.0, 0.0),    {"Spine": (-2, 0, 0), "Chest": (1, 0, 0), "Head": (1, 0, 0), "UpperArm.L": (4, 0, -4), "Forearm.L": (12, 0, 0), "UpperArm.R": (6, 0, 4), "Forearm.R": (16, 0, 0), "Weapon.R": (2, 0, 0), "Cloak": (-4, 0, 0)}),
    ])

    # 2. Walk (0.87s loop, frames 1..26) — grounded 2-step stride with knee bend & counter-twist
    build_clip("Walk", 26, [
        (1,  (0.0, 0.0, 0.0),    {"Pelvis": (0, 6, 0),  "Spine": (-5, -4, 0), "Chest": (-3, -6, 0), "Head": (5, 4, 0),
                                  "Thigh.L": (24, 0, 0), "Shin.L": (-8, 0, 0), "Foot.L": (-10, 0, 0),
                                  "Thigh.R": (-20, 0, 0),"Shin.R": (-16, 0, 0),"Foot.R": (12, 0, 0),
                                  "UpperArm.L": (-16, 0, -4), "Forearm.L": (18, 0, 0),
                                  "UpperArm.R": (20, 0, 4),   "Forearm.R": (24, 0, 0), "Weapon.R": (-6, 0, 0), "Cloak": (-12, 0, 3)}),
        (7,  (0.0, -0.022, 0.0), {"Pelvis": (0, 0, 2),  "Spine": (-6, 0, -2), "Chest": (-4, 0, 0),  "Head": (6, 0, 0),
                                  "Thigh.L": (8, 0, 0),  "Shin.L": (-14, 0, 0), "Foot.L": (4, 0, 0),
                                  "Thigh.R": (6, 0, 0),  "Shin.R": (-42, 0, 0), "Foot.R": (16, 0, 0),
                                  "UpperArm.L": (0, 0, -4),   "Forearm.L": (22, 0, 0),
                                  "UpperArm.R": (4, 0, 4),    "Forearm.R": (26, 0, 0), "Weapon.R": (-2, 0, 0), "Cloak": (-16, 0, 0)}),
        (14, (0.0, 0.0, 0.0),    {"Pelvis": (0, -6, 0), "Spine": (-5, 4, 0),  "Chest": (-3, 6, 0),  "Head": (5, -4, 0),
                                  "Thigh.L": (-20, 0, 0),"Shin.L": (-16, 0, 0), "Foot.L": (12, 0, 0),
                                  "Thigh.R": (24, 0, 0), "Shin.R": (-8, 0, 0),  "Foot.R": (-10, 0, 0),
                                  "UpperArm.L": (20, 0, -4),  "Forearm.L": (24, 0, 0),
                                  "UpperArm.R": (-14, 0, 4),  "Forearm.R": (20, 0, 0), "Weapon.R": (6, 0, 0),  "Cloak": (-12, 0, -3)}),
        (20, (0.0, -0.022, 0.0), {"Pelvis": (0, 0, -2), "Spine": (-6, 0, 2),  "Chest": (-4, 0, 0),  "Head": (6, 0, 0),
                                  "Thigh.L": (6, 0, 0),  "Shin.L": (-42, 0, 0), "Foot.L": (16, 0, 0),
                                  "Thigh.R": (8, 0, 0),  "Shin.R": (-14, 0, 0), "Foot.R": (4, 0, 0),
                                  "UpperArm.L": (4, 0, -4),   "Forearm.L": (22, 0, 0),
                                  "UpperArm.R": (0, 0, 4),    "Forearm.R": (24, 0, 0), "Weapon.R": (2, 0, 0),  "Cloak": (-16, 0, 0)}),
        (26, (0.0, 0.0, 0.0),    {"Pelvis": (0, 6, 0),  "Spine": (-5, -4, 0), "Chest": (-3, -6, 0), "Head": (5, 4, 0),
                                  "Thigh.L": (24, 0, 0), "Shin.L": (-8, 0, 0), "Foot.L": (-10, 0, 0),
                                  "Thigh.R": (-20, 0, 0),"Shin.R": (-16, 0, 0),"Foot.R": (12, 0, 0),
                                  "UpperArm.L": (-16, 0, -4), "Forearm.L": (18, 0, 0),
                                  "UpperArm.R": (20, 0, 4),   "Forearm.R": (24, 0, 0), "Weapon.R": (-6, 0, 0), "Cloak": (-12, 0, 3)}),
    ])

    # 3. Run (0.60s loop, frames 1..18) — athletic forward lean, high knee lift, vigorous arm pump
    build_clip("Run", 18, [
        (1,  (0.0, 0.015, 0.0),  {"Pelvis": (-4, 10, 0), "Spine": (-12, -6, 0), "Chest": (-8, -10, 0), "Head": (14, 8, 0),
                                  "Thigh.L": (42, 0, 0),  "Shin.L": (-16, 0, 0), "Foot.L": (-12, 0, 0),
                                  "Thigh.R": (-34, 0, 0), "Shin.R": (-32, 0, 0), "Foot.R": (22, 0, 0),
                                  "UpperArm.L": (-34, 0, -6), "Forearm.L": (56, 0, 0),
                                  "UpperArm.R": (36, 0, 6),   "Forearm.R": (62, 0, 0), "Weapon.R": (-18, 0, 0), "Cloak": (-28, 0, 5)}),
        (5,  (0.0, -0.035, 0.0), {"Pelvis": (-4, 0, 3),  "Spine": (-14, 0, -3), "Chest": (-8, 0, 0),   "Head": (15, 0, 0),
                                  "Thigh.L": (14, 0, 0),  "Shin.L": (-26, 0, 0), "Foot.L": (8, 0, 0),
                                  "Thigh.R": (18, 0, 0),  "Shin.R": (-68, 0, 0), "Foot.R": (24, 0, 0),
                                  "UpperArm.L": (4, 0, -6),   "Forearm.L": (64, 0, 0),
                                  "UpperArm.R": (6, 0, 6),    "Forearm.R": (66, 0, 0), "Weapon.R": (-14, 0, 0), "Cloak": (-34, 0, 0)}),
        (10, (0.0, 0.015, 0.0),  {"Pelvis": (-4, -10, 0),"Spine": (-12, 6, 0),  "Chest": (-8, 10, 0),  "Head": (14, -8, 0),
                                  "Thigh.L": (-34, 0, 0), "Shin.L": (-32, 0, 0), "Foot.L": (22, 0, 0),
                                  "Thigh.R": (42, 0, 0),  "Shin.R": (-16, 0, 0), "Foot.R": (-12, 0, 0),
                                  "UpperArm.L": (36, 0, -6),  "Forearm.L": (62, 0, 0),
                                  "UpperArm.R": (-30, 0, 6),  "Forearm.R": (54, 0, 0), "Weapon.R": (-8, 0, 0),  "Cloak": (-28, 0, -5)}),
        (14, (0.0, -0.035, 0.0), {"Pelvis": (-4, 0, -3), "Spine": (-14, 0, 3),  "Chest": (-8, 0, 0),   "Head": (15, 0, 0),
                                  "Thigh.L": (18, 0, 0),  "Shin.L": (-68, 0, 0), "Foot.L": (24, 0, 0),
                                  "Thigh.R": (14, 0, 0),  "Shin.R": (-26, 0, 0), "Foot.R": (8, 0, 0),
                                  "UpperArm.L": (6, 0, -6),   "Forearm.L": (64, 0, 0),
                                  "UpperArm.R": (4, 0, 6),    "Forearm.R": (62, 0, 0), "Weapon.R": (-14, 0, 0), "Cloak": (-34, 0, 0)}),
        (18, (0.0, 0.015, 0.0),  {"Pelvis": (-4, 10, 0), "Spine": (-12, -6, 0), "Chest": (-8, -10, 0), "Head": (14, 8, 0),
                                  "Thigh.L": (42, 0, 0),  "Shin.L": (-16, 0, 0), "Foot.L": (-12, 0, 0),
                                  "Thigh.R": (-34, 0, 0), "Shin.R": (-32, 0, 0), "Foot.R": (22, 0, 0),
                                  "UpperArm.L": (-34, 0, -6), "Forearm.L": (56, 0, 0),
                                  "UpperArm.R": (36, 0, 6),   "Forearm.R": (62, 0, 0), "Weapon.R": (-18, 0, 0), "Cloak": (-28, 0, 5)}),
    ])

    # 4. Jump (0.67s loopable airborne hang, frames 1..20)
    build_clip("Jump", 20, [
        (1,  (0.0, 0.03, 0.0),  {"Spine": (-8, 0, 0), "Chest": (-4, 0, 0), "Head": (6, 0, 0),
                                 "Thigh.L": (32, 0, 0), "Shin.L": (-48, 0, 0), "Foot.L": (22, 0, 0),
                                 "Thigh.R": (14, 0, 0), "Shin.R": (-26, 0, 0), "Foot.R": (18, 0, 0),
                                 "UpperArm.L": (24, 0, -28), "Forearm.L": (36, 0, 0),
                                 "UpperArm.R": (28, 0, 24),  "Forearm.R": (32, 0, 0), "Weapon.R": (-12, 0, 0), "Cloak": (-36, 0, 0)}),
        (10, (0.0, 0.05, 0.0),  {"Spine": (-10, 0, 0), "Chest": (-6, 0, 0), "Head": (8, 0, 0),
                                 "Thigh.L": (38, 0, 0), "Shin.L": (-54, 0, 0), "Foot.L": (26, 0, 0),
                                 "Thigh.R": (20, 0, 0), "Shin.R": (-34, 0, 0), "Foot.R": (22, 0, 0),
                                 "UpperArm.L": (32, 0, -34), "Forearm.L": (42, 0, 0),
                                 "UpperArm.R": (34, 0, 28),  "Forearm.R": (38, 0, 0), "Weapon.R": (-16, 0, 0), "Cloak": (-44, 0, 0)}),
        (20, (0.0, 0.03, 0.0),  {"Spine": (-8, 0, 0), "Chest": (-4, 0, 0), "Head": (6, 0, 0),
                                 "Thigh.L": (32, 0, 0), "Shin.L": (-48, 0, 0), "Foot.L": (22, 0, 0),
                                 "Thigh.R": (14, 0, 0), "Shin.R": (-26, 0, 0), "Foot.R": (18, 0, 0),
                                 "UpperArm.L": (24, 0, -28), "Forearm.L": (36, 0, 0),
                                 "UpperArm.R": (28, 0, 24),  "Forearm.R": (32, 0, 0), "Weapon.R": (-12, 0, 0), "Cloak": (-36, 0, 0)}),
    ])

    # 5. Dash (0.47s arcane glide, frames 1..14)
    build_clip("Dash", 14, [
        (1,  (0.0, -0.02, 0.0), {"Pelvis": (-10, 0, 0), "Spine": (-18, 0, 0), "Chest": (-14, 0, 0), "Head": (28, 0, 0),
                                 "Thigh.L": (26, 0, 0), "Shin.L": (-36, 0, 0),
                                 "Thigh.R": (-34, 0, 0),"Shin.R": (-24, 0, 0),
                                 "UpperArm.L": (-42, 0, -18), "Forearm.L": (18, 0, 0),
                                 "UpperArm.R": (-46, 0, 18),  "Forearm.R": (14, 0, 0), "Weapon.R": (-26, 0, 0), "Cloak": (-52, 0, 0)}),
        (14, (0.0, -0.02, 0.0), {"Pelvis": (-10, 0, 0), "Spine": (-18, 0, 0), "Chest": (-14, 0, 0), "Head": (28, 0, 0),
                                 "Thigh.L": (26, 0, 0), "Shin.L": (-36, 0, 0),
                                 "Thigh.R": (-34, 0, 0),"Shin.R": (-24, 0, 0),
                                 "UpperArm.L": (-42, 0, -18), "Forearm.L": (18, 0, 0),
                                 "UpperArm.R": (-46, 0, 18),  "Forearm.R": (14, 0, 0), "Weapon.R": (-26, 0, 0), "Cloak": (-52, 0, 0)}),
    ])

    # 6. Cast (0.60s dramatic 3-beat spellcast, frames 1..18)
    build_clip("Cast", 18, [
        (1,  (0.0, 0.0, 0.0),    {"Spine": (-2, 0, 0),  "Chest": (0, 0, 0),   "Head": (0, 0, 0),
                                  "UpperArm.L": (6, 0, -6),   "Forearm.L": (16, 0, 0),
                                  "UpperArm.R": (10, 0, 6),   "Forearm.R": (20, 0, 0), "Weapon.R": (0, 0, 0),  "Cloak": (-4, 0, 0)}),
        # Wind-up anticipation (pull right shoulder & staff back)
        (5,  (0.0, -0.03, 0.0),  {"Pelvis": (0, -10, 0),"Spine": (6, -12, 0), "Chest": (8, -18, 0), "Head": (-4, 16, 0),
                                  "Thigh.L": (12, 0, 0), "Shin.L": (-16, 0, 0), "Thigh.R": (-14, 0, 0), "Shin.R": (-12, 0, 0),
                                  "UpperArm.L": (22, 0, -18), "Forearm.L": (34, 0, 0),
                                  "UpperArm.R": (-38, 0, 26), "Forearm.R": (48, 0, 0), "Weapon.R": (-24, 0, 0), "Cloak": (-14, 0, 8)}),
        # Explosive spell release (snap torso forward, thrust staff/hand forward)
        (10, (0.0, 0.02, 0.0),   {"Pelvis": (-4, 12, 0),"Spine": (-12, 12, 0),"Chest": (-10, 20, 0),"Head": (12, -16, 0),
                                  "Thigh.L": (18, 0, 0), "Shin.L": (-14, 0, 0), "Thigh.R": (-18, 0, 0), "Shin.R": (-10, 0, 0),
                                  "UpperArm.L": (-26, 0, -20),"Forearm.L": (24, 0, 0),
                                  "UpperArm.R": (72, 0, 10),  "Forearm.R": (16, 0, 0), "Weapon.R": (28, 0, 0),  "Cloak": (-26, 0, -10)}),
        # Settle back to ready stance
        (18, (0.0, 0.0, 0.0),    {"Spine": (-2, 0, 0),  "Chest": (0, 0, 0),   "Head": (0, 0, 0),
                                  "UpperArm.L": (6, 0, -6),   "Forearm.L": (16, 0, 0),
                                  "UpperArm.R": (10, 0, 6),   "Forearm.R": (20, 0, 0), "Weapon.R": (0, 0, 0),  "Cloak": (-4, 0, 0)}),
    ])

    # 7. HitReact (0.40s crisp stagger recoil, frames 1..12)
    build_clip("HitReact", 12, [
        (1,  (0.0, 0.0, 0.0),    {"Spine": (0, 0, 0),   "Chest": (0, 0, 0),   "Head": (0, 0, 0), "UpperArm.L": (4, 0, -4), "UpperArm.R": (4, 0, 4)}),
        (4,  (0.0, -0.02, -0.04),{"Spine": (18, 0, 4),  "Chest": (16, -6, 0), "Head": (16, 4, 0),
                                  "UpperArm.L": (34, 0, -28), "Forearm.L": (48, 0, 0),
                                  "UpperArm.R": (28, 0, 28),  "Forearm.R": (44, 0, 0), "Cloak": (18, 0, 0)}),
        (12, (0.0, 0.0, 0.0),    {"Spine": (0, 0, 0),   "Chest": (0, 0, 0),   "Head": (0, 0, 0), "UpperArm.L": (4, 0, -4), "UpperArm.R": (4, 0, 4)}),
    ])

    # 8. Defeat (0.80s collapse, frames 1..24)
    build_clip("Defeat", 24, [
        (1,  (0.0, 0.0, 0.0),    {"Pelvis": (0, 0, 0),  "Spine": (0, 0, 0),   "Chest": (0, 0, 0),   "Head": (0, 0, 0),
                                  "Thigh.L": (0, 0, 0), "Shin.L": (0, 0, 0),  "Thigh.R": (0, 0, 0), "Shin.R": (0, 0, 0),
                                  "UpperArm.L": (0, 0, 0), "UpperArm.R": (0, 0, 0)}),
        (10, (0.0, -0.18, 0.0),  {"Pelvis": (-12, 0, 0),"Spine": (-16, 0, 0), "Chest": (-12, 0, 0), "Head": (-14, 0, 0),
                                  "Thigh.L": (46, 0, 0), "Shin.L": (-86, 0, 0),"Thigh.R": (42, 0, 0), "Shin.R": (-82, 0, 0),
                                  "UpperArm.L": (24, 0, -18), "UpperArm.R": (20, 0, 18)}),
        (24, (0.0, -0.40, 0.08), {"Pelvis": (-76, 0, 0),"Spine": (-12, 0, 0), "Chest": (-8, 0, 0),  "Head": (12, 0, 0),
                                  "Thigh.L": (24, 0, 0), "Shin.L": (-42, 0, 0),"Thigh.R": (20, 0, 0), "Shin.R": (-38, 0, 0),
                                  "UpperArm.L": (68, 0, -32), "UpperArm.R": (64, 0, 32), "Cloak": (-22, 0, 0)}),
    ])

    # Clear active action so glTF exports all NLA tracks cleanly
    arm_obj.animation_data.action = None
    reset_pose()
    bpy.ops.object.mode_set(mode="OBJECT")


def rig_and_animate_scene(mesh_objs: list, archetype: str = "tall") -> tuple:
    """Rigs all mesh_objs to a single Armature + skinned mesh with 8 NLA animations.
    Returns (arm_obj, char_mesh_obj)."""
    valid_meshes = [o for o in mesh_objs if o is not None and o.type == "MESH" and len(o.data.vertices) > 0]
    if not valid_meshes:
        raise RuntimeError("rig_and_animate_scene received no valid mesh objects")

    z_min, z_max, _x_max = _compute_bounds(valid_meshes)
    if abs(z_min) > 0.005:
        for obj in valid_meshes:
            obj.location.z -= z_min
        z_max -= z_min
        z_min = 0.0

    h = max(0.6, z_max - z_min)
    arm_obj, joints = _create_armature(h, archetype)
    char_mesh_obj = _join_and_skin(valid_meshes, arm_obj, joints, h)
    _bake_animations(arm_obj, h)
    return arm_obj, char_mesh_obj
