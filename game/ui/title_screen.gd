class_name TitleScreen
extends Control

const WORLD_SCENE_PATH: String = "res://world/aetherspire_world.tscn"

@onready var _continue_btn: Button = $CenterVBox/MenuBox/ContinueBtn
@onready var _new_game_btn: Button = $CenterVBox/MenuBox/NewGameBtn
@onready var _platform_lbl: Label = $FooterLabel
@onready var _settings_ui: SettingsMenuUI = $SettingsMenuUI
@onready var _credits_panel: PanelContainer = $CreditsPanel
@onready var _credits_text: RichTextLabel = $CreditsPanel/Margin/VBox/CreditsText
@onready var _load_panel: PanelContainer = $LoadPanel
@onready var _slots_vbox: VBoxContainer = $LoadPanel/Margin/VBox/SlotsVBox


func _ready() -> void:
	get_tree().paused = false
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

	_settings_ui.visible = false
	_credits_panel.visible = false
	_load_panel.visible = false

	_continue_btn.pressed.connect(_on_continue_pressed)
	_new_game_btn.pressed.connect(_on_new_game_pressed)
	$CenterVBox/MenuBox/LoadBtn.pressed.connect(_on_load_pressed)
	$CenterVBox/MenuBox/SettingsBtn.pressed.connect(_on_settings_pressed)
	$CenterVBox/MenuBox/CreditsBtn.pressed.connect(_on_credits_pressed)
	$CenterVBox/MenuBox/QuitBtn.pressed.connect(_on_quit_pressed)
	$CreditsPanel/Margin/VBox/CloseCreditsBtn.pressed.connect(func() -> void: _credits_panel.visible = false)
	$LoadPanel/Margin/VBox/CloseLoadBtn.pressed.connect(func() -> void: _load_panel.visible = false)

	_continue_btn.disabled = _find_latest_save_slot() < 0
	_platform_lbl.text = "v1.0.0 • %s • Godot 4.7.2 + JoltPhysics3D • Syncyclic-lab" % PlatformBridge.backend_name

	if FileAccess.file_exists("res://THIRD_PARTY_NOTICES.txt"):
		_credits_text.text = FileAccess.get_file_as_string("res://THIRD_PARTY_NOTICES.txt")
	else:
		_credits_text.text = "Project AetherSpire (MIT License)\nBuilt with Godot 4.7.2 (MIT) + JoltPhysics3D (MIT)."

	if not _continue_btn.disabled:
		_continue_btn.grab_focus()
	else:
		_new_game_btn.grab_focus()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		get_tree().quit(0)


func _find_latest_save_slot() -> int:
	var best_slot: int = -1
	var best_time: int = -1
	for i: int in range(SaveManager.MAX_SLOTS):
		if SaveManager.has_save(i):
			var info: Dictionary = SaveManager.get_slot_summary(i)
			var ts: int = int(info.get("saved_at_unix", 0))
			if ts >= best_time:
				best_time = ts
				best_slot = i
	return best_slot


func _on_continue_pressed() -> void:
	var latest: int = _find_latest_save_slot()
	if latest >= 0 and SaveManager.load_slot(latest):
		get_tree().change_scene_to_file(WORLD_SCENE_PATH)


func _on_new_game_pressed() -> void:
	GameState.level = 1
	GameState.xp = 0
	GameState.gold = 50
	GameState.mastery_points = 1
	GameState.school_mastery_ranks = { 0: 0, 1: 0, 2: 0, 3: 0 }
	GameState.inventory.clear()
	GameState.equipped_items.clear()
	GameState.quest_flags.clear()
	GameState.current_district = &"sunspire_academy"
	GameState.discovered_waystones = [&"sunspire_academy"]
	GameState.recalculate_and_clamp_resources(true)
	QuestManager.reset_state()
	QuestManager.accept_quest(&"act1_sunspire_trials")
	get_tree().change_scene_to_file(WORLD_SCENE_PATH)


func _on_load_pressed() -> void:
	for child: Node in _slots_vbox.get_children():
		child.queue_free()
	for i: int in range(SaveManager.MAX_SLOTS):
		var btn: Button = Button.new()
		var slot_name: String = "Autosave" if i == 0 else "Slot %d" % i
		if SaveManager.has_save(i):
			var s: Dictionary = SaveManager.get_slot_summary(i)
			btn.text = "%s — Lv %d • %s" % [
				slot_name,
				int(s.get("level", 1)),
				str(s.get("district", "sunspire_academy")).replace("_", " ").capitalize(),
			]
			btn.pressed.connect(func() -> void:
				if SaveManager.load_slot(i):
					get_tree().change_scene_to_file(WORLD_SCENE_PATH)
			)
		else:
			btn.text = "%s — (Empty)" % slot_name
			btn.disabled = true
		_slots_vbox.add_child(btn)
	_load_panel.visible = true


func _on_settings_pressed() -> void:
	_settings_ui.sync_from_manager()
	_settings_ui.visible = true


func _on_credits_pressed() -> void:
	_credits_panel.visible = true


func _on_quit_pressed() -> void:
	get_tree().quit(0)
