extends Node

const QUEST_DATA_DIR: String = "res://rpg/data/quests"

var _all_quests: Array[QuestData] = []
var _by_id: Dictionary = {} # StringName -> QuestData

var active_quests: Array[StringName] = []
var completed_quests: Array[StringName] = []
var objective_progress: Dictionary = {} # StringName (quest_id) -> Dictionary[StringName, bool]


func _ready() -> void:
	reload_catalog()
	EventBus.boss_defeated.connect(_on_boss_defeated)
	EventBus.district_entered.connect(_on_district_entered)
	EventBus.elemental_combo_triggered.connect(_on_combo_triggered)
	EventBus.prop_fractured.connect(_on_prop_fractured)


func reload_catalog() -> void:
	_all_quests.clear()
	_by_id.clear()

	var filenames: PackedStringArray = _list_quest_files()
	filenames.sort()

	for fn: String in filenames:
		var full_path: String = QUEST_DATA_DIR + "/" + fn
		var quest: QuestData = load(full_path) as QuestData
		if quest != null and quest.id != &"":
			_all_quests.append(quest)
			_by_id[quest.id] = quest


func _list_quest_files() -> PackedStringArray:
	var seen: Dictionary = {}
	var out: PackedStringArray = PackedStringArray()

	var listed: PackedStringArray = ResourceLoader.list_directory(QUEST_DATA_DIR)
	for entry: String in listed:
		var clean: String = entry.trim_suffix(".remap")
		if clean.ends_with(".tres") and not seen.has(clean):
			seen[clean] = true
			out.append(clean)

	if not out.is_empty():
		return out

	var dir: DirAccess = DirAccess.open(QUEST_DATA_DIR)
	if dir == null:
		return out
	dir.list_dir_begin()
	var file_name: String = dir.get_next()
	while file_name != "":
		if not dir.current_is_dir():
			var clean: String = file_name.trim_suffix(".remap")
			if clean.ends_with(".tres") and not seen.has(clean):
				seen[clean] = true
				out.append(clean)
		file_name = dir.get_next()
	dir.list_dir_end()
	return out


func reset_state() -> void:
	active_quests.clear()
	completed_quests.clear()
	objective_progress.clear()


func get_all_quests() -> Array[QuestData]:
	if _all_quests.is_empty():
		reload_catalog()
	return _all_quests.duplicate()


func get_by_id(quest_id: StringName) -> QuestData:
	if _all_quests.is_empty():
		reload_catalog()
	return _by_id.get(quest_id, null) as QuestData


func get_by_act(act: QuestData.Act) -> Array[QuestData]:
	if _all_quests.is_empty():
		reload_catalog()
	var out: Array[QuestData] = []
	for q: QuestData in _all_quests:
		if q.act == act:
			out.append(q)
	return out


func can_accept_quest(quest_id: StringName) -> bool:
	var q: QuestData = get_by_id(quest_id)
	if q == null:
		return false
	if active_quests.has(quest_id) or completed_quests.has(quest_id):
		return false
	for prereq: StringName in q.prerequisite_flags:
		if prereq != &"" and not GameState.has_quest_flag(prereq):
			return false
	return true


func accept_quest(quest_id: StringName) -> bool:
	if not can_accept_quest(quest_id):
		return false
	var q: QuestData = get_by_id(quest_id)
	active_quests.append(quest_id)
	var prog: Dictionary = {}
	for obj_id: StringName in q.objective_ids:
		prog[obj_id] = false
	objective_progress[quest_id] = prog
	EventBus.quest_accepted.emit(quest_id)
	return true


func complete_objective(quest_id: StringName, objective_id: StringName) -> bool:
	if not active_quests.has(quest_id):
		return false
	var prog: Dictionary = objective_progress.get(quest_id, {}) as Dictionary
	if not prog.has(objective_id):
		return false
	if bool(prog[objective_id]):
		return false
	prog[objective_id] = true
	objective_progress[quest_id] = prog
	EventBus.quest_objective_progressed.emit(quest_id, objective_id, true)

	# Auto-complete quest if all objectives are finished
	var all_done: bool = true
	for done_val: Variant in prog.values():
		if not bool(done_val):
			all_done = false
			break
	if all_done:
		complete_quest(quest_id)
	return true


func complete_quest(quest_id: StringName) -> bool:
	var q: QuestData = get_by_id(quest_id)
	if q == null or completed_quests.has(quest_id):
		return false
	if active_quests.has(quest_id):
		active_quests.erase(quest_id)
	completed_quests.append(quest_id)

	GameState.add_xp(q.reward_xp)
	GameState.add_gold(q.reward_gold)
	for item_id: StringName in q.reward_item_ids:
		var reward_item: ItemData = ItemRegistry.get_by_id(item_id)
		if reward_item != null:
			GameState.add_to_inventory(reward_item)
	if q.completion_flag != &"":
		GameState.set_quest_flag(q.completion_flag, true)

	EventBus.quest_completed.emit(quest_id, q.reward_xp, q.reward_gold)
	return true


func get_objective_status(quest_id: StringName) -> Dictionary:
	return (objective_progress.get(quest_id, {}) as Dictionary).duplicate()


func to_save_dict() -> Dictionary:
	var active_strs: Array[String] = []
	for qid: StringName in active_quests:
		active_strs.append(String(qid))
	var done_strs: Array[String] = []
	for qid: StringName in completed_quests:
		done_strs.append(String(qid))
	var prog_out: Dictionary = {}
	for q_key: Variant in objective_progress.keys():
		var inner: Dictionary = objective_progress[q_key] as Dictionary
		var inner_out: Dictionary = {}
		for o_key: Variant in inner.keys():
			inner_out[String(o_key)] = bool(inner[o_key])
		prog_out[String(q_key)] = inner_out
	return {
		"active_quests": active_strs,
		"completed_quests": done_strs,
		"objective_progress": prog_out,
	}


func from_save_dict(data: Dictionary) -> void:
	reset_state()
	var act_arr: Array = data.get("active_quests", [])
	for v: Variant in act_arr:
		active_quests.append(StringName(str(v)))
	var done_arr: Array = data.get("completed_quests", [])
	for v: Variant in done_arr:
		completed_quests.append(StringName(str(v)))
	var prog_in: Dictionary = data.get("objective_progress", {})
	for q_str: Variant in prog_in.keys():
		var inner_in: Dictionary = prog_in[q_str] as Dictionary
		var inner_typed: Dictionary = {}
		for o_str: Variant in inner_in.keys():
			inner_typed[StringName(str(o_str))] = bool(inner_in[o_str])
		objective_progress[StringName(str(q_str))] = inner_typed


func _on_boss_defeated(boss_id: StringName, _boss_name: String) -> void:
	var obj_id: StringName = StringName("defeat_" + String(boss_id))
	for qid: StringName in active_quests.duplicate():
		complete_objective(qid, obj_id)


func _on_district_entered(district_id: StringName) -> void:
	var obj_id: StringName = StringName("visit_" + String(district_id))
	for qid: StringName in active_quests.duplicate():
		complete_objective(qid, obj_id)


func _on_combo_triggered(_target: Node3D, combo_id: StringName, _src: StringName, _school: SpellData.School, _dmg: float) -> void:
	var obj_id: StringName = StringName("trigger_" + String(combo_id) + "_combo")
	for qid: StringName in active_quests.duplicate():
		complete_objective(qid, obj_id)


func _on_prop_fractured(prop_id: StringName, _pos: Vector3, _shards: int, _mat: int) -> void:
	for qid: StringName in active_quests.duplicate():
		complete_objective(qid, StringName("fracture_" + String(prop_id)))
		complete_objective(qid, &"fracture_courtyard_archway")
