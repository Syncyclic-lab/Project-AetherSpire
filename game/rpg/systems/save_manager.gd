extends Node

const SAVE_VERSION: int = 1
const SAVE_DIR: String = "user://saves"
const MAX_SLOTS: int = 4 # 0=Autosave, 1-3=Manual Slots


func get_slot_path(slot_index: int) -> String:
	var clamped: int = clampi(slot_index, 0, MAX_SLOTS - 1)
	return "%s/slot_%d.json" % [SAVE_DIR, clamped]


func has_save(slot_index: int) -> bool:
	return FileAccess.file_exists(get_slot_path(slot_index))


func save_slot(slot_index: int) -> bool:
	var abs_dir: String = ProjectSettings.globalize_path(SAVE_DIR)
	var mk_err: Error = DirAccess.make_dir_recursive_absolute(abs_dir)
	if mk_err != OK and mk_err != ERR_ALREADY_EXISTS:
		push_error("SaveManager: could not create save dir: " + abs_dir)
		return false

	var payload: Dictionary = {
		"save_version": SAVE_VERSION,
		"saved_at_unix": int(Time.get_unix_time_from_system()),
		"district": String(GameState.current_district),
		"level": GameState.level,
		"game_state": GameState.to_save_dict(),
		"quests": QuestManager.to_save_dict(),
	}

	var target_path: String = get_slot_path(slot_index)
	var tmp_path: String = target_path + ".tmp"
	var file: FileAccess = FileAccess.open(tmp_path, FileAccess.WRITE)
	if file == null:
		push_error("SaveManager: failed to open temp save file: " + tmp_path)
		return false

	file.store_string(JSON.stringify(payload, "\t"))
	file.flush()
	file.close()

	var abs_tmp: String = ProjectSettings.globalize_path(tmp_path)
	var abs_target: String = ProjectSettings.globalize_path(target_path)
	if FileAccess.file_exists(target_path):
		DirAccess.remove_absolute(abs_target)
	var ren_err: Error = DirAccess.rename_absolute(abs_tmp, abs_target)
	if ren_err != OK:
		push_error("SaveManager: atomic rename failed for " + target_path)
		return false

	EventBus.game_saved.emit(slot_index, target_path)
	return true


func load_slot(slot_index: int) -> bool:
	var target_path: String = get_slot_path(slot_index)
	if not FileAccess.file_exists(target_path):
		return false
	var raw_text: String = FileAccess.get_file_as_string(target_path)
	var parsed: Variant = JSON.parse_string(raw_text)
	if not (parsed is Dictionary):
		push_warning("SaveManager: corrupted save file " + target_path)
		return false

	var payload: Dictionary = parsed as Dictionary
	var gs_dict: Dictionary = payload.get("game_state", {}) as Dictionary
	var q_dict: Dictionary = payload.get("quests", {}) as Dictionary

	var item_lookup: Dictionary = {}
	for it: ItemData in ItemRegistry.get_all_items():
		item_lookup[it.id] = it

	GameState.from_save_dict(gs_dict, item_lookup)
	QuestManager.from_save_dict(q_dict)
	EventBus.game_loaded.emit(slot_index, target_path)
	return true


func get_slot_summary(slot_index: int) -> Dictionary:
	var target_path: String = get_slot_path(slot_index)
	if not FileAccess.file_exists(target_path):
		return {}
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(target_path))
	if not (parsed is Dictionary):
		return {}
	var payload: Dictionary = parsed as Dictionary
	return {
		"slot": slot_index,
		"level": int(payload.get("level", 1)),
		"district": str(payload.get("district", "sunspire_academy")),
		"saved_at_unix": int(payload.get("saved_at_unix", 0)),
		"save_version": int(payload.get("save_version", 1)),
	}


func delete_slot(slot_index: int) -> bool:
	var target_path: String = get_slot_path(slot_index)
	if not FileAccess.file_exists(target_path):
		return false
	return DirAccess.remove_absolute(ProjectSettings.globalize_path(target_path)) == OK
