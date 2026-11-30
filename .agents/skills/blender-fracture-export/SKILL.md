---
name: blender-fracture-export
description: >-
  Generate stylized LOD0-LOD2 meshes and pre-fractured Jolt physics shard
  pairs (*_intact.glb and *_fractured.glb) via headless Blender 5.2 bpy CLI.
  Use when adding or regenerating destructible props or architectural assets.
---

# Blender Fracture & LOD Export Skill

Invokes `tools/blender/generate_fracture_pair.py` inside headless Blender 5.2 (`blender --background --python ...`) to procedurally model stylized props, bake LOD0–LOD2 variants, fracture shards, and export `.glb` pairs into `game/assets/props/`.

## Scripts
- Wrapper CLI: [run_fracture_export.py](./scripts/run_fracture_export.py)

## Usage
```powershell
python .agents/skills/blender-fracture-export/scripts/run_fracture_export.py --all
python .agents/skills/blender-fracture-export/scripts/run_fracture_export.py --prop wood_crate
```
