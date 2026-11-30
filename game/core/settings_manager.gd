extends Node

const SETTINGS_PATH: String = "user://settings.cfg"

const RESOLUTIONS: Array[Vector2i] = [
	Vector2i(1280, 720),
	Vector2i(1600, 900),
	Vector2i(1920, 1080),
	Vector2i(2560, 1440),
]

var window_mode: int = 0 # 0=Windowed, 1=Borderless, 2=Fullscreen
var resolution_index: int = 0
var vsync: bool = true
var fps_cap: int = 60
var graphics_quality: int = 2 # 0=Low, 1=Medium, 2=High

var fov: float = 68.0
var mouse_sensitivity: float = 0.0028
var invert_y: bool = false

var master_volume: float = 0.85
var music_volume: float = 0.75
var sfx_volume: float = 0.85
var foley_volume: float = 0.85


func _ready() -> void:
	load_settings()
	apply_all_settings()


func reset_defaults() -> void:
	window_mode = 0
	resolution_index = 0
	vsync = true
	fps_cap = 60
	graphics_quality = 2
	fov = 68.0
	mouse_sensitivity = 0.0028
	invert_y = false
	master_volume = 0.85
	music_volume = 0.75
	sfx_volume = 0.85
	foley_volume = 0.85
	apply_all_settings()


func get_resolution_vector() -> Vector2i:
	return RESOLUTIONS[clampi(resolution_index, 0, RESOLUTIONS.size() - 1)]


func save_settings() -> bool:
	var cfg: ConfigFile = ConfigFile.new()
	cfg.set_value("display", "window_mode", window_mode)
	cfg.set_value("display", "resolution_index", resolution_index)
	cfg.set_value("display", "vsync", vsync)
	cfg.set_value("display", "fps_cap", fps_cap)
	cfg.set_value("display", "graphics_quality", graphics_quality)

	cfg.set_value("controls", "fov", fov)
	cfg.set_value("controls", "mouse_sensitivity", mouse_sensitivity)
	cfg.set_value("controls", "invert_y", invert_y)

	cfg.set_value("audio", "master_volume", master_volume)
	cfg.set_value("audio", "music_volume", music_volume)
	cfg.set_value("audio", "sfx_volume", sfx_volume)
	cfg.set_value("audio", "foley_volume", foley_volume)

	return cfg.save(SETTINGS_PATH) == OK


func load_settings() -> bool:
	var cfg: ConfigFile = ConfigFile.new()
	if cfg.load(SETTINGS_PATH) != OK:
		return false

	window_mode = clampi(int(cfg.get_value("display", "window_mode", 0)), 0, 2)
	resolution_index = clampi(int(cfg.get_value("display", "resolution_index", 0)), 0, RESOLUTIONS.size() - 1)
	vsync = bool(cfg.get_value("display", "vsync", true))
	fps_cap = clampi(int(cfg.get_value("display", "fps_cap", 60)), 0, 240)
	graphics_quality = clampi(int(cfg.get_value("display", "graphics_quality", 2)), 0, 2)

	fov = clampf(float(cfg.get_value("controls", "fov", 68.0)), 55.0, 90.0)
	mouse_sensitivity = clampf(float(cfg.get_value("controls", "mouse_sensitivity", 0.0028)), 0.0008, 0.008)
	invert_y = bool(cfg.get_value("controls", "invert_y", false))

	master_volume = clampf(float(cfg.get_value("audio", "master_volume", 0.85)), 0.0, 1.0)
	music_volume = clampf(float(cfg.get_value("audio", "music_volume", 0.75)), 0.0, 1.0)
	sfx_volume = clampf(float(cfg.get_value("audio", "sfx_volume", 0.85)), 0.0, 1.0)
	foley_volume = clampf(float(cfg.get_value("audio", "foley_volume", 0.85)), 0.0, 1.0)
	return true


func apply_all_settings() -> void:
	Engine.max_fps = fps_cap

	var master_idx: int = AudioServer.get_bus_index("Master")
	if master_idx >= 0:
		AudioServer.set_bus_volume_db(master_idx, linear_to_db(maxf(master_volume, 0.0001)))
		AudioServer.set_bus_mute(master_idx, master_volume <= 0.001)

	if DisplayServer.get_name() != "headless":
		DisplayServer.window_set_vsync_mode(
			DisplayServer.VSYNC_ENABLED if vsync else DisplayServer.VSYNC_DISABLED
		)
		match window_mode:
			0:
				DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
				DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_BORDERLESS, false)
				DisplayServer.window_set_size(get_resolution_vector())
			1:
				DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
				DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_BORDERLESS, true)
			2:
				DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN)

	EventBus.settings_changed.emit()
