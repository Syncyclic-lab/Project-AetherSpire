---
name: rpg-balance-sim
description: >-
  Validate RPG resource catalogs (.tres/.json) for orphan IDs/paths and run the
  Level 1-40 Monte Carlo combat and economy balance simulation. Use after
  editing SpellData, ItemData, QuestData, or enemy stats.
---

# RPG Balance & Catalog Validation Skill

Executes both:
1. `tools/balance/validate_catalog.py` — Checks all `.tres` and `.json` definitions for duplicate IDs, schema completeness, and broken `res://` asset references.
2. `tools/balance/simulate_progression.py --ci` — Simulates Levels 1–40 combat TTK, DPS scaling, mana sustain, and gold economy curves.

## Scripts
- Runner: [run_balance_sim.py](./scripts/run_balance_sim.py)

## Usage
```powershell
python .agents/skills/rpg-balance-sim/scripts/run_balance_sim.py
```
