---
trigger: glob
globs: "**/*.gd, **/*.tscn"
---

# GDScript & Scene Architecture Rules

1. **Strict Static Typing:**
   - Annotate every member variable, local variable (when type is non-obvious or `Variant`), function parameter, and return type (`-> void`, `-> float`, `-> bool`).
   - Use typed arrays (`Array[SpellData]`, `Array[Node3D]`) and typed dictionaries (`Dictionary[StringName, float]`).
2. **EventBus Contract Discipline:**
   - Do not reach across sibling systems via brittle `get_node("/root/...")` paths. Emit and connect through `EventBus` (`res://core/event_bus.gd`) or typed dependency injection (`@export` / method setters).
3. **Resource Schema Compliance:**
   - All `SpellData`, `ItemData`, `QuestData`, and `DestructibleProfile` instances must use the exact `class_name` schemas in `game/core/resources/`.
4. **Zero Circular Dependencies:**
   - Never `preload` a scene or script that mutually references the current `class_name`. Use `ResourceLoader.load` or signal indirection if breaking a cycle.
5. **Collision Layers:**
   - Always assign `collision_layer` and `collision_mask` matching the 8-layer bitmask table in `AGENTS.md`.
