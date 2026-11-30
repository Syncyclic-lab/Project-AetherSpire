extends GutTest


func before_each() -> void:
	GameState.level = 1
	GameState.xp = 0
	GameState.gold = 50
	GameState.equipped_items.clear()
	GameState.quest_flags.clear()
	GameState.active_buffs.clear()
	GameState.shield_hp = 0.0
	GameState.recalculate_and_clamp_resources(true)


func test_xp_curve_is_strictly_increasing_1_to_40() -> void:
	var prev_xp: int = -1
	for lvl: int in range(1, GameState.MAX_LEVEL + 1):
		var req: int = GameState.xp_for_level(lvl)
		assert_gt(req, prev_xp, "XP curve must increase strictly at level %d" % lvl)
		prev_xp = req


func test_equipment_and_save_load_roundtrip() -> void:
	var hat: ItemData = load("res://rpg/data/items/apprentice_traveler_hat.tres") as ItemData
	var robe: ItemData = load("res://rpg/data/items/apprentice_sky_robe.tres") as ItemData
	assert_true(GameState.equip_item(hat))
	assert_true(GameState.equip_item(robe))

	var expected_sp: float = GameState.get_spell_power()
	assert_almost_eq(expected_sp, 19.0, 0.01)

	GameState.set_quest_flag(&"act1_sunspire_trials_complete", true)
	var saved: Dictionary = GameState.to_save_dict()

	# Reset and restore
	GameState.equipped_items.clear()
	GameState.quest_flags.clear()
	var lookup: Dictionary = {
		hat.id: hat,
		robe.id: robe,
	}
	GameState.from_save_dict(saved, lookup)
	assert_almost_eq(GameState.get_spell_power(), expected_sp, 0.01)
	assert_true(GameState.has_quest_flag(&"act1_sunspire_trials_complete"))
