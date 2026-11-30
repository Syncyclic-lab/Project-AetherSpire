#!/usr/bin/env python3
"""Generate 56 additional QuestData .tres files (57 total) and 12 branching JSON dialogue graphs."""

from __future__ import annotations

import json
from pathlib import Path

# Act enum: 0=ACT_1, 1=ACT_2, 2=ACT_3, 3=SIDE, 4=COMPANION
# (id, title, act, district_id, prereqs, objectives, completion_flag, xp, gold, reward_items, summary)
MAIN_QUESTS_NEW = [
    # Act I (Q2-Q6; Q1 is existing act1_sunspire_trials.tres)
    ("act1_fractured_omen", "Fractures Beneath the Spire", 0, "sunspire_academy", ["act1_sunspire_trials_complete"], ["fracture_arcane_crystal_seal", "speak_scholar_elara"], "act1_fractured_omen_complete", 220, 95, ["sunspire_init_uncommon_hat"], "Investigate unstable crystal seals humming beneath Sunspire Courtyard."),
    ("act1_bramble_road", "Road to Bramble Market", 0, "bramble_market", ["act1_fractured_omen_complete"], ["visit_bramble_market", "clear_bramble_alley_vines"], "act1_bramble_road_complete", 310, 125, ["courtyard_sch_uncommon_boots"], "Travel via Waystone to Bramble Market and burn through the encroaching briars."),
    ("act1_crate_uprising", "The Crate Uprising", 0, "bramble_market", ["act1_bramble_road_complete"], ["fracture_wood_crate", "trigger_thermal_shatter_combo"], "act1_crate_uprising_complete", 410, 160, ["courtyard_sch_rare_staff"], "Shatter corrupted market crates and test Thermal Shatter combos."),
    ("act1_briar_heart", "Wards of the Briar Heart", 0, "bramble_market", ["act1_crate_uprising_complete"], ["speak_merchant_pip", "trigger_astral_supernova_combo"], "act1_briar_heart_complete", 520, 210, ["bramble_herb_uncommon_robe"], "Track corrupted amber shards to the heart of Bramble Market."),
    ("act1_matriarch_fall", "Fall of the Bramble Matriarch", 0, "bramble_market", ["act1_briar_heart_complete"], ["defeat_boss_bramble_matriarch"], "act1_matriarch_fall_complete", 720, 320, ["bramble_herb_rare_mantle"], "Defeat Sylva, The Bramble Matriarch, and recover the First Conduit Shard."),

    # Act II (Q7-Q12)
    ("act2_canal_lockdown", "Lockdown at Clockwork Canal", 1, "clockwork_canal", ["act1_matriarch_fall_complete"], ["visit_clockwork_canal", "freeze_canal_crossing"], "act2_canal_lockdown_complete", 880, 380, ["clockwork_art_uncommon_boots"], "Enter Clockwork Canal and freeze the aqueduct locks with Master Artificer Cog."),
    ("act2_chronos_reckoning", "Chronos Reckoning", 1, "clockwork_canal", ["act2_canal_lockdown_complete"], ["defeat_boss_arch_artificer_chronos"], "act2_chronos_reckoning_complete", 1120, 520, ["clockwork_art_rare_staff"], "Defeat Arch-Artificer Chronos and claim the Second Conduit Shard."),
    ("act2_frostglass_ascent", "Ascent to Frostglass Terrace", 1, "frostglass_terrace", ["act2_chronos_reckoning_complete"], ["visit_frostglass_terrace", "trigger_shatter_shock_combo"], "act2_frostglass_ascent_complete", 1320, 620, ["frostglass_prs_rare_hat"], "Cross the iridescent rune bridges of Frostglass Terrace alongside Sage Lyra."),
    ("act2_sovereign_shatter", "Crown of Shattered Ice", 1, "frostglass_terrace", ["act2_frostglass_ascent_complete"], ["defeat_boss_glacier_sovereign"], "act2_sovereign_shatter_complete", 1620, 780, ["frostglass_prs_epic_robe"], "Defeat Vespera, The Glacier Sovereign, and reclaim the Third Conduit Shard."),
    ("act2_foundry_breach", "Breach of the Cinder Foundry", 1, "cinder_foundry", ["act2_sovereign_shatter_complete"], ["visit_cinder_foundry", "fracture_masonry_archway"], "act2_foundry_breach_complete", 1900, 920, ["cinder_smith_rare_mantle"], "Descend into Cinder Foundry and shatter the volcanic kiln arches."),
    ("act2_colossus_quenched", "Quenching the Foundry Colossus", 1, "cinder_foundry", ["act2_foundry_breach_complete"], ["defeat_boss_ignis_colossus"], "act2_colossus_quenched_complete", 2300, 1180, ["cinder_smith_epic_staff"], "Defeat Ignis-IX, The Foundry Colossus, to secure the Fourth Conduit Shard."),

    # Act III (Q13-Q18)
    ("act3_starlight_crossing", "The Starlight Crossing", 2, "shattered_observatory", ["act2_colossus_quenched_complete"], ["visit_shattered_observatory", "speak_astronomer_vael"], "act3_starlight_crossing_complete", 2600, 1320, ["astral_arch_rare_hat"], "Ascend to The Shattered Observatory and consult High Astronomer Vael."),
    ("act3_first_astral_seal", "Western Conduit Seal", 2, "shattered_observatory", ["act3_starlight_crossing_complete"], ["fracture_arcane_crystal_seal"], "act3_first_astral_seal_complete", 2950, 1480, ["astral_arch_epic_boots"], "Break the Western Conduit Seal defended by Observatory Void Acolytes."),
    ("act3_second_astral_seal", "Eastern Conduit Seal", 2, "shattered_observatory", ["act3_first_astral_seal_complete"], ["trigger_celestial_tempest_combo"], "act3_second_astral_seal_complete", 3300, 1650, ["astral_arch_epic_robe"], "Unleash a Celestial Tempest combo to shatter the Eastern Conduit Seal."),
    ("act3_archons_truth", "Memory of the Fractured Archon", 2, "shattered_observatory", ["act3_second_astral_seal_complete"], ["discover_archon_truth"], "act3_archons_truth_complete", 3650, 1820, ["astral_arch_epic_staff"], "Uncover why the Academy Council originally sealed Malakor's Conduit."),
    ("act3_fractured_archon", "Duel at Event Horizon", 2, "shattered_observatory", ["act3_archons_truth_complete"], ["defeat_boss_fractured_archon"], "act3_fractured_archon_complete", 4400, 2400, ["astral_arch_mythic_hat"], "Defeat Malakor, The Fractured Archon, across all three sanctum phases."),
    ("act3_conduit_choice", "Fate of the Grand Conduit", 2, "shattered_observatory", ["act3_fractured_archon_complete"], ["choose_conduit_ending"], "act3_conduit_choice_complete", 5000, 3000, ["astral_arch_mythic_staff"], "Choose how the Grand Conduit reshapes AetherSpire's future."),
]

COMPANION_QUESTS = [
    ("comp_elara_1_lost_folio", "Elara: The Lost Folio", 4, "sunspire_academy", [], ["speak_scholar_elara", "fracture_wood_crate"], "comp_elara_1_complete", 260, 110, ["sunspire_init_uncommon_robe"], "Help Scholar Elara recover her scorched Pyre theorem from courtyard crates."),
    ("comp_elara_2_ember_theorem", "Elara: The Ember Theorem", 4, "cinder_foundry", ["comp_elara_1_complete"], ["visit_cinder_foundry", "trigger_astral_supernova_combo"], "comp_elara_2_complete", 950, 420, ["cinder_smith_rare_hat"], "Test Elara's Astral Supernova resonance inside Cinder Foundry."),
    ("comp_elara_3_council_oath", "Elara: Oath of the Spire", 4, "shattered_observatory", ["comp_elara_2_complete"], ["visit_shattered_observatory"], "comp_elara_3_complete", 1800, 880, ["astral_arch_rare_robe"], "Stand beside Scholar Elara to reform the Academy's ancient charter."),

    ("comp_cog_1_brass_pendulum", "Cog: The Brass Pendulum", 4, "clockwork_canal", [], ["visit_clockwork_canal", "fracture_masonry_archway"], "comp_cog_1_complete", 480, 220, ["clockwork_art_uncommon_hat"], "Clear collapsed masonry jamming Master Artificer Cog's canal sluice."),
    ("comp_cog_2_storm_dynamo", "Cog: Storm Dynamo", 4, "clockwork_canal", ["comp_cog_1_complete"], ["trigger_arc_overload_combo"], "comp_cog_2_complete", 1100, 520, ["clockwork_art_epic_mantle"], "Supercharge Cog's aqueduct dynamo using an Arc Overload combo."),
    ("comp_cog_3_open_aqueduct", "Cog: Free Waters of the Spire", 4, "frostglass_terrace", ["comp_cog_2_complete"], ["visit_frostglass_terrace"], "comp_cog_3_complete", 1850, 920, ["stormcaller_epic_staff"], "Link the Clockwork Canal locks to Frostglass Terrace's meltwater."),

    ("comp_lyra_1_prism_echoes", "Lyra: Prism Echoes", 4, "frostglass_terrace", [], ["visit_frostglass_terrace", "fracture_arcane_crystal_seal"], "comp_lyra_1_complete", 650, 300, ["frostglass_prs_rare_boots"], "Release trapped winter memories from Frostglass crystal seals."),
    ("comp_lyra_2_glacial_memory", "Lyra: Glacial Memory", 4, "frostglass_terrace", ["comp_lyra_1_complete"], ["trigger_starlight_stasis_combo"], "comp_lyra_2_complete", 1300, 640, ["frostglass_prs_epic_mantle"], "Weave a Starlight Stasis combo to stabilize Lyra's prism archive."),
    ("comp_lyra_3_aurora_pact", "Lyra: The Aurora Pact", 4, "shattered_observatory", ["comp_lyra_2_complete"], ["visit_shattered_observatory"], "comp_lyra_3_complete", 2000, 1050, ["frostglass_prs_mythic_hat"], "Seal the Aurora Pact with Sage Lyra beneath the Observatory stars."),
]

SIDE_DISTRICTS = [
    ("sunspire_academy", "Sunspire", 1, "sunspire_init_common_hat"),
    ("bramble_market", "Bramble", 6, "bramble_herb_uncommon_boots"),
    ("clockwork_canal", "Canal", 12, "clockwork_art_rare_robe"),
    ("frostglass_terrace", "Frostglass", 18, "frostglass_prs_rare_staff"),
    ("cinder_foundry", "Foundry", 26, "cinder_smith_epic_boots"),
    ("shattered_observatory", "Observatory", 34, "astral_arch_epic_hat"),
]

SIDE_TEMPLATES = [
    ("1_rune_survey", "Waystone Survey", "visit_{dist}", "Chart the ley-line resonance around the district Waystone."),
    ("2_rubble_clear", "Clearing the Rubble", "fracture_wood_crate", "Shatter unstable arcane debris blocking the district thoroughfare."),
    ("3_combo_exhibition", "Elemental Exhibition", "trigger_shatter_shock_combo", "Demonstrate a Shatter Shock combo for local apprentices."),
    ("4_archway_excavation", "Ancient Archway Excavation", "fracture_masonry_archway", "Collapse a cracked masonry arch to uncover buried relics."),
    ("5_crystal_harvest", "Conduit Crystal Harvest", "fracture_arcane_crystal_seal", "Fracture volatile arcane crystal seals for the guild archive."),
]


def write_quest_tres(
    out_dir: Path,
    qid: str,
    title: str,
    act: int,
    district_id: str,
    prereqs: list[str],
    objectives: list[str],
    completion_flag: str,
    xp: int,
    gold: int,
    reward_items: list[str],
    summary: str,
) -> None:
    prereq_str = ", ".join(f'&"{p}"' for p in prereqs)
    obj_str = ", ".join(f'&"{o}"' for o in objectives)
    item_str = ", ".join(f'&"{i}"' for i in reward_items)
    content = f"""[gd_resource type="Resource" script_class="QuestData" load_steps=2 format=3]

[ext_resource type="Script" path="res://core/resources/quest_data.gd" id="1_qd"]

[resource]
script = ExtResource("1_qd")
id = &"{qid}"
title = "{title}"
act = {act}
district_id = &"{district_id}"
prerequisite_flags = Array[StringName]([{prereq_str}])
objective_ids = Array[StringName]([{obj_str}])
completion_flag = &"{completion_flag}"
reward_xp = {xp}
reward_gold = {gold}
reward_item_ids = Array[StringName]([{item_str}])
summary = "{summary}"
"""
    (out_dir / f"{qid}.tres").write_text(content, encoding="utf-8")


def build_dialogues() -> dict[str, dict]:
    return {
        "act1_council_briefing": {
            "dialogue_id": "act1_council_briefing",
            "speaker_name": "Archivist Orin",
            "entry_node": "start",
            "nodes": {
                "start": {
                    "text": "The Grand Conduit cracked at dusk. Sunspire Courtyard's training seals are humming with wild magic.",
                    "choices": [
                        {"label": "I will pass the Courtyard Trials and stabilize the seals.", "next": "accept_trial", "accepts_quest": "act1_sunspire_trials", "sets_flag": "act1_briefing_accepted"},
                        {"label": "Tell me what happened to the Observatory.", "next": "lore_obs"},
                    ],
                },
                "lore_obs": {
                    "text": "High above Frostglass Terrace, Archon Malakor struck the central prism. Every floating island feels the tremor.",
                    "choices": [
                        {"label": "Then let us begin immediately.", "next": "accept_trial", "accepts_quest": "act1_sunspire_trials", "sets_flag": "act1_briefing_accepted"},
                        {"label": "I need a moment to prepare.", "next": ""},
                    ],
                },
                "accept_trial": {
                    "text": "Combine Frost and Tempest for Shatter Shock, fracture the archway, and report back when ready.",
                    "choices": [{"label": "On my way.", "next": ""}],
                },
            },
        },
        "act2_conduit_discovery": {
            "dialogue_id": "act2_conduit_discovery",
            "speaker_name": "Scholar Elara",
            "entry_node": "start",
            "nodes": {
                "start": {
                    "text": "The shards from Bramble Market and Clockwork Canal vibrate in unison. Malakor wasn't trying to destroy AetherSpire—he's unlocking the Council's vault.",
                    "choices": [
                        {"label": "We must stop him before the districts fall.", "next": "order_stance", "sets_flag": "act2_stance_order"},
                        {"label": "If the Council hid magic from the citizens, we need the full truth.", "next": "freedom_stance", "sets_flag": "act2_stance_freedom"},
                    ],
                },
                "order_stance": {
                    "text": "Agreed. Let's secure Frostglass Terrace and Cinder Foundry before ascending to the Observatory.",
                    "choices": [{"label": "Forward to the next district.", "next": ""}],
                },
                "freedom_stance": {
                    "text": "Careful with that thought—though I admit the Academy's monopoly has lasted too long. Let's find the truth at the Observatory.",
                    "choices": [{"label": "We'll uncover it together.", "next": ""}],
                },
            },
        },
        "act3_fractured_conduit_finale": {
            "dialogue_id": "act3_fractured_conduit_finale",
            "speaker_name": "The Fractured Conduit",
            "entry_node": "start",
            "nodes": {
                "start": {
                    "text": "Malakor kneels defeated among shattered starlight arches. The Grand Conduit pulses before you—four elemental schools awaiting a single weave.",
                    "choices": [
                        {"label": "[Restore] Reforge the Grand Conduit in harmony with the Academy and your companions.", "next": "end_restored", "sets_flag": "act3_conduit_choice_complete", "completes_quest": "act3_conduit_choice", "triggers_ending": "ending_restored_spire", "ending_title": "Dawn of the Restored Spire"},
                        {"label": "[Unbind] Shatter the central monopoly and scatter free starlight across all six districts.", "next": "end_unbound", "sets_flag": "act3_conduit_choice_complete", "completes_quest": "act3_conduit_choice", "triggers_ending": "ending_unbound_aether", "ending_title": "The Unbound Aether"},
                        {"label": "[Ascend] Absorb the Fractured Conduit and claim the Mantle of the Astral Sovereign.", "next": "end_sovereign", "sets_flag": "act3_conduit_choice_complete", "completes_quest": "act3_conduit_choice", "triggers_ending": "ending_astral_sovereign", "ending_title": "Mantle of the Astral Sovereign"},
                    ],
                },
                "end_restored": {
                    "text": "Golden dawn breaks over Sunspire Academy. Every rune bridge steadies, and your companions raise their staves in salute.",
                    "choices": [{"label": "Return to AetherSpire.", "next": ""}],
                },
                "end_unbound": {
                    "text": "A thousand iridescent ribbons cascade down to Bramble Market, Clockwork Canal, and Cinder Foundry—magic belongs to everyone.",
                    "choices": [{"label": "Return to AetherSpire.", "next": ""}],
                },
                "end_sovereign": {
                    "text": "Orbiting celestial rings crown your mantle. From the Shattered Observatory, the six floating districts answer your weave alone.",
                    "choices": [{"label": "Return to AetherSpire.", "next": ""}],
                },
            },
        },
        "companion_elara": {
            "dialogue_id": "companion_elara",
            "speaker_name": "Scholar Elara",
            "entry_node": "start",
            "nodes": {
                "start": {
                    "text": "My Pyre-Astral notes scattered when the courtyard archway trembled. Care to help an academy colleague?",
                    "choices": [
                        {"label": "I'll recover your lost folio.", "next": "accepted", "accepts_quest": "comp_elara_1_lost_folio", "sets_flag": "comp_elara_met"},
                        {"label": "Tell me about elemental combos.", "next": "tips"},
                        {"label": "Later, Elara.", "next": ""},
                    ],
                },
                "tips": {
                    "text": "Ignite a foe with Pyre, then follow with Astral for an Astral Supernova! Frost plus Tempest triggers Shatter Shock.",
                    "choices": [{"label": "Thanks for the tip.", "next": ""}],
                },
                "accepted": {
                    "text": "Splendid! Smash the courtyard crates and bring back the folio.",
                    "choices": [{"label": "Count on it.", "next": ""}],
                },
            },
        },
        "companion_cog": {
            "dialogue_id": "companion_cog",
            "speaker_name": "Master Artificer Cog",
            "entry_node": "start",
            "nodes": {
                "start": {
                    "text": "Half my brass waterwheels seized when the Conduit cracked! Freeze the canal locks or blast that fallen masonry!",
                    "choices": [
                        {"label": "I'll clear your sluice gate, Cog.", "next": "accepted", "accepts_quest": "comp_cog_1_brass_pendulum", "sets_flag": "comp_cog_met"},
                        {"label": "Just passing through the Canal.", "next": ""},
                    ],
                },
                "accepted": {
                    "text": "Grand! Use Tempest or Pyre on the jammed masonry arch and watch the gears sing again.",
                    "choices": [{"label": "I'm on it.", "next": ""}],
                },
            },
        },
        "companion_lyra": {
            "dialogue_id": "companion_lyra",
            "speaker_name": "Frostglass Sage Lyra",
            "entry_node": "start",
            "nodes": {
                "start": {
                    "text": "The crystal seals on Frostglass Terrace remember centuries of starlight—yet the Sovereign's frost has locked them silent.",
                    "choices": [
                        {"label": "Let's free the prism echoes together.", "next": "accepted", "accepts_quest": "comp_lyra_1_prism_echoes", "sets_flag": "comp_lyra_met"},
                        {"label": "I'll return once I'm stronger.", "next": ""},
                    ],
                },
                "accepted": {
                    "text": "Strike the crystal seals with Astral or Tempest spells to release their resonance.",
                    "choices": [{"label": "Consider it done.", "next": ""}],
                },
            },
        },
        "npc_archivist_orin": {
            "dialogue_id": "npc_archivist_orin",
            "speaker_name": "Archivist Orin",
            "entry_node": "start",
            "nodes": {
                "start": {
                    "text": "Welcome to Sunspire Academy's archive. All 44 spells in the Grimoire await your mastery.",
                    "choices": [
                        {"label": "Assign me the Courtyard Trials.", "next": "trials", "accepts_quest": "act1_sunspire_trials"},
                        {"label": "Farewell, Archivist.", "next": ""},
                    ],
                },
                "trials": {
                    "text": "Press [G] to study your Grimoire and [C] to invest Mastery Points as you level up.",
                    "choices": [{"label": "Understood.", "next": ""}],
                },
            },
        },
        "npc_merchant_pip": {
            "dialogue_id": "npc_merchant_pip",
            "speaker_name": "Apothecary Pip",
            "entry_node": "start",
            "nodes": {
                "start": {
                    "text": "Watch your step! My potion crates grew legs and ran straight toward the Bramble Matriarch!",
                    "choices": [
                        {"label": "I'll clear the market rubble.", "next": "thanks", "accepts_quest": "side_bramble_market_2_rubble_clear"},
                        {"label": "Stay safe, Pip.", "next": ""},
                    ],
                },
                "thanks": {
                    "text": "Burn those thorny alley vines with Pyre if you want a shortcut!",
                    "choices": [{"label": "Will do.", "next": ""}],
                },
            },
        },
        "npc_merchant_tessa": {
            "dialogue_id": "npc_merchant_tessa",
            "speaker_name": "Wandwright Tessa",
            "entry_node": "start",
            "nodes": {
                "start": {
                    "text": "Looking to upgrade from an Apprentice twig to a Mythic conduit staff? Defeat the district bosses for guaranteed Mythic drops!",
                    "choices": [
                        {"label": "I'll survey the market Waystone for you.", "next": "ok", "accepts_quest": "side_bramble_market_1_rune_survey"},
                        {"label": "Good to know!", "next": ""},
                    ],
                },
                "ok": {
                    "text": "Press [M] anytime to travel between discovered district Waystones.",
                    "choices": [{"label": "Thanks, Tessa.", "next": ""}],
                },
            },
        },
        "npc_forgesmith_korr": {
            "dialogue_id": "npc_forgesmith_korr",
            "speaker_name": "Runesmith Korr",
            "entry_node": "start",
            "nodes": {
                "start": {
                    "text": "Ignis-IX overheated the kiln! Shatter the cracked foundry arches to cool the forge floor!",
                    "choices": [
                        {"label": "I'll bring down the cracked arches.", "next": "forge", "accepts_quest": "side_cinder_foundry_4_archway_excavation"},
                        {"label": "I'm ready for the Colossus.", "next": ""},
                    ],
                },
                "forge": {
                    "text": "Frost spells hit Cinder-Forged enemies for bonus weakness damage—use it wisely!",
                    "choices": [{"label": "Got it.", "next": ""}],
                },
            },
        },
        "npc_astronomer_vael": {
            "dialogue_id": "npc_astronomer_vael",
            "speaker_name": "High Astronomer Vael",
            "entry_node": "start",
            "nodes": {
                "start": {
                    "text": "You have reached The Shattered Observatory. Beyond this rune bridge waits Malakor—and the choice that will define AetherSpire.",
                    "choices": [
                        {"label": "Tell me of the Fractured Conduit.", "next": "conduit"},
                        {"label": "I am ready to face the Conduit's choice.", "next": "ready", "accepts_quest": "act3_conduit_choice"},
                        {"label": "Let me prepare first.", "next": ""},
                    ],
                },
                "conduit": {
                    "text": "Three paths lie open once Malakor falls: restore the Spire, unbind the Aether for all, or claim the Sovereign Mantle.",
                    "choices": [{"label": "I will choose wisely.", "next": ""}],
                },
                "ready": {
                    "text": "May the stars guide your staff, Archmage.",
                    "choices": [{"label": "Farewell, Vael.", "next": ""}],
                },
            },
        },
        "npc_waystone_keeper": {
            "dialogue_id": "npc_waystone_keeper",
            "speaker_name": "Waystone Keeper",
            "entry_node": "start",
            "nodes": {
                "start": {
                    "text": "Every floating district holds a crystalline Waystone. Step close to attune it, then open your map with [M] to fast travel.",
                    "choices": [{"label": "Thank you.", "next": ""}],
                }
            },
        },
    }


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    quest_dir = repo_root / "game" / "rpg" / "data" / "quests"
    dialogue_dir = repo_root / "game" / "rpg" / "data" / "dialogues"
    quest_dir.mkdir(parents=True, exist_ok=True)
    dialogue_dir.mkdir(parents=True, exist_ok=True)

    written_q = 0
    for row in MAIN_QUESTS_NEW:
        write_quest_tres(quest_dir, *row)
        written_q += 1

    for row in COMPANION_QUESTS:
        write_quest_tres(quest_dir, *row)
        written_q += 1

    for dist_id, dist_short, base_lvl, reward_item in SIDE_DISTRICTS:
        for slug, title_suffix, obj_tmpl, summary in SIDE_TEMPLATES:
            qid = f"side_{dist_id}_{slug}"
            title = f"{dist_short}: {title_suffix}"
            obj = obj_tmpl.format(dist=dist_id)
            xp = 120 + base_lvl * 45
            gold = 45 + base_lvl * 18
            write_quest_tres(
                quest_dir,
                qid,
                title,
                3,
                dist_id,
                [],
                [obj],
                f"{qid}_complete",
                xp,
                gold,
                [reward_item],
                summary,
            )
            written_q += 1

    dialogues = build_dialogues()
    for d_id, payload in dialogues.items():
        (dialogue_dir / f"{d_id}.json").write_text(
            json.dumps(payload, indent=2) + "\n", encoding="utf-8"
        )

    total_q = len(list(quest_dir.glob("*.tres")))
    print(
        f"[generate_narrative_catalog] Wrote {written_q} new quests (total {total_q}) "
        f"and {len(dialogues)} branching dialogue graphs."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
