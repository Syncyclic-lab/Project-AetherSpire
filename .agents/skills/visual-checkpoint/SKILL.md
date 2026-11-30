---
name: visual-checkpoint
description: >-
  Render 8 fixed Camera3D viewpoints in Sunspire Courtyard to PNG files so visual
  quality, Wizard101-inspired shaders, sigil bloom, and destruction silhouettes
  can be inspected against docs/concept_art/.
---

# Visual Checkpoint Skill

Steps through `VisualCheckpoint_1` through `VisualCheckpoint_8` in `game/world/districts/sunspire_courtyard.tscn` and saves `checkpoint_1.png`..`checkpoint_8.png` into `artifacts/visual_checkpoints/`.

## Scripts
- Runner: [run_visual_checkpoint.ps1](./scripts/run_visual_checkpoint.ps1)
- Godot Scene Driver: [capture_checkpoints.gd](./scripts/capture_checkpoints.gd)

## Usage
```powershell
.\.agents\skills\visual-checkpoint\scripts\run_visual_checkpoint.ps1
```
