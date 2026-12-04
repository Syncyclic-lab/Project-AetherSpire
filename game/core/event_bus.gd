extends Node

signal spell_cast_started(caster: Node3D, spell: SpellData, origin: Vector3)
signal spell_cast_completed(caster: Node3D, spell: SpellData, target_point: Vector3)
signal elemental_combo_triggered(
	target: Node3D,
	combo_id: StringName,
	source_status: StringName,
	trigger_school: SpellData.School,
	bonus_damage: float
)
signal entity_damaged(target: Node3D, amount: float, school: SpellData.School, is_crit: bool)
signal status_applied(target: Node3D, status_id: StringName, duration_sec: float)
signal prop_fractured(prop_id: StringName, world_pos: Vector3, shard_count: int, material_type: int)
signal equipment_changed(slot: int, item: ItemData)
signal player_stats_changed(
	level: int,
	current_hp: float,
	max_hp: float,
	current_mana: float,
	max_mana: float
)
signal target_lock_changed(locked_target: Node3D)
signal quest_updated(quest_id: StringName, flag: StringName, completed: bool)
signal district_entered(district_id: StringName)
signal active_spell_slot_changed(slot_index: int, spell: SpellData)
signal spell_cooldown_updated(slot_index: int, remaining_sec: float, total_sec: float)
signal spell_catalog_loaded(count: int)
signal spell_equipped_to_slot(slot_index: int, spell: SpellData)
signal self_buff_applied(caster: Node3D, buff_id: StringName, duration_sec: float)
signal environmental_reaction_triggered(prop_id: StringName, reaction_id: StringName, world_pos: Vector3)
signal combat_intensity_changed(state: StringName)
signal debris_impact_sound(material_type: int, impact_speed: float, world_pos: Vector3)
signal ui_modal_toggled(modal_name: StringName, is_open: bool)
signal time_of_day_changed(hour_24: float, phase_name: StringName)
signal waystone_discovered(district_id: StringName, waystone_name: String)
signal fast_travel_requested(district_id: StringName)
signal district_stream_state_changed(district_id: StringName, state: StringName)
signal npc_schedule_phase_changed(npc_id: StringName, activity: StringName)
signal item_catalog_loaded(count: int)
signal loot_dropped(item: ItemData, gold_amount: int, world_pos: Vector3)
signal mastery_rank_changed(school: SpellData.School, new_rank: int, remaining_points: int)
signal boss_phase_changed(boss_name: String, phase: int, max_phases: int, current_hp: float, max_hp: float)
signal boss_defeated(boss_id: StringName, boss_name: String)
signal quest_accepted(quest_id: StringName)
signal quest_objective_progressed(quest_id: StringName, objective_id: StringName, completed: bool)
signal quest_completed(quest_id: StringName, reward_xp: int, reward_gold: int)
signal dialogue_started(dialogue_id: StringName, speaker_name: String)
signal dialogue_ended(dialogue_id: StringName, outcome_flag: StringName)
signal campaign_ending_reached(ending_id: StringName, ending_title: String)
signal game_saved(slot_index: int, file_path: String)
signal game_loaded(slot_index: int, file_path: String)
signal settings_changed()
signal achievement_unlocked(achievement_id: StringName, title: String)
signal appearance_changed(lineage_id: StringName, dye_index: int)
