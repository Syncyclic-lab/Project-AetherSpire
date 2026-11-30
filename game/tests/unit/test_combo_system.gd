extends GutTest


func before_each() -> void:
	GameState.active_buffs.clear()
	GameState.shield_hp = 0.0
	GameState.recalculate_and_clamp_resources(true)


func after_each() -> void:
	GameState.active_buffs.clear()
	GameState.shield_hp = 0.0


func test_all_eight_elemental_combos_trigger_cleanly() -> void:
	var status_comp: StatusComponent = add_child_autofree(StatusComponent.new()) as StatusComponent
	var dummy: Node3D = add_child_autofree(Node3D.new()) as Node3D

	var pairs: Array[Array] = [
		[&"frost_glacier_lance", &"tempest_arc_beam", &"shatter_shock"],
		[&"pyre_ember_bolt", &"astral_star_orb", &"astral_supernova"],
		[&"pyre_ember_bolt", &"frost_glacier_lance", &"thermal_shatter"],
		[&"tempest_arc_beam", &"pyre_ember_bolt", &"arc_overload"],
		[&"astral_star_orb", &"tempest_volt_bolt", &"celestial_tempest"],
		[&"astral_star_orb", &"frost_icicle_shard", &"starlight_stasis"],
		[&"tempest_volt_bolt", &"astral_comet_dart", &"void_conduit"],
		[&"pyre_ember_bolt", &"tempest_volt_bolt", &"plasma_flare"],
	]

	for pair: Array in pairs:
		status_comp.clear_statuses()
		var setup_spell: SpellData = SpellRegistry.get_by_id(pair[0] as StringName)
		var trigger_spell: SpellData = SpellRegistry.get_by_id(pair[1] as StringName)
		var expected_combo: StringName = pair[2] as StringName
		assert_not_null(setup_spell)
		assert_not_null(trigger_spell)

		status_comp.process_spell_hit(dummy, setup_spell)
		var result: Dictionary = status_comp.process_spell_hit(dummy, trigger_spell)
		assert_eq(result["combo_id"], expected_combo, "Expected combo " + String(expected_combo))
		assert_gt(float(result["bonus_damage"]), 30.0)


func test_celestial_tempest_refunds_mana_and_self_buff_absorbs_damage() -> void:
	var status_comp: StatusComponent = add_child_autofree(StatusComponent.new()) as StatusComponent
	var dummy: Node3D = add_child_autofree(Node3D.new()) as Node3D

	GameState.spend_mana(40.0)
	var mana_before: float = GameState.current_mana
	status_comp.process_spell_hit(dummy, SpellRegistry.get_by_id(&"astral_star_orb"))
	status_comp.process_spell_hit(dummy, SpellRegistry.get_by_id(&"tempest_volt_bolt"))
	assert_gt(GameState.current_mana, mana_before, "Celestial Tempest must refund mana")

	var hp_before: float = GameState.current_hp
	GameState.apply_self_buff(&"frost_glacial_aegis", 10.0, 12.0, 50.0, 3.0)
	assert_almost_eq(GameState.shield_hp, 50.0, 0.01)
	GameState.apply_player_damage(35.0)
	assert_almost_eq(GameState.current_hp, hp_before, 0.01, "Shield should absorb full 35 damage")
	assert_almost_eq(GameState.shield_hp, 15.0, 0.01)
