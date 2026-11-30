extends GutTest

const TEST_SAVE_SLOT: int = 3


func before_each() -> void:
	GameState.level = 1
	GameState.xp = 0
	GameState.gold = 50
	GameState.mastery_points = 1
	GameState.school_mastery_ranks = { 0: 0, 1: 0, 2: 0, 3: 0 }
	GameState.inventory.clear()
	GameState.equipped_items.clear()
	GameState.quest_flags.clear()
	GameState.active_buffs.clear()
	GameState.shield_hp = 0.0
	QuestManager.reset_state()


func after_each() -> void:
	SaveManager.delete_slot(TEST_SAVE_SLOT)
	QuestManager.reset_state()
	GameState.quest_flags.clear()


func test_quest_manager_loads_57_quests_across_acts_companions_and_sides() -> void:
	QuestManager.reload_catalog()
	var all_q: Array[QuestData] = QuestManager.get_all_quests()
	assert_eq(all_q.size(), 57, "Expected 57 total quests (18 Main + 9 Companion + 30 Side)")

	var main_count: int = (
		QuestManager.get_by_act(QuestData.Act.ACT_1).size()
		+ QuestManager.get_by_act(QuestData.Act.ACT_2).size()
		+ QuestManager.get_by_act(QuestData.Act.ACT_3).size()
	)
	var comp_count: int = QuestManager.get_by_act(QuestData.Act.COMPANION).size()
	var side_count: int = QuestManager.get_by_act(QuestData.Act.SIDE).size()

	assert_eq(main_count, 18, "Must have 18 Main Campaign quests across Acts I-III")
	assert_eq(comp_count, 9, "Must have 9 Companion Arc quests (3 companions x 3)")
	assert_eq(side_count, 30, "Must have 30 District Side Quests (6 districts x 5)")


func test_quest_lifecycle_accept_objective_complete_and_rewards() -> void:
	assert_true(QuestManager.can_accept_quest(&"act1_sunspire_trials"))
	assert_false(QuestManager.can_accept_quest(&"act1_fractured_omen"), "Q2 locked until Q1 completes")
	assert_true(QuestManager.accept_quest(&"act1_sunspire_trials"))

	var gold_before: int = GameState.gold
	assert_true(QuestManager.complete_objective(&"act1_sunspire_trials", &"fracture_courtyard_archway"))
	assert_true(QuestManager.complete_objective(&"act1_sunspire_trials", &"trigger_shatter_shock_combo"))
	assert_true(QuestManager.complete_objective(&"act1_sunspire_trials", &"defeat_training_golems"))

	assert_true(QuestManager.completed_quests.has(&"act1_sunspire_trials"))
	assert_gt(GameState.gold, gold_before)
	assert_true(GameState.has_quest_flag(&"act1_sunspire_trials_complete"))
	assert_true(QuestManager.can_accept_quest(&"act1_fractured_omen"), "Q2 unlocks after Q1 flag")


func test_dialogue_engine_branching_flags_and_all_three_endings() -> void:
	var engine: DialogueEngine = add_child_autofree(DialogueEngine.new()) as DialogueEngine

	var expected_endings: Array[StringName] = [
		&"ending_restored_spire",
		&"ending_unbound_aether",
		&"ending_astral_sovereign",
	]

	for i: int in range(expected_endings.size()):
		GameState.quest_flags.clear()
		QuestManager.reset_state()
		var view: Dictionary = engine.start_dialogue(&"act3_fractured_conduit_finale")
		assert_eq(view["speaker"], "The Fractured Conduit")
		assert_eq((view["choices"] as Array).size(), 3, "Finale must present 3 branching ending choices")
		engine.choose(i)
		assert_true(GameState.has_quest_flag(expected_endings[i]), "Ending flag must be set: " + String(expected_endings[i]))
		engine.end_dialogue()


func test_save_manager_atomic_multi_slot_roundtrip_with_quests() -> void:
	GameState.add_xp(1200)
	GameState.add_gold(333)
	GameState.discover_waystone(&"cinder_foundry", "Cinder Foundry")
	QuestManager.accept_quest(&"act1_sunspire_trials")
	QuestManager.complete_objective(&"act1_sunspire_trials", &"fracture_courtyard_archway")

	assert_true(SaveManager.save_slot(TEST_SAVE_SLOT))
	assert_true(SaveManager.has_save(TEST_SAVE_SLOT))
	var summary: Dictionary = SaveManager.get_slot_summary(TEST_SAVE_SLOT)
	assert_eq(int(summary["level"]), GameState.level)

	var expected_level: int = GameState.level
	var expected_gold: int = GameState.gold

	# Wipe live state and reload from disk
	GameState.level = 1
	GameState.gold = 0
	GameState.discovered_waystones = [&"sunspire_academy"]
	QuestManager.reset_state()

	assert_true(SaveManager.load_slot(TEST_SAVE_SLOT))
	assert_eq(GameState.level, expected_level)
	assert_eq(GameState.gold, expected_gold)
	assert_true(GameState.is_waystone_discovered(&"cinder_foundry"))
	assert_true(QuestManager.active_quests.has(&"act1_sunspire_trials"))
	assert_true(bool(QuestManager.get_objective_status(&"act1_sunspire_trials").get(&"fracture_courtyard_archway", false)))
