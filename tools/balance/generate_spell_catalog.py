#!/usr/bin/env python3
"""Generate 36 additional SpellData .tres resources (bringing total catalog to 44 spells).

Preserves the 8 starter Milestone 1 spells intact and adds 9 more per school
(Pyre, Frost, Tempest, Astral) across Ranks 1-4 and all 5 DeliveryTypes.
"""

from __future__ import annotations

from pathlib import Path

VFX_BY_DELIVERY = {
    0: "res://spells/vfx/spell_projectile.tscn",
    1: "res://spells/vfx/spell_beam.tscn",
    2: "res://spells/vfx/spell_nova.tscn",
    3: "res://spells/vfx/spell_ground_zone.tscn",
    4: "res://spells/vfx/spell_self_buff.tscn",
}

# (id, display_name, school, delivery, rank, mana, cast_time, cooldown, dmg, force, status, combos, desc)
NEW_SPELLS = [
    # --- PYRE (school=0) ---
    ("pyre_spark_volley", "Spark Volley", 0, 0, 1, 16.0, 0.35, 1.1, 30.0, 10.0, "ignited", {"chilled": "thermal_shatter", "shocked": "arc_overload"}, "Fires a crisp cluster of sunfire sparks."),
    ("pyre_hearth_ward", "Hearthfire Ward", 0, 4, 1, 18.0, 0.30, 8.0, 20.0, 4.0, "", {}, "Wraps the caster in a warm ember aura granting spell power and shield."),
    ("pyre_searing_ray", "Searing Solar Ray", 0, 1, 2, 22.0, 0.35, 2.2, 42.0, 16.0, "ignited", {"chilled": "thermal_shatter", "shocked": "arc_overload"}, "Projects a focused beam of Sunspire flame that melts stone."),
    ("pyre_magma_pool", "Magma Ring", 0, 3, 2, 26.0, 0.50, 4.5, 24.0, 14.0, "ignited", {"chilled": "thermal_shatter", "shocked": "arc_overload"}, "Scorches the cobblestones with a molten sigil circle."),
    ("pyre_phoenix_lance", "Phoenix Lance", 0, 0, 3, 28.0, 0.40, 2.4, 58.0, 22.0, "ignited", {"chilled": "thermal_shatter", "shocked": "arc_overload"}, "Hurls a winged spear of incandescent fire."),
    ("pyre_foundry_eruption", "Foundry Eruption", 0, 2, 3, 34.0, 0.50, 4.2, 66.0, 26.0, "ignited", {"chilled": "thermal_shatter", "shocked": "arc_overload"}, "Detonates a forge-grade blast wave that shatters masonry."),
    ("pyre_sun_mantle", "Solar Archon Mantle", 0, 4, 3, 30.0, 0.35, 11.0, 36.0, 6.0, "", {}, "Envelops the wizard in solar gold, boosting spell power and barrier."),
    ("pyre_inferno_beam", "Helios Cataclysm Beam", 0, 1, 4, 42.0, 0.45, 5.0, 88.0, 32.0, "ignited", {"chilled": "thermal_shatter", "shocked": "arc_overload"}, "Mythic beam of concentrated starfire capable of cleaving fortress arches."),
    ("pyre_supernova_pyre", "Sunspire Cataclysm", 0, 2, 4, 46.0, 0.60, 6.5, 96.0, 36.0, "ignited", {"chilled": "thermal_shatter", "shocked": "arc_overload"}, "Mythic fire nova unleashing radial shockwaves across the courtyard."),

    # --- FROST (school=1) ---
    ("frost_icicle_shard", "Icicle Dart", 1, 0, 1, 13.0, 0.30, 0.85, 25.0, 10.0, "chilled", {"ignited": "thermal_shatter", "astral_marked": "starlight_stasis"}, "Quick crystalline shard that chills targets on contact."),
    ("frost_glacial_aegis", "Glacial Aegis", 1, 4, 1, 18.0, 0.30, 8.5, 22.0, 4.0, "", {}, "Conjures floating frostglass plates that absorb incoming damage."),
    ("frost_winter_nova", "Hoarfrost Nova", 1, 2, 2, 24.0, 0.45, 3.2, 40.0, 17.0, "chilled", {"ignited": "thermal_shatter", "astral_marked": "starlight_stasis"}, "Radiates a freezing pulse that turns stone brittle."),
    ("frost_cryo_beam", "Frostglass Ray", 1, 1, 2, 21.0, 0.35, 2.0, 38.0, 15.0, "chilled", {"ignited": "thermal_shatter", "astral_marked": "starlight_stasis"}, "Channels a piercing cyan beam of sub-zero mist."),
    ("frost_blizzard_well", "Blizzard Sigil", 1, 3, 3, 30.0, 0.50, 5.0, 28.0, 16.0, "chilled", {"ignited": "thermal_shatter", "astral_marked": "starlight_stasis"}, "Summons a whirling snowstorm sigil over a wide area."),
    ("frost_avalanche_spear", "Avalanche Halberd", 1, 0, 3, 27.0, 0.40, 2.3, 56.0, 24.0, "chilled", {"ignited": "thermal_shatter", "astral_marked": "starlight_stasis"}, "Launches a heavy glacial javelin with high shatter force."),
    ("frost_diamond_ward", "Permafrost Ward", 1, 4, 3, 30.0, 0.35, 11.5, 38.0, 5.0, "", {}, "Fortifies the wizard with mythic frostglass armor and mana clarity."),
    ("frost_absolute_zero", "Absolute Zero Nova", 1, 2, 4, 44.0, 0.55, 6.0, 90.0, 34.0, "chilled", {"ignited": "thermal_shatter", "astral_marked": "starlight_stasis"}, "Mythic flash-freeze shockwave freezing everything in range."),
    ("frost_aurora_lance", "Boreal Sovereign Beam", 1, 1, 4, 40.0, 0.45, 4.8, 84.0, 30.0, "chilled", {"ignited": "thermal_shatter", "astral_marked": "starlight_stasis"}, "Mythic prism beam refracting glacial fury across the battlefield."),

    # --- TEMPEST (school=2) ---
    ("tempest_volt_bolt", "Volt Bolt", 2, 0, 1, 14.0, 0.30, 0.9, 27.0, 11.0, "shocked", {"chilled": "shatter_shock", "ignited": "plasma_flare", "astral_marked": "celestial_tempest"}, "Snaps a crackling bolt of storm violet toward the target."),
    ("tempest_gale_stride", "Zephyr Surge", 2, 4, 1, 17.0, 0.25, 8.0, 18.0, 4.0, "", {}, "Charges the wizard with stormlight, accelerating mana recovery."),
    ("tempest_thunder_zone", "Thunderhead Sigil", 2, 3, 2, 25.0, 0.45, 4.2, 23.0, 15.0, "shocked", {"chilled": "shatter_shock", "ignited": "plasma_flare", "astral_marked": "celestial_tempest"}, "Projects a crackling storm rune that strikes repeatedly."),
    ("tempest_chain_orb", "Fulmination Sphere", 2, 0, 2, 21.0, 0.35, 1.8, 39.0, 17.0, "shocked", {"chilled": "shatter_shock", "ignited": "plasma_flare", "astral_marked": "celestial_tempest"}, "Hurls a spinning ball of gold-rimmed lightning."),
    ("tempest_sky_sunder", "Sky-Sunder Beam", 2, 1, 3, 31.0, 0.35, 2.8, 62.0, 25.0, "shocked", {"chilled": "shatter_shock", "ignited": "plasma_flare", "astral_marked": "celestial_tempest"}, "High-voltage tempest lance that triggers Shatter Shock on chilled targets."),
    ("tempest_maelstrom_ring", "Maelstrom Pulse", 2, 2, 3, 33.0, 0.45, 4.0, 64.0, 27.0, "shocked", {"chilled": "shatter_shock", "ignited": "plasma_flare", "astral_marked": "celestial_tempest"}, "Unleashes a violent radial lightning shockwave."),
    ("tempest_storm_crown", "Stormcaller's Crown", 2, 4, 3, 29.0, 0.30, 11.0, 35.0, 6.0, "", {}, "Orbits the wizard with lightning rings boosting spell power."),
    ("tempest_leviathan_arc", "Tempest Sovereign Arc", 2, 1, 4, 43.0, 0.45, 5.2, 92.0, 35.0, "shocked", {"chilled": "shatter_shock", "ignited": "plasma_flare", "astral_marked": "celestial_tempest"}, "Mythic storm conduit beam tearing through arches and golems alike."),
    ("tempest_cataclysm_nova", "Aetherstorm Cataclysm", 2, 2, 4, 45.0, 0.55, 6.2, 94.0, 36.0, "shocked", {"chilled": "shatter_shock", "ignited": "plasma_flare", "astral_marked": "celestial_tempest"}, "Mythic cyclone detonation roaring with violet-gold thunder."),

    # --- ASTRAL (school=3) ---
    ("astral_comet_dart", "Comet Dart", 3, 0, 1, 13.0, 0.30, 0.85, 26.0, 12.0, "astral_marked", {"ignited": "astral_supernova", "shocked": "void_conduit"}, "Sends a streaking indigo starbolt that marks foes with astral dust."),
    ("astral_starlight_veil", "Starlight Veil", 3, 4, 1, 18.0, 0.30, 8.5, 21.0, 4.0, "", {}, "Surrounds the caster with orbiting constellation sigils."),
    ("astral_prism_beam", "Observatory Prism Ray", 3, 1, 2, 22.0, 0.35, 2.1, 41.0, 18.0, "astral_marked", {"ignited": "astral_supernova", "shocked": "void_conduit"}, "Fires a refracted starlight beam tuned to shatter crystal seals."),
    ("astral_nebula_burst", "Nebula Burst", 3, 2, 2, 25.0, 0.45, 3.3, 43.0, 19.0, "astral_marked", {"ignited": "astral_supernova", "shocked": "void_conduit"}, "Expands a pink-indigo starlight wave around the wizard."),
    ("astral_meteor_orb", "Falling Star Orb", 3, 0, 3, 29.0, 0.40, 2.5, 60.0, 26.0, "astral_marked", {"ignited": "astral_supernova", "shocked": "void_conduit"}, "Hurls a dense celestial core that fractures heavy stone."),
    ("astral_eclipse_beam", "Eclipse Conduit Beam", 3, 1, 3, 32.0, 0.40, 3.0, 65.0, 27.0, "astral_marked", {"ignited": "astral_supernova", "shocked": "void_conduit"}, "Channels twin golden-violet observatory rings into a piercing beam."),
    ("astral_archmage_halo", "Archmage Celestial Halo", 3, 4, 3, 32.0, 0.35, 12.0, 40.0, 6.0, "", {}, "Manifests the mythic starry halo of the Shattered Observatory."),
    ("astral_supernova_nova", "Supernova Convergence", 3, 2, 4, 46.0, 0.55, 6.4, 95.0, 36.0, "astral_marked", {"ignited": "astral_supernova", "shocked": "void_conduit"}, "Mythic cosmic detonation igniting the sky in starlight bloom."),
    ("astral_singularity_zone", "Celestial Singularity", 3, 3, 4, 42.0, 0.55, 6.0, 40.0, 30.0, "astral_marked", {"ignited": "astral_supernova", "shocked": "void_conduit"}, "Mythic spinning observatory vortex pulsing with immense astral force."),
]


def format_combos(combos: dict[str, str]) -> str:
    if not combos:
        return "{}"
    lines = ["{"]
    items = list(combos.items())
    for idx, (k, v) in enumerate(items):
        comma = "," if idx < len(items) - 1 else ""
        lines.append(f'&"{k}": &"{v}"{comma}')
    lines.append("}")
    return "\n".join(lines)


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    out_dir = repo_root / "game" / "spells" / "data"
    out_dir.mkdir(parents=True, exist_ok=True)

    written = 0
    for (
        spell_id,
        display_name,
        school,
        delivery,
        rank,
        mana,
        cast_time,
        cooldown,
        dmg,
        force,
        status,
        combos,
        desc,
    ) in NEW_SPELLS:
        vfx_path = VFX_BY_DELIVERY[delivery]
        content = f"""[gd_resource type="Resource" script_class="SpellData" load_steps=2 format=3]

[ext_resource type="Script" path="res://core/resources/spell_data.gd" id="1_sd"]

[resource]
script = ExtResource("1_sd")
id = &"{spell_id}"
display_name = "{display_name}"
school = {school}
delivery = {delivery}
rank = {rank}
mana_cost = {mana}
cast_time_sec = {cast_time}
cooldown_sec = {cooldown}
base_damage = {dmg}
destruction_force = {force}
applies_status = &"{status}"
combo_triggers = {format_combos(combos)}
sigil_decal_path = "res://spells/vfx/ground_sigil.tscn"
vfx_scene_path = "{vfx_path}"
description = "{desc}"
"""
        (out_dir / f"{spell_id}.tres").write_text(content, encoding="utf-8")
        written += 1

    total = len(list(out_dir.glob("*.tres")))
    print(f"[generate_spell_catalog] Wrote {written} new spells. Total catalog: {total} spells.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
