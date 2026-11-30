extends GutTest

const SPELL_PATHS: Array[String] = [
	"res://spells/data/pyre_ember_bolt.tres",
	"res://spells/data/pyre_cinder_nova.tres",
	"res://spells/data/frost_glacier_lance.tres",
	"res://spells/data/frost_rime_zone.tres",
	"res://spells/data/tempest_arc_beam.tres",
	"res://spells/data/tempest_storm_burst.tres",
	"res://spells/data/astral_star_orb.tres",
	"res://spells/data/astral_gravity_well.tres",
]


func test_all_starter_spells_conform_to_schema() -> void:
	var seen_ids: Dictionary = {}
	for path: String in SPELL_PATHS:
		var spell: SpellData = load(path) as SpellData
		assert_not_null(spell, "Failed to load SpellData: " + path)
		assert_ne(spell.id, &"", "Spell id must not be empty: " + path)
		assert_false(seen_ids.has(spell.id), "Duplicate spell id: " + String(spell.id))
		seen_ids[spell.id] = true

		assert_gt(spell.mana_cost, 0.0, "mana_cost > 0 for " + path)
		assert_gt(spell.base_damage, 0.0, "base_damage > 0 for " + path)
		assert_gt(spell.destruction_force, 0.0, "destruction_force > 0 for " + path)
		assert_true(ResourceLoader.exists(spell.vfx_scene_path), "Missing VFX: " + spell.vfx_scene_path)
		assert_true(ResourceLoader.exists(spell.sigil_decal_path), "Missing Sigil: " + spell.sigil_decal_path)


func test_spell_damage_scales_with_rank_and_spell_power() -> void:
	var bolt: SpellData = load("res://spells/data/pyre_ember_bolt.tres") as SpellData
	var dmg_low: float = bolt.get_scaled_damage(10.0)
	var dmg_high: float = bolt.get_scaled_damage(40.0)
	assert_gt(dmg_high, dmg_low, "Higher spell_power must increase scaled damage")
