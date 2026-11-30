class_name StatusComponent
extends Node

const DEFAULT_STATUS_DURATION: float = 6.0

const COMBO_DAMAGE_BONUSES: Dictionary = {
	&"shatter_shock": 38.0,
	&"astral_supernova": 46.0,
	&"thermal_shatter": 34.0,
	&"arc_overload": 40.0,
}

var _active_statuses: Dictionary = {} # StringName -> float (remaining seconds)


func _process(delta: float) -> void:
	tick_statuses(delta)


func tick_statuses(delta: float) -> void:
	if _active_statuses.is_empty():
		return
	var expired: Array[StringName] = []
	for key: Variant in _active_statuses.keys():
		var status_id: StringName = key as StringName
		var remaining: float = float(_active_statuses[status_id]) - delta
		if remaining <= 0.0:
			expired.append(status_id)
		else:
			_active_statuses[status_id] = remaining
	for status_id: StringName in expired:
		_active_statuses.erase(status_id)


func has_status(status_id: StringName) -> bool:
	return _active_statuses.has(status_id) and float(_active_statuses[status_id]) > 0.0


func get_active_statuses() -> Array[StringName]:
	var out: Array[StringName] = []
	for key: Variant in _active_statuses.keys():
		out.append(key as StringName)
	return out


func clear_statuses() -> void:
	_active_statuses.clear()


func process_spell_hit(
	owner_node: Node3D,
	spell: SpellData,
	duration_sec: float = DEFAULT_STATUS_DURATION
) -> Dictionary:
	var result: Dictionary = {
		"combo_id": &"",
		"source_status": &"",
		"bonus_damage": 0.0,
		"applied_status": &"",
	}
	if spell == null:
		return result

	# 1. Check if incoming spell triggers a combo with an existing status
	for key: Variant in spell.combo_triggers.keys():
		var required_status: StringName = StringName(key)
		if has_status(required_status):
			var combo_id: StringName = StringName(spell.combo_triggers[key])
			var bonus: float = float(COMBO_DAMAGE_BONUSES.get(combo_id, 30.0))
			_active_statuses.erase(required_status)
			result["combo_id"] = combo_id
			result["source_status"] = required_status
			result["bonus_damage"] = bonus
			if owner_node != null and owner_node.is_inside_tree():
				EventBus.elemental_combo_triggered.emit(
					owner_node,
					combo_id,
					required_status,
					spell.school,
					bonus
				)
			break

	# 2. Apply incoming status if no combo consumed it (or refresh new element)
	if spell.applies_status != &"" and result["combo_id"] == &"":
		_active_statuses[spell.applies_status] = duration_sec
		result["applied_status"] = spell.applies_status
		if owner_node != null and owner_node.is_inside_tree():
			EventBus.status_applied.emit(owner_node, spell.applies_status, duration_sec)

	return result
