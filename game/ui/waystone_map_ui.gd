class_name WaystoneMapUI
extends Control

var is_open: bool = false

@onready var _list_box: VBoxContainer = $CenterPanel/MainMargin/MainVBox/ScrollContainer/DistrictListVBox
@onready var _time_label: Label = $CenterPanel/MainMargin/MainVBox/HeaderHBox/TimeLabel


func _ready() -> void:
	visible = false
	$CenterPanel/MainMargin/MainVBox/HeaderHBox/CloseBtn.pressed.connect(close_map)
	EventBus.ui_modal_toggled.connect(_on_modal_event)


func toggle_map() -> void:
	if is_open:
		close_map()
	else:
		open_map()


func open_map() -> void:
	is_open = true
	visible = true
	_rebuild_district_buttons()
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	EventBus.ui_modal_toggled.emit(&"waystone_map", true)


func close_map() -> void:
	if not is_open:
		return
	is_open = false
	visible = false
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	EventBus.ui_modal_toggled.emit(&"waystone_map", false)


func _on_modal_event(modal_name: StringName, opened: bool) -> void:
	if modal_name == &"waystone_map_request" and opened:
		open_map()


func _rebuild_district_buttons() -> void:
	for child: Node in _list_box.get_children():
		child.queue_free()

	var hour: int = int(floor(GameState.world_time_hour))
	var phase: StringName = DayNightCycle.get_phase_name(GameState.world_time_hour)
	_time_label.text = "%02d:00 • %s" % [hour, String(phase).capitalize()]

	for path: String in DistrictStreamer.DISTRICT_DATA_PATHS:
		var data: DistrictData = load(path) as DistrictData
		if data == null:
			continue
		var row: HBoxContainer = HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)

		var info: Label = Label.new()
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var current_tag: String = " [HERE]" if data.id == GameState.current_district else ""
		var discovered_tag: String = "★" if GameState.is_waystone_discovered(data.id) else "◇"
		info.text = "%s %s (Lv %d)%s — %s" % [
			discovered_tag,
			data.display_name,
			data.recommended_level,
			current_tag,
			data.summary,
		]
		row.add_child(info)

		var travel_btn: Button = Button.new()
		travel_btn.text = "Travel"
		travel_btn.disabled = data.id == GameState.current_district
		travel_btn.pressed.connect(_on_travel_pressed.bind(data.id))
		row.add_child(travel_btn)

		_list_box.add_child(row)


func _on_travel_pressed(district_id: StringName) -> void:
	EventBus.fast_travel_requested.emit(district_id)
	close_map()
