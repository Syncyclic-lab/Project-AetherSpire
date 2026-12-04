class_name CharacterSheetUI
extends Control

const SLOT_NAMES: Array[String] = ["Hat", "Robe", "Staff", "Boots", "Mantle"]
const RARITY_NAMES: Array[String] = ["Common", "Uncommon", "Rare", "Epic", "Mythic"]

var is_open: bool = false
var _selected_item: ItemData = null

@onready var _stats_label: Label = $CenterPanel/MainMargin/MainVBox/BodyHBox/LeftVBox/StatsLabel
@onready var _equipped_label: Label = $CenterPanel/MainMargin/MainVBox/BodyHBox/LeftVBox/EquippedLabel
@onready var _mastery_pts_label: Label = $CenterPanel/MainMargin/MainVBox/BodyHBox/LeftVBox/MasteryPointsLabel
@onready var _inv_list: ItemList = $CenterPanel/MainMargin/MainVBox/BodyHBox/RightVBox/InventoryList
@onready var _equip_btn: Button = $CenterPanel/MainMargin/MainVBox/BodyHBox/RightVBox/EquipBtn

var _appearance_label: Label = null
var _dye_btn: Button = null


func _ready() -> void:
	visible = false
	$CenterPanel/MainMargin/MainVBox/HeaderHBox/CloseBtn.pressed.connect(close_sheet)
	_equip_btn.pressed.connect(_on_equip_pressed)
	_inv_list.item_selected.connect(_on_inv_selected)

	var mbox: VBoxContainer = $CenterPanel/MainMargin/MainVBox/BodyHBox/LeftVBox/MasteryVBox
	mbox.get_node("PyreRow/PlusBtn").pressed.connect(_on_invest.bind(SpellData.School.PYRE))
	mbox.get_node("FrostRow/PlusBtn").pressed.connect(_on_invest.bind(SpellData.School.FROST))
	mbox.get_node("TempestRow/PlusBtn").pressed.connect(_on_invest.bind(SpellData.School.TEMPEST))
	mbox.get_node("AstralRow/PlusBtn").pressed.connect(_on_invest.bind(SpellData.School.ASTRAL))
	_build_appearance_bar()


func _build_appearance_bar() -> void:
	var left_vbox: VBoxContainer = $CenterPanel/MainMargin/MainVBox/BodyHBox/LeftVBox as VBoxContainer
	if left_vbox == null:
		return
	_appearance_label = Label.new()
	_appearance_label.text = "Lineage & Gouache Dye:"
	left_vbox.add_child(_appearance_label)

	var lineage_row: HBoxContainer = HBoxContainer.new()
	lineage_row.add_theme_constant_override("separation", 6)
	var options: Array[Array] = [
		[&"battlewitch", "Battle-Witch"],
		[&"sporekin", "Sporekin"],
		[&"owlkin", "Owlfolk"],
		[&"clockwork", "Clockwork"],
	]
	for opt: Array in options:
		var btn: Button = Button.new()
		btn.text = str(opt[1])
		btn.pressed.connect(_on_select_lineage.bind(opt[0] as StringName))
		lineage_row.add_child(btn)
	left_vbox.add_child(lineage_row)

	_dye_btn = Button.new()
	_dye_btn.pressed.connect(_on_cycle_dye)
	left_vbox.add_child(_dye_btn)


func _on_select_lineage(lineage_id: StringName) -> void:
	GameState.set_lineage(lineage_id)
	_refresh_ui()


func _on_cycle_dye() -> void:
	GameState.set_dye_palette(GameState.dye_palette_index + 1)
	_refresh_ui()


func toggle_sheet() -> void:
	if is_open:
		close_sheet()
	else:
		open_sheet()


func open_sheet() -> void:
	is_open = true
	visible = true
	_refresh_ui()
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	EventBus.ui_modal_toggled.emit(&"character_sheet", true)


func close_sheet() -> void:
	if not is_open:
		return
	is_open = false
	visible = false
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	EventBus.ui_modal_toggled.emit(&"character_sheet", false)


func _refresh_ui() -> void:
	_stats_label.text = "Lv %d • XP: %d • Gold: %d\nSpell Power: %.1f • Crit: %d%%\nHP: %d • Mana: %d (%.1f/s)" % [
		GameState.level,
		GameState.xp,
		GameState.gold,
		GameState.get_spell_power(),
		int(round(GameState.get_crit_chance() * 100.0)),
		int(round(GameState.get_max_hp())),
		int(round(GameState.get_max_mana())),
		GameState.get_mana_regen(),
	]

	var eq_lines: PackedStringArray = PackedStringArray(["Equipped Gear (5 Slots):"])
	for slot_idx: int in range(5):
		var item: ItemData = GameState.equipped_items.get(slot_idx, null) as ItemData
		var item_str: String = item.display_name if item != null else "(Empty)"
		eq_lines.append("• %s: %s" % [SLOT_NAMES[slot_idx], item_str])
	_equipped_label.text = "\n".join(eq_lines)

	_mastery_pts_label.text = "School Mastery Trees (Points Available: %d)" % GameState.mastery_points
	if _appearance_label != null:
		var lin_name: String = str(StorybookStyleLibrary.LINEAGE_LABELS.get(GameState.selected_lineage, "Battle-Witch"))
		_appearance_label.text = "Lineage: %s" % lin_name
	if _dye_btn != null:
		_dye_btn.text = "Cycle Gouache Dye: %s" % StorybookStyleLibrary.get_dye_name(GameState.dye_palette_index)
	var mbox: VBoxContainer = $CenterPanel/MainMargin/MainVBox/BodyHBox/LeftVBox/MasteryVBox
	var rows: Array[Array] = [
		["PyreRow", "Pyre", SpellData.School.PYRE],
		["FrostRow", "Frost", SpellData.School.FROST],
		["TempestRow", "Tempest", SpellData.School.TEMPEST],
		["AstralRow", "Astral", SpellData.School.ASTRAL],
	]
	for r: Array in rows:
		var lbl: Label = mbox.get_node(str(r[0]) + "/Label") as Label
		var school: SpellData.School = r[2] as SpellData.School
		var rk: int = GameState.get_school_mastery_rank(school)
		lbl.text = "%s Mastery: %d / 10 (+%d%% DMG)" % [str(r[1]), rk, rk * 8]

	_inv_list.clear()
	_selected_item = null
	for item: ItemData in GameState.inventory:
		if item == null:
			continue
		var r_name: String = RARITY_NAMES[clampi(int(item.rarity), 0, 4)]
		var s_name: String = SLOT_NAMES[clampi(int(item.slot), 0, 4)]
		var idx: int = _inv_list.add_item("[%s %s] %s (Lv %d, +%.0f SP)" % [
			r_name,
			s_name,
			item.display_name,
			item.level_req,
			item.spell_power,
		])
		_inv_list.set_item_metadata(idx, item)
	if _inv_list.item_count > 0:
		_inv_list.select(0)
		_on_inv_selected(0)


func _on_inv_selected(index: int) -> void:
	_selected_item = _inv_list.get_item_metadata(index) as ItemData


func _on_equip_pressed() -> void:
	if _selected_item == null:
		return
	if GameState.equip_item(_selected_item):
		_refresh_ui()


func _on_invest(school: SpellData.School) -> void:
	if GameState.invest_mastery_point(school):
		_refresh_ui()
