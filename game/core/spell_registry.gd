extends Node

const SPELL_DATA_DIR: String = "res://spells/data"

var _all_spells: Array[SpellData] = []
var _by_id: Dictionary = {} # StringName -> SpellData


func _ready() -> void:
	reload_catalog()


func reload_catalog() -> void:
	_all_spells.clear()
	_by_id.clear()

	var dir: DirAccess = DirAccess.open(SPELL_DATA_DIR)
	if dir == null:
		push_warning("SpellRegistry: could not open " + SPELL_DATA_DIR)
		return

	var filenames: PackedStringArray = PackedStringArray()
	dir.list_dir_begin()
	var file_name: String = dir.get_next()
	while file_name != "":
		if not dir.current_is_dir() and file_name.ends_with(".tres"):
			filenames.append(file_name)
		file_name = dir.get_next()
	dir.list_dir_end()
	filenames.sort()

	for fn: String in filenames:
		var full_path: String = SPELL_DATA_DIR + "/" + fn
		var spell: SpellData = load(full_path) as SpellData
		if spell != null and spell.id != &"":
			_all_spells.append(spell)
			_by_id[spell.id] = spell

	EventBus.spell_catalog_loaded.emit(_all_spells.size())


func get_all_spells() -> Array[SpellData]:
	if _all_spells.is_empty():
		reload_catalog()
	return _all_spells.duplicate()


func get_by_id(spell_id: StringName) -> SpellData:
	if _all_spells.is_empty():
		reload_catalog()
	return _by_id.get(spell_id, null) as SpellData


func get_by_school(school: SpellData.School) -> Array[SpellData]:
	if _all_spells.is_empty():
		reload_catalog()
	var out: Array[SpellData] = []
	for s: SpellData in _all_spells:
		if s.school == school:
			out.append(s)
	return out


func get_by_rank(rank: int) -> Array[SpellData]:
	if _all_spells.is_empty():
		reload_catalog()
	var out: Array[SpellData] = []
	for s: SpellData in _all_spells:
		if s.rank == rank:
			out.append(s)
	return out
