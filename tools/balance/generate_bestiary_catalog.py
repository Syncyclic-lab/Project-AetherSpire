#!/usr/bin/env python3
"""Generate 12 EnemyProfile .tres families and 5 multi-phase BossProfile .tres resources."""

from __future__ import annotations

from pathlib import Path

# (id, name, family, faction, affinity, weak, lvl, hp, spd, rng, dmg, tele, cd, xp, gold, p_rgb, a_rgb, scale)
ENEMIES = [
    ("enemy_academy_sentinel", "Academy Ward Sentinel", "academy_sentinel", 0, 3, 2, 1, 165.0, 3.0, 3.8, 12.0, 0.90, 2.3, 40, 16, (0.36, 0.38, 0.50), (0.45, 0.85, 1.0), 1.0),
    ("enemy_rogue_tome_swarm", "Rogue Grimoire Swarm", "rogue_tome_swarm", 0, 3, 0, 3, 195.0, 4.1, 4.5, 14.0, 0.75, 2.0, 52, 22, (0.46, 0.24, 0.58), (1.0, 0.78, 0.30), 0.85),
    ("enemy_bramble_briarling", "Bramble Briarling", "bramble_briarling", 1, 1, 0, 6, 260.0, 3.6, 3.5, 18.0, 0.85, 2.1, 70, 32, (0.24, 0.48, 0.22), (0.68, 0.92, 0.32), 0.95),
    ("enemy_market_mimic_crate", "Enchanted Mimic Crate", "market_mimic_crate", 1, 0, 0, 8, 310.0, 3.2, 3.2, 22.0, 0.90, 2.4, 88, 45, (0.52, 0.34, 0.18), (0.95, 0.42, 0.22), 1.05),
    ("enemy_clockwork_automaton", "Clockwork Automaton", "clockwork_automaton", 2, 2, 1, 12, 420.0, 3.1, 4.2, 26.0, 0.90, 2.3, 120, 60, (0.72, 0.56, 0.24), (0.38, 0.88, 1.0), 1.1),
    ("enemy_canal_steam_drake", "Canal Steam Drake", "canal_steam_drake", 2, 0, 1, 14, 470.0, 4.0, 5.0, 29.0, 0.80, 2.1, 142, 72, (0.58, 0.40, 0.24), (1.0, 0.62, 0.20), 1.15),
    ("enemy_frostglass_wisp", "Frostglass Prism Wisp", "frostglass_wisp", 3, 1, 0, 18, 560.0, 4.3, 5.5, 34.0, 0.75, 2.0, 180, 92, (0.34, 0.82, 0.96), (0.86, 0.98, 1.0), 0.9),
    ("enemy_glacier_prism_golem", "Glacier Prism Golem", "glacier_prism_golem", 3, 1, 2, 21, 680.0, 2.8, 4.0, 40.0, 0.95, 2.5, 215, 110, (0.26, 0.62, 0.86), (0.52, 0.96, 1.0), 1.25),
    ("enemy_cinder_imp", "Cinder Foundry Imp", "cinder_imp", 4, 0, 1, 26, 760.0, 4.5, 4.8, 45.0, 0.70, 1.9, 265, 140, (0.76, 0.24, 0.14), (1.0, 0.66, 0.16), 0.85),
    ("enemy_obsidian_kiln_brute", "Obsidian Kiln Brute", "obsidian_kiln_brute", 4, 0, 1, 29, 920.0, 2.7, 4.2, 54.0, 1.00, 2.6, 310, 165, (0.24, 0.18, 0.22), (1.0, 0.38, 0.10), 1.3),
    ("enemy_void_acolyte", "Observatory Void Acolyte", "void_acolyte", 5, 3, 2, 33, 1020.0, 3.8, 6.0, 58.0, 0.80, 2.1, 365, 200, (0.28, 0.16, 0.56), (0.94, 0.44, 0.96), 1.05),
    ("enemy_starlight_stalker", "Starlight Conduit Stalker", "starlight_stalker", 5, 2, 3, 36, 1180.0, 4.6, 4.6, 65.0, 0.72, 1.85, 420, 240, (0.22, 0.18, 0.48), (1.0, 0.78, 0.32), 1.15),
]

# (id, name, family, faction, affinity, weak, lvl, hp, spd, rng, dmg, tele, cd, xp, gold, p_rgb, a_rgb, scale, mythic_id, district_id, phase_names)
BOSSES = [
    (
        "boss_bramble_matriarch",
        "Sylva, The Bramble Matriarch",
        "bramble_matriarch",
        1, 1, 0, 8, 950.0, 3.2, 5.2, 26.0, 0.95, 2.2, 420, 260,
        (0.20, 0.46, 0.22), (1.0, 0.74, 0.22), 1.65,
        "mythic_bramble_crown_hat", "bramble_market",
        ["Rootbound Awakening", "Thorngrove Rampage", "Heart of the Bramble"],
    ),
    (
        "boss_arch_artificer_chronos",
        "Arch-Artificer Chronos",
        "clockwork_chronos",
        2, 2, 1, 15, 1650.0, 3.4, 5.8, 36.0, 0.90, 2.1, 780, 480,
        (0.76, 0.56, 0.20), (0.34, 0.90, 1.0), 1.75,
        "mythic_chronos_gear_staff", "clockwork_canal",
        ["Pendulum Calibration", "Overclocked Surge", "Aether-Gear Meltdown"],
    ),
    (
        "boss_glacier_sovereign",
        "Vespera, The Glacier Sovereign",
        "glacier_sovereign",
        3, 1, 2, 22, 2450.0, 3.5, 6.2, 48.0, 0.85, 2.0, 1250, 760,
        (0.24, 0.72, 0.94), (0.90, 0.98, 1.0), 1.80,
        "mythic_frostglass_mantle", "frostglass_terrace",
        ["Prism Coronation", "Shattered Reflections", "Absolute Zero Reign"],
    ),
    (
        "boss_ignis_colossus",
        "Ignis-IX, The Foundry Colossus",
        "ignis_colossus",
        4, 0, 1, 30, 3400.0, 3.0, 5.5, 62.0, 1.00, 2.3, 1850, 1150,
        (0.32, 0.16, 0.16), (1.0, 0.48, 0.12), 1.95,
        "mythic_cinder_forge_boots", "cinder_foundry",
        ["Crucible Ignition", "Molten Fracture", "Superheated Core"],
    ),
    (
        "boss_fractured_archon",
        "Malakor, The Fractured Archon",
        "fractured_archon",
        5, 3, 2, 38, 4600.0, 3.8, 6.8, 76.0, 0.85, 1.9, 2800, 1800,
        (0.22, 0.12, 0.48), (1.0, 0.72, 0.25), 2.05,
        "mythic_astral_robe", "shattered_observatory",
        ["Conduit Alignment", "Celestial Rupture", "Event Horizon Finale"],
    ),
]


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    enemy_dir = repo_root / "game" / "rpg" / "data" / "enemies"
    boss_dir = repo_root / "game" / "rpg" / "data" / "bosses"
    enemy_dir.mkdir(parents=True, exist_ok=True)
    boss_dir.mkdir(parents=True, exist_ok=True)

    for (
        eid, name, family, faction, affinity, weak, lvl, hp, spd, rng, dmg,
        tele, cd, xp, gold, p_rgb, a_rgb, scale
    ) in ENEMIES:
        content = f"""[gd_resource type="Resource" script_class="EnemyProfile" load_steps=2 format=3]

[ext_resource type="Script" path="res://core/resources/enemy_profile.gd" id="1_ep"]

[resource]
script = ExtResource("1_ep")
id = &"{eid}"
display_name = "{name}"
family_id = &"{family}"
faction = {faction}
school_affinity = {affinity}
weak_school = {weak}
base_level = {lvl}
max_hp = {hp:.1f}
move_speed = {spd:.2f}
attack_range = {rng:.2f}
attack_damage = {dmg:.1f}
telegraph_sec = {tele:.2f}
attack_cooldown_sec = {cd:.2f}
xp_reward = {xp}
gold_reward = {gold}
primary_color = Color({p_rgb[0]:.2f}, {p_rgb[1]:.2f}, {p_rgb[2]:.2f}, 1)
accent_color = Color({a_rgb[0]:.2f}, {a_rgb[1]:.2f}, {a_rgb[2]:.2f}, 1)
scale_factor = {scale:.2f}
"""
        (enemy_dir / f"{eid}.tres").write_text(content, encoding="utf-8")

    for (
        bid, name, family, faction, affinity, weak, lvl, hp, spd, rng, dmg,
        tele, cd, xp, gold, p_rgb, a_rgb, scale, mythic_id, district_id, phases
    ) in BOSSES:
        phase_str = ", ".join(f'"{p}"' for p in phases)
        content = f"""[gd_resource type="Resource" script_class="BossProfile" load_steps=2 format=3]

[ext_resource type="Script" path="res://core/resources/boss_profile.gd" id="1_bp"]

[resource]
script = ExtResource("1_bp")
phase_thresholds = Array[float]([0.66, 0.33])
phase_names = Array[String]([{phase_str}])
guaranteed_mythic_item_id = &"{mythic_id}"
arena_fracture_radius = 12.0
district_id = &"{district_id}"
id = &"{bid}"
display_name = "{name}"
family_id = &"{family}"
faction = {faction}
school_affinity = {affinity}
weak_school = {weak}
base_level = {lvl}
max_hp = {hp:.1f}
move_speed = {spd:.2f}
attack_range = {rng:.2f}
attack_damage = {dmg:.1f}
telegraph_sec = {tele:.2f}
attack_cooldown_sec = {cd:.2f}
xp_reward = {xp}
gold_reward = {gold}
primary_color = Color({p_rgb[0]:.2f}, {p_rgb[1]:.2f}, {p_rgb[2]:.2f}, 1)
accent_color = Color({a_rgb[0]:.2f}, {a_rgb[1]:.2f}, {a_rgb[2]:.2f}, 1)
scale_factor = {scale:.2f}
"""
        (boss_dir / f"{bid}.tres").write_text(content, encoding="utf-8")

    print(f"[generate_bestiary_catalog] Wrote {len(ENEMIES)} EnemyProfile and {len(BOSSES)} BossProfile .tres files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
