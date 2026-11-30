class_name PauseMenuUI
extends Control

const TITLE_SCENE_PATH: String = "res://ui/title_screen.tscn"

var is_open: bool = false

@onready var _status_lbl: Label = $Panel/Margin/VBox/StatusLabel
@onready var _ach_lbl: Label = $Panel/Margin/VBox/AchievementsLabel
@onready var _settings_ui: SettingsMenuUI = $SettingsMenuUI


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	visible = false
	_settings_ui.visible = false
	$Panel/Margin/VBox/ResumeBtn.pressed.connect(close_pause)
	$Panel/Margin/VBox/SaveBtn.pressed.connect(_on_save_pressed)
	$Panel/Margin/VBox/LoadBtn.pressed.connect(_on_load_pressed)
	$Panel/Margin/VBox/SettingsBtn.pressed.connect(_on_settings_pressed)
	$Panel/Margin/VBox/TitleBtn.pressed.connect(_on_title_pressed)
	$Panel/Margin/VBox/QuitBtn.pressed.connect(_on_quit_pressed)


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		SaveManager.save_slot(0)
		get_tree().quit(0)


func toggle_pause() -> void:
	if is_open:
		close_pause()
	else:
		open_pause()


func open_pause() -> void:
	is_open = true
	visible = true
	_settings_ui.visible = false
	_status_lbl.text = ""
	_ach_lbl.text = "Achievements: %d / %d (%s)" % [
		PlatformBridge.get_unlocked_count(),
		PlatformBridge.ACHIEVEMENTS.size(),
		PlatformBridge.backend_name,
	]
	get_tree().paused = true
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	EventBus.ui_modal_toggled.emit(&"pause_menu", true)
	$Panel/Margin/VBox/ResumeBtn.grab_focus()


func close_pause() -> void:
	if not is_open:
		return
	is_open = false
	visible = false
	_settings_ui.visible = false
	get_tree().paused = false
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	EventBus.ui_modal_toggled.emit(&"pause_menu", false)


func _on_save_pressed() -> void:
	if SaveManager.save_slot(1):
		_status_lbl.text = "Game saved to Slot 1."


func _on_load_pressed() -> void:
	if SaveManager.load_slot(1):
		_status_lbl.text = "Loaded Slot 1."
		close_pause()
	else:
		_status_lbl.text = "Slot 1 is empty."


func _on_settings_pressed() -> void:
	_settings_ui.sync_from_manager()
	_settings_ui.visible = true


func _on_title_pressed() -> void:
	SaveManager.save_slot(0)
	get_tree().paused = false
	get_tree().change_scene_to_file(TITLE_SCENE_PATH)


func _on_quit_pressed() -> void:
	SaveManager.save_slot(0)
	get_tree().paused = false
	get_tree().quit(0)
