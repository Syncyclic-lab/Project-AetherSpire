# Project AetherSpire

**A dense, open-world third-person action-RPG wizard game** featuring modernized *Wizard101*-inspired stylized visuals, flashy combo spellcasting, Jolt 3D destructible environments, and a 3-Act campaign — built using **100% free, open-source tools**.

---

## Core Pillars
- **Flashy Spellcasting:** 4 magic schools (`Pyre`, `Frost`, `Tempest`, `Astral`), 40+ spells across 4 ranks (`Apprentice` → `Mythic`), elemental combo reactions (`Shatter Shock`, `Astral Supernova`, `Thermal Shatter`, `Arc Overload`), animated ground-projected spinning spell sigils, hitstop, and dynamic lighting flashes.
- **Destructible Environments:** Jolt Physics 3D multi-stage prop fracturing (wood crates/stalls, masonry archways, arcane crystal seals) with radial impulse physics, tactical crush damage, burnable/freezeable interactions, and pooled debris dissolve cleanup (`MAX_ACTIVE_DEBRIS = 160`) maintaining 60 FPS.
- **Dense Open World:** Seamless Terrain3D + floating-island world organized into 6 vertically layered districts (*Sunspire Academy*, *Bramble Market*, *Clockwork Canal*, *Frostglass Terrace*, *Cinder Foundry*, *The Shattered Observatory*).
- **Full Story & RPG Progression:** 3-Act campaign (*The Fractured Conduit*), Levels 1–40 progression, 5 visible equipment slots (`Hat`, `Robe`, `Staff`, `Boots`, `Mantle`), 120+ gear items, 12 enemy families, and 5 multi-phase bosses.

---

## Visual Direction (Concept Art Ground Truth)
| Gear Tiers (Apprentice → Mythic) | Spellcasting & Destruction | Sunspire Academy Vista |
| :---: | :---: | :---: |
| ![Gear Tiers](docs/concept_art/01_gear_progression_tiers.jpg) | ![Combat & Destruction](docs/concept_art/02_spellcasting_destruction_combat.jpg) | ![Sunspire Vista](docs/concept_art/03_world_vista_sunspire_academy.jpg) |

---

## Free & Open-Source Tech Stack
| Layer | Tool | License |
| :--- | :--- | :--- |
| Game Engine & Physics | **Godot 4.7.2** + **JoltPhysics3D** | MIT |
| Terrain | **Terrain3D v1.1** | MIT |
| 3D & Fracture Automation | **Blender 5.2 LTS** (`bpy` headless CLI) | GPL / OSS |
| Testing & CI | **GUT v9.6.1** + **GitHub Actions** + **Git LFS** | MIT |
| Balance & Catalog QA | **Python 3** Monte Carlo Sim & Validator | PSF / MIT |

---

## Quickstart & Local Verification

### 1. Run Godot Headless Validation & GUT Unit Tests
```powershell
.\.agents\skills\godot-verify\scripts\verify.ps1
```

### 2. Run RPG Catalog & Balance Simulation
```powershell
python tools/balance/validate_catalog.py
python tools/balance/simulate_progression.py --ci
```

### 3. Generate Pre-Fractured 3D Props (Requires Blender 5.2)
```powershell
python .agents/skills/blender-fracture-export/scripts/run_fracture_export.py --all
```

### 4. Open Playable Vertical Slice (`Sunspire Courtyard`)
Open `game/project.godot` in Godot 4.7.2 and press **F5** (or run `godot --path game`).

---

## Repository Layout
```text
├── AGENTS.md                 # Antigravity workspace contract & invariants
├── .agents/
│   ├── rules/                # Modular glob/manual rules
│   └── skills/               # godot-verify, blender-fracture-export, rpg-balance-sim, visual-checkpoint
├── .github/workflows/        # Automated Godot + Python CI
├── docs/
│   ├── ROADMAP.md            # 6-Milestone Master Roadmap
│   └── concept_art/          # Visual ground truth references
├── game/                     # Godot 4.7.2 project root
│   ├── addons/               # GUT v9.6.1, Terrain3D v1.1
│   ├── core/                 # EventBus, GameState, typed Resource contracts
│   ├── player/               # Third-person controller, 5-slot rig, SpellCaster
│   ├── combat/               # StatusComponent, combos, DamageableTarget
│   ├── shaders/              # Stylized PBR, spinning sigils, rune bridges
│   ├── spells/               # Spell VFX & .tres spell catalog
│   ├── rpg/data/             # Gear, quest & destructible profile resources
│   ├── world/                # Districts, Jolt destruction & debris pooling
│   └── ui/                   # Stylized HUD & overlays
├── tests/unit/               # GUT unit test suite
└── tools/
    ├── blender/              # Headless bpy LOD & Cell Fracture pipeline
    └── balance/              # Catalog orphan-ID validator & Level 1-40 Monte Carlo sim
```

## License
[MIT](LICENSE)
