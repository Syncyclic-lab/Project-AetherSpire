---
trigger: model_decision
description: Apply when creating or modifying Jolt 3D physics, destructible props, fracture pairs, debris pooling, radial impulses, or collision masks.
---

# Jolt Physics & Destructible Environment Rules

1. **Pre-Fractured Mesh Pairing:**
   - Every destructible asset uses an intact static representation paired with pre-fractured rigid-body shards (`*_intact.glb` + `*_fractured.glb`, or modular shard scenes bound to `DestructibleProfile`). Never run runtime CSG mesh slicing on the main thread.
2. **Active Debris Pool Cap:**
   - Register every spawned debris `RigidBody3D` with `DebrisPool` (`res://world/destruction/debris_pool_manager.gd`).
   - Enforce `MAX_ACTIVE_DEBRIS = 160`. When exceeded, immediately trigger dissolve eviction on the oldest sleeping/active shards.
3. **Jolt Stability & Sleep Thresholds:**
   - `project.godot` must run `Jolt Physics` with `max_bodies >= 10000`.
   - Debris shards start awake for radial blast impulse, enable Jolt sleeping (`can_sleep = true`), and dissolve smoothly (`dissolve_amount` `0.0 -> 1.0` over `0.6s`) after `debris_lifetime_sec`.
4. **Collision Layer Discipline:**
   - Intact props sit on Layer 5 (`DestructibleIntact`, bitmask `16`) and collide with `SpellHitbox` + actors.
   - Fractured shards sit on Layer 6 (`DestructibleDebris`, bitmask `32`) and collide with `WorldStatic` (1) + `Enemy` (4) + `DestructibleDebris` (32), **excluding** `CameraBlock` (128) and `Player` (2) after initial burst so debris never traps player movement or camera spring arms.
5. **Tactical Interactions:**
   - Falling debris deals crush damage (`velocity.length() * mass * profile.crush_damage_multiplier`) to `DamageableTarget` nodes on impact.
   - `burnable` wood props take `1.5x` structural damage from `Pyre`; `freezeable` props become brittle (`2.0x` fracture sensitivity) while `&"chilled"`.
