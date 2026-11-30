extends Node

const ITEM_DATA_DIR: String = "res://rpg/data/items"

var _all_items: Array[ItemData] = []
var _by_id: Dictionary = {} # StringName -> ItemData


func _ready() -> void:
	reload_catalog()


func reload_catalog() -> void:
	_all_items.clear()
	_by_id.clear()

	var filenames: PackedStringArray = _list_item_files()
	filenames.sort()

	for fn: String in filenames:
		var full_path: String = ITEM_DATA_DIR + "/" + fn
		var item: ItemData = load(full_path) as ItemData
		if item != null and item.id != &"":
			_all_items.append(item)
			_by_id[item.id] = item

	EventBus.item_catalog_loaded.emit(_all_items.size())


func _list_item_files() -> PackedStringArray:
	var seen: Dictionary = {}
	var out: PackedStringArray = PackedStringArray()

	var listed: PackedStringArray = ResourceLoader.list_directory(ITEM_DATA_DIR)
	for entry: String in listed:
		var clean: String = entry.trim_suffix(".remap")
		if clean.ends_with(".tres") and not seen.has(clean):
			seen[clean] = true
			out.append(clean)

	if not out.is_empty():
		return out

	var dir: DirAccess = DirAccess.open(ITEM_DATA_DIR)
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


func get_all_items() -> Array[ItemData]:
	if _all_items.is_empty():
		reload_catalog()
	return _all_items.duplicate()


func get_by_id(item_id: StringName) -> ItemData:
	if _all_items.is_empty():
		reload_catalog()
	return _by_id.get(item_id, null) as ItemData


func get_by_slot(slot: ItemData.Slot) -> Array[ItemData]:
	if _all_items.is_empty():
		reload_catalog()
	var out: Array[ItemData] = []
	for item: ItemData in _all_items:
		if item.slot == slot:
			out.append(item)
	return out


func get_by_rarity(rarity: ItemData.Rarity) -> Array[ItemData]:
	if _all_items.is_empty():
		reload_catalog()
	var out: Array[ItemData] = []
	for item: ItemData in _all_items:
		if item.rarity == rarity:
			out.append(item)
	return out


func roll_loot_drop(enemy_level: int, min_rarity: int = 0) -> ItemData:
	if _all_items.is_empty():
		reload_catalog()
	var candidates: Array[ItemData] = []
	var max_lvl: int = clampi(enemy_level + 4, 1, 40)
	var min_lvl: int = maxi(enemy_level - 6, 1)
	for item: ItemData in _all_items:
		if item.level_req >= min_lvl and item.level_req <= max_lvl and int(item.rarity) >= min_rarity:
			candidates.append(item)
	if candidates.is_empty():
		for item: ItemData in _all_items:
			if int(item.rarity) >= min_rarity:
				candidates.append(item)
	if candidates.is_empty():
		return null
	return candidates[randi() % candidates.size()]
