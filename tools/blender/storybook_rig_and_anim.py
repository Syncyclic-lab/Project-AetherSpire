"""Shared Blender 5.2+ skeletal rigging & 10-clip Bezier animation module for Project AetherSpire.

Converts any collection of sculpted character meshes (+Z up, +Y forward, z=0 at feet) into:
  1. A 26-bone hierarchical Armature ('CharacterArmature' -> Godot Skeleton3D) including
     HatTip, Shoulder.L/R clavicles, and Skirt.L/R/B billowing coat bones
  2. A single cleanly skinned CharacterMesh with smooth anatomical vertex-group weights
     (rigid weights for faces/accessories/held weapons, smooth blends across torso, limbs,
     witch hat tip, and coat skirts)
  3. 10 fluid, Bezier-eased skeletal Action clips pushed to NLA tracks (-> Godot AnimationPlayer):
     Idle, Walk, Run, Jump, Dash, Cast, CastPyre, CastFrost, HitReact, Defeat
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
ROLE_PELVIS = 9
ROLE_SKIRT = 10
ROLE_HAT_CROWN = 11
ROLE_SHOULDER_L = 12
ROLE_SHOULDER_R = 13

BONE_NAMES = [
    "Root",
    "Pelvis",
    "Spine",
    "Chest",
    "Neck",
    "Head",
    "HatTip",
    "Shoulder.L",
    "UpperArm.L",
    "Forearm.L",
    "Hand.L",
    "Shoulder.R",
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
    "Skirt.L",
    "Skirt.R",
    "Skirt.B",
]


def _has_side_token(lo: str, side: str) -> bool:
    return lo.endswith(f"_{side}") or f"_{side}_" in lo or lo.endswith(f"_{side}1") or lo.endswith(f"_{side}2") or lo.endswith(f"_{side}3")


def _classify_mesh_role(name: str) -> int:
    lo = name.lower()
    # Back-mounted scabbards/swords/packs & rigid collars/gorgets stay rigid on Chest
    if any(k in lo for k in ("scabbard", "sheath", "spore_sword", "greatsword", "back_sword", "backblade", "backpack", "pack", "gear", "cog", "gorget", "collar")):
        return ROLE_CHEST
    # Held right-hand weapons stay rigid on Weapon.R
    if any(k in lo for k in ("staff", "glaive", "broom", "hammer", "maul", "sceptre", "lantern", "crook", "chain", "halberd", "blade", "bristle", "astro")):
        return ROLE_WEAPON_R
    # Articulated witch/wizard hat crown & tip blend Head -> HatTip
    if any(k in lo for k in ("hatcrown", "hattip", "hatcone")):
        return ROLE_HAT_CROWN
    # Head & hat brim/band/face accessories stay rigid on Head
    if any(k in lo for k in ("hat", "cap", "gill", "head", "face", "eye", "beak", "hood", "mask", "beard", "goggle", "antler", "horn", "crown", "halo", "hair", "smirk")):
        return ROLE_HEAD
    # Coat skirts, tunics, shrouds, fur hems & hip tassets deform with Pelvis + Skirt.L/R/B (never leg bones)
    if any(k in lo for k in ("coat", "skirt", "hemshaggy", "tasset", "shroud", "tunic")):
        return ROLE_SKIRT
    # Cloak, cape, scarf, feather mantle sway from Chest -> Cloak
    if any(k in lo for k in ("cloak", "cape", "scarf", "tail", "mantle", "feather")):
        return ROLE_CLOAK
    # Explicit left/right legs (check before pouches so BW_ThighPouch_L rides Thigh.L)
    if any(k in lo for k in ("leg", "boot", "greave", "thigh", "knee", "foot", "shin")):
        if _has_side_token(lo, "l") or "left" in lo:
            return ROLE_LEG_L
        if _has_side_token(lo, "r") or "right" in lo:
            return ROLE_LEG_R
    # Waist belts, buckles, hip pouches & belt vials stay locked to Pelvis
    if any(k in lo for k in ("belt", "buckle", "pouch", "vial")):
        return ROLE_PELVIS
    # Explicit shoulder pauldrons & crimson mantle blend Chest -> Shoulder -> UpperArm
    if any(k in lo for k in ("pauldron", "crimsonshoulder", "shoulderbrooch", "shoulderball")):
        if _has_side_token(lo, "l") or "left" in lo:
            return ROLE_SHOULDER_L
        if _has_side_token(lo, "r") or "right" in lo:
            return ROLE_SHOULDER_R
    # Explicit left/right limbs
    if any(k in lo for k in ("arm", "sleeve", "glove", "hand", "bandage", "claw", "cuff", "vambrace", "bracer", "finger", "thumb", "palm")):
        if _has_side_token(lo, "l") or "left" in lo:
            return ROLE_ARM_L
        if _has_side_token(lo, "r") or "right" in lo:
            return ROLE_ARM_R
    return ROLE_AUTO


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if abs(edge1 - edge0) < 1e-6:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _compute_bounds(mesh_objs: list, exclude_weapons: bool = False) -> tuple[float, float, float]:
    z_min = 1e9
    z_max = -1e9
    x_max = 0.25
    filtered = [o for o in mesh_objs if not (exclude_weapons and _classify_mesh_role(o.name) == ROLE_WEAPON_R)]
    targets = filtered if filtered else mesh_objs
    for obj in targets:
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
    if archetype == "battlewitch":
        j = {
            "pelvis": 0.90,
            "spine": 1.07,
            "chest": 1.22,
            "neck": 1.34,
            "head": 1.41,
            "head_top": 1.62,
            "hat_x": -0.04,
            "hat_y": -0.02,
            "hat_mid": 1.70,
            "hat_top": 1.98,
            "sh_x": 0.215,
            "sh_z": 1.26,
            "el_x": 0.295,
            "el_y": 0.04,
            "el_z": 1.07,
            "wr_x": 0.34,
            "wr_y": 0.14,
            "wr_z": 0.89,
            "hp_x": 0.145,
            "kn_z": 0.50,
            "an_z": 0.08,
            "weapon_head": (0.35, 0.16, 0.89),
            "weapon_tail": (0.42, 0.44, 2.03),
        }
    elif archetype == "stout":
        j = {
            "pelvis": 0.34 * h,
            "spine": 0.45 * h,
            "chest": 0.56 * h,
            "neck": 0.65 * h,
            "head": 0.71 * h,
            "head_top": 0.84 * h,
            "hat_x": 0.0,
            "hat_y": 0.0,
            "hat_mid": 0.82 * h,
            "hat_top": 0.98 * h,
            "sh_x": 0.22 * h,
            "sh_z": 0.56 * h,
            "el_x": 0.246 * h,
            "el_y": 0.0,
            "el_z": 0.45 * h,
            "wr_x": 0.26 * h,
            "wr_y": 0.02 * h,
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
            "head": 0.85 * h,
            "head_top": 0.95 * h,
            "hat_x": 0.0,
            "hat_y": 0.0,
            "hat_mid": 0.89 * h,
            "hat_top": 1.00 * h,
            "sh_x": 0.18 * h,
            "sh_z": 0.70 * h,
            "el_x": 0.202 * h,
            "el_y": 0.0,
            "el_z": 0.57 * h,
            "wr_x": 0.212 * h,
            "wr_y": 0.02 * h,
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
            "head": 0.84 * h,
            "head_top": 0.94 * h,
            "hat_x": 0.0,
            "hat_y": 0.0,
            "hat_mid": 0.88 * h,
            "hat_top": 1.02 * h,
            "sh_x": 0.17 * h,
            "sh_z": 0.71 * h,
            "el_x": 0.190 * h,
            "el_y": 0.0,
            "el_z": 0.58 * h,
            "wr_x": 0.201 * h,
            "wr_y": 0.02 * h,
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

    def add_bone(
        name: str,
        head: tuple,
        tail: tuple,
        parent_name: str | None = None,
        connected: bool = False,
        align_axis: tuple[float, float, float] | None = None,
    ):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.roll = 0.0
        if align_axis is not None:
            b.align_roll(Vector(align_axis))
        if parent_name is not None:
            b.parent = eb[parent_name]
            b.use_connect = connected
        return b

    # Spine chain (all pointing +Z: negative X rotation leans FORWARD +Y)
    add_bone("Root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.12 * h))
    add_bone("Pelvis", (0.0, 0.0, j["pelvis"]), (0.0, 0.0, j["spine"]), "Root", False)
    add_bone("Spine", (0.0, 0.0, j["spine"]), (0.0, 0.0, j["chest"]), "Pelvis", True)
    add_bone("Chest", (0.0, 0.0, j["chest"]), (0.0, 0.0, j["neck"]), "Spine", True)
    add_bone("Neck", (0.0, 0.0, j["neck"]), (0.0, 0.0, j["head"]), "Chest", True)
    add_bone("Head", (0.0, 0.0, j["head"]), (0.0, 0.0, j["head_top"]), "Neck", True)
    # Articulated witch hat tip bone (pointing +Z so -X whips forward, +X trails back, +/-Y sways side-to-side)
    add_bone("HatTip", (j["hat_x"], j["hat_y"], j["hat_mid"]), (j["hat_x"], j["hat_y"], j["hat_top"]), "Head", False)

    # Clavicles & Arms
    # Shoulder.R: -X pulls back, +X pulls forward, -Z shrugs up
    # Shoulder.L: -X pulls back, +X pulls forward, +Z shrugs up
    # UpperArm/Forearm/Hand: +X swings forward +Y, Forearm +X bends elbow forward
    sx = j["sh_x"]
    ex = j["el_x"]
    ey = j["el_y"]
    wx = j["wr_x"]
    wy = j["wr_y"]
    clav_in = 0.045 * (h / 1.8)
    add_bone("Shoulder.L", (-clav_in, 0.0, j["sh_z"] - 0.02), (-sx, 0.0, j["sh_z"]), "Chest", False, (0.0, 1.0, 0.0))
    add_bone("UpperArm.L", (-sx, 0.0, j["sh_z"]), (-ex, ey, j["el_z"]), "Shoulder.L", True, (0.0, 1.0, 0.0))
    add_bone("Forearm.L", (-ex, ey, j["el_z"]), (-wx, wy, j["wr_z"]), "UpperArm.L", True, (0.0, 1.0, 0.0))
    add_bone("Hand.L", (-wx, wy, j["wr_z"]), (-wx, wy + 0.02, j["wr_z"] - 0.08), "Forearm.L", True, (0.0, 1.0, 0.0))

    add_bone("Shoulder.R", (clav_in, 0.0, j["sh_z"] - 0.02), (sx, 0.0, j["sh_z"]), "Chest", False, (0.0, 1.0, 0.0))
    add_bone("UpperArm.R", (sx, 0.0, j["sh_z"]), (ex, ey, j["el_z"]), "Shoulder.R", True, (0.0, 1.0, 0.0))
    add_bone("Forearm.R", (ex, ey, j["el_z"]), (wx, wy, j["wr_z"]), "UpperArm.R", True, (0.0, 1.0, 0.0))
    add_bone("Hand.R", (wx, wy, j["wr_z"]), (wx, wy + 0.02, j["wr_z"] - 0.08), "Forearm.R", True, (0.0, 1.0, 0.0))

    w_head = j.get("weapon_head", (wx, wy + 0.02, j["wr_z"]))
    w_tail = j.get("weapon_tail", (wx, wy + 0.02, j["wr_z"] + 0.25 * h))
    add_bone("Weapon.R", w_head, w_tail, "Hand.R", False, (0.0, -1.0, 0.0))

    # Legs (pointing -Z: positive X rotation swings leg FORWARD +Y, Shin -X bends knee back)
    hx = j["hp_x"]
    add_bone("Thigh.L", (-hx, 0.0, j["pelvis"]), (-hx, 0.0, j["kn_z"]), "Pelvis", False, (0.0, 1.0, 0.0))
    add_bone("Shin.L", (-hx, 0.0, j["kn_z"]), (-hx, 0.0, j["an_z"]), "Thigh.L", True, (0.0, 1.0, 0.0))
    add_bone("Foot.L", (-hx, 0.0, j["an_z"]), (-hx, 0.16, 0.0), "Shin.L", True, (0.0, 0.0, 1.0))

    add_bone("Thigh.R", (hx, 0.0, j["pelvis"]), (hx, 0.0, j["kn_z"]), "Pelvis", False, (0.0, 1.0, 0.0))
    add_bone("Shin.R", (hx, 0.0, j["kn_z"]), (hx, 0.0, j["an_z"]), "Thigh.R", True, (0.0, 1.0, 0.0))
    add_bone("Foot.R", (hx, 0.0, j["an_z"]), (hx, 0.16, 0.0), "Shin.R", True, (0.0, 0.0, 1.0))

    # Secondary Cloak behind Chest & Skirt bones below Pelvis
    add_bone("Cloak", (0.0, -0.09 * h, j["chest"]), (0.0, -0.15 * h, j["pelvis"] * 0.45), "Chest", False, (0.0, 1.0, 0.0))
    add_bone("Skirt.L", (-0.18, 0.0, j["pelvis"]), (-0.28, -0.02, j["pelvis"] * 0.44), "Pelvis", False, (0.0, 1.0, 0.0))
    add_bone("Skirt.R", (0.18, 0.0, j["pelvis"]), (0.28, -0.02, j["pelvis"] * 0.44), "Pelvis", False, (0.0, 1.0, 0.0))
    add_bone("Skirt.B", (0.0, -0.14, j["pelvis"]), (0.0, -0.26, j["pelvis"] * 0.38), "Pelvis", False, (0.0, 1.0, 0.0))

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

    # Create vertex groups matching all 26 bones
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
    hat_mid = j.get("hat_mid", j["head_top"] + 0.08)
    hat_top = j.get("hat_top", hat_mid + 0.25)
    sh_x = j["sh_x"]
    sh_z = j["sh_z"]
    el_z = j["el_z"]
    wr_z = j["wr_z"]
    kn_z = j["kn_z"]
    an_z = j["an_z"]
    blend = 0.055 * h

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
        if role == ROLE_HAT_CROWN:
            t_hat = _smoothstep(hat_mid - 0.05, min(hat_top - 0.06, hat_mid + 0.16), z)
            # Ensure lateral tip curl stays 100% HatTip even as tip dips down
            radial_tip = _smoothstep(0.14, 0.26, math.hypot(x, y)) if z > hat_mid else 0.0
            w_tip = max(t_hat, radial_tip)
            assign(vi, {"Head": 1.0 - w_tip, "HatTip": w_tip})
            continue
        if role == ROLE_WEAPON_R:
            assign(vi, {"Weapon.R": 1.0})
            continue
        if role == ROLE_CHEST:
            assign(vi, {"Chest": 1.0})
            continue
        if role == ROLE_PELVIS:
            assign(vi, {"Pelvis": 1.0})
            continue
        if role == ROLE_CLOAK:
            t = _smoothstep(chest_z, pelvis_z * 0.4, z)
            assign(vi, {"Chest": 1.0 - t * 0.85, "Cloak": t * 0.85})
            continue
        if role == ROLE_SKIRT:
            if z >= pelvis_z + 0.04:
                t_sp = _smoothstep(pelvis_z, spine_z, z)
                assign(vi, {"Pelvis": 1.0 - t_sp, "Spine": t_sp})
                continue
            t_sk = _smoothstep(pelvis_z + 0.03, pelvis_z - 0.18, z)
            r_xy = max(0.05, math.hypot(x, y))
            nx = x / r_xy
            ny = y / r_xy
            w_l = max(0.0, -nx + 0.16) ** 1.4
            w_r = max(0.0, nx + 0.16) ** 1.4
            w_b = max(0.0, -ny + 0.12) ** 1.4
            w_sum = max(1e-4, w_l + w_r + w_b)
            assign(vi, {
                "Pelvis": 1.0 - t_sk,
                "Skirt.L": t_sk * (w_l / w_sum),
                "Skirt.R": t_sk * (w_r / w_sum),
                "Skirt.B": t_sk * (w_b / w_sum),
            })
            continue

        if role == ROLE_SHOULDER_L or role == ROLE_SHOULDER_R:
            side = ".L" if role == ROLE_SHOULDER_L else ".R"
            ax = abs(x)
            t_clav = _smoothstep(sh_x * 0.45, sh_x * 0.92, ax)
            t_arm = _smoothstep(sh_x * 1.15, sh_x * 1.42, ax) * _smoothstep(sh_z + 0.02, el_z + 0.04, z)
            assign(vi, {
                "Chest": (1.0 - t_clav) * 0.45,
                "Shoulder" + side: max(0.15, t_clav * (1.0 - t_arm)),
                "UpperArm" + side: t_arm,
            })
            continue

        # Left/Right arms (explicit or spatial outer-upper zone)
        if role == ROLE_ARM_L or (role == ROLE_AUTO and x < -sh_x * 0.85 and z >= wr_z - 0.12 and z <= neck_z):
            t_el = _smoothstep(el_z + blend * 0.65, el_z - blend * 0.65, z)
            t_wr = _smoothstep(wr_z + blend * 0.50, wr_z - blend * 0.50, z)
            w_up = 1.0 - t_el
            w_fo = t_el * (1.0 - t_wr)
            w_ha = t_wr
            t_clav = _smoothstep(-sh_x * 0.65, -sh_x * 1.08, x)
            assign(vi, {
                "Shoulder.L": w_up * (1.0 - t_clav) * 0.55,
                "UpperArm.L": w_up * (0.45 + 0.55 * t_clav),
                "Forearm.L": w_fo,
                "Hand.L": w_ha,
            })
            continue

        if role == ROLE_ARM_R or (role == ROLE_AUTO and x > sh_x * 0.85 and z >= wr_z - 0.12 and z <= neck_z):
            t_el = _smoothstep(el_z + blend * 0.65, el_z - blend * 0.65, z)
            t_wr = _smoothstep(wr_z + blend * 0.50, wr_z - blend * 0.50, z)
            w_up = 1.0 - t_el
            w_fo = t_el * (1.0 - t_wr)
            w_ha = t_wr
            t_clav = _smoothstep(sh_x * 0.65, sh_x * 1.08, x)
            assign(vi, {
                "Shoulder.R": w_up * (1.0 - t_clav) * 0.55,
                "UpperArm.R": w_up * (0.45 + 0.55 * t_clav),
                "Forearm.R": w_fo,
                "Hand.R": w_ha,
            })
            continue

        # Left/Right legs (explicit or spatial below pelvis)
        if role == ROLE_LEG_L or role == ROLE_LEG_R or (role == ROLE_AUTO and z < pelvis_z):
            side = ".L" if (role == ROLE_LEG_L or (role == ROLE_AUTO and x < 0.0)) else ".R"
            t_pelv = _smoothstep(pelvis_z + blend * 0.45, pelvis_z - blend * 1.0, z)
            t_kn = _smoothstep(kn_z + blend * 0.75, kn_z - blend * 0.75, z)
            t_an = _smoothstep(an_z + blend * 0.45, an_z - blend * 0.45, z)
            w_th = t_pelv * (1.0 - t_kn)
            w_sh = t_kn * (1.0 - t_an)
            w_ft = t_an
            assign(vi, {"Pelvis": 1.0 - t_pelv, "Thigh" + side: w_th, "Shin" + side: w_sh, "Foot" + side: w_ft})
            continue

        # Upper head zone fallback
        if z > neck_z + 0.03:
            t_hd = _smoothstep(neck_z, neck_z + 0.08, z)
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

    # 1. Idle (2.4s loop, frames 1..72) — poised battle-witch breathing, weight shift, hat tip & coat settle
    build_clip("Idle", 72, [
        (1,  (0.0,    0.0,    0.0),   {"Pelvis": (0, 2, 0),   "Spine": (-2, -1, 0), "Chest": (1, -1, 0),  "Head": (1, 1, 0),   "HatTip": (-2, 1, 0),
                                       "Shoulder.L": (0, 0, 0), "UpperArm.L": (8, 0, -4),  "Forearm.L": (18, 0, 0),
                                       "Shoulder.R": (0, 0, 0), "UpperArm.R": (10, 0, 4),  "Forearm.R": (22, 0, 0), "Weapon.R": (-30, 0, 0),
                                       "Cloak": (-4, 0, 0),   "Skirt.L": (-2, 0, 3), "Skirt.R": (-2, 0, -3), "Skirt.B": (-4, 0, 0)}),
        (18, (0.006,  0.010,  0.0),   {"Pelvis": (0, 3, 1),   "Spine": (2, 2, -1),  "Chest": (3, 2, 0),   "Head": (-2, -2, 1), "HatTip": (2, -2, 1),
                                       "Shoulder.L": (0, 0, 2), "UpperArm.L": (11, 0, -6), "Forearm.L": (22, 0, 0),
                                       "Shoulder.R": (0, 0,-2), "UpperArm.R": (14, 0, 6),  "Forearm.R": (26, 0, 0), "Weapon.R": (-38, 2, 0),
                                       "Cloak": (-7, 0, 2),   "Skirt.L": (-4, 0, 5), "Skirt.R": (-3, 0, -5), "Skirt.B": (-6, 0, 2)}),
        (36, (0.0,    0.002,  0.0),   {"Pelvis": (0, 0, 0),   "Spine": (0, 1, 0),   "Chest": (2, 1, 0),   "Head": (0, 0, 0),   "HatTip": (4, -3, 0),
                                       "Shoulder.L": (0, 0, 1), "UpperArm.L": (9, 0, -5),  "Forearm.L": (19, 0, 0),
                                       "Shoulder.R": (0, 0,-1), "UpperArm.R": (12, 0, 5),  "Forearm.R": (24, 0, 0), "Weapon.R": (-34, 0, 0),
                                       "Cloak": (-5, 0, 0),   "Skirt.L": (-3, 0, 4), "Skirt.R": (-3, 0, -4), "Skirt.B": (-5, 0, 0)}),
        (54, (-0.006,-0.008,  0.0),   {"Pelvis": (0, -3, -1), "Spine": (-3, -2, 1), "Chest": (0, -2, 0),  "Head": (2, 3, -1),  "HatTip": (-3, 3, -1),
                                       "Shoulder.L": (0, 0,-1), "UpperArm.L": (6, 0, -3),  "Forearm.L": (15, 0, 0),
                                       "Shoulder.R": (0, 0, 1), "UpperArm.R": (8, 0, 3),   "Forearm.R": (19, 0, 0), "Weapon.R": (-25, -2, 0),
                                       "Cloak": (-3, 0, -2),  "Skirt.L": (-1, 0, 2), "Skirt.R": (-2, 0, -2), "Skirt.B": (-3, 0, -2)}),
        (72, (0.0,    0.0,    0.0),   {"Pelvis": (0, 2, 0),   "Spine": (-2, -1, 0), "Chest": (1, -1, 0),  "Head": (1, 1, 0),   "HatTip": (-2, 1, 0),
                                       "Shoulder.L": (0, 0, 0), "UpperArm.L": (8, 0, -4),  "Forearm.L": (18, 0, 0),
                                       "Shoulder.R": (0, 0, 0), "UpperArm.R": (10, 0, 4),  "Forearm.R": (22, 0, 0), "Weapon.R": (-30, 0, 0),
                                       "Cloak": (-4, 0, 0),   "Skirt.L": (-2, 0, 3), "Skirt.R": (-2, 0, -3), "Skirt.B": (-4, 0, 0)}),
    ])

    # 2. Walk (0.87s loop, frames 1..26) — 9-keyframe grounded stride with weight transfer & billowing skirts
    build_clip("Walk", 26, [
        (1,  (-0.010,  0.0,    0.0), {"Pelvis": (0, 7, -1),   "Spine": (-5, -5, 1), "Chest": (-3, -6, 0), "Head": (5, 4, 0),   "HatTip": (8, -4, 0),
                                      "Shoulder.L": (-4, 0, 0), "UpperArm.L": (-18, 0, -5), "Forearm.L": (22, 0, 0),
                                      "Shoulder.R": (4, 0, 0),  "UpperArm.R": (20, 0, 5),   "Forearm.R": (28, 0, 0), "Weapon.R": (-42, 0, 0),
                                      "Thigh.L": (26, 0, 0),  "Shin.L": (-8, 0, 0),  "Foot.L": (-12, 0, 0),
                                      "Thigh.R": (-22, 0, 0), "Shin.R": (-16, 0, 0), "Foot.R": (14, 0, 0),
                                      "Cloak": (-14, 0, 3),   "Skirt.L": (-6, 0, 6), "Skirt.R": (-14, 0, -5), "Skirt.B": (-14, 0, 4)}),
        (4,  (-0.012, -0.018,  0.0), {"Pelvis": (0, 4, 2),    "Spine": (-6, -2, -2),"Chest": (-4, -3, 0), "Head": (6, 2, 0),   "HatTip": (12, -2, 0),
                                      "Shoulder.L": (-2, 0, 0), "UpperArm.L": (-10, 0, -5), "Forearm.L": (24, 0, 0),
                                      "Shoulder.R": (2, 0, 0),  "UpperArm.R": (14, 0, 5),   "Forearm.R": (30, 0, 0), "Weapon.R": (-36, 0, 0),
                                      "Thigh.L": (16, 0, 0),  "Shin.L": (-16, 0, 0), "Foot.L": (2, 0, 0),
                                      "Thigh.R": (-8, 0, 0),  "Shin.R": (-34, 0, 0), "Foot.R": (18, 0, 0),
                                      "Cloak": (-18, 0, 2),   "Skirt.L": (-10, 0, 7),"Skirt.R": (-16, 0, -6), "Skirt.B": (-17, 0, 2)}),
        (7,  (0.0,     0.010,  0.0), {"Pelvis": (0, 0, 2),    "Spine": (-5, 0, -2), "Chest": (-4, 0, 0),  "Head": (5, 0, 0),   "HatTip": (10, 2, 0),
                                      "Shoulder.L": (0, 0, 0),  "UpperArm.L": (0, 0, -5),   "Forearm.L": (24, 0, 0),
                                      "Shoulder.R": (0, 0, 0),  "UpperArm.R": (8, 0, 5),    "Forearm.R": (28, 0, 0), "Weapon.R": (-30, 0, 0),
                                      "Thigh.L": (4, 0, 0),   "Shin.L": (-10, 0, 0), "Foot.L": (4, 0, 0),
                                      "Thigh.R": (10, 0, 0),  "Shin.R": (-44, 0, 0), "Foot.R": (16, 0, 0),
                                      "Cloak": (-16, 0, 0),   "Skirt.L": (-12, 0, 5),"Skirt.R": (-12, 0, -6), "Skirt.B": (-16, 0, 0)}),
        (11, (0.008,  -0.012,  0.0), {"Pelvis": (0, -5, 1),   "Spine": (-5, 4, -1), "Chest": (-3, 4, 0),  "Head": (5, -3, 0),  "HatTip": (7, 4, 0),
                                      "Shoulder.L": (3, 0, 0),  "UpperArm.L": (14, 0, -5),  "Forearm.L": (26, 0, 0),
                                      "Shoulder.R": (-3, 0, 0), "UpperArm.R": (-6, 0, 5),   "Forearm.R": (24, 0, 0), "Weapon.R": (-16, 0, 0),
                                      "Thigh.L": (-12, 0, 0), "Shin.L": (-12, 0, 0), "Foot.L": (8, 0, 0),
                                      "Thigh.R": (22, 0, 0),  "Shin.R": (-20, 0, 0), "Foot.R": (-4, 0, 0),
                                      "Cloak": (-14, 0, -2),  "Skirt.L": (-14, 0, 5),"Skirt.R": (-8, 0, -6),  "Skirt.B": (-15, 0, -2)}),
        (14, (0.010,   0.0,    0.0), {"Pelvis": (0, -7, 1),   "Spine": (-5, 5, -1), "Chest": (-3, 6, 0),  "Head": (5, -4, 0),  "HatTip": (8, 4, 0),
                                      "Shoulder.L": (4, 0, 0),  "UpperArm.L": (22, 0, -5),  "Forearm.L": (28, 0, 0),
                                      "Shoulder.R": (-4, 0, 0), "UpperArm.R": (-12, 0, 5),  "Forearm.R": (22, 0, 0), "Weapon.R": (-10, 0, 0),
                                      "Thigh.L": (-22, 0, 0), "Shin.L": (-16, 0, 0), "Foot.L": (14, 0, 0),
                                      "Thigh.R": (26, 0, 0),  "Shin.R": (-8, 0, 0),  "Foot.R": (-12, 0, 0),
                                      "Cloak": (-14, 0, -3),  "Skirt.L": (-14, 0, 5),"Skirt.R": (-6, 0, -7),  "Skirt.B": (-14, 0, -4)}),
        (17, (0.012,  -0.018,  0.0), {"Pelvis": (0, -4, -2),  "Spine": (-6, 2, 2),  "Chest": (-4, 3, 0),  "Head": (6, -2, 0),  "HatTip": (12, 2, 0),
                                      "Shoulder.L": (2, 0, 0),  "UpperArm.L": (14, 0, -5),  "Forearm.L": (28, 0, 0),
                                      "Shoulder.R": (-2, 0, 0), "UpperArm.R": (-4, 0, 5),   "Forearm.R": (24, 0, 0), "Weapon.R": (-18, 0, 0),
                                      "Thigh.L": (-8, 0, 0),  "Shin.L": (-34, 0, 0), "Foot.L": (18, 0, 0),
                                      "Thigh.R": (16, 0, 0),  "Shin.R": (-16, 0, 0), "Foot.R": (2, 0, 0),
                                      "Cloak": (-18, 0, -2),  "Skirt.L": (-16, 0, 6),"Skirt.R": (-10, 0, -8), "Skirt.B": (-17, 0, -2)}),
        (20, (0.0,     0.010,  0.0), {"Pelvis": (0, 0, -2),   "Spine": (-5, 0, 2),  "Chest": (-4, 0, 0),  "Head": (5, 0, 0),   "HatTip": (10, -2, 0),
                                      "Shoulder.L": (0, 0, 0),  "UpperArm.L": (4, 0, -5),   "Forearm.L": (24, 0, 0),
                                      "Shoulder.R": (0, 0, 0),  "UpperArm.R": (6, 0, 5),    "Forearm.R": (26, 0, 0), "Weapon.R": (-26, 0, 0),
                                      "Thigh.L": (10, 0, 0),  "Shin.L": (-44, 0, 0), "Foot.L": (16, 0, 0),
                                      "Thigh.R": (4, 0, 0),   "Shin.R": (-10, 0, 0), "Foot.R": (4, 0, 0),
                                      "Cloak": (-16, 0, 0),   "Skirt.L": (-12, 0, 6),"Skirt.R": (-12, 0, -5), "Skirt.B": (-16, 0, 0)}),
        (23, (-0.008, -0.012,  0.0), {"Pelvis": (0, 5, -1),   "Spine": (-5, -4, 1), "Chest": (-3, -4, 0), "Head": (5, 3, 0),   "HatTip": (7, -3, 0),
                                      "Shoulder.L": (-3, 0, 0), "UpperArm.L": (-10, 0, -5), "Forearm.L": (22, 0, 0),
                                      "Shoulder.R": (3, 0, 0),  "UpperArm.R": (14, 0, 5),   "Forearm.R": (27, 0, 0), "Weapon.R": (-35, 0, 0),
                                      "Thigh.L": (22, 0, 0),  "Shin.L": (-20, 0, 0), "Foot.L": (-4, 0, 0),
                                      "Thigh.R": (-12, 0, 0), "Shin.R": (-12, 0, 0), "Foot.R": (8, 0, 0),
                                      "Cloak": (-14, 0, 2),   "Skirt.L": (-8, 0, 6), "Skirt.R": (-14, 0, -5), "Skirt.B": (-15, 0, 2)}),
        (26, (-0.010,  0.0,    0.0), {"Pelvis": (0, 7, -1),   "Spine": (-5, -5, 1), "Chest": (-3, -6, 0), "Head": (5, 4, 0),   "HatTip": (8, -4, 0),
                                      "Shoulder.L": (-4, 0, 0), "UpperArm.L": (-18, 0, -5), "Forearm.L": (22, 0, 0),
                                      "Shoulder.R": (4, 0, 0),  "UpperArm.R": (20, 0, 5),   "Forearm.R": (28, 0, 0), "Weapon.R": (-42, 0, 0),
                                      "Thigh.L": (26, 0, 0),  "Shin.L": (-8, 0, 0),  "Foot.L": (-12, 0, 0),
                                      "Thigh.R": (-22, 0, 0), "Shin.R": (-16, 0, 0), "Foot.R": (14, 0, 0),
                                      "Cloak": (-14, 0, 3),   "Skirt.L": (-6, 0, 6), "Skirt.R": (-14, 0, -5), "Skirt.B": (-14, 0, 4)}),
    ])

    # 3. Run (0.60s loop, frames 1..18) — athletic forward drive, high knee lift, hat tip & coat whip
    build_clip("Run", 18, [
        (1,  (-0.012,  0.016,  0.0), {"Pelvis": (-5, 11, -1),  "Spine": (-12, -7, 1), "Chest": (-9, -11, 0), "Head": (15, 8, 0),  "HatTip": (24, -7, 0),
                                      "Shoulder.L": (-9, 0, 2), "UpperArm.L": (-36, 0, -7), "Forearm.L": (58, 0, 0),
                                      "Shoulder.R": (9, 0, -2), "UpperArm.R": (36, 0, 7),   "Forearm.R": (64, 0, 0), "Weapon.R": (-76, -4, 0),
                                      "Thigh.L": (46, 0, 0),   "Shin.L": (-16, 0, 0), "Foot.L": (-14, 0, 0),
                                      "Thigh.R": (-36, 0, 0),  "Shin.R": (-34, 0, 0), "Foot.R": (24, 0, 0),
                                      "Cloak": (-30, 0, 5),    "Skirt.L": (-16, 0, 10),"Skirt.R": (-28, 0, -12),"Skirt.B": (-30, 0, 6)}),
        (3,  (-0.014, -0.020,  0.0), {"Pelvis": (-6, 6, 3),   "Spine": (-14, -3, -3),"Chest": (-10, -5, 0), "Head": (16, 4, 0),  "HatTip": (30, -4, 0),
                                      "Shoulder.L": (-4, 0, 2), "UpperArm.L": (-18, 0, -7), "Forearm.L": (64, 0, 0),
                                      "Shoulder.R": (4, 0, -2), "UpperArm.R": (22, 0, 7),   "Forearm.R": (68, 0, 0), "Weapon.R": (-66, -2, 0),
                                      "Thigh.L": (28, 0, 0),   "Shin.L": (-28, 0, 0), "Foot.L": (4, 0, 0),
                                      "Thigh.R": (-10, 0, 0),  "Shin.R": (-56, 0, 0), "Foot.R": (26, 0, 0),
                                      "Cloak": (-36, 0, 2),    "Skirt.L": (-22, 0, 12),"Skirt.R": (-32, 0, -14),"Skirt.B": (-36, 0, 3)}),
        (5,  (0.0,    -0.036,  0.0), {"Pelvis": (-5, 0, 3),   "Spine": (-14, 0, -3), "Chest": (-9, 0, 0),   "Head": (15, 0, 0),  "HatTip": (32, 2, 0),
                                      "Shoulder.L": (0, 0, 0),  "UpperArm.L": (4, 0, -7),   "Forearm.L": (66, 0, 0),
                                      "Shoulder.R": (0, 0, 0),  "UpperArm.R": (8, 0, 7),    "Forearm.R": (68, 0, 0), "Weapon.R": (-54, 0, 0),
                                      "Thigh.L": (12, 0, 0),   "Shin.L": (-26, 0, 0), "Foot.L": (8, 0, 0),
                                      "Thigh.R": (22, 0, 0),   "Shin.R": (-74, 0, 0), "Foot.R": (24, 0, 0),
                                      "Cloak": (-38, 0, 0),    "Skirt.L": (-26, 0, 12),"Skirt.R": (-28, 0, -14),"Skirt.B": (-38, 0, 0)}),
        (8,  (0.010,   0.008,  0.0), {"Pelvis": (-5, -8, 1),  "Spine": (-12, 5, -1), "Chest": (-9, 8, 0),   "Head": (15, -6, 0), "HatTip": (26, 6, 0),
                                      "Shoulder.L": (7, 0, -2), "UpperArm.L": (28, 0, -7),  "Forearm.L": (64, 0, 0),
                                      "Shoulder.R": (-7, 0, 2), "UpperArm.R": (-18, 0, 7),  "Forearm.R": (58, 0, 0), "Weapon.R": (-30, 2, 0),
                                      "Thigh.L": (-22, 0, 0),  "Shin.L": (-30, 0, 0), "Foot.L": (20, 0, 0),
                                      "Thigh.R": (40, 0, 0),   "Shin.R": (-22, 0, 0), "Foot.R": (-10, 0, 0),
                                      "Cloak": (-32, 0, -4),   "Skirt.L": (-28, 0, 10),"Skirt.R": (-20, 0, -14),"Skirt.B": (-32, 0, -4)}),
        (10, (0.012,   0.016,  0.0), {"Pelvis": (-5, -11, 1), "Spine": (-12, 7, -1), "Chest": (-9, 11, 0),  "Head": (15, -8, 0), "HatTip": (24, 7, 0),
                                      "Shoulder.L": (9, 0, -2), "UpperArm.L": (38, 0, -7),  "Forearm.L": (64, 0, 0),
                                      "Shoulder.R": (-9, 0, 2), "UpperArm.R": (-26, 0, 7),  "Forearm.R": (54, 0, 0), "Weapon.R": (-22, 4, 0),
                                      "Thigh.L": (-36, 0, 0),  "Shin.L": (-34, 0, 0), "Foot.L": (24, 0, 0),
                                      "Thigh.R": (46, 0, 0),   "Shin.R": (-16, 0, 0), "Foot.R": (-14, 0, 0),
                                      "Cloak": (-30, 0, -5),   "Skirt.L": (-28, 0, 10),"Skirt.R": (-16, 0, -12),"Skirt.B": (-30, 0, -6)}),
        (12, (0.014,  -0.020,  0.0), {"Pelvis": (-6, -6, -3), "Spine": (-14, 3, 3),  "Chest": (-10, 5, 0),  "Head": (16, -4, 0), "HatTip": (30, 4, 0),
                                      "Shoulder.L": (4, 0, -2), "UpperArm.L": (22, 0, -7),  "Forearm.L": (66, 0, 0),
                                      "Shoulder.R": (-4, 0, 2), "UpperArm.R": (-12, 0, 7),  "Forearm.R": (58, 0, 0), "Weapon.R": (-34, 2, 0),
                                      "Thigh.L": (-10, 0, 0),  "Shin.L": (-56, 0, 0), "Foot.L": (26, 0, 0),
                                      "Thigh.R": (28, 0, 0),   "Shin.R": (-28, 0, 0), "Foot.R": (4, 0, 0),
                                      "Cloak": (-36, 0, -2),   "Skirt.L": (-32, 0, 12),"Skirt.R": (-22, 0, -14),"Skirt.B": (-36, 0, -3)}),
        (14, (0.0,    -0.036,  0.0), {"Pelvis": (-5, 0, -3),  "Spine": (-14, 0, 3),  "Chest": (-9, 0, 0),   "Head": (15, 0, 0),  "HatTip": (32, -2, 0),
                                      "Shoulder.L": (0, 0, 0),  "UpperArm.L": (6, 0, -7),   "Forearm.L": (66, 0, 0),
                                      "Shoulder.R": (0, 0, 0),  "UpperArm.R": (8, 0, 7),    "Forearm.R": (64, 0, 0), "Weapon.R": (-50, 0, 0),
                                      "Thigh.L": (22, 0, 0),   "Shin.L": (-74, 0, 0), "Foot.L": (24, 0, 0),
                                      "Thigh.R": (12, 0, 0),   "Shin.R": (-26, 0, 0), "Foot.R": (8, 0, 0),
                                      "Cloak": (-38, 0, 0),    "Skirt.L": (-28, 0, 12),"Skirt.R": (-26, 0, -14),"Skirt.B": (-38, 0, 0)}),
        (16, (-0.010,  0.008,  0.0), {"Pelvis": (-5, 8, -1),  "Spine": (-12, -5, 1), "Chest": (-9, -8, 0),  "Head": (15, 6, 0),  "HatTip": (26, -6, 0),
                                      "Shoulder.L": (-7, 0, 2), "UpperArm.L": (-22, 0, -7), "Forearm.L": (60, 0, 0),
                                      "Shoulder.R": (7, 0, -2), "UpperArm.R": (26, 0, 7),   "Forearm.R": (64, 0, 0), "Weapon.R": (-68, -2, 0),
                                      "Thigh.L": (40, 0, 0),   "Shin.L": (-22, 0, 0), "Foot.L": (-10, 0, 0),
                                      "Thigh.R": (-22, 0, 0),  "Shin.R": (-30, 0, 0), "Foot.R": (20, 0, 0),
                                      "Cloak": (-32, 0, 4),    "Skirt.L": (-20, 0, 12),"Skirt.R": (-28, 0, -12),"Skirt.B": (-32, 0, 4)}),
        (18, (-0.012,  0.016,  0.0), {"Pelvis": (-5, 11, -1), "Spine": (-12, -7, 1), "Chest": (-9, -11, 0), "Head": (15, 8, 0),  "HatTip": (24, -7, 0),
                                      "Shoulder.L": (-9, 0, 2), "UpperArm.L": (-36, 0, -7), "Forearm.L": (58, 0, 0),
                                      "Shoulder.R": (9, 0, -2), "UpperArm.R": (36, 0, 7),   "Forearm.R": (64, 0, 0), "Weapon.R": (-76, -4, 0),
                                      "Thigh.L": (46, 0, 0),   "Shin.L": (-16, 0, 0), "Foot.L": (-14, 0, 0),
                                      "Thigh.R": (-36, 0, 0),  "Shin.R": (-34, 0, 0), "Foot.R": (24, 0, 0),
                                      "Cloak": (-30, 0, 5),    "Skirt.L": (-16, 0, 10),"Skirt.R": (-28, 0, -12),"Skirt.B": (-30, 0, 6)}),
    ])

    # 4. Jump (0.67s loopable airborne hang, frames 1..20)
    build_clip("Jump", 20, [
        (1,  (0.0, 0.030, 0.0), {"Spine": (-8, 0, 0),  "Chest": (-4, 0, 0), "Head": (6, 0, 0),  "HatTip": (22, 0, 0),
                                 "Shoulder.L": (0, 0, 12), "UpperArm.L": (24, 0, -28), "Forearm.L": (36, 0, 0),
                                 "Shoulder.R": (0, 0,-12), "UpperArm.R": (28, 0, 24),  "Forearm.R": (32, 0, 0), "Weapon.R": (-48, 0, 0),
                                 "Thigh.L": (34, 0, 0), "Shin.L": (-50, 0, 0), "Foot.L": (22, 0, 0),
                                 "Thigh.R": (14, 0, 0), "Shin.R": (-28, 0, 0), "Foot.R": (18, 0, 0),
                                 "Cloak": (-38, 0, 0),  "Skirt.L": (-18, 0, 22), "Skirt.R": (-18, 0, -22), "Skirt.B": (-34, 0, 0)}),
        (5,  (0.0, 0.044, 0.0), {"Spine": (-9, 2, 0),  "Chest": (-5, 2, 0), "Head": (7, -2, 0), "HatTip": (28, 3, 0),
                                 "Shoulder.L": (0, 0, 15), "UpperArm.L": (29, 0, -32), "Forearm.L": (40, 0, 0),
                                 "Shoulder.R": (0, 0,-15), "UpperArm.R": (32, 0, 27),  "Forearm.R": (36, 0, 0), "Weapon.R": (-54, 0, 0),
                                 "Thigh.L": (38, 0, 0), "Shin.L": (-56, 0, 0), "Foot.L": (25, 0, 0),
                                 "Thigh.R": (18, 0, 0), "Shin.R": (-34, 0, 0), "Foot.R": (21, 0, 0),
                                 "Cloak": (-44, 0, 2),  "Skirt.L": (-22, 0, 26), "Skirt.R": (-22, 0, -26), "Skirt.B": (-40, 0, 2)}),
        (10, (0.0, 0.054, 0.0), {"Spine": (-10, 0, 0), "Chest": (-6, 0, 0), "Head": (8, 0, 0),  "HatTip": (32, 0, 0),
                                 "Shoulder.L": (0, 0, 16), "UpperArm.L": (34, 0, -35), "Forearm.L": (44, 0, 0),
                                 "Shoulder.R": (0, 0,-16), "UpperArm.R": (36, 0, 30),  "Forearm.R": (40, 0, 0), "Weapon.R": (-60, 0, 0),
                                 "Thigh.L": (40, 0, 0), "Shin.L": (-58, 0, 0), "Foot.L": (26, 0, 0),
                                 "Thigh.R": (22, 0, 0), "Shin.R": (-38, 0, 0), "Foot.R": (24, 0, 0),
                                 "Cloak": (-48, 0, 0),  "Skirt.L": (-24, 0, 28), "Skirt.R": (-24, 0, -28), "Skirt.B": (-44, 0, 0)}),
        (15, (0.0, 0.042, 0.0), {"Spine": (-9, -2, 0), "Chest": (-5, -2, 0),"Head": (7, 2, 0),  "HatTip": (26, -3, 0),
                                 "Shoulder.L": (0, 0, 14), "UpperArm.L": (28, 0, -31), "Forearm.L": (39, 0, 0),
                                 "Shoulder.R": (0, 0,-14), "UpperArm.R": (31, 0, 26),  "Forearm.R": (35, 0, 0), "Weapon.R": (-52, 0, 0),
                                 "Thigh.L": (36, 0, 0), "Shin.L": (-53, 0, 0), "Foot.L": (24, 0, 0),
                                 "Thigh.R": (16, 0, 0), "Shin.R": (-31, 0, 0), "Foot.R": (20, 0, 0),
                                 "Cloak": (-42, 0, -2), "Skirt.L": (-20, 0, 25), "Skirt.R": (-20, 0, -25), "Skirt.B": (-38, 0, -2)}),
        (20, (0.0, 0.030, 0.0), {"Spine": (-8, 0, 0),  "Chest": (-4, 0, 0), "Head": (6, 0, 0),  "HatTip": (22, 0, 0),
                                 "Shoulder.L": (0, 0, 12), "UpperArm.L": (24, 0, -28), "Forearm.L": (36, 0, 0),
                                 "Shoulder.R": (0, 0,-12), "UpperArm.R": (28, 0, 24),  "Forearm.R": (32, 0, 0), "Weapon.R": (-48, 0, 0),
                                 "Thigh.L": (34, 0, 0), "Shin.L": (-50, 0, 0), "Foot.L": (22, 0, 0),
                                 "Thigh.R": (14, 0, 0), "Shin.R": (-28, 0, 0), "Foot.R": (18, 0, 0),
                                 "Cloak": (-38, 0, 0),  "Skirt.L": (-18, 0, 22), "Skirt.R": (-18, 0, -22), "Skirt.B": (-34, 0, 0)}),
    ])

    # 5. Dash (0.47s aerodynamic arcane glide, frames 1..14)
    build_clip("Dash", 14, [
        (1,  (0.0, -0.022, 0.0), {"Pelvis": (-11, 0, 0), "Spine": (-18, 0, 0), "Chest": (-15, 0, 0), "Head": (28, 0, 0), "HatTip": (38, 0, 0),
                                  "Shoulder.L": (-12, 0, 4), "UpperArm.L": (-44, 0, -18), "Forearm.L": (18, 0, 0),
                                  "Shoulder.R": (-12, 0,-4), "UpperArm.R": (-44, 0, 18),  "Forearm.R": (16, 0, 0), "Weapon.R": (38, 0, 0),
                                  "Thigh.L": (26, 0, 0),  "Shin.L": (-38, 0, 0),
                                  "Thigh.R": (-34, 0, 0), "Shin.R": (-24, 0, 0),
                                  "Cloak": (-54, 0, 0),   "Skirt.L": (-36, 0, 14), "Skirt.R": (-36, 0, -14), "Skirt.B": (-52, 0, 0)}),
        (5,  (0.0, -0.028, 0.0), {"Pelvis": (-12, 0, 0), "Spine": (-19, 0, 0), "Chest": (-16, 0, 0), "Head": (30, 0, 0), "HatTip": (44, 3, 0),
                                  "Shoulder.L": (-14, 0, 4), "UpperArm.L": (-48, 0, -20), "Forearm.L": (20, 0, 0),
                                  "Shoulder.R": (-14, 0,-4), "UpperArm.R": (-48, 0, 20),  "Forearm.R": (18, 0, 0), "Weapon.R": (42, 0, 0),
                                  "Thigh.L": (28, 0, 0),  "Shin.L": (-40, 0, 0),
                                  "Thigh.R": (-36, 0, 0), "Shin.R": (-26, 0, 0),
                                  "Cloak": (-58, 0, 2),   "Skirt.L": (-40, 0, 16), "Skirt.R": (-40, 0, -16), "Skirt.B": (-56, 0, 2)}),
        (10, (0.0, -0.026, 0.0), {"Pelvis": (-12, 0, 0), "Spine": (-19, 0, 0), "Chest": (-16, 0, 0), "Head": (30, 0, 0), "HatTip": (42, -3, 0),
                                  "Shoulder.L": (-14, 0, 4), "UpperArm.L": (-47, 0, -20), "Forearm.L": (20, 0, 0),
                                  "Shoulder.R": (-14, 0,-4), "UpperArm.R": (-47, 0, 20),  "Forearm.R": (18, 0, 0), "Weapon.R": (40, 0, 0),
                                  "Thigh.L": (27, 0, 0),  "Shin.L": (-39, 0, 0),
                                  "Thigh.R": (-35, 0, 0), "Shin.R": (-25, 0, 0),
                                  "Cloak": (-56, 0, -2),  "Skirt.L": (-38, 0, 16), "Skirt.R": (-38, 0, -16), "Skirt.B": (-54, 0, -2)}),
        (14, (0.0, -0.022, 0.0), {"Pelvis": (-11, 0, 0), "Spine": (-18, 0, 0), "Chest": (-15, 0, 0), "Head": (28, 0, 0), "HatTip": (38, 0, 0),
                                  "Shoulder.L": (-12, 0, 4), "UpperArm.L": (-44, 0, -18), "Forearm.L": (18, 0, 0),
                                  "Shoulder.R": (-12, 0,-4), "UpperArm.R": (-44, 0, 18),  "Forearm.R": (16, 0, 0), "Weapon.R": (38, 0, 0),
                                  "Thigh.L": (26, 0, 0),  "Shin.L": (-38, 0, 0),
                                  "Thigh.R": (-34, 0, 0), "Shin.R": (-24, 0, 0),
                                  "Cloak": (-54, 0, 0),   "Skirt.L": (-36, 0, 14), "Skirt.R": (-36, 0, -14), "Skirt.B": (-52, 0, 0)}),
    ])

    # 6. Cast (0.60s dramatic 3-beat fallback spellcast for Tempest/Astral/NPCs, frames 1..18)
    build_clip("Cast", 18, [
        (1,  (0.0, 0.0, 0.0),     {"Spine": (-2, 0, 0),  "Chest": (0, 0, 0),    "Head": (0, 0, 0),   "HatTip": (0, 0, 0),
                                   "UpperArm.L": (8, 0, -4),   "Forearm.L": (18, 0, 0),
                                   "UpperArm.R": (10, 0, 4),   "Forearm.R": (22, 0, 0), "Weapon.R": (-30, 0, 0),
                                   "Cloak": (-4, 0, 0), "Skirt.L": (-2, 0, 3), "Skirt.R": (-2, 0, -3), "Skirt.B": (-4, 0, 0)}),
        (3,  (0.0, -0.018, 0.010),{"Pelvis": (0, -6, 0), "Spine": (3, -8, 0),   "Chest": (5, -10, 0), "Head": (-2, 14, 0), "HatTip": (-6, 6, 0),
                                   "Shoulder.R": (-10, 0, -8), "UpperArm.R": (-18, 0, -20), "Forearm.R": (32, 0, 0), "Weapon.R": (-18, -8, -16),
                                   "Shoulder.L": (6, 0, 4),    "UpperArm.L": (16, 0, -14),  "Forearm.L": (28, 0, 0),
                                   "Thigh.L": (8, 0, 0), "Shin.L": (-12, 0, 0), "Thigh.R": (-10, 0, 0), "Shin.R": (-10, 0, 0),
                                   "Cloak": (-10, 0, 5), "Skirt.L": (-6, 0, 6), "Skirt.R": (-6, 0, -6), "Skirt.B": (-10, 0, 4)}),
        (6,  (0.0, -0.032, 0.018),{"Pelvis": (0, -10, 0),"Spine": (5, -10, 0),  "Chest": (6, -12, 0), "Head": (-4, 24, 0), "HatTip": (-12, 12, 0),
                                   "Shoulder.R": (-18, 0,-12), "UpperArm.R": (-30, 0, -32), "Forearm.R": (42, 0, 0), "Weapon.R": (-14, -12, -26),
                                   "Shoulder.L": (10, 0, 6),   "UpperArm.L": (24, 0, -18),  "Forearm.L": (36, 0, 0),
                                   "Thigh.L": (12, 0, 0), "Shin.L": (-18, 0, 0), "Thigh.R": (-14, 0, 0), "Shin.R": (-14, 0, 0),
                                   "Cloak": (-16, 0, 8), "Skirt.L": (-10, 0, 10),"Skirt.R": (-10, 0, -10),"Skirt.B": (-16, 0, 8)}),
        (10, (0.0, 0.014, -0.030),{"Pelvis": (-4, 10, 0),"Spine": (-10, 8, 0),  "Chest": (-10, 10, 0),"Head": (14, -22, 0),"HatTip": (-20, -12, 0),
                                   "Shoulder.R": (-12, 0, 2),  "UpperArm.R": (72, -12, 0),  "Forearm.R": (10, 0, 0), "Hand.R": (-28, 0, 0), "Weapon.R": (-88, -44, 0),
                                   "Shoulder.L": (10, 0, 0),   "UpperArm.L": (-24, 0, 18),  "Forearm.L": (24, 0, 0),
                                   "Thigh.L": (20, 0, 0), "Shin.L": (-16, 0, 0), "Thigh.R": (-18, 0, 0), "Shin.R": (-10, 0, 0),
                                   "Cloak": (-28, 0, -10),"Skirt.L": (-18, 0, 16),"Skirt.R": (-18, 0, -16),"Skirt.B": (-28, 0, -10)}),
        (14, (0.0, 0.004, -0.012),{"Pelvis": (-2, 5, 0), "Spine": (-5, 4, 0),   "Chest": (-5, 5, 0),  "Head": (6, -10, 0), "HatTip": (14, -4, 0),
                                   "Shoulder.R": (-4, 0, 0),   "UpperArm.R": (38, -6, 2),   "Forearm.R": (18, 0, 0), "Hand.R": (-12, 0, 0), "Weapon.R": (-56, -20, 0),
                                   "Shoulder.L": (4, 0, 0),    "UpperArm.L": (-8, 0, 6),    "Forearm.L": (20, 0, 0),
                                   "Thigh.L": (10, 0, 0), "Shin.L": (-10, 0, 0), "Thigh.R": (-8, 0, 0),  "Shin.R": (-6, 0, 0),
                                   "Cloak": (-14, 0, -4), "Skirt.L": (-10, 0, 8), "Skirt.R": (-10, 0, -8), "Skirt.B": (-14, 0, -4)}),
        (18, (0.0, 0.0, 0.0),     {"Spine": (-2, 0, 0),  "Chest": (0, 0, 0),    "Head": (0, 0, 0),   "HatTip": (0, 0, 0),
                                   "UpperArm.L": (8, 0, -4),   "Forearm.L": (18, 0, 0),
                                   "UpperArm.R": (10, 0, 4),   "Forearm.R": (22, 0, 0), "Weapon.R": (-30, 0, 0),
                                   "Cloak": (-4, 0, 0), "Skirt.L": (-2, 0, 3), "Skirt.R": (-2, 0, -3), "Skirt.B": (-4, 0, 0)}),
    ])

    # 7. CastPyre (0.73s bespoke Pyre Slot 1 spell animation, 22 frames @ 30fps, 11 dense keyframes):
    # Athletic back-foot plant & hip drop -> torso & right shoulder twist 38 deg back sweeping broom-glaive
    # high overhead-right while left palm pulls to chest -> explosive diagonal downward-forward overhead
    # cleave + left palm thrust toward target (peak extension frames 9-11) -> secondary broom-glaive
    # follow-through low-left, hat-tip & coat-skirt whip, and graceful settle into ready stance.
    build_clip("CastPyre", 22, [
        # f1: Ready stance start
        (1,  (0.0,    0.0,    0.0),   {"Pelvis": (0, 0, 0),    "Spine": (-2, 0, 0),  "Chest": (0, 0, 0),   "Head": (0, 0, 0),   "HatTip": (0, 0, 0),
                                       "Shoulder.L": (0, 0, 0),"UpperArm.L": (8, 0, -4),  "Forearm.L": (18, 0, 0), "Hand.L": (0, 0, 0),
                                       "Shoulder.R": (0, 0, 0),"UpperArm.R": (10, 0, 4),  "Forearm.R": (22, 0, 0), "Hand.R": (0, 0, 0), "Weapon.R": (-30, 0, 0),
                                       "Thigh.L": (0, 0, 0),   "Shin.L": (0, 0, 0),  "Foot.L": (0, 0, 0),
                                       "Thigh.R": (0, 0, 0),   "Shin.R": (0, 0, 0),  "Foot.R": (0, 0, 0),
                                       "Cloak": (-4, 0, 0),    "Skirt.L": (-2, 0, 3), "Skirt.R": (-2, 0, -3), "Skirt.B": (-4, 0, 0)}),
        # f3: Athletic back-foot plant & hip drop, sweeping broom-glaive out-right
        (3,  (0.012, -0.036,  0.020), {"Pelvis": (2, -6, 2),   "Spine": (2, -6, -1), "Chest": (3, -8, -2), "Head": (-2, 16, 0), "HatTip": (-6, 10, 0),
                                       "Shoulder.L": (6, 0, 4),"UpperArm.L": (24, -12, 14),"Forearm.L": (56, 0, 0),"Hand.L": (-10, 0, 0),
                                       "Shoulder.R": (-14,0,-10),"UpperArm.R": (8, 0, -48),"Forearm.R": (26, 0, 0),"Hand.R": (0, 0, 0), "Weapon.R": (-28, -10, -44),
                                       "Thigh.L": (22, 0, 0),  "Shin.L": (-28, 0, 0),"Foot.L": (6, 0, 0),
                                       "Thigh.R": (-20, 0, 0), "Shin.R": (-18, 0, 0),"Foot.R": (12, 0, 0),
                                       "Cloak": (-10, 0, 6),   "Skirt.L": (-6, 6, 8), "Skirt.R": (-8, 6, -10), "Skirt.B": (-12, 8, 0)}),
        # f5: Peak coiled anticipation — torso & right shoulder twisted 38 deg back, glaive high overhead-right, left palm at chest
        (5,  (0.018, -0.052,  0.030), {"Pelvis": (2, -10, 2),  "Spine": (4, -12, -2),"Chest": (6, -16, -3),"Head": (2, 34, 0),  "HatTip": (-12, 18, 0),
                                       "Shoulder.L": (10, 0, 6),"UpperArm.L": (36, -24, 24),"Forearm.L": (92, 0, 0),"Hand.L": (-18, 0, 0),
                                       "Shoulder.R": (-24,0,-20),"UpperArm.R": (6, 0, -92),"Forearm.R": (32, 0, 0),"Hand.R": (0, 0, 0), "Weapon.R": (-25, -18, -82),
                                       "Thigh.L": (26, 0, 0),  "Shin.L": (-34, 0, 0),"Foot.L": (8, 0, 0),
                                       "Thigh.R": (-26, 0, 0), "Shin.R": (-20, 0, 0),"Foot.R": (16, 0, 0),
                                       "Cloak": (-14, 8, 10),  "Skirt.L": (-10, 12, 14),"Skirt.R": (-14, 12, -18),"Skirt.B": (-16, 14, 0)}),
        # f6: Micro-hold stretch at top of coil before explosive whip
        (6,  (0.016, -0.050,  0.026), {"Pelvis": (2, -8, 2),   "Spine": (2, -10, -2),"Chest": (4, -14, -3),"Head": (4, 30, 0),  "HatTip": (-14, 20, 0),
                                       "Shoulder.L": (10, 0, 6),"UpperArm.L": (38, -22, 22),"Forearm.L": (90, 0, 0),"Hand.L": (-16, 0, 0),
                                       "Shoulder.R": (-22,0,-18),"UpperArm.R": (14, 0, -86),"Forearm.R": (28, 0, 0),"Hand.R": (-4, 0, 0), "Weapon.R": (-36, -24, -74),
                                       "Thigh.L": (26, 0, 0),  "Shin.L": (-34, 0, 0),"Foot.L": (8, 0, 0),
                                       "Thigh.R": (-26, 0, 0), "Shin.R": (-20, 0, 0),"Foot.R": (16, 0, 0),
                                       "Cloak": (-16, 8, 10),  "Skirt.L": (-10, 12, 14),"Skirt.R": (-14, 12, -18),"Skirt.B": (-18, 14, 0)}),
        # f8: Mid-snap explosive acceleration — torso snapping forward, broom-glaive arcing high overhead-forward
        (8,  (0.004, -0.028, -0.018), {"Pelvis": (-2, 2, 0),   "Spine": (-6, 2, 1), "Chest": (-6, 4, 1),  "Head": (14, -10, 0),"HatTip": (6, 4, 0),
                                       "Shoulder.L": (12, 0, 2),"UpperArm.L": (62, -6, 6), "Forearm.L": (46, 0, 0),"Hand.L": (-24, 0, 0),
                                       "Shoulder.R": (-14,0,-8),"UpperArm.R": (62, -6, -42),"Forearm.R": (18, 0, 0),"Hand.R": (-12, 0, 0),"Weapon.R": (-62, -36, -34),
                                       "Thigh.L": (30, 0, 0),  "Shin.L": (-32, 0, 0),"Foot.L": (6, 0, 0),
                                       "Thigh.R": (-24, 0, 0), "Shin.R": (-16, 0, 0),"Foot.R": (18, 0, 0),
                                       "Cloak": (-24, -6, -6), "Skirt.L": (-16, -6, 18),"Skirt.R": (-16, -6, -18),"Skirt.B": (-28, -6, 0)}),
        # f10: PEAK EXPLOSIVE RELEASE — diagonal downward-forward overhead cleave + left palm thrust straight at target!
        (10, (-0.006,-0.022, -0.054), {"Pelvis": (-6, 10, -2), "Spine": (-10, 8, 2),"Chest": (-10, 10, 2),"Head": (24, -26, 0),"HatTip": (-24, -14, 0),
                                       "Shoulder.L": (12, 0,-4),"UpperArm.L": (88, -8, 0), "Forearm.L": (8, 0, 0), "Hand.L": (-32, 0, 0),
                                       "Shoulder.R": (-12,0, 2),"UpperArm.R": (68, -14, 0),"Forearm.R": (10, 0, 0),"Hand.R": (-24, 0, 0),"Weapon.R": (-92, -48, 0),
                                       "Thigh.L": (34, 0, 0),  "Shin.L": (-36, 0, 0),"Foot.L": (6, 0, 0),
                                       "Thigh.R": (-28, 0, 0), "Shin.R": (-14, 0, 0),"Foot.R": (22, 0, 0),
                                       "Cloak": (-34, -10,-10),"Skirt.L": (-24, -12, 24),"Skirt.R": (-24, -12, -22),"Skirt.B": (-38, -10, 0)}),
        # f11: Peak extension sustain — palm flare & cleave downward drive
        (11, (-0.008,-0.026, -0.056), {"Pelvis": (-6, 12, -2), "Spine": (-10, 9, 2),"Chest": (-10, 12, 2),"Head": (24, -28, 0),"HatTip": (-30, -18, 0),
                                       "Shoulder.L": (12, 0,-4),"UpperArm.L": (82, -8,-4), "Forearm.L": (10, 0, 0),"Hand.L": (-30, 0, 0),
                                       "Shoulder.R": (-6, 0, 4),"UpperArm.R": (58, -10,-8),"Forearm.R": (12, 0, 0),"Hand.R": (-30, 0, 0),"Weapon.R": (-102, -32, 0),
                                       "Thigh.L": (34, 0, 0),  "Shin.L": (-38, 0, 0),"Foot.L": (6, 0, 0),
                                       "Thigh.R": (-28, 0, 0), "Shin.R": (-14, 0, 0),"Foot.R": (22, 0, 0),
                                       "Cloak": (-36, -12,-10),"Skirt.L": (-26, -14, 26),"Skirt.R": (-26, -14, -24),"Skirt.B": (-40, -12, 0)}),
        # f13: Secondary broom-glaive follow-through low-left + hat-tip & coat-skirt whip
        (13, (-0.010,-0.024, -0.042), {"Pelvis": (-4, 12, -2), "Spine": (-8, 10, 2),"Chest": (-8, 12, 2),"Head": (18, -24, 0),"HatTip": (18, -16, 0),
                                       "Shoulder.L": (8, 0,-2),"UpperArm.L": (46, -10, 12),"Forearm.L": (26, 0, 0),"Hand.L": (-14, 0, 0),
                                       "Shoulder.R": (6, 0, 8),"UpperArm.R": (48, -6, -18),"Forearm.R": (16, 0, 0),"Hand.R": (-36, 0, 0),"Weapon.R": (-112, -14, 0),
                                       "Thigh.L": (28, 0, 0),  "Shin.L": (-32, 0, 0),"Foot.L": (4, 0, 0),
                                       "Thigh.R": (-22, 0, 0), "Shin.R": (-14, 0, 0),"Foot.R": (18, 0, 0),
                                       "Cloak": (-28, -10,-12),"Skirt.L": (-22, -16, 24),"Skirt.R": (-20, -14, -20),"Skirt.B": (-32, -12, 0)}),
        # f16: Recoil recovery — lifting broom-glaive gracefully back toward right side, hat tip rebounding
        (16, (-0.004,-0.012, -0.018), {"Pelvis": (-2, 6, -1),  "Spine": (-5, 5, 1), "Chest": (-4, 6, 1),  "Head": (8, -10, 0), "HatTip": (12, 6, 0),
                                       "Shoulder.L": (4, 0, 0), "UpperArm.L": (24, -4, 2),"Forearm.L": (24, 0, 0),"Hand.L": (-4, 0, 0),
                                       "Shoulder.R": (4, 0, 4), "UpperArm.R": (26, -4,-6),"Forearm.R": (20, 0, 0),"Hand.R": (-18, 0, 0),"Weapon.R": (-70, -8, 0),
                                       "Thigh.L": (14, 0, 0),  "Shin.L": (-16, 0, 0),"Foot.L": (2, 0, 0),
                                       "Thigh.R": (-10, 0, 0), "Shin.R": (-8, 0, 0), "Foot.R": (8, 0, 0),
                                       "Cloak": (-14, -4, -4), "Skirt.L": (-10, -6, 12),"Skirt.R": (-10, -6, -12),"Skirt.B": (-16, -4, 0)}),
        # f19: Smooth settle toward ready stance
        (19, (0.0,   -0.003, -0.004), {"Pelvis": (0, 2, 0),    "Spine": (-3, 1, 0), "Chest": (-1, 2, 0),  "Head": (2, -2, 0),  "HatTip": (-3, 2, 0),
                                       "Shoulder.L": (0, 0, 0), "UpperArm.L": (12, 0, -2),"Forearm.L": (20, 0, 0),"Hand.L": (0, 0, 0),
                                       "Shoulder.R": (0, 0, 0), "UpperArm.R": (14, 0, 2), "Forearm.R": (22, 0, 0),"Hand.R": (-6, 0, 0),"Weapon.R": (-42, -2, 0),
                                       "Thigh.L": (4, 0, 0),   "Shin.L": (-4, 0, 0), "Foot.L": (0, 0, 0),
                                       "Thigh.R": (-2, 0, 0),  "Shin.R": (-2, 0, 0), "Foot.R": (2, 0, 0),
                                       "Cloak": (-6, 0, 0),    "Skirt.L": (-4, 0, 5), "Skirt.R": (-4, 0, -5), "Skirt.B": (-7, 0, 0)}),
        # f22: Clean return to ready stance
        (22, (0.0,    0.0,    0.0),   {"Pelvis": (0, 0, 0),    "Spine": (-2, 0, 0), "Chest": (0, 0, 0),   "Head": (0, 0, 0),   "HatTip": (0, 0, 0),
                                       "Shoulder.L": (0, 0, 0), "UpperArm.L": (8, 0, -4), "Forearm.L": (18, 0, 0),"Hand.L": (0, 0, 0),
                                       "Shoulder.R": (0, 0, 0), "UpperArm.R": (10, 0, 4), "Forearm.R": (22, 0, 0),"Hand.R": (0, 0, 0), "Weapon.R": (-30, 0, 0),
                                       "Thigh.L": (0, 0, 0),   "Shin.L": (0, 0, 0),  "Foot.L": (0, 0, 0),
                                       "Thigh.R": (0, 0, 0),   "Shin.R": (0, 0, 0),  "Foot.R": (0, 0, 0),
                                       "Cloak": (-4, 0, 0),    "Skirt.L": (-2, 0, 3), "Skirt.R": (-2, 0, -3), "Skirt.B": (-4, 0, 0)}),
    ])

    # 8. CastFrost (0.80s bespoke Frost Slot 2 spell animation, 24 frames @ 30fps, 11 dense keyframes):
    # Poised fencer/archmage side-step -> raise broom-glaive vertically in front of chest with balanced
    # two-handed flourish, chin slightly dipped under hat brim -> decisive forward lunge thrusting the
    # glaive spear straight ahead while left arm snaps back for aristocratic counterweight (peak lunge
    # frames 10-12) -> smooth poised withdrawal & flourish settle.
    build_clip("CastFrost", 24, [
        # f1: Ready stance start
        (1,  (0.0,    0.0,    0.0),   {"Pelvis": (0, 0, 0),    "Spine": (-2, 0, 0),  "Chest": (0, 0, 0),   "Head": (0, 0, 0),   "HatTip": (0, 0, 0),
                                       "Shoulder.L": (0, 0, 0),"UpperArm.L": (8, 0, -4),  "Forearm.L": (18, 0, 0), "Hand.L": (0, 0, 0),
                                       "Shoulder.R": (0, 0, 0),"UpperArm.R": (10, 0, 4),  "Forearm.R": (22, 0, 0), "Hand.R": (0, 0, 0), "Weapon.R": (-30, 0, 0),
                                       "Thigh.L": (0, 0, 0),   "Shin.L": (0, 0, 0),  "Foot.L": (0, 0, 0),
                                       "Thigh.R": (0, 0, 0),   "Shin.R": (0, 0, 0),  "Foot.R": (0, 0, 0),
                                       "Cloak": (-4, 0, 0),    "Skirt.L": (-2, 0, 3), "Skirt.R": (-2, 0, -3), "Skirt.B": (-4, 0, 0)}),
        # f3: Poised fencer/archmage side-step
        (3,  (0.024, -0.018,  0.012), {"Pelvis": (0, -6, 0),   "Spine": (-2, -3, 0), "Chest": (-2, -3, 0), "Head": (-4, 12, 0), "HatTip": (-4, 6, 0),
                                       "Shoulder.L": (6, 0, 6),"UpperArm.L": (28, 12, 10),"Forearm.L": (54, 0, 0), "Hand.L": (6, 0, 0),
                                       "Shoulder.R": (-4,0,-6),"UpperArm.R": (28, -8, -6), "Forearm.R": (50, 0, 0), "Hand.R": (0, 0, 0), "Weapon.R": (-52, -16, 0),
                                       "Thigh.L": (14, 0, -6), "Shin.L": (-16, 0, 0),"Foot.L": (4, 0, 0),
                                       "Thigh.R": (-10, 0, 6), "Shin.R": (-20, 0, 0),"Foot.R": (8, 0, 0),
                                       "Cloak": (-8, 6, 4),    "Skirt.L": (-6, 8, 8), "Skirt.R": (-6, 8, -8), "Skirt.B": (-8, 8, 0)}),
        # f5: Raise broom-glaive vertically in front of chest — two-handed flourish, chin slightly dipped under hat brim
        (5,  (0.020,  0.006,  0.008), {"Pelvis": (0, -10, 0),  "Spine": (-2, -4, 0), "Chest": (-2, -4, 0), "Head": (-10, 18, 0),"HatTip": (-12, 6, 0),
                                       "Shoulder.L": (8, 0, 8),"UpperArm.L": (44, 24, 18),"Forearm.L": (78, 0, 0),"Hand.L": (10, 0, 0),
                                       "Shoulder.R": (-6,0,-8),"UpperArm.R": (44, -14,-10),"Forearm.R": (72, 0, 0),"Hand.R": (0, 0, 0), "Weapon.R": (-74, -28, 0),
                                       "Thigh.L": (18, 0, -8), "Shin.L": (-22, 0, 0),"Foot.L": (4, 0, 0),
                                       "Thigh.R": (-14, 0, 6), "Shin.R": (-24, 0, 0),"Foot.R": (10, 0, 0),
                                       "Cloak": (-10, 10, 6),  "Skirt.L": (-8, 12, 10),"Skirt.R": (-8, 12, -10),"Skirt.B": (-10, 12, 0)}),
        # f7: Poised beat & coiled fencer crouch (chin tucked, eyes locked from under brim, ready to lunge)
        (7,  (0.010, -0.044,  0.022), {"Pelvis": (-2, -4, 0),  "Spine": (-5, -2, 0), "Chest": (-5, -2, 0), "Head": (-8, 10, 0), "HatTip": (-8, 4, 0),
                                       "Shoulder.L": (4, 0, 8),"UpperArm.L": (24, 18, 14),"Forearm.L": (56, 0, 0), "Hand.L": (0, 0, 0),
                                       "Shoulder.R": (-10,0,-6),"UpperArm.R": (32, -10, -8),"Forearm.R": (56, 0, 0),"Hand.R": (-18, 0, 0),"Weapon.R": (-72, -36, 0),
                                       "Thigh.L": (28, 0, -4), "Shin.L": (-38, 0, 0),"Foot.L": (8, 0, 0),
                                       "Thigh.R": (-22, 0, 4), "Shin.R": (-34, 0, 0),"Foot.R": (16, 0, 0),
                                       "Cloak": (-14, 6, 4),   "Skirt.L": (-10, 6, 14),"Skirt.R": (-10, 6, -14),"Skirt.B": (-16, 6, 0)}),
        # f10: PEAK DECISIVE FORWARD LUNGE — glaive spear thrust straight ahead (+Y), left arm snapped back for aristocratic counterweight!
        (10, (-0.010,-0.068, -0.088), {"Pelvis": (-6, 8, 0),   "Spine": (-8, 4, 0),  "Chest": (-8, 4, 0),  "Head": (18, -16, 0),"HatTip": (26, -10, 0),
                                       "Shoulder.L": (-14,0,12),"UpperArm.L": (-44, 18, 22),"Forearm.L": (12, 0, 0),"Hand.L": (-16, 0, 0),
                                       "Shoulder.R": (-14,0,-2),"UpperArm.R": (80, -12, 0),"Forearm.R": (8, 0, 0), "Hand.R": (-34, 0, 0),"Weapon.R": (-92, -48, 0),
                                       "Thigh.L": (48, 0, 0),  "Shin.L": (-52, 0, 0),"Foot.L": (4, 0, 0),
                                       "Thigh.R": (-38, 0, 0), "Shin.R": (-10, 0, 0),"Foot.R": (24, 0, 0),
                                       "Cloak": (-42, -10,-8), "Skirt.L": (-18, -10, 22),"Skirt.R": (-28, -10, -22),"Skirt.B": (-44, -10, 0)}),
        # f12: Peak thrust hold & piercing fencer follow-through extension
        (12, (-0.012,-0.070, -0.092), {"Pelvis": (-6, 10, 0),  "Spine": (-8, 4, 0),  "Chest": (-8, 4, 0),  "Head": (18, -18, 0),"HatTip": (32, -12, 0),
                                       "Shoulder.L": (-16,0,14),"UpperArm.L": (-48, 20, 24),"Forearm.L": (10, 0, 0),"Hand.L": (-18, 0, 0),
                                       "Shoulder.R": (-14,0,-2),"UpperArm.R": (82, -12, 0),"Forearm.R": (6, 0, 0), "Hand.R": (-36, 0, 0),"Weapon.R": (-92, -50, 0),
                                       "Thigh.L": (50, 0, 0),  "Shin.L": (-54, 0, 0),"Foot.L": (4, 0, 0),
                                       "Thigh.R": (-40, 0, 0), "Shin.R": (-8, 0, 0), "Foot.R": (26, 0, 0),
                                       "Cloak": (-44, -12,-8), "Skirt.L": (-18, -12, 24),"Skirt.R": (-30, -12, -24),"Skirt.B": (-46, -12, 0)}),
        # f14: Subtle poised recoil before withdrawal
        (14, (-0.008,-0.056, -0.068), {"Pelvis": (-4, 8, 0),   "Spine": (-6, 3, 0),  "Chest": (-6, 3, 0),  "Head": (14, -14, 0),"HatTip": (20, -6, 0),
                                       "Shoulder.L": (-10,0,10),"UpperArm.L": (-34, 14, 16),"Forearm.L": (18, 0, 0),"Hand.L": (-10, 0, 0),
                                       "Shoulder.R": (-10,0,-2),"UpperArm.R": (66, -10, 0),"Forearm.R": (16, 0, 0),"Hand.R": (-26, 0, 0),"Weapon.R": (-82, -40, 0),
                                       "Thigh.L": (40, 0, 0),  "Shin.L": (-44, 0, 0),"Foot.L": (4, 0, 0),
                                       "Thigh.R": (-32, 0, 0), "Shin.R": (-12, 0, 0),"Foot.R": (20, 0, 0),
                                       "Cloak": (-34, -8, -6), "Skirt.L": (-14, -8, 18),"Skirt.R": (-22, -8, -18),"Skirt.B": (-34, -8, 0)}),
        # f17: Smooth poised withdrawal — drawing glaive spear cleanly back upright toward chest
        (17, (0.006, -0.022, -0.024), {"Pelvis": (-2, 2, 0),   "Spine": (-4, 1, 0),  "Chest": (-3, 1, 0),  "Head": (6, -4, 0),  "HatTip": (-10, 4, 0),
                                       "Shoulder.L": (2, 0, 4), "UpperArm.L": (14, 8, 4), "Forearm.L": (44, 0, 0), "Hand.L": (4, 0, 0),
                                       "Shoulder.R": (-4,0,-4), "UpperArm.R": (36, -10,-6),"Forearm.R": (48, 0, 0), "Hand.R": (-10, 0, 0),"Weapon.R": (-64, -20, 0),
                                       "Thigh.L": (18, 0, 0),  "Shin.L": (-22, 0, 0),"Foot.L": (4, 0, 0),
                                       "Thigh.R": (-14, 0, 0), "Shin.R": (-14, 0, 0),"Foot.R": (10, 0, 0),
                                       "Cloak": (-18, 2, 0),   "Skirt.L": (-8, 2, 10), "Skirt.R": (-10, 2, -10),"Skirt.B": (-18, 2, 0)}),
        # f20: Aristocratic wrist flourish raising glaive back into vertical guard
        (20, (0.004, -0.006, -0.006), {"Pelvis": (0, -2, 0),   "Spine": (-2, -1, 0), "Chest": (-1, -1, 0), "Head": (0, 4, 0),   "HatTip": (-6, 4, 0),
                                       "Shoulder.L": (2, 0, 2), "UpperArm.L": (16, 4, -2),"Forearm.L": (32, 0, 0), "Hand.L": (4, 0, 0),
                                       "Shoulder.R": (-2,0,-2), "UpperArm.R": (20, -4, 0), "Forearm.R": (34, 0, 0),"Hand.R": (-2, 0, 0), "Weapon.R": (-44, -8, 0),
                                       "Thigh.L": (6, 0, 0),   "Shin.L": (-8, 0, 0), "Foot.L": (2, 0, 0),
                                       "Thigh.R": (-4, 0, 0),  "Shin.R": (-6, 0, 0), "Foot.R": (4, 0, 0),
                                       "Cloak": (-8, 2, 2),    "Skirt.L": (-4, 2, 5), "Skirt.R": (-4, 2, -5), "Skirt.B": (-8, 2, 0)}),
        # f22: Soft settle breath
        (22, (0.0,   -0.002,  0.0),   {"Pelvis": (0, -1, 0),   "Spine": (-2, 0, 0),  "Chest": (0, 0, 0),   "Head": (0, 2, 0),   "HatTip": (2, 0, 0),
                                       "Shoulder.L": (0, 0, 0), "UpperArm.L": (10, 0, -4),"Forearm.L": (22, 0, 0),"Hand.L": (0, 0, 0),
                                       "Shoulder.R": (0, 0, 0), "UpperArm.R": (12, 0, 3), "Forearm.R": (25, 0, 0),"Hand.R": (0, 0, 0), "Weapon.R": (-34, -2, 0),
                                       "Thigh.L": (2, 0, 0),   "Shin.L": (-2, 0, 0), "Foot.L": (0, 0, 0),
                                       "Thigh.R": (-1, 0, 0),  "Shin.R": (-2, 0, 0), "Foot.R": (1, 0, 0),
                                       "Cloak": (-5, 0, 0),    "Skirt.L": (-3, 0, 4), "Skirt.R": (-3, 0, -4), "Skirt.B": (-5, 0, 0)}),
        # f24: Clean return to ready stance
        (24, (0.0,    0.0,    0.0),   {"Pelvis": (0, 0, 0),    "Spine": (-2, 0, 0),  "Chest": (0, 0, 0),   "Head": (0, 0, 0),   "HatTip": (0, 0, 0),
                                       "Shoulder.L": (0, 0, 0), "UpperArm.L": (8, 0, -4), "Forearm.L": (18, 0, 0),"Hand.L": (0, 0, 0),
                                       "Shoulder.R": (0, 0, 0), "UpperArm.R": (10, 0, 4), "Forearm.R": (22, 0, 0),"Hand.R": (0, 0, 0), "Weapon.R": (-30, 0, 0),
                                       "Thigh.L": (0, 0, 0),   "Shin.L": (0, 0, 0),  "Foot.L": (0, 0, 0),
                                       "Thigh.R": (0, 0, 0),   "Shin.R": (0, 0, 0),  "Foot.R": (0, 0, 0),
                                       "Cloak": (-4, 0, 0),    "Skirt.L": (-2, 0, 3), "Skirt.R": (-2, 0, -3), "Skirt.B": (-4, 0, 0)}),
    ])

    # 9. HitReact (0.40s crisp stagger recoil, frames 1..12)
    build_clip("HitReact", 12, [
        (1,  (0.0, 0.0, 0.0),     {"Spine": (0, 0, 0),  "Chest": (0, 0, 0),   "Head": (0, 0, 0),  "HatTip": (0, 0, 0),
                                   "UpperArm.L": (6, 0, -4), "UpperArm.R": (6, 0, 4),
                                   "Skirt.L": (0, 0, 2), "Skirt.R": (0, 0, -2), "Skirt.B": (-4, 0, 0)}),
        (3,  (0.0, -0.022, 0.042),{"Spine": (18, 0, 4), "Chest": (18, -8, 0), "Head": (18, 6, 0), "HatTip": (-18, -6, 0),
                                   "Shoulder.L": (8, 0, 12), "UpperArm.L": (36, 0, -28), "Forearm.L": (52, 0, 0),
                                   "Shoulder.R": (-8, 0,-8), "UpperArm.R": (28, 0, 28),  "Forearm.R": (46, 0, 0), "Weapon.R": (16, 0, 0),
                                   "Cloak": (20, 0, 0), "Skirt.L": (12, 0, 10), "Skirt.R": (12, 0, -10), "Skirt.B": (14, 0, 0)}),
        (5,  (0.0, -0.018, 0.036),{"Spine": (14, 0, 3), "Chest": (14, -6, 0), "Head": (12, 4, 0), "HatTip": (26, 6, 0),
                                   "Shoulder.L": (6, 0, 8),  "UpperArm.L": (30, 0, -24), "Forearm.L": (46, 0, 0),
                                   "Shoulder.R": (-6, 0,-6), "UpperArm.R": (24, 0, 24),  "Forearm.R": (42, 0, 0), "Weapon.R": (12, 0, 0),
                                   "Cloak": (12, 0, 0), "Skirt.L": (6, 0, 8), "Skirt.R": (6, 0, -8), "Skirt.B": (6, 0, 0)}),
        (8,  (0.0, -0.008, 0.012),{"Spine": (5, 0, 1),  "Chest": (6, -2, 0),  "Head": (4, 2, 0),  "HatTip": (12, 2, 0),
                                   "Shoulder.L": (2, 0, 3),  "UpperArm.L": (14, 0, -10), "Forearm.L": (28, 0, 0),
                                   "Shoulder.R": (-2, 0,-2), "UpperArm.R": (12, 0, 12),  "Forearm.R": (28, 0, 0), "Weapon.R": (4, 0, 0),
                                   "Cloak": (2, 0, 0), "Skirt.L": (-2, 0, 4), "Skirt.R": (-2, 0, -4), "Skirt.B": (-4, 0, 0)}),
        (12, (0.0, 0.0, 0.0),     {"Spine": (0, 0, 0),  "Chest": (0, 0, 0),   "Head": (0, 0, 0),  "HatTip": (0, 0, 0),
                                   "UpperArm.L": (6, 0, -4), "UpperArm.R": (6, 0, 4),
                                   "Skirt.L": (0, 0, 2), "Skirt.R": (0, 0, -2), "Skirt.B": (-4, 0, 0)}),
    ])

    # 10. Defeat (0.80s dramatic knee-drop collapse, frames 1..24)
    build_clip("Defeat", 24, [
        (1,  (0.0,  0.0,    0.0),   {"Pelvis": (0, 0, 0),   "Spine": (0, 0, 0),   "Chest": (0, 0, 0),  "Head": (0, 0, 0),  "HatTip": (0, 0, 0),
                                     "Thigh.L": (0, 0, 0),  "Shin.L": (0, 0, 0),  "Thigh.R": (0, 0, 0), "Shin.R": (0, 0, 0),
                                     "UpperArm.L": (0, 0, 0), "UpperArm.R": (0, 0, 0),
                                     "Skirt.L": (-2, 0, 3), "Skirt.R": (-2, 0, -3), "Skirt.B": (-4, 0, 0)}),
        (6,  (0.0, -0.09,   0.02),  {"Pelvis": (-6, 0, 0),  "Spine": (-8, 0, 0),  "Chest": (-6, 0, 0), "Head": (-8, 0, 0), "HatTip": (14, 0, 0),
                                     "Thigh.L": (26, 0, 0), "Shin.L": (-52, 0, 0),"Thigh.R": (24, 0, 0), "Shin.R": (-48, 0, 0),
                                     "UpperArm.L": (14, 0, -10), "UpperArm.R": (12, 0, 10),
                                     "Skirt.L": (-10, 0, 12), "Skirt.R": (-10, 0, -12), "Skirt.B": (-12, 0, 0)}),
        (11, (0.0, -0.20,   0.04),  {"Pelvis": (-14, 0, 0), "Spine": (-16, 0, 0), "Chest": (-12, 0, 0),"Head": (-14, 0, 0),"HatTip": (22, 0, 0),
                                     "Thigh.L": (48, 0, 0), "Shin.L": (-90, 0, 0),"Thigh.R": (44, 0, 0), "Shin.R": (-84, 0, 0),
                                     "UpperArm.L": (28, 0, -20), "UpperArm.R": (24, 0, 20), "Weapon.R": (16, 0, 0),
                                     "Skirt.L": (-18, 0, 22), "Skirt.R": (-18, 0, -22), "Skirt.B": (-18, 0, 0)}),
        (17, (0.0, -0.32,  -0.02),  {"Pelvis": (-48, 0, 0), "Spine": (-14, 0, 0), "Chest": (-10, 0, 0),"Head": (2, 0, 0),  "HatTip": (-20, 0, 0),
                                     "Thigh.L": (36, 0, 0), "Shin.L": (-64, 0, 0),"Thigh.R": (32, 0, 0), "Shin.R": (-60, 0, 0),
                                     "UpperArm.L": (52, 0, -28), "UpperArm.R": (48, 0, 28), "Weapon.R": (-10, 0, 0),
                                     "Cloak": (-18, 0, 0), "Skirt.L": (-8, 0, 26), "Skirt.R": (-8, 0, -26), "Skirt.B": (-22, 0, 0)}),
        (24, (0.0, -0.40,  -0.08),  {"Pelvis": (-76, 0, 0), "Spine": (-12, 0, 0), "Chest": (-8, 0, 0), "Head": (12, 0, 0), "HatTip": (-28, 0, 0),
                                     "Thigh.L": (24, 0, 0), "Shin.L": (-42, 0, 0),"Thigh.R": (20, 0, 0), "Shin.R": (-38, 0, 0),
                                     "UpperArm.L": (68, 0, -32), "UpperArm.R": (64, 0, 32), "Weapon.R": (-16, 0, 0),
                                     "Cloak": (-22, 0, 0), "Skirt.L": (4, 0, 28), "Skirt.R": (4, 0, -28), "Skirt.B": (-28, 0, 0)}),
    ])

    # Clear active action so glTF exports all 10 NLA tracks cleanly
    arm_obj.animation_data.action = None
    reset_pose()
    bpy.ops.object.mode_set(mode="OBJECT")


def rig_and_animate_scene(mesh_objs: list, archetype: str = "tall") -> tuple:
    """Rigs all mesh_objs to a single Armature + skinned mesh with 10 NLA animations.
    Returns (arm_obj, char_mesh_obj)."""
    valid_meshes = [o for o in mesh_objs if o is not None and o.type == "MESH" and len(o.data.vertices) > 0]
    if not valid_meshes:
        raise RuntimeError("rig_and_animate_scene received no valid mesh objects")

    z_min, z_max, _x_max = _compute_bounds(valid_meshes, exclude_weapons=True)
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
