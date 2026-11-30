extends Node

const MAX_LEVEL: int = 40
const BASE_HP: float = 120.0
const HP_PER_LEVEL: float = 18.0
const BASE_MANA: float = 100.0
const MANA_PER_LEVEL: float = 10.0
const BASE_MANA_REGEN: float = 8.0
const BASE_SPELL_POWER: float = 12.0
const SPELL_POWER_PER_LEVEL: float = 3.5
const BASE_CRIT_CHANCE: float = 0.08

var level: int = 1
var xp: int = 0
var gold: int = 50
var current_hp: float = BASE_HP
var current_mana: float = BASE_MANA
var current_district: StringName = &"sunspire_academy"
var world_time_hour: float = 17.5
var discovered_waystones: Array[StringName] = [&"sunspire_academy"]

var equipped_items: Dictionary = {} # int (ItemData.Slot) -> ItemData
var unlocked_spells: Array[StringName] = []
var quest_flags: Dictionary = {}    # StringName -> bool
var active_buffs: Dictionary = {}   # StringName -> Dictionary
var shield_hp: float = 0.0


func _ready() -> void:
	recalculate_and_clamp_resources(true)


func _process(delta: float) -> void:
	tick_buffs(delta)


static func xp_for_level(target_level: int) -> int:
	var clamped: int = clampi(target_level, 1, MAX_LEVEL)
	if clamped <= 1:
		return 0
	return int(round(100.0 * pow(float(clamped - 1), 1.65)))


func get_max_hp() -> float:
	var bonus: float = 0.0
	for item_variant: Variant in equipped_items.values():
		var item: ItemData = item_variant as ItemData
		if item != null:
			bonus += item.max_health_bonus
	return BASE_HP + float(level - 1) * HP_PER_LEVEL + bonus


func get_max_mana() -> float:
	var bonus: float = 0.0
	for item_variant: Variant in equipped_items.values():
		var item: ItemData = item_variant as ItemData
		if item != null:
			bonus += item.max_mana_bonus
	return BASE_MANA + float(level - 1) * MANA_PER_LEVEL + bonus


func get_mana_regen() -> float:
	var bonus: float = 0.0
	for item_variant: Variant in equipped_items.values():
		var item: ItemData = item_variant as ItemData
		if item != null:
			bonus += item.mana_regen_bonus
	return BASE_MANA_REGEN + float(level - 1) * 0.4 + bonus + get_active_buff_mana_regen_bonus()


func get_spell_power() -> float:
	var bonus: float = 0.0
	for item_variant: Variant in equipped_items.values():
		var item: ItemData = item_variant as ItemData
		if item != null:
			bonus += item.spell_power
	return BASE_SPELL_POWER + float(level - 1) * SPELL_POWER_PER_LEVEL + bonus + get_active_buff_spell_power_bonus()


func get_crit_chance() -> float:
	var bonus: float = 0.0
	for item_variant: Variant in equipped_items.values():
		var item: ItemData = item_variant as ItemData
		if item != null:
			bonus += item.crit_chance
	return clampf(BASE_CRIT_CHANCE + bonus, 0.0, 0.75)


func equip_item(item: ItemData) -> bool:
	if item == null:
		return false
	if item.level_req > level:
		return false
	equipped_items[int(item.slot)] = item
	recalculate_and_clamp_resources(false)
	EventBus.equipment_changed.emit(int(item.slot), item)
	return true


func add_xp(amount: int) -> void:
	if amount <= 0 or level >= MAX_LEVEL:
		return
	xp += amount
	while level < MAX_LEVEL and xp >= xp_for_level(level + 1):
		level += 1
		recalculate_and_clamp_resources(true)
	_emit_stats()


func spend_mana(amount: float) -> bool:
	if amount <= 0.0:
		return true
	if current_mana < amount:
		return false
	current_mana = maxf(current_mana - amount, 0.0)
	_emit_stats()
	return true


func restore_mana(amount: float) -> void:
	if amount <= 0.0:
		return
	var max_m: float = get_max_mana()
	var prev: float = current_mana
	current_mana = minf(current_mana + amount, max_m)
	if not is_equal_approx(prev, current_mana):
		_emit_stats()


func apply_player_damage(amount: float) -> void:
	if amount <= 0.0:
		return
	var remaining: float = amount
	if shield_hp > 0.0:
		var absorbed: float = minf(shield_hp, remaining)
		shield_hp -= absorbed
		remaining -= absorbed
	if remaining > 0.0:
		current_hp = maxf(current_hp - remaining, 0.0)
	_emit_stats()


func apply_self_buff(
	buff_id: StringName,
	duration_sec: float,
	spell_power_bonus: float,
	shield_amount: float,
	mana_regen_bonus: float
) -> void:
	active_buffs[buff_id] = {
		"remaining": maxf(duration_sec, 0.5),
		"spell_power_bonus": maxf(spell_power_bonus, 0.0),
		"mana_regen_bonus": maxf(mana_regen_bonus, 0.0),
	}
	if shield_amount > 0.0:
		shield_hp = maxf(shield_hp, shield_amount)
	_emit_stats()


func tick_buffs(delta: float) -> void:
	if active_buffs.is_empty():
		return
	var expired: Array[StringName] = []
	for key: Variant in active_buffs.keys():
		var buff_id: StringName = key as StringName
		var entry: Dictionary = active_buffs[buff_id] as Dictionary
		var rem: float = float(entry.get("remaining", 0.0)) - delta
		if rem <= 0.0:
			expired.append(buff_id)
		else:
			entry["remaining"] = rem
	for buff_id: StringName in expired:
		active_buffs.erase(buff_id)


func get_active_buff_spell_power_bonus() -> float:
	var total: float = 0.0
	for entry_var: Variant in active_buffs.values():
		var entry: Dictionary = entry_var as Dictionary
		total += float(entry.get("spell_power_bonus", 0.0))
	return total


func get_active_buff_mana_regen_bonus() -> float:
	var total: float = 0.0
	for entry_var: Variant in active_buffs.values():
		var entry: Dictionary = entry_var as Dictionary
		total += float(entry.get("mana_regen_bonus", 0.0))
	return total


func unlock_spell(spell_id: StringName) -> void:
	if spell_id != &"" and not unlocked_spells.has(spell_id):
		unlocked_spells.append(spell_id)


func discover_waystone(district_id: StringName, display_name: String = "") -> bool:
	if district_id == &"" or discovered_waystones.has(district_id):
		return false
	discovered_waystones.append(district_id)
	EventBus.waystone_discovered.emit(
		district_id,
		display_name if display_name != "" else String(district_id)
	)
	return true


func is_waystone_discovered(district_id: StringName) -> bool:
	return discovered_waystones.has(district_id)


func heal_player(amount: float) -> void:
	if amount <= 0.0:
		return
	current_hp = minf(current_hp + amount, get_max_hp())
	_emit_stats()


func set_quest_flag(flag: StringName, value: bool = true) -> void:
	quest_flags[flag] = value
	EventBus.quest_updated.emit(flag, flag, value)


func has_quest_flag(flag: StringName) -> bool:
	return bool(quest_flags.get(flag, false))


func recalculate_and_clamp_resources(refill: bool) -> void:
	var max_h: float = get_max_hp()
	var max_m: float = get_max_mana()
	if refill:
		current_hp = max_h
		current_mana = max_m
	else:
		current_hp = clampf(current_hp, 0.0, max_h)
		current_mana = clampf(current_mana, 0.0, max_m)
	_emit_stats()


func _emit_stats() -> void:
	EventBus.player_stats_changed.emit(
		level,
		current_hp,
		get_max_hp(),
		current_mana,
		get_max_mana()
	)


func to_save_dict() -> Dictionary:
	var eq_ids: Dictionary = {}
	for slot_key: Variant in equipped_items.keys():
		var item: ItemData = equipped_items[slot_key] as ItemData
		if item != null:
			eq_ids[str(slot_key)] = String(item.id)
	var spell_strs: Array[String] = []
	for s_id: StringName in unlocked_spells:
		spell_strs.append(String(s_id))
	var flag_dict: Dictionary = {}
	for flag_key: Variant in quest_flags.keys():
		flag_dict[String(flag_key)] = bool(quest_flags[flag_key])
	var waystone_strs: Array[String] = []
	for w_id: StringName in discovered_waystones:
		waystone_strs.append(String(w_id))
	return {
		"level": level,
		"xp": xp,
		"gold": gold,
		"current_hp": current_hp,
		"current_mana": current_mana,
		"current_district": String(current_district),
		"world_time_hour": world_time_hour,
		"discovered_waystones": waystone_strs,
		"equipped_item_ids": eq_ids,
		"unlocked_spells": spell_strs,
		"quest_flags": flag_dict,
	}


func from_save_dict(data: Dictionary, item_lookup: Dictionary = {}) -> void:
	level = clampi(int(data.get("level", 1)), 1, MAX_LEVEL)
	xp = maxi(int(data.get("xp", 0)), 0)
	gold = maxi(int(data.get("gold", 0)), 0)
	current_district = StringName(str(data.get("current_district", "sunspire_academy")))
	world_time_hour = fposmod(float(data.get("world_time_hour", 17.5)), 24.0)

	discovered_waystones.clear()
	var ws_arr: Array = data.get("discovered_waystones", ["sunspire_academy"])
	for w_val: Variant in ws_arr:
		var w_id: StringName = StringName(str(w_val))
		if w_id != &"" and not discovered_waystones.has(w_id):
			discovered_waystones.append(w_id)
	if discovered_waystones.is_empty():
		discovered_waystones.append(&"sunspire_academy")

	equipped_items.clear()
	var eq_ids: Dictionary = data.get("equipped_item_ids", {})
	for slot_str: Variant in eq_ids.keys():
		var item_id: StringName = StringName(str(eq_ids[slot_str]))
		if item_lookup.has(item_id):
			var loaded_item: ItemData = item_lookup[item_id] as ItemData
			if loaded_item != null:
				equipped_items[int(slot_str)] = loaded_item

	unlocked_spells.clear()
	var spell_arr: Array = data.get("unlocked_spells", [])
	for s_val: Variant in spell_arr:
		unlocked_spells.append(StringName(str(s_val)))

	quest_flags.clear()
	var flags: Dictionary = data.get("quest_flags", {})
	for f_key: Variant in flags.keys():
		quest_flags[StringName(str(f_key))] = bool(flags[f_key])

	current_hp = clampf(float(data.get("current_hp", get_max_hp())), 0.0, get_max_hp())
	current_mana = clampf(float(data.get("current_mana", get_max_mana())), 0.0, get_max_mana())
	_emit_stats()
