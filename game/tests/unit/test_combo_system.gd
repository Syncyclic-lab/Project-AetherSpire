extends GutTest


func test_frost_then_tempest_triggers_shatter_shock() -> void:
	var status_comp: StatusComponent = add_child_autofree(StatusComponent.new()) as StatusComponent
	var dummy: Node3D = add_child_autofree(Node3D.new()) as Node3D

	var frost_spell: SpellData = load("res://spells/data/frost_glacier_lance.tres") as SpellData
	var tempest_spell: SpellData = load("res://spells/data/tempest_arc_beam.tres") as SpellData

	var first_hit: Dictionary = status_comp.process_spell_hit(dummy, frost_spell)
	assert_eq(first_hit["applied_status"], &"chilled")
	assert_true(status_comp.has_status(&"chilled"))

	var second_hit: Dictionary = status_comp.process_spell_hit(dummy, tempest_spell)
	assert_eq(second_hit["combo_id"], &"shatter_shock")
	assert_gt(float(second_hit["bonus_damage"]), 0.0)
	assert_false(status_comp.has_status(&"chilled"), "Combo should consume chilled status")


func test_pyre_then_astral_triggers_supernova() -> void:
	var status_comp: StatusComponent = add_child_autofree(StatusComponent.new()) as StatusComponent
	var dummy: Node3D = add_child_autofree(Node3D.new()) as Node3D

	var pyre_spell: SpellData = load("res://spells/data/pyre_ember_bolt.tres") as SpellData
	var astral_spell: SpellData = load("res://spells/data/astral_star_orb.tres") as SpellData

	status_comp.process_spell_hit(dummy, pyre_spell)
	assert_true(status_comp.has_status(&"ignited"))

	var combo: Dictionary = status_comp.process_spell_hit(dummy, astral_spell)
	assert_eq(combo["combo_id"], &"astral_supernova")
	assert_gt(float(combo["bonus_damage"]), 40.0)
