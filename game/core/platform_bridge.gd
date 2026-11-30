extends Node

const ACHIEVEMENTS_PATH: String = "user://achievements.json"

const ACHIEVEMENTS: Dictionary = {
	&"ach_first_cast": "Initiate of the Spire — Cast your first spell.",
	&"ach_first_combo": "Elemental Weaver — Trigger your first elemental combo.",
	&"ach_first_fracture": "Shatter the Stone — Fracture a destructible structure.",
	&"ach_explorer_6_waystones": "Waystone Walker — Discover all 6 AetherSpire districts.",
	&"ach_boss_bramble": "Briar Breaker — Vanquish Sylva, The Bramble Matriarch.",
	&"ach_boss_chronos": "Timekeeper's Fall — Vanquish Arch-Artificer Chronos.",
	&"ach_boss_glacier": "Prism Shattered — Vanquish Vespera, The Glacier Sovereign.",
	&"ach_boss_ignis": "Forge Quenched — Vanquish Ignis-IX, The Foundry Colossus.",
	&"ach_boss_archon": "Conduit Unbroken — Vanquish Malakor, The Fractured Archon.",
	&"ach_campaign_ending": "Fate of AetherSpire — Reach a campaign ending.",
	&"ach_mastery_scholar": "School Savant — Invest in a School Mastery rank.",
	&"ach_level_40": "Archmage Supreme — Reach Level 40.",
}

var is_steam_active: bool = false
var is_steam_deck: bool = false
var backend_name: String = "Standalone OSS"
var unlocked_achievements: Dictionary = {} # StringName -> bool
var _steam_singleton: Object = null


func _ready() -> void:
	_detect_platform()
	_load_local_achievements()

	EventBus.spell_cast_completed.connect(_on_spell_cast)
	EventBus.elemental_combo_triggered.connect(_on_combo)
	EventBus.prop_fractured.connect(_on_fracture)
	EventBus.waystone_discovered.connect(_on_waystone)
	EventBus.boss_defeated.connect(_on_boss_defeated)
	EventBus.campaign_ending_reached.connect(_on_ending_reached)
	EventBus.mastery_rank_changed.connect(_on_mastery_changed)
	EventBus.district_entered.connect(_on_district_entered)


func _detect_platform() -> void:
	if Engine.has_singleton("Steam"):
		_steam_singleton = Engine.get_singleton("Steam")
		if _steam_singleton != null and _steam_singleton.has_method("steamInit"):
			var init_res: Variant = _steam_singleton.call("steamInit")
			if init_res is Dictionary and int((init_res as Dictionary).get("status", 1)) == 0:
				is_steam_active = true
				backend_name = "Steamworks"
				if _steam_singleton.has_method("isSteamRunningOnSteamDeck"):
					is_steam_deck = bool(_steam_singleton.call("isSteamRunningOnSteamDeck"))


func unlock_achievement(achievement_id: StringName) -> bool:
	if not ACHIEVEMENTS.has(achievement_id):
		return false
	if bool(unlocked_achievements.get(achievement_id, false)):
		return false

	unlocked_achievements[achievement_id] = true
	_save_local_achievements()

	if is_steam_active and _steam_singleton != null:
		if _steam_singleton.has_method("setAchievement"):
			_steam_singleton.call("setAchievement", String(achievement_id))
		if _steam_singleton.has_method("storeStats"):
			_steam_singleton.call("storeStats")

	var title: String = str(ACHIEVEMENTS[achievement_id])
	EventBus.achievement_unlocked.emit(achievement_id, title)
	return true


func is_achievement_unlocked(achievement_id: StringName) -> bool:
	return bool(unlocked_achievements.get(achievement_id, false))


func get_unlocked_count() -> int:
	return unlocked_achievements.size()


func set_rich_presence(status_text: String) -> void:
	if is_steam_active and _steam_singleton != null and _steam_singleton.has_method("setRichPresence"):
		_steam_singleton.call("setRichPresence", "status", status_text)


func _load_local_achievements() -> void:
	unlocked_achievements.clear()
	if not FileAccess.file_exists(ACHIEVEMENTS_PATH):
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(ACHIEVEMENTS_PATH))
	if parsed is Dictionary:
		for key: Variant in (parsed as Dictionary).keys():
			if bool((parsed as Dictionary)[key]):
				unlocked_achievements[StringName(str(key))] = true


func _save_local_achievements() -> void:
	var out: Dictionary = {}
	for key: Variant in unlocked_achievements.keys():
		out[String(key)] = bool(unlocked_achievements[key])
	var file: FileAccess = FileAccess.open(ACHIEVEMENTS_PATH, FileAccess.WRITE)
	if file != null:
		file.store_string(JSON.stringify(out, "\t"))
		file.close()


func _on_spell_cast(_caster: Node3D, _spell: SpellData, _pt: Vector3) -> void:
	unlock_achievement(&"ach_first_cast")


func _on_combo(_t: Node3D, _cid: StringName, _src: StringName, _sch: SpellData.School, _dmg: float) -> void:
	unlock_achievement(&"ach_first_combo")


func _on_fracture(_pid: StringName, _pos: Vector3, _shards: int, _mat: int) -> void:
	unlock_achievement(&"ach_first_fracture")


func _on_waystone(_did: StringName, _name: String) -> void:
	if GameState.discovered_waystones.size() >= 6:
		unlock_achievement(&"ach_explorer_6_waystones")


func _on_boss_defeated(boss_id: StringName, _boss_name: String) -> void:
	match boss_id:
		&"boss_bramble_matriarch":
			unlock_achievement(&"ach_boss_bramble")
		&"boss_arch_artificer_chronos":
			unlock_achievement(&"ach_boss_chronos")
		&"boss_glacier_sovereign":
			unlock_achievement(&"ach_boss_glacier")
		&"boss_ignis_colossus":
			unlock_achievement(&"ach_boss_ignis")
		&"boss_fractured_archon":
			unlock_achievement(&"ach_boss_archon")


func _on_ending_reached(_ending_id: StringName, _title: String) -> void:
	unlock_achievement(&"ach_campaign_ending")


func _on_mastery_changed(_school: SpellData.School, _rank: int, _rem: int) -> void:
	unlock_achievement(&"ach_mastery_scholar")


func _on_district_entered(district_id: StringName) -> void:
	set_rich_presence("Exploring %s (Lv %d)" % [String(district_id).replace("_", " ").capitalize(), GameState.level])
	if GameState.level >= GameState.MAX_LEVEL:
		unlock_achievement(&"ach_level_40")
