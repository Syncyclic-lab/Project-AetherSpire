---
trigger: glob
globs: "**/*.gdshader, game/spells/**/*"
---

# Shaders, Lighting & VFX Standards

1. **Visual Ground Truth (`docs/concept_art/`):**
   - Match the modernized *Wizard101* aesthetic: vibrant saturated school hues, warm-vs-cool stylized shadow tinting, stepped specular highlights, and crisp Fresnel rim lighting.
   - School palette anchor hues:
     - `Pyre`: Ember Orange (`#FF6A1A`) + Gold Core (`#FFD166`)
     - `Frost`: Glacier Cyan (`#38D9F5`) + Ice Blue (`#A5F3FC`)
     - `Tempest`: Arcane Violet (`#B548FF`) + Storm Gold (`#FFE066`)
     - `Astral`: Cosmic Indigo (`#6366F1`) + Starlight Pink (`#F472B6`)
2. **HDR Bloom Budget:**
   - Keep shader `EMISSION` multipliers `<= 3.5` so ACES tonemapping + `glow_bloom` produces vibrant silhouettes without washing out scene geometry.
3. **Ground-Projected Spinning Sigils:**
   - Every active spell cast projects a spinning concentric rune sigil (`spell_sigil.gdshader`) beneath the caster matching the active school color.
4. **Particle & Light Pooling:**
   - Keep simultaneous `GPUParticles3D` emission bursts bounded (`<= 64` particles per projectile, `<= 128` per nova) and clean up transient `OmniLight3D` flashes within `0.35s`.
