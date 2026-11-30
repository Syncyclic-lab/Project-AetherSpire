extends Node3D

var _lifetime: float = 1.4
var _elapsed: float = 0.0
var _mat: ShaderMaterial = null

@onready var _mesh: MeshInstance3D = $SigilMesh
@onready var _light: OmniLight3D = $SigilLight


func configure(school_color: Color, radius_scale: float = 1.35) -> void:
	scale = Vector3.ONE * radius_scale
	var shader: Shader = load("res://shaders/spell_sigil.gdshader") as Shader
	if shader != null and _mesh != null:
		_mat = ShaderMaterial.new()
		_mat.shader = shader
		_mat.set_shader_parameter(&"school_color", school_color)
		_mat.set_shader_parameter(&"hdr_boost", 2.8)
		_mat.set_shader_parameter(&"fade_alpha", 1.0)
		_mesh.material_override = _mat
	if _light != null:
		_light.light_color = school_color
		_light.light_energy = 2.2


func _process(delta: float) -> void:
	_elapsed += delta
	var t: float = clampf(_elapsed / _lifetime, 0.0, 1.0)
	if _mat != null:
		_mat.set_shader_parameter(&"fade_alpha", 1.0 - t)
	if _light != null:
		_light.light_energy = lerpf(2.2, 0.0, t)
	if _elapsed >= _lifetime:
		queue_free()
