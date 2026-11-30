# Project AetherSpire — Workspace Guide & Contracts

**Engine:** Godot 4.7.2 (MIT) + JoltPhysics3D (`max_bodies >= 10000`) | **Terrain:** Built-In `HeightMapShape3D` Chunked Terrain (Zero Runtime DLLs) | **3D:** Blender 5.2 LTS (`bpy`) | **Tests:** GUT v9.6.1

---

## 1. Repository Map

- `game/` — Godot 4.7.2 project root (`project.godot`)
  - `game/addons/` — MIT dev/test plugins (`gut/`, excluded from release exports)
  - `game/core/` — `EventBus`, `GameState`, typed `Resource` schemas (`resources/`)
  - `game/player/` — Third-person wizard controller, 5-slot rig, `SpellCaster`
  - `game/combat/` — `StatusComponent`, elemental combo resolver, `DamageableTarget`
  - `game/shaders/` — Stylized painterly PBR, spinning ground sigils, rune bridges
  - `game/spells/` — Spell VFX scenes (`vfx/`) and `.tres` spell catalog (`data/`)
  - `game/rpg/` — RPG systems (`systems/`) and `.tres`/`.json` item/quest/destructible catalogs (`data/`)
  - `game/world/` — Districts (`districts/`), Jolt destruction (`destruction/`), streaming (`streaming/`)
  - `game/ui/` — Stylized HUD, Spell Wheel, Grimoire
  - `game/assets/` — Imported `.glb` props/characters (`*_intact.glb`, `*_fractured.glb`) and textures
- `tests/unit/` — GUT unit test suite (mapped via `res://tests` symlink or `game/tests` — see `game/tests/unit/`)
- `tools/blender/` — Headless Blender 5.2 `bpy` LOD & Cell Fracture exporters
- `tools/balance/` — Python catalog orphan-ID validator & Level 1–40 Monte Carlo simulator
- `docs/` — `ROADMAP.md` & `concept_art/` (visual ground truth)
- `.agents/` — Modular `.agents/rules/*.md` and `.agents/skills/*/SKILL.md`
- `.github/workflows/` — Headless CI verification

---

## 2. Non-Negotiable GDScript Invariants

1. **Strict Static Typing Everywhere:**
   - Every variable, parameter, and return type MUST be explicitly typed (`var speed: float = 7.5`, `func cast_spell(spell: SpellData) -> bool:`).
   - Use typed collections (`Array[StringName]`, `Array[SpellData]`, `Dictionary[int, ItemData]`).
   - Avoid `:=` on expressions that resolve to `Variant`; cast or annotate explicitly.
2. **Signal-Driven Decoupling via `EventBus`:**
   - Cross-system communication goes through `EventBus` (`res://core/event_bus.gd`) with strongly typed signal parameters.
   - Never couple UI directly to player/combat internals or destructibles directly to HUD nodes.
3. **Zero Hardcoded Magic Strings for IDs:**
   - Use `StringName` constants (e.g., `&"shatter_shock"`, `&"chilled"`) or typed `Resource` references (`SpellData.id`, `ItemData.id`).
4. **Resource-Driven Data:**
   - Gameplay items, spells, quests, and destructibles are `.tres` assets conforming to `game/core/resources/*.gd`.

---

## 3. Collision Layer Bitmask Table (Layers 1–8)

| Layer | Name | Bitmask | Purpose |
| :---: | :--- | :---: | :--- |
| 1 | `WorldStatic` | `1` | Terrain, towers, floors, static architecture |
| 2 | `Player` | `2` | Player wizard `CharacterBody3D` |
| 3 | `Enemy` | `4` | Enemies, golems, bosses |
| 4 | `SpellHitbox` | `8` | Projectiles, beams, AoE spell hurtboxes |
| 5 | `DestructibleIntact` | `16` | Unfractured `StaticBody3D` destructible props |
| 6 | `DestructibleDebris` | `32` | Fractured `RigidBody3D` shards (never block player camera) |
| 7 | `InteractableTrigger` | `64` | Waystones, NPC dialogue, quest triggers |
| 8 | `CameraBlock` | `128` | `SpringArm3D` camera collision geometry |

---

## 4. Multi-Agent Ownership & Contract-First Handoff

- **Systems, Narrative & Core Architecture Track (Opus 5.5 Profile):**
  - Owns `game/core/`, `game/player/`, `game/combat/`, `game/rpg/systems/`, `game/ui/`, `game/world/streaming/`.
- **VFX, Physics Math, Tooling, Balance & QA Track (Neon Profile):**
  - Owns `game/shaders/`, `game/spells/`, `game/world/destruction/`, `game/rpg/data/`, `tools/`, `.github/workflows/`, `game/tests/`.
- **Handoff Rule:** Systems Track defines and verifies `.gd` base classes and `EventBus` signal contracts before VFX/Data Track binds `.tres` resources or shaders. Do not modify the other track's owned schemas without a linked interface spec.

---

## 5. Verification Commands

- **Godot Headless Import + GUT Suite:** `.\.agents\skills\godot-verify\scripts\verify.ps1`
- **Catalog Integrity Check:** `python tools/balance/validate_catalog.py`
- **Balance Simulation (CI):** `python tools/balance/simulate_progression.py --ci`
- **Blender Fracture Export:** `python .agents/skills/blender-fracture-export/scripts/run_fracture_export.py --all`
- **Visual Checkpoints:** `.\.agents\skills\visual-checkpoint\scripts\run_visual_checkpoint.ps1`
