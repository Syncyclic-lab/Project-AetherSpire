class_name StatusComponent
extends Node

const DEFAULT_STATUS_DURATION: float = 6.0

const COMBO_DAMAGE_BONUSES: Dictionary = {
	&"shatter_shock": 42.0,
	&"astral_supernova": 52.0,
	&"thermal_shatter": 38.0,
	&"arc_overload": 44.0,
	&"celestial_tempest": 46.0,
	&"starlight_stasis": 40.0,
	&"void_conduit": 45.0,
	&"plasma_flare": 48.0,
}

const COMBO_DESCRIPTIONS: Dictionary = {
	&"shatter_shock": "Frost (Chilled) + Tempest -> 4.5m AoE shatter shockwave (+42 DMG).",
	&"astral_supernova": "Pyre (Ignited) + Astral -> 5.0m cosmic detonation (+52 DMG).",
	&"thermal_shatter": "Pyre + Frost -> Violent thermal steam fracture (+38 DMG).",
	&"arc_overload": "Tempest (Shocked) + Pyre -> Overloaded arc burst (+44 DMG).",
	&"celestial_tempest": "Astral (Marked) + Tempest -> Lightning nova & +12 Mana refund (+46 DMG).",
	&"starlight_stasis": "Astral (Marked) + Frost -> Crystalline stasis freeze (+40 DMG).",
	&"void_conduit": "Tempest (Shocked) + Astral -> Gravitational conduit pulse (+45 DMG).",
	&"plasma_flare": "Pyre (Ignited) + Tempest -> Superheated plasma flare (+48 DMG).",
}

var _active_statuses: Dictionary = {} # StringName -> float (remaining seconds)


func _process(delta: float) -> void:
	tick_statuses(delta)


static func get_combo_catalog() -> Dictionary:
	return COMBO_DESCRIPTIONS.duplicate()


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

	for key: Variant in spell.combo_triggers.keys():
		var required_status: StringName = StringName(key)
		if has_status(required_status):
			var combo_id: StringName = StringName(spell.combo_triggers[key])
			var bonus: float = float(COMBO_DAMAGE_BONUSES.get(combo_id, 35.0))
			_active_statuses.erase(required_status)
			result["combo_id"] = combo_id
			result["source_status"] = required_status
			result["bonus_damage"] = bonus
			_apply_combo_secondary_effect(owner_node, combo_id, spell.school, bonus)
			if owner_node != null and owner_node.is_inside_tree():
				EventBus.elemental_combo_triggered.emit(
					owner_node,
					combo_id,
					required_status,
					spell.school,
					bonus
				)
			break

	if spell.applies_status != &"" and result["combo_id"] == &"":
		_active_statuses[spell.applies_status] = duration_sec
		result["applied_status"] = spell.applies_status
		if owner_node != null and owner_node.is_inside_tree():
			EventBus.status_applied.emit(owner_node, spell.applies_status, duration_sec)

	return result


func _apply_combo_secondary_effect(
	owner_node: Node3D,
	combo_id: StringName,
	trigger_school: SpellData.School,
	bonus_damage: float
) -> void:
	match combo_id:
		&"celestial_tempest":
			GameState.restore_mana(12.0)
		&"starlight_stasis":
			_active_statuses[&"stasis_frozen"] = 2.5
		&"shatter_shock", &"astral_supernova":
			if owner_node != null and owner_node.is_inside_tree():
				var radius: float = 4.5 if combo_id == &"shatter_shock" else 5.0
				for node: Node in owner_node.get_tree().get_nodes_in_group(&"destructible_props"):
					var prop: DestructibleProp = node as DestructibleProp
					if prop != null and not prop.is_fractured:
						if prop.global_position.distance_to(owner_node.global_position) <= radius:
							prop.apply_spell_impact(
								owner_node.global_position,
								20.0,
								trigger_school,
								bonus_damage * 0.75
							)
