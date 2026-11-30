class_name GrimoireUI
extends Control

const RANK_NAMES: Array[String] = [
	"Apprentice",
	"Adept",
	"Archmage",
	"Mythic",
]

var is_open: bool = false
var _selected_spell: SpellData = null
var _current_filter: int = -1 # -1 = All, 0..3 = School, 99 = Combos

@onready var _spell_list: ItemList = $CenterPanel/MainMargin/MainVBox/BodyHBox/SpellList
@onready var _detail_label: RichTextLabel = $CenterPanel/MainMargin/MainVBox/BodyHBox/DetailVBox/DetailLabel
@onready var _header_label: Label = $CenterPanel/MainMargin/MainVBox/HeaderHBox/HeaderTitle
@onready var _bind_bar: HBoxContainer = $CenterPanel/MainMargin/MainVBox/BodyHBox/DetailVBox/BindBar


func _ready() -> void:
	visible = false
	_wire_buttons()
	_refresh_list()


func toggle_grimoire() -> void:
	if is_open:
		close_grimoire()
	else:
		open_grimoire()


func open_grimoire() -> void:
	is_open = true
	visible = true
	_refresh_list()
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	EventBus.ui_modal_toggled.emit(&"grimoire", true)


func close_grimoire() -> void:
	if not is_open:
		return
	is_open = false
	visible = false
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	EventBus.ui_modal_toggled.emit(&"grimoire", false)


func _wire_buttons() -> void:
	$CenterPanel/MainMargin/MainVBox/HeaderHBox/CloseBtn.pressed.connect(close_grimoire)
	$CenterPanel/MainMargin/MainVBox/FilterHBox/AllBtn.pressed.connect(_set_filter.bind(-1))
	$CenterPanel/MainMargin/MainVBox/FilterHBox/PyreBtn.pressed.connect(_set_filter.bind(0))
	$CenterPanel/MainMargin/MainVBox/FilterHBox/FrostBtn.pressed.connect(_set_filter.bind(1))
	$CenterPanel/MainMargin/MainVBox/FilterHBox/TempestBtn.pressed.connect(_set_filter.bind(2))
	$CenterPanel/MainMargin/MainVBox/FilterHBox/AstralBtn.pressed.connect(_set_filter.bind(3))
	$CenterPanel/MainMargin/MainVBox/FilterHBox/CombosBtn.pressed.connect(_set_filter.bind(99))

	_spell_list.item_selected.connect(_on_spell_selected)
	for i: int in range(4):
		var btn: Button = _bind_bar.get_node_or_null("BindSlot%d" % i) as Button
		if btn != null:
			btn.pressed.connect(_on_bind_slot.bind(i))


func _set_filter(filter_id: int) -> void:
	_current_filter = filter_id
	_refresh_list()


func _refresh_list() -> void:
	_spell_list.clear()
	_selected_spell = null
	var all_spells: Array[SpellData] = SpellRegistry.get_all_spells()
	_header_label.text = "AETHERSPIRE GRIMOIRE (%d Spells)" % all_spells.size()

	if _current_filter == 99:
		_bind_bar.visible = false
		var combos: Dictionary = StatusComponent.get_combo_catalog()
		var lines: PackedStringArray = PackedStringArray(["[b]ELEMENTAL COMBO MATRIX[/b]\n"])
		for key: Variant in combos.keys():
			var cname: String = String(key).to_upper().replace("_", " ")
			lines.append("• [b]%s[/b]: %s" % [cname, str(combos[key])])
		_detail_label.text = "\n".join(lines)
		return

	_bind_bar.visible = true
	var filtered: Array[SpellData] = []
	for sp: SpellData in all_spells:
		if _current_filter == -1 or int(sp.school) == _current_filter:
			filtered.append(sp)

	for sp: SpellData in filtered:
		var rank_str: String = RANK_NAMES[clampi(sp.rank - 1, 0, RANK_NAMES.size() - 1)]
		var idx: int = _spell_list.add_item("[%s] %s (%s)" % [
			SpellData.get_school_name(sp.school),
			sp.display_name,
			rank_str,
		])
		_spell_list.set_item_metadata(idx, sp)

	if _spell_list.item_count > 0:
		_spell_list.select(0)
		_on_spell_selected(0)
	else:
		_detail_label.text = "No spells found."


func _on_spell_selected(index: int) -> void:
	var sp: SpellData = _spell_list.get_item_metadata(index) as SpellData
	_selected_spell = sp
	if sp == null:
		return
	var rank_str: String = RANK_NAMES[clampi(sp.rank - 1, 0, RANK_NAMES.size() - 1)]
	var combo_pairs: PackedStringArray = PackedStringArray()
	for k: Variant in sp.combo_triggers.keys():
		combo_pairs.append("%s -> %s" % [String(k), String(sp.combo_triggers[k])])
	var combo_text: String = ", ".join(combo_pairs) if not combo_pairs.is_empty() else "None"

	_detail_label.text = (
		"[b]%s[/b] (%s • %s)\n\n"
		+ "%s\n\n"
		+ "Mana Cost: %d MP | Cooldown: %.1fs\n"
		+ "Base Damage: %d | Destruction Force: %.1f\n"
		+ "Status Applied: %s\n"
		+ "Combo Triggers: %s"
	) % [
		sp.display_name,
		SpellData.get_school_name(sp.school),
		rank_str,
		sp.description,
		int(sp.mana_cost),
		sp.cooldown_sec,
		int(sp.base_damage),
		sp.destruction_force,
		String(sp.applies_status) if sp.applies_status != &"" else "Self Buff",
		combo_text,
	]


func _on_bind_slot(slot_index: int) -> void:
	if _selected_spell == null:
		return
	var player: Node = get_tree().get_first_node_in_group(&"player")
	if player != null:
		var caster: SpellCaster = player.get_node_or_null("SpellCaster") as SpellCaster
		if caster != null:
			caster.assign_spell_to_slot(slot_index, _selected_spell)
