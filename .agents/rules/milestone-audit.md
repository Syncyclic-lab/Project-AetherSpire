---
trigger: manual
---

# Milestone Audit Rubric (`@milestone-audit`)

Run this checklist before merging any milestone to `main`:

1. **Headless Engine Verification:**
   - `.\.agents\skills\godot-verify\scripts\verify.ps1` exits `0` with zero GDScript errors, zero missing resource warnings, and 100% GUT unit test pass rate.
2. **Catalog & Economy Integrity:**
   - `python tools/balance/validate_catalog.py` exits `0` (zero duplicate IDs, zero broken `res://` paths).
   - `python tools/balance/simulate_progression.py --ci` exits `0` (TTK, mana sustain, XP/gold curve within target bounds).
3. **Visual Fidelity Check:**
   - Run `visual-checkpoint` to capture the 8 fixed camera viewpoints and compare silhouettes, color saturation, ground sigil bloom, and warm/cool lighting against `docs/concept_art/`.
4. **Performance Budget:**
   - Jolt active debris stays `<= 160`; GPU particle counts and draw calls support 60 FPS target in *Sunspire Courtyard*.
5. **Roadmap Sync:**
   - Update `docs/ROADMAP.md` and the session `task.md` checklist to reflect verified completions only.
