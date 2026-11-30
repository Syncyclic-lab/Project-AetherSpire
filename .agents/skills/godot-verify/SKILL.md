---
name: godot-verify
description: >-
  Run headless Godot 4.7.2 resource import validation, GDScript static-type
  parse checks, and the full GUT unit test suite. Use after editing any
  .gd, .tscn, .tres, .gdshader, or project.godot file.
---

# Godot Verification Skill

Runs the full headless Godot verification pipeline against `game/`:
1. Locates Godot 4.7.2 console binary (`godot` on PATH, `.local_tools/godot/`, or WinGet package directory).
2. Runs `godot --headless --path game --import --quit` to verify project import, shader compilation, and GDScript parsing with zero errors.
3. Runs the GUT unit test suite (`res://addons/gut/gut_cmdln.gd -gdir=res://tests/unit -gexit`).

## Scripts
- Windows PowerShell: [verify.ps1](./scripts/verify.ps1)
- Linux/CI Bash: [verify.sh](./scripts/verify.sh)

## Usage
```powershell
.\.agents\skills\godot-verify\scripts\verify.ps1
```
