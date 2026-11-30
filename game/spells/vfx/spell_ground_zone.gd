extends Node3D

@export var zone_radius: float = 4.2
@export var duration_sec: float = 4.5
@export var tick_interval: float = 0.75

var _spell: SpellData = null
var _spell_power: float = 12.0
var _crit_chance: float = 0.08
var _elapsed: float = 0.0
var _tick_timer: float = 0.0
var _mat: ShaderMaterial = null

@onready var _zone_mesh: MeshInstance3D = $ZoneSigil


func launch(
	spell: SpellData,
	_caster: Node3D,
	_origin: Vector3,
	_direction: Vector3,
	aim_target: Vector3,
	spell_power: float,
	crit_chance: float
) -> void:
	_spell = spell
	_spell_power = spell_power
	_crit_chance = crit_chance
	global_position = Vector3(aim_target.x, maxf(aim_target.y, 0.05), aim_target.z)

	var col: Color = SpellData.get_school_color(spell.school)
	var shader: Shader = load("res://shaders/spell_sigil.gdshader") as Shader
	if shader != null and _zone_mesh != null:
		_mat = ShaderMaterial.new()
		_mat.shader = shader
		_mat.set_shader_parameter(&"school_color", col)
		_mat.set_shader_parameter(&"hdr_boost", 2.5)
		_mat.set_shader_parameter(&"spin_speed", -1.1)
		_zone_mesh.material_override = _mat
	_apply_pulse()


func _process(delta: float) -> void:
	_elapsed += delta
	_tick_timer += delta
	if _tick_timer >= tick_interval:
		_tick_timer = 0.0
		_apply_pulse()

	if _mat != null:
		var fade: float = 1.0 - clampf((_elapsed - (duration_sec - 0.8)) / 0.8, 0.0, 1.0)
		_mat.set_shader_parameter(&"fade_alpha", fade)

	if _elapsed >= duration_sec:
		queue_free()


func _apply_pulse() -> void:
	if _spell == null:
		return
	for node: Node in get_tree().get_nodes_in_group(&"damageable_targets"):
		var target: DamageableTarget = node as DamageableTarget
		if target != null and not target.is_defeated:
			if target.global_position.distance_to(global_position) <= zone_radius:
				var pull_dir: Vector3 = (global_position - target.global_position).normalized()
				target.apply_spell_hit(_spell, _spell_power * 0.45, _crit_chance, pull_dir)

	for node: Node in get_tree().get_nodes_in_group(&"destructible_props"):
		var prop: DestructibleProp = node as DestructibleProp
		if prop != null and not prop.is_fractured:
			if prop.global_position.distance_to(global_position) <= zone_radius:
				prop.apply_spell_impact(
					global_position,
					_spell.destruction_force * 0.5,
					_spell.school,
					_spell.get_scaled_damage(_spell_power) * 0.35
				)

	for node: Node in get_tree().get_nodes_in_group(&"environmental_hazards"):
		var hazard: EnvironmentalHazard = node as EnvironmentalHazard
		if hazard != null and hazard.global_position.distance_to(global_position) <= zone_radius:
			hazard.apply_spell_impact(
				global_position,
				_spell.destruction_force * 0.5,
				_spell.school,
				_spell.get_scaled_damage(_spell_power) * 0.35
			)
