class_name QuestJournalUI
extends Control

var is_open: bool = false
var _filter_mode: StringName = &"main"
var _selected_quest: QuestData = null

@onready var _header_label: Label = $CenterPanel/MainMargin/MainVBox/HeaderHBox/TitleLabel
@onready var _quest_list: ItemList = $CenterPanel/MainMargin/MainVBox/BodyHBox/QuestList
@onready var _detail_label: RichTextLabel = $CenterPanel/MainMargin/MainVBox/BodyHBox/DetailVBox/DetailLabel
@onready var _accept_btn: Button = $CenterPanel/MainMargin/MainVBox/BodyHBox/DetailVBox/ActionBar/AcceptBtn
@onready var _save_status: Label = $CenterPanel/MainMargin/MainVBox/SaveBar/SaveStatusLabel


func _ready() -> void:
	visible = false
	$CenterPanel/MainMargin/MainVBox/HeaderHBox/CloseBtn.pressed.connect(close_journal)
	var fbar: HBoxContainer = $CenterPanel/MainMargin/MainVBox/FilterHBox
	fbar.get_node("ActiveBtn").pressed.connect(_set_filter.bind(&"active"))
	fbar.get_node("MainBtn").pressed.connect(_set_filter.bind(&"main"))
	fbar.get_node("CompBtn").pressed.connect(_set_filter.bind(&"companion"))
	fbar.get_node("SideBtn").pressed.connect(_set_filter.bind(&"side"))
	fbar.get_node("DoneBtn").pressed.connect(_set_filter.bind(&"completed"))

	_quest_list.item_selected.connect(_on_quest_selected)
	_accept_btn.pressed.connect(_on_accept_pressed)

	var sbar: HBoxContainer = $CenterPanel/MainMargin/MainVBox/SaveBar
	sbar.get_node("Save1Btn").pressed.connect(_on_save_slot.bind(1))
	sbar.get_node("Load1Btn").pressed.connect(_on_load_slot.bind(1))
	sbar.get_node("Save2Btn").pressed.connect(_on_save_slot.bind(2))
	sbar.get_node("Load2Btn").pressed.connect(_on_load_slot.bind(2))


func toggle_journal() -> void:
	if is_open:
		close_journal()
	else:
		open_journal()


func open_journal() -> void:
	is_open = true
	visible = true
	_refresh_list()
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	EventBus.ui_modal_toggled.emit(&"quest_journal", true)


func close_journal() -> void:
	if not is_open:
		return
	is_open = false
	visible = false
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	EventBus.ui_modal_toggled.emit(&"quest_journal", false)


func _set_filter(mode: StringName) -> void:
	_filter_mode = mode
	_refresh_list()


func _refresh_list() -> void:
	_quest_list.clear()
	_selected_quest = null
	var all_q: Array[QuestData] = QuestManager.get_all_quests()
	_header_label.text = "CAMPAIGN JOURNAL (%d Quests • %d Done)" % [
		all_q.size(),
		QuestManager.completed_quests.size(),
	]

	for q: QuestData in all_q:
		var include: bool = false
		match _filter_mode:
			&"active":
				include = QuestManager.active_quests.has(q.id)
			&"main":
				include = q.act == QuestData.Act.ACT_1 or q.act == QuestData.Act.ACT_2 or q.act == QuestData.Act.ACT_3
			&"companion":
				include = q.act == QuestData.Act.COMPANION
			&"side":
				include = q.act == QuestData.Act.SIDE
			&"completed":
				include = QuestManager.completed_quests.has(q.id)
		if include:
			var status_tag: String = "[DONE] " if QuestManager.completed_quests.has(q.id) else (
				"[ACTIVE] " if QuestManager.active_quests.has(q.id) else ""
			)
			var idx: int = _quest_list.add_item("%s%s" % [status_tag, q.title])
			_quest_list.set_item_metadata(idx, q)

	if _quest_list.item_count > 0:
		_quest_list.select(0)
		_on_quest_selected(0)
	else:
		_detail_label.text = "No quests in this tab."
		_accept_btn.disabled = true


func _on_quest_selected(index: int) -> void:
	var q: QuestData = _quest_list.get_item_metadata(index) as QuestData
	_selected_quest = q
	if q == null:
		return
	var prog: Dictionary = QuestManager.get_objective_status(q.id)
	var obj_lines: PackedStringArray = PackedStringArray()
	for obj_id: StringName in q.objective_ids:
		var mark: String = "[x]" if bool(prog.get(obj_id, false)) or QuestManager.completed_quests.has(q.id) else "[ ]"
		obj_lines.append("  %s %s" % [mark, String(obj_id).replace("_", " ").capitalize()])

	_detail_label.text = (
		"[b]%s[/b]\nDistrict: %s\n\n%s\n\n[b]Objectives:[/b]\n%s\n\n"
		+ "[b]Rewards:[/b] %d XP • %d Gold"
	) % [
		q.title,
		String(q.district_id).replace("_", " ").capitalize(),
		q.summary,
		"\n".join(obj_lines),
		q.reward_xp,
		q.reward_gold,
	]
	_accept_btn.disabled = not QuestManager.can_accept_quest(q.id)


func _on_accept_pressed() -> void:
	if _selected_quest != null and QuestManager.accept_quest(_selected_quest.id):
		_refresh_list()


func _on_save_slot(slot_idx: int) -> void:
	if SaveManager.save_slot(slot_idx):
		_save_status.text = "Saved Slot %d!" % slot_idx


func _on_load_slot(slot_idx: int) -> void:
	if SaveManager.load_slot(slot_idx):
		_save_status.text = "Loaded Slot %d!" % slot_idx
		_refresh_list()
	else:
		_save_status.text = "Slot %d empty." % slot_idx
