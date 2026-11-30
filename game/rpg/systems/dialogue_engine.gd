class_name DialogueEngine
extends Node

const DIALOGUE_DIR: String = "res://rpg/data/dialogues"

var current_dialogue_id: StringName = &""
var current_speaker: String = ""
var current_node_id: String = ""
var _graph_data: Dictionary = {}
var _last_outcome_flag: StringName = &""


func is_active() -> bool:
	return current_dialogue_id != &"" and current_node_id != ""


func start_dialogue(dialogue_id: StringName) -> Dictionary:
	var path: String = "%s/%s.json" % [DIALOGUE_DIR, String(dialogue_id)]
	if not FileAccess.file_exists(path):
		push_warning("DialogueEngine: missing dialogue JSON: " + path)
		return {}

	var raw_text: String = FileAccess.get_file_as_string(path)
	var parsed: Variant = JSON.parse_string(raw_text)
	if not (parsed is Dictionary):
		push_warning("DialogueEngine: invalid JSON in " + path)
		return {}

	_graph_data = parsed as Dictionary
	current_dialogue_id = dialogue_id
	current_speaker = str(_graph_data.get("speaker_name", "Wizard"))
	current_node_id = str(_graph_data.get("entry_node", "start"))
	_last_outcome_flag = &""

	if is_inside_tree():
		EventBus.dialogue_started.emit(current_dialogue_id, current_speaker)
	return get_current_node_view()


func get_current_node_view() -> Dictionary:
	if not is_active():
		return {}
	var nodes: Dictionary = _graph_data.get("nodes", {}) as Dictionary
	var node_data: Dictionary = nodes.get(current_node_id, {}) as Dictionary
	return {
		"dialogue_id": current_dialogue_id,
		"speaker": current_speaker,
		"node_id": current_node_id,
		"text": str(node_data.get("text", "")),
		"choices": get_available_choices(),
	}


func get_available_choices() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if not is_active():
		return out
	var nodes: Dictionary = _graph_data.get("nodes", {}) as Dictionary
	var node_data: Dictionary = nodes.get(current_node_id, {}) as Dictionary
	var raw_choices: Array = node_data.get("choices", []) as Array
	for entry: Variant in raw_choices:
		if not (entry is Dictionary):
			continue
		var choice: Dictionary = entry as Dictionary
		var req_flag: String = str(choice.get("requires_flag", ""))
		if req_flag != "" and not GameState.has_quest_flag(StringName(req_flag)):
			continue
		out.append(choice)
	return out


func choose(choice_index: int) -> Dictionary:
	var choices: Array[Dictionary] = get_available_choices()
	if choice_index < 0 or choice_index >= choices.size():
		end_dialogue()
		return {}

	var picked: Dictionary = choices[choice_index]

	var sets_flag: String = str(picked.get("sets_flag", ""))
	if sets_flag != "":
		var flag_sn: StringName = StringName(sets_flag)
		GameState.set_quest_flag(flag_sn, true)
		_last_outcome_flag = flag_sn

	var acc_q: String = str(picked.get("accepts_quest", ""))
	if acc_q != "":
		QuestManager.accept_quest(StringName(acc_q))

	var comp_q: String = str(picked.get("completes_quest", ""))
	if comp_q != "":
		QuestManager.complete_quest(StringName(comp_q))

	var ending_id: String = str(picked.get("triggers_ending", ""))
	if ending_id != "":
		var ending_title: String = str(picked.get("ending_title", ending_id))
		GameState.set_quest_flag(StringName(ending_id), true)
		_last_outcome_flag = StringName(ending_id)
		if is_inside_tree():
			EventBus.campaign_ending_reached.emit(StringName(ending_id), ending_title)

	var next_node: String = str(picked.get("next", ""))
	var nodes: Dictionary = _graph_data.get("nodes", {}) as Dictionary
	if next_node == "" or not nodes.has(next_node):
		end_dialogue()
		return {}

	current_node_id = next_node
	return get_current_node_view()


func end_dialogue() -> void:
	if current_dialogue_id == &"":
		return
	var finished_id: StringName = current_dialogue_id
	var outcome: StringName = _last_outcome_flag
	current_dialogue_id = &""
	current_node_id = ""
	_graph_data.clear()
	if is_inside_tree():
		EventBus.dialogue_ended.emit(finished_id, outcome)
