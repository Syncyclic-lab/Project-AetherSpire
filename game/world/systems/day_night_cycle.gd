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
		sun.shadow_normal_bias = 1.4
		sun.directional_shadow_blend_splits = true
		var sun_angle: float = ((hour_24 - 6.0) / 24.0) * TAU
		sun.rotation.x = -sin(sun_angle) * 1.15 - 0.28
		sun.rotation.y = cos(sun_angle) * 0.65
		match phase:
			&"dawn":
				sun.light_color = Color(1.0, 0.84, 0.66)
				sun.light_energy = 1.25
			&"day":
				sun.light_color = Color(1.0, 0.95, 0.86)
				sun.light_energy = 1.50
			&"twilight":
				sun.light_color = Color(1.0, 0.82, 0.62)
				sun.light_energy = 1.32
			_:
				sun.light_color = Color(0.68, 0.76, 0.94)
				sun.light_energy = 0.78

	var env_node: WorldEnvironment = get_node_or_null(world_env_path) as WorldEnvironment
	if env_node != null and env_node.environment != null:
		var env: Environment = env_node.environment
		env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
		env.tonemap_exposure = 0.96
		env.glow_enabled = true
		env.glow_hdr_threshold = 1.75
		env.glow_intensity = 0.55
		env.glow_bloom = 0.14
		env.fog_enabled = true

		var horizon_col: Color = Color(0.86, 0.72, 0.64)
		var top_col: Color = Color(0.32, 0.36, 0.52)
		var ground_col: Color = Color(0.28, 0.25, 0.24)
		var fog_density: float = 0.0052
		var ambient_col: Color = Color(0.76, 0.72, 0.68)
		var ambient_energy: float = 0.68

		match phase:
			&"dawn":
				top_col = Color(0.34, 0.40, 0.58)
				horizon_col = Color(0.94, 0.74, 0.58)
				ground_col = Color(0.32, 0.28, 0.26)
				fog_density = 0.0055
				ambient_col = Color(0.84, 0.74, 0.66)
				ambient_energy = 0.68
			&"day":
				top_col = Color(0.20, 0.48, 0.84)
				horizon_col = Color(0.86, 0.87, 0.80)
				ground_col = Color(0.36, 0.40, 0.30)
				fog_density = 0.0028
				ambient_col = Color(0.86, 0.85, 0.80)
				ambient_energy = 0.76
			&"twilight":
				top_col = Color(0.22, 0.22, 0.46)
				horizon_col = Color(0.86, 0.62, 0.54)
				ground_col = Color(0.24, 0.20, 0.24)
				fog_density = 0.0040
				ambient_col = Color(0.74, 0.64, 0.66)
				ambient_energy = 0.64
			_:
				top_col = Color(0.10, 0.12, 0.24)
				horizon_col = Color(0.26, 0.24, 0.38)
				ground_col = Color(0.12, 0.11, 0.16)
				fog_density = 0.0065
				ambient_col = Color(0.46, 0.50, 0.68)
				ambient_energy = 0.54

		env.fog_light_color = horizon_col
		env.fog_density = fog_density
		env.ambient_light_color = ambient_col
		env.ambient_light_energy = ambient_energy

		if env.sky != null and env.sky.sky_material is ProceduralSkyMaterial:
			var sky_mat: ProceduralSkyMaterial = env.sky.sky_material as ProceduralSkyMaterial
			sky_mat.sky_top_color = top_col
			sky_mat.sky_horizon_color = horizon_col
			sky_mat.ground_horizon_color = horizon_col.lerp(ground_col, 0.45)
			sky_mat.ground_bottom_color = ground_col
