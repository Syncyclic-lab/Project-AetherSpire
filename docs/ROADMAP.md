# Project AetherSpire — Master Roadmap

**Repository:** `https://github.com/Syncyclic-lab/Project-AetherSpire`

---

## Phase 0 — Repository, Toolchain & Antigravity Control Plane Bootstrap
- [x] Git + Git LFS initialization, MIT `LICENSE`, `README.md`, `docs/concept_art/`
- [x] GitHub repository `Syncyclic-lab/Project-AetherSpire`
- [x] Antigravity Control Plane (`AGENTS.md`, 5 `.agents/rules/*.md`, 4 `.agents/skills/*`)
- [x] GitHub Actions CI (`.github/workflows/ci.yml`)
- [x] Local OSS toolchain installation (Godot 4.7.2, Blender 5.2.3 LTS, GUT v9.6.1, Terrain3D v1.1.0-stable)

## Milestone 1 — Core Contracts & Vertical Slice (*Sunspire Courtyard*)
- [x] `game/project.godot` with Forward+, JoltPhysics3D (`max_bodies=16384`), Layers 1–8, Autoloads, InputMap
- [x] Strongly typed `Resource` contracts (`SpellData`, `ItemData`, `QuestData`, `DestructibleProfile`)
- [x] `EventBus` & `GameState` singletons (Level 1–40 XP curve, 5-slot equipment, JSON save/load)
- [x] `StatusComponent` & elemental combos (`shatter_shock`, `astral_supernova`, `thermal_shatter`, `arc_overload`)
- [x] `WizardController` (third-person camera, aim zoom, soft lock-on, dash, mantle) + 5-slot visual rig + `SpellCaster`
- [x] Stylized *Wizard101* shaders (`stylized_pbr.gdshader`, `spell_sigil.gdshader`, `rune_bridge.gdshader`)
- [x] Jolt `DestructibleProp` + `DebrisPoolManager` (`MAX_ACTIVE_DEBRIS = 160`) + 3 destructible prop archetypes
- [x] 8 starter `SpellData` `.tres` (Pyre, Frost, Tempest, Astral) + starter gear sets + VFX scenes
- [x] Playable *Sunspire Courtyard* vertical slice arena + stylized HUD + 8 `VisualCheckpoint_*` cameras
- [x] Blender 5.2 `bpy` fracture/LOD generator + exported `.glb` pairs + Python catalog validator & Level 1–40 balance simulator + GUT unit tests (8/8 passing)

## Milestone 2 — Full Magic Grimoire, Combat Polish & Adaptive Audio
- [x] 44 spells across all 4 schools and 4 ranks (`Apprentice` → `Mythic`) + `SpellRegistry` & `SELF_BUFF` VFX
- [x] Full 8-combo elemental matrix & environmental interaction puzzles (`BurnableVines`, `FreezeableCanal`)
- [x] Radial Spell Wheel UI (`R`) & Grimoire Codex UI (`G`) with live slot rebinding
- [x] `IKModifier3D` (`TwoBoneIK3D` + `LookAtModifier3D`) staff-aim & foot-placement IK rig polish
- [x] Procedural adaptive audio stems (exploration/combat/boss) & velocity-scaled Jolt debris Foley

## Milestone 3 — Dense Open World (6 Districts & Streaming)
- [ ] Terrain3D v1.1 + floating islands + async district streaming
- [ ] 6 districts: *Sunspire Academy*, *Bramble Market*, *Clockwork Canal*, *Frostglass Terrace*, *Cinder Foundry*, *The Shattered Observatory*
- [ ] Day/night lighting & weather cycle, NPC daily schedules, Waystone fast travel

## Milestone 4 — RPG Progression, 120+ Gear Items & Bestiary
- [ ] 120+ gear items across 5 visible slots and 5 rarities (`Common` → `Mythic`)
- [ ] Levels 1–40 progression & school mastery trees validated via Monte Carlo balance sim
- [ ] 12 enemy families & 5 multi-phase bosses with destructible arena mechanics

## Milestone 5 — 3-Act Campaign (*The Fractured Conduit*) & Narrative
- [ ] Story Bible, 18 Main Quests, 3 Companion Arcs, 30+ District Side Quests
- [ ] Branching dialogue graphs & multiple endings + DAG/reachability CI validator
- [ ] Full multi-slot save/load world state persistence

## Milestone 6 — Visual QA, 60 FPS Optimization & Release
- [ ] 8-viewpoint `visual-checkpoint` inspection against `docs/concept_art/`
- [ ] 60 FPS Jolt/particle/streaming profiling & `@milestone-audit` pass
- [ ] Tagged `v1.0.0` release & cross-platform export builds
