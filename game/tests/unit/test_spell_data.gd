extends GutTest


func test_spell_registry_loads_full_44_spell_catalog() -> void:
	SpellRegistry.reload_catalog()
	var spells: Array[SpellData] = SpellRegistry.get_all_spells()
	assert_gte(spells.size(), 40, "Catalog must contain at least 40 spells")
	assert_eq(spells.size(), 44, "Expected 44 spells (11 per starter school)")

	var seen_ids: Dictionary = {}
	var schools_seen: Dictionary = {}
	var ranks_seen: Dictionary = {}
	var deliveries_seen: Dictionary = {}

	for spell: SpellData in spells:
		assert_not_null(spell)
		assert_ne(spell.id, &"", "Spell id must not be empty")
		assert_false(seen_ids.has(spell.id), "Duplicate spell id: " + String(spell.id))
		seen_ids[spell.id] = true
		schools_seen[int(spell.school)] = true
		ranks_seen[spell.rank] = true
		deliveries_seen[int(spell.delivery)] = true

		assert_gt(spell.mana_cost, 0.0, "mana_cost > 0 for " + String(spell.id))
		assert_gt(spell.base_damage, 0.0, "base_damage > 0 for " + String(spell.id))
		assert_gt(spell.destruction_force, 0.0, "destruction_force > 0 for " + String(spell.id))
		assert_true(ResourceLoader.exists(spell.vfx_scene_path), "Missing VFX: " + spell.vfx_scene_path)
		assert_true(ResourceLoader.exists(spell.sigil_decal_path), "Missing Sigil: " + spell.sigil_decal_path)

	assert_eq(schools_seen.size(), 4, "All 4 magic schools must be represented")
	assert_eq(ranks_seen.size(), 4, "All 4 spell ranks (1-4) must be represented")
	assert_eq(deliveries_seen.size(), 5, "All 5 delivery types including SELF_BUFF must be represented")


func test_spell_damage_scales_with_rank_and_spell_power() -> void:
	var bolt: SpellData = SpellRegistry.get_by_id(&"pyre_ember_bolt")
	assert_not_null(bolt)
	var dmg_low: float = bolt.get_scaled_damage(10.0)
	var dmg_high: float = bolt.get_scaled_damage(40.0)
	assert_gt(dmg_high, dmg_low, "Higher spell_power must increase scaled damage")
