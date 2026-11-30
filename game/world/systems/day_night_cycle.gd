class_name DayNightCycle
extends Node

@export var sun_light_path: NodePath = ^"../SunLight"
@export var world_env_path: NodePath = ^"../WorldEnvironment"
@export var day_length_minutes: float = 12.0
@export var paused: bool = false

var current_phase: StringName = &"twilight"
var _last_emitted_phase: StringName = &""


func _ready() -> void:
	apply_atmosphere(GameState.world_time_hour)


func _process(delta: float) -> void:
	if paused or day_length_minutes <= 0.0:
		return
	var hours_per_sec: float = 24.0 / (day_length_minutes * 60.0)
	GameState.world_time_hour = fposmod(GameState.world_time_hour + delta * hours_per_sec, 24.0)
	apply_atmosphere(GameState.world_time_hour)


func set_time_hour(hour_24: float) -> void:
	GameState.world_time_hour = fposmod(hour_24, 24.0)
	apply_atmosphere(GameState.world_time_hour)


static func get_phase_name(hour_24: float) -> StringName:
	var h: float = fposmod(hour_24, 24.0)
	if h >= 5.0 and h < 8.0:
		return &"dawn"
	if h >= 8.0 and h < 16.5:
		return &"day"
	if h >= 16.5 and h < 20.0:
		return &"twilight"
	return &"night"


func apply_atmosphere(hour_24: float) -> void:
	var phase: StringName = get_phase_name(hour_24)
	current_phase = phase
	if phase != _last_emitted_phase:
		_last_emitted_phase = phase
		EventBus.time_of_day_changed.emit(hour_24, phase)

	var sun: DirectionalLight3D = get_node_or_null(sun_light_path) as DirectionalLight3D
	if sun != null:
		var sun_angle: float = ((hour_24 - 6.0) / 24.0) * TAU
		sun.rotation.x = -sin(sun_angle) * 1.15 - 0.25
		sun.rotation.y = cos(sun_angle) * 0.65
		match phase:
			&"dawn":
				sun.light_color = Color(1.0, 0.78, 0.58)
				sun.light_energy = 1.2
			&"day":
				sun.light_color = Color(1.0, 0.96, 0.86)
				sun.light_energy = 1.6
			&"twilight":
				sun.light_color = Color(1.0, 0.82, 0.65)
				sun.light_energy = 1.35
			_:
				sun.light_color = Color(0.55, 0.68, 1.0)
				sun.light_energy = 0.65

	var env_node: WorldEnvironment = get_node_or_null(world_env_path) as WorldEnvironment
	if env_node != null and env_node.environment != null and env_node.environment.sky != null:
		var sky_mat: ProceduralSkyMaterial = env_node.environment.sky.sky_material as ProceduralSkyMaterial
		if sky_mat != null:
			match phase:
				&"dawn":
					sky_mat.sky_top_color = Color(0.24, 0.28, 0.58)
					sky_mat.sky_horizon_color = Color(0.95, 0.64, 0.52)
				&"day":
					sky_mat.sky_top_color = Color(0.24, 0.48, 0.88)
					sky_mat.sky_horizon_color = Color(0.68, 0.84, 0.98)
				&"twilight":
					sky_mat.sky_top_color = Color(0.18, 0.16, 0.42)
					sky_mat.sky_horizon_color = Color(0.76, 0.56, 0.72)
				_:
					sky_mat.sky_top_color = Color(0.05, 0.06, 0.16)
					sky_mat.sky_horizon_color = Color(0.16, 0.14, 0.34)
