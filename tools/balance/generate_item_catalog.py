#!/usr/bin/env python3
"""Generate 120 additional ItemData .tres resources (bringing total catalog to 126 items).

Preserves the 6 starter Milestone 1 items intact, adds 4 boss-exclusive Mythics,
and generates 116 tiered items spanning all 5 slots (Hat, Robe, Staff, Boots, Mantle)
and all 5 rarities (Common -> Mythic) across Levels 1-40.
"""

from __future__ import annotations

from pathlib import Path

SLOTS = [
    (0, "hat", "Hat", ["Brim", "Cowl", "Pointed Hat", "Diadem", "Spire-Hat"]),
    (1, "robe", "Robe", ["Tunic", "Vestment", "Robe", "Raiment", "Regalia"]),
    (2, "staff", "Staff", ["Wand", "Rod", "Staff", "Scepter", "Conduit"]),
    (3, "boots", "Boots", ["Slippers", "Treads", "Boots", "Greaves", "Striders"]),
    (4, "mantle", "Mantle", ["Shawl", "Scarf", "Mantle", "Epaulets", "Aegis-Cloak"]),
]

RARITY_META = [
    # (rarity_idx, slug, mult, primary_rgb, accent_rgb)
    (0, "common", 1.00, (0.50, 0.44, 0.38), (0.76, 0.72, 0.64)),
    (1, "uncommon", 1.28, (0.24, 0.56, 0.48), (0.48, 0.90, 0.62)),
    (2, "rare", 1.62, (0.24, 0.48, 0.84), (0.42, 0.84, 1.00)),
    (3, "epic", 2.05, (0.54, 0.18, 0.64), (0.95, 0.76, 0.28)),
    (4, "mythic", 2.60, (0.24, 0.14, 0.52), (1.00, 0.72, 0.22)),
]

THEMES = [
    (1, "Sunspire Initiate", "sunspire_init"),
    (5, "Courtyard Scholar", "courtyard_sch"),
    (10, "Bramble Herbalist", "bramble_herb"),
    (15, "Clockwork Artificer", "clockwork_art"),
    (20, "Frostglass Prism", "frostglass_prs"),
    (25, "Stormcaller", "stormcaller"),
    (30, "Cinder Runesmith", "cinder_smith"),
    (35, "Astral Archmage", "astral_arch"),
    (40, "Sovereign Conduit", "sovereign_cnd"),
]

# Boss-specific Mythics (4 new + existing mythic_astral_robe = 5 boss Mythics)
BOSS_MYTHICS = [
    (
        "mythic_bramble_crown_hat",
        "Crown of the Bramble Matriarch",
        0,
        4,
        8,
        24.0,
        65.0,
        55.0,
        2.6,
        0.07,
        680,
        (0.22, 0.48, 0.26),
        (1.0, 0.74, 0.24),
        "Woven from living amber-briar crowns dropped by the Bramble Matriarch.",
    ),
    (
        "mythic_chronos_gear_staff",
        "Chronos-Gear Conduit Staff",
        2,
        4,
        15,
        44.0,
        50.0,
        85.0,
        4.0,
        0.10,
        1350,
        (0.76, 0.56, 0.22),
        (0.32, 0.92, 1.0),
        "A ticking brass-and-stormlight staff forged by Arch-Artificer Chronos.",
    ),
    (
        "mythic_frostglass_mantle",
        "Mantle of the Glacier Sovereign",
        4,
        4,
        22,
        52.0,
        110.0,
        95.0,
        4.6,
        0.11,
        2050,
        (0.28, 0.78, 0.96),
        (0.88, 0.98, 1.0),
        "Refracts glacial starlight around the wizard's shoulders.",
    ),
    (
        "mythic_cinder_forge_boots",
        "Kiln-Strider Mythic Boots",
        3,
        4,
        30,
        62.0,
        140.0,
        110.0,
        5.2,
        0.12,
        2850,
        (0.46, 0.16, 0.14),
        (1.0, 0.56, 0.16),
        "Volcanic runic boots forged in the heart of Cinder Foundry.",
    ),
]


def write_item_tres(
    out_dir: Path,
    item_id: str,
    display_name: str,
    slot: int,
    rarity: int,
    level_req: int,
    spell_power: float,
    hp_bonus: float,
    mana_bonus: float,
    regen_bonus: float,
    crit: float,
    gold_val: int,
    primary_rgb: tuple[float, float, float],
    accent_rgb: tuple[float, float, float],
    desc: str,
) -> None:
    content = f"""[gd_resource type="Resource" script_class="ItemData" load_steps=2 format=3]

[ext_resource type="Script" path="res://core/resources/item_data.gd" id="1_id"]

[resource]
script = ExtResource("1_id")
id = &"{item_id}"
display_name = "{display_name}"
slot = {slot}
rarity = {rarity}
level_req = {level_req}
spell_power = {spell_power:.1f}
max_health_bonus = {hp_bonus:.1f}
max_mana_bonus = {mana_bonus:.1f}
mana_regen_bonus = {regen_bonus:.2f}
crit_chance = {crit:.3f}
gold_value = {gold_val}
visual_scene_path = "res://player/wizard_player.tscn"
primary_color = Color({primary_rgb[0]:.2f}, {primary_rgb[1]:.2f}, {primary_rgb[2]:.2f}, 1)
accent_color = Color({accent_rgb[0]:.2f}, {accent_rgb[1]:.2f}, {accent_rgb[2]:.2f}, 1)
description = "{desc}"
"""
    (out_dir / f"{item_id}.tres").write_text(content, encoding="utf-8")


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    out_dir = repo_root / "game" / "rpg" / "data" / "items"
    out_dir.mkdir(parents=True, exist_ok=True)

    written = 0
    for row in BOSS_MYTHICS:
        write_item_tres(out_dir, *row)
        written += 1

    # Generate 116 tiered items across 9 level bands x 5 slots x 2-3 rarities
    # Total generated = 4 + 116 = 120 new (+ 6 existing = 126 total items)
    slot_weights = {
        0: (0.85, 0.80, 0.90),  # Hat
        1: (1.00, 1.35, 1.15),  # Robe
        2: (1.45, 0.45, 1.10),  # Staff
        3: (0.70, 0.85, 0.75),  # Boots
        4: (0.95, 0.90, 1.00),  # Mantle
    }

    target_new = 120
    for theme_idx, (lvl, theme_name, theme_slug) in enumerate(THEMES):
        # Choose rarities appropriate for this level tier
        if lvl <= 5:
            rarities_for_tier = [0, 1, 2]
        elif lvl <= 15:
            rarities_for_tier = [1, 2, 3]
        elif lvl <= 25:
            rarities_for_tier = [2, 3, 4]
        else:
            rarities_for_tier = [2, 3, 4]

        for slot_idx, slot_slug, _slot_title, noun_list in SLOTS:
            sp_w, hp_w, mp_w = slot_weights[slot_idx]
            for r_idx in rarities_for_tier:
                if written >= target_new:
                    break
                _, r_slug, r_mult, p_rgb, a_rgb = RARITY_META[r_idx]
                item_id = f"{theme_slug}_{r_slug}_{slot_slug}"
                noun = noun_list[min(r_idx, len(noun_list) - 1)]
                display_name = f"{theme_name} {noun}"

                base_sp = (3.5 + lvl * 1.15) * sp_w * r_mult
                base_hp = (10.0 + lvl * 3.0) * hp_w * r_mult
                base_mp = (8.0 + lvl * 2.2) * mp_w * r_mult
                regen = (0.4 + lvl * 0.08) * r_mult
                crit = min(0.18, (0.01 + lvl * 0.0018) * r_mult)
                gold = int(round((22.0 + lvl * 38.0) * (r_mult ** 1.35)))
                desc = f"Tier Lv {lvl} {r_slug.capitalize()} {theme_name} {noun.lower()} imbued with AetherSpire runes."

                write_item_tres(
                    out_dir,
                    item_id,
                    display_name,
                    slot_idx,
                    r_idx,
                    lvl,
                    base_sp,
                    base_hp,
                    base_mp,
                    regen,
                    crit,
                    gold,
                    p_rgb,
                    a_rgb,
                    desc,
                )
                written += 1

    total = len(list(out_dir.glob("*.tres")))
    print(f"[generate_item_catalog] Wrote {written} new items. Total ItemData catalog: {total} items.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
