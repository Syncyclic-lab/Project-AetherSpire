---
trigger: glob
globs: "game/rpg/**/*.tres, game/rpg/**/*.json, game/spells/data/**/*.tres"
---

# RPG, Narrative & Catalog Data Rules

1. **Zero Orphan Asset IDs:**
   - Every `res://` path referenced inside `.tres` or `.json` files (`sigil_decal_path`, `vfx_scene_path`, `visual_scene_path`, `intact_mesh_path`, `fractured_scene_path`) must exist on disk and pass `tools/balance/validate_catalog.py`.
2. **Quest & Dialogue Hygiene:**
   - Quest completion flags must follow `act<1|2|3>_<quest_slug>_<step>` or `side_<district>_<slug>_<step>`.
   - Dialogue graphs must form a valid directed graph with a reachable terminal/exit node and no dead-end loops.
3. **Balanced Stat & Economy Budgets (Levels 1–40):**
   - Gear `spell_power`, `max_health_bonus`, `max_mana_bonus`, and `gold_value` must scale monotonically with `level_req` and `rarity` (`COMMON` < `UNCOMMON` < `RARE` < `EPIC` < `MYTHIC`) and pass `tools/balance/simulate_progression.py --ci`.
