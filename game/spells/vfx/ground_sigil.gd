extends Node3D

const SCALE_IN_DURATION: float = 0.14
const DEFAULT_LIFETIME: float = 1.45
const PEAK_LIGHT_ENERGY: float = 3.4

var _lifetime: float = DEFAULT_LIFETIME
var _elapsed: float = 0.0
var _target_scale: float = 1.35
var _school_id: int = 0
var _school_color: Color = Color(1.0, 0.416, 0.102, 1.0)
var _configured: bool = false
var _mat: ShaderMaterial = null

@onready var _mesh: MeshInstance3D = $SigilMesh
@onready var _light: OmniLight3D = $SigilLight
@onready var _particles: GPUParticles3D = $RimParticles


func _ready() -> void:
	if _configured:
		_apply_configuration()


func configure(school_color: Color, radius_scale: float = 1.35, school_id: int = 0) -> void:
	_school_color = school_color
	_target_scale = maxf(radius_scale, 0.1)
	_school_id = school_id
	_elapsed = 0.0
	_configured = true
	scale = Vector3.ZERO
	if is_node_ready():
		_apply_configuration()


func _apply_configuration() -> void:
	var shader: Shader = load("res://shaders/spell_sigil.gdshader") as Shader
	if shader != null and _mesh != null:
		_mat = ShaderMaterial.new()
		_mat.shader = shader
		_mat.set_shader_parameter(&"school_color", _school_color)
		_mat.set_shader_parameter(&"school_id", _school_id)
		_mat.set_shader_parameter(&"hdr_boost", 2.75 if _school_id <= 1 else 2.55)
		_mat.set_shader_parameter(&"spin_speed", 1.55 if _school_id == 0 else (1.25 if _school_id == 1 else 1.4))
		_mat.set_shader_parameter(&"fade_alpha", 1.0)
		_mesh.material_override = _mat

	if _light != null:
		_light.light_color = _get_light_tint(_school_color, _school_id)
		_light.light_energy = 0.0

	_configure_rim_particles()


func _configure_rim_particles() -> void:
	if _particles == null:
		return
	var base_pmat: ParticleProcessMaterial = _particles.process_material as ParticleProcessMaterial
	var pmat: ParticleProcessMaterial = base_pmat.duplicate() as ParticleProcessMaterial if base_pmat != null else ParticleProcessMaterial.new()

	var ramp: Gradient = Gradient.new()
	if _school_id == 0:
		# Pyre: white-gold core -> molten ember orange -> deep crimson fade
		ramp.offsets = PackedFloat32Array([0.0, 0.45, 1.0])
		ramp.colors = PackedColorArray([
			Color(1.0, 0.96, 0.72, 1.0),
			Color(1.0, 0.45, 0.08, 0.95),
			Color(0.85, 0.12, 0.02, 0.0),
		])
		pmat.gravity = Vector3(0.0, 2.2, 0.0)
		pmat.initial_velocity_min = 1.6
		pmat.initial_velocity_max = 3.5
		pmat.tangential_accel_min = 1.4
		pmat.tangential_accel_max = 2.6
	elif _school_id == 1:
		# Frost: pure glacial white -> crisp frost cyan -> deep sapphire fade
		ramp.offsets = PackedFloat32Array([0.0, 0.45, 1.0])
		ramp.colors = PackedColorArray([
			Color(0.96, 0.99, 1.0, 1.0),
			Color(0.32, 0.90, 1.0, 0.95),
			Color(0.08, 0.42, 0.95, 0.0),
		])
		pmat.gravity = Vector3(0.0, 0.9, 0.0)
		pmat.initial_velocity_min = 1.1
		pmat.initial_velocity_max = 2.4
		pmat.tangential_accel_min = -1.8
		pmat.tangential_accel_max = -0.8
	else:
		ramp.offsets = PackedFloat32Array([0.0, 0.5, 1.0])
		ramp.colors = PackedColorArray([
			_school_color.lightened(0.55),
			_school_color,
			Color(_school_color.r, _school_color.g, _school_color.b, 0.0),
		])
		pmat.gravity = Vector3(0.0, 1.4, 0.0)

	var ramp_tex: GradientTexture1D = GradientTexture1D.new()
	ramp_tex.gradient = ramp
	pmat.color_ramp = ramp_tex
	pmat.scale_min = 0.55
	pmat.scale_max = 1.35

	var scale_curve: Curve = Curve.new()
	scale_curve.add_point(Vector2(0.0, 0.4))
	scale_curve.add_point(Vector2(0.25, 1.15))
	scale_curve.add_point(Vector2(1.0, 0.0))
	var scale_tex: CurveTexture = CurveTexture.new()
	scale_tex.curve = scale_curve
	pmat.scale_curve = scale_tex

	_particles.process_material = pmat

	var draw_mat: StandardMaterial3D = StandardMaterial3D.new()
	draw_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	draw_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	draw_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	draw_mat.vertex_color_use_as_albedo = true
	draw_mat.albedo_color = Color(2.4, 2.4, 2.4, 1.0)
	_particles.material_override = draw_mat
	_particles.emitting = true


func _process(delta: float) -> void:
	_elapsed += delta
	var t_life: float = clampf(_elapsed / _lifetime, 0.0, 1.0)

	# Snappy spring scale-in over 0.14s
	if _elapsed < SCALE_IN_DURATION:
		var t_in: float = clampf(_elapsed / SCALE_IN_DURATION, 0.0, 1.0)
		var spring: float = _ease_out_back(t_in)
		scale = Vector3.ONE * (_target_scale * spring)
	else:
		scale = Vector3.ONE * _target_scale

	# Smooth alpha dissolve during final 45% of lifetime
	var dissolve_t: float = clampf((t_life - 0.52) / 0.48, 0.0, 1.0)
	var alpha: float = 1.0 - (dissolve_t * dissolve_t)
	if _mat != null:
		_mat.set_shader_parameter(&"fade_alpha", alpha)

	# Stop emitting new rim sparks early so existing sparks finish cleanly before queue_free()
	if _particles != null and _particles.emitting and t_life >= 0.62:
		_particles.emitting = false

	# Warm/cold OmniLight3D surge + shimmer + clean fade before queue_free()
	if _light != null:
		var surge: float = clampf(_elapsed / SCALE_IN_DURATION, 0.0, 1.0)
		var pulse: float = 1.0 + 0.14 * sin(_elapsed * 18.0)
		var light_fade: float = 1.0 - clampf((t_life - 0.38) / 0.58, 0.0, 1.0)
		_light.light_energy = PEAK_LIGHT_ENERGY * surge * pulse * (light_fade * light_fade)

	if _elapsed >= _lifetime:
		queue_free()


static func _ease_out_back(t: float) -> float:
	var c1: float = 1.70158
	var c3: float = c1 + 1.0
	var x: float = t - 1.0
	return maxf(1.0 + c3 * x * x * x + c1 * x * x, 0.0)


static func _get_light_tint(base_color: Color, school_id: int) -> Color:
	if school_id == 0:
		return Color(1.0, 0.54, 0.16, 1.0)
	if school_id == 1:
		return Color(0.36, 0.90, 1.0, 1.0)
	return base_color
