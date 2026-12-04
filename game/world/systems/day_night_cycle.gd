class_name DayNightCycle
extends Node

const STORYBOOK_SKY_SHADER_PATH: String = "res://shaders/storybook_sky.gdshader"

@export var sun_light_path: NodePath = ^"../SunLight"
@export var world_env_path: NodePath = ^"../WorldEnvironment"
@export var day_length_minutes: float = 12.0
@export var paused: bool = false

var current_phase: StringName = &"twilight"
var _last_emitted_phase: StringName = &""
var _sky_shader: Shader = null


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
		sun.rotation.x = -absf(sin(sun_angle)) * 0.68 - 0.36
		sun.rotation.y = cos(sun_angle) * 0.55 + 0.42
		match phase:
			&"dawn":
				sun.light_color = Color(1.0, 0.84, 0.66)
				sun.light_energy = 1.32
			&"day":
				sun.light_color = Color(1.0, 0.95, 0.84)
				sun.light_energy = 1.62
			&"twilight":
				sun.light_color = Color(1.0, 0.86, 0.64)
				sun.light_energy = 1.46
			_:
				sun.light_color = Color(0.72, 0.80, 0.96)
				sun.light_energy = 0.82

	var env_node: WorldEnvironment = get_node_or_null(world_env_path) as WorldEnvironment
	if env_node != null and env_node.environment != null:
		var env: Environment = env_node.environment
		env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
		env.tonemap_exposure = 1.0
		env.glow_enabled = true
		env.glow_hdr_threshold = 1.65
		env.glow_intensity = 0.58
		env.glow_bloom = 0.16
		env.fog_enabled = true
		env.fog_sky_affect = 0.12
		env.ambient_light_sky_contribution = 0.55

		var top_col: Color = Color(0.10, 0.38, 0.86)
		var horizon_col: Color = Color(0.84, 0.89, 0.94)
		var ground_col: Color = Color(0.32, 0.38, 0.28)
		var cloud_lit: Color = Color(1.0, 0.97, 0.90)
		var cloud_shadow: Color = Color(0.46, 0.56, 0.80)
		var sky_sun_col: Color = Color(1.0, 0.90, 0.62)
		var cloud_cov: float = 0.46
		var fog_density: float = 0.0024
		var fog_col: Color = Color(0.80, 0.86, 0.90)
		var ambient_col: Color = Color(0.76, 0.82, 0.94)
		var ambient_energy: float = 0.64

		match phase:
			&"dawn":
				top_col = Color(0.20, 0.34, 0.72)
				horizon_col = Color(0.96, 0.70, 0.54)
				ground_col = Color(0.28, 0.24, 0.26)
				cloud_lit = Color(1.0, 0.86, 0.74)
				cloud_shadow = Color(0.44, 0.44, 0.68)
				sky_sun_col = Color(1.0, 0.78, 0.52)
				cloud_cov = 0.48
				fog_density = 0.0036
				fog_col = Color(0.90, 0.76, 0.66)
				ambient_col = Color(0.78, 0.72, 0.76)
				ambient_energy = 0.64
			&"day":
				top_col = Color(0.10, 0.38, 0.86)
				horizon_col = Color(0.82, 0.89, 0.94)
				ground_col = Color(0.32, 0.38, 0.28)
				cloud_lit = Color(1.0, 0.97, 0.90)
				cloud_shadow = Color(0.46, 0.56, 0.80)
				sky_sun_col = Color(1.0, 0.90, 0.62)
				cloud_cov = 0.46
				fog_density = 0.0024
				fog_col = Color(0.80, 0.86, 0.90)
				ambient_col = Color(0.74, 0.82, 0.94)
				ambient_energy = 0.66
			&"twilight":
				top_col = Color(0.16, 0.24, 0.58)
				horizon_col = Color(0.96, 0.66, 0.46)
				ground_col = Color(0.24, 0.22, 0.28)
				cloud_lit = Color(1.0, 0.84, 0.66)
				cloud_shadow = Color(0.38, 0.36, 0.64)
				sky_sun_col = Color(1.0, 0.78, 0.44)
				cloud_cov = 0.46
				fog_density = 0.0028
				fog_col = Color(0.86, 0.70, 0.62)
				ambient_col = Color(0.66, 0.68, 0.88)
				ambient_energy = 0.62
			_:
				top_col = Color(0.06, 0.10, 0.24)
				horizon_col = Color(0.22, 0.24, 0.42)
				ground_col = Color(0.08, 0.08, 0.14)
				cloud_lit = Color(0.46, 0.54, 0.76)
				cloud_shadow = Color(0.16, 0.18, 0.32)
				sky_sun_col = Color(0.76, 0.86, 1.0)
				cloud_cov = 0.38
				fog_density = 0.0042
				fog_col = Color(0.22, 0.24, 0.38)
				ambient_col = Color(0.42, 0.48, 0.68)
				ambient_energy = 0.54

		env.fog_light_color = fog_col
		env.fog_density = fog_density
		env.ambient_light_color = ambient_col
		env.ambient_light_energy = ambient_energy

		_ensure_storybook_sky(env)
		if env.sky != null and env.sky.sky_material is ShaderMaterial:
			var sky_shader_mat: ShaderMaterial = env.sky.sky_material as ShaderMaterial
			sky_shader_mat.set_shader_parameter(&"sky_top_color", top_col)
			sky_shader_mat.set_shader_parameter(&"sky_horizon_color", horizon_col)
			sky_shader_mat.set_shader_parameter(&"ground_bottom_color", ground_col)
			sky_shader_mat.set_shader_parameter(&"cloud_lit_color", cloud_lit)
			sky_shader_mat.set_shader_parameter(&"cloud_shadow_color", cloud_shadow)
			sky_shader_mat.set_shader_parameter(&"sun_color", sky_sun_col)
			sky_shader_mat.set_shader_parameter(&"cloud_coverage", cloud_cov)
			sky_shader_mat.set_shader_parameter(&"time_speed", 0.015)
		elif env.sky != null and env.sky.sky_material is ProceduralSkyMaterial:
			var sky_mat: ProceduralSkyMaterial = env.sky.sky_material as ProceduralSkyMaterial
			sky_mat.sky_top_color = top_col
			sky_mat.sky_horizon_color = horizon_col
			sky_mat.ground_horizon_color = horizon_col.lerp(ground_col, 0.45)
			sky_mat.ground_bottom_color = ground_col


func _ensure_storybook_sky(env: Environment) -> void:
	if env.sky == null:
		var new_sky: Sky = Sky.new()
		env.sky = new_sky
		env.background_mode = Environment.BG_SKY

	var current_mat: Material = env.sky.sky_material
	if current_mat is ShaderMaterial:
		var existing_sm: ShaderMaterial = current_mat as ShaderMaterial
		if existing_sm.shader != null and existing_sm.shader.resource_path == STORYBOOK_SKY_SHADER_PATH:
			return

	if _sky_shader == null:
		_sky_shader = load(STORYBOOK_SKY_SHADER_PATH) as Shader
	if _sky_shader != null:
		var sky_sm: ShaderMaterial = ShaderMaterial.new()
		sky_sm.shader = _sky_shader
		env.sky.process_mode = Sky.PROCESS_MODE_REALTIME
		env.sky.sky_material = sky_sm
