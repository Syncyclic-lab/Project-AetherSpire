class_name SettingsMenuUI
extends Control

signal closed

@onready var _win_mode: OptionButton = $Panel/Margin/VBox/Grid/WindowModeOpt
@onready var _res_opt: OptionButton = $Panel/Margin/VBox/Grid/ResolutionOpt
@onready var _vsync_chk: CheckBox = $Panel/Margin/VBox/Grid/VSyncCheck
@onready var _fps_opt: OptionButton = $Panel/Margin/VBox/Grid/FPSOpt
@onready var _qual_opt: OptionButton = $Panel/Margin/VBox/Grid/QualityOpt
@onready var _fov_slider: HSlider = $Panel/Margin/VBox/Grid/FOVSlider
@onready var _sens_slider: HSlider = $Panel/Margin/VBox/Grid/SensSlider
@onready var _invert_chk: CheckBox = $Panel/Margin/VBox/Grid/InvertCheck
@onready var _master_slider: HSlider = $Panel/Margin/VBox/Grid/MasterSlider
@onready var _music_slider: HSlider = $Panel/Margin/VBox/Grid/MusicSlider
@onready var _sfx_slider: HSlider = $Panel/Margin/VBox/Grid/SFXSlider
@onready var _foley_slider: HSlider = $Panel/Margin/VBox/Grid/FoleySlider


func _ready() -> void:
	_populate_options()
	$Panel/Margin/VBox/Buttons/ApplyBtn.pressed.connect(_on_apply_pressed)
	$Panel/Margin/VBox/Buttons/ResetBtn.pressed.connect(_on_reset_pressed)
	$Panel/Margin/VBox/Buttons/BackBtn.pressed.connect(_on_back_pressed)
	sync_from_manager()


func sync_from_manager() -> void:
	_win_mode.selected = SettingsManager.window_mode
	_res_opt.selected = SettingsManager.resolution_index
	_vsync_chk.button_pressed = SettingsManager.vsync
	var fps_idx: int = [0, 60, 120, 144].find(SettingsManager.fps_cap)
	_fps_opt.selected = fps_idx if fps_idx >= 0 else 1
	_qual_opt.selected = SettingsManager.graphics_quality
	_fov_slider.value = SettingsManager.fov
	_sens_slider.value = SettingsManager.mouse_sensitivity * 1000.0
	_invert_chk.button_pressed = SettingsManager.invert_y
	_master_slider.value = SettingsManager.master_volume
	_music_slider.value = SettingsManager.music_volume
	_sfx_slider.value = SettingsManager.sfx_volume
	_foley_slider.value = SettingsManager.foley_volume


func _populate_options() -> void:
	_win_mode.clear()
	for label: String in ["Windowed", "Borderless Fullscreen", "Exclusive Fullscreen"]:
		_win_mode.add_item(label)

	_res_opt.clear()
	for r: Vector2i in SettingsManager.RESOLUTIONS:
		_res_opt.add_item("%dx%d" % [r.x, r.y])

	_fps_opt.clear()
	for label: String in ["Unlimited", "60 FPS", "120 FPS", "144 FPS"]:
		_fps_opt.add_item(label)

	_qual_opt.clear()
	for label: String in ["Low", "Medium", "High"]:
		_qual_opt.add_item(label)


func _on_apply_pressed() -> void:
	SettingsManager.window_mode = _win_mode.selected
	SettingsManager.resolution_index = _res_opt.selected
	SettingsManager.vsync = _vsync_chk.button_pressed
	var fps_vals: Array[int] = [0, 60, 120, 144]
	SettingsManager.fps_cap = fps_vals[clampi(_fps_opt.selected, 0, fps_vals.size() - 1)]
	SettingsManager.graphics_quality = _qual_opt.selected
	SettingsManager.fov = float(_fov_slider.value)
	SettingsManager.mouse_sensitivity = float(_sens_slider.value) * 0.001
	SettingsManager.invert_y = _invert_chk.button_pressed
	SettingsManager.master_volume = float(_master_slider.value)
	SettingsManager.music_volume = float(_music_slider.value)
	SettingsManager.sfx_volume = float(_sfx_slider.value)
	SettingsManager.foley_volume = float(_foley_slider.value)
	SettingsManager.apply_all_settings()
	SettingsManager.save_settings()


func _on_reset_pressed() -> void:
	SettingsManager.reset_defaults()
	SettingsManager.save_settings()
	sync_from_manager()


func _on_back_pressed() -> void:
	visible = false
	closed.emit()
