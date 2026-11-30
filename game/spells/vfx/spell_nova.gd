extends Node3D

@export var blast_radius: float = 6.5

var _duration: float = 0.55
var _elapsed: float = 0.0

@onready var _ring_mesh: MeshInstance3D = $NovaRing
@onready var _light: OmniLight3D = $NovaLight
@onready var _particles: GPUParticles3D = $BurstParticles


func launch(
	spell: SpellData,
	caster: Node3D,
	origin: Vector3,
	_direction: Vector3,
	_aim_target: Vector3,
	spell_power: float,
	crit_chance: float
) -> void:
	var center: Vector3 = caster.global_position + Vector3(0.0, 0.5, 0.0)
	if origin.distance_to(center) > 0.1:
		global_position = center
	else:
		global_position = origin

	var col: Color = SpellData.get_school_color(spell.school)
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_color = col
	mat.emission_enabled = true
	mat.emission = col
	mat.emission_energy_multiplier = 3.2
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	if _ring_mesh != null:
		_ring_mesh.material_override = mat
	if _light != null:
		_light.light_color = col
	if _particles != null:
		_particles.emitting = true

	var hit_any: bool = false
	for node: Node in get_tree().get_nodes_in_group(&"damageable_targets"):
		var target: DamageableTarget = node as DamageableTarget
		if target != null and not target.is_defeated:
			var dist: float = target.global_position.distance_to(global_position)
			if dist <= blast_radius:
				var push: Vector3 = (target.global_position - global_position).normalized()
				target.apply_spell_hit(spell, spell_power, crit_chance, push)
				hit_any = true

	for node: Node in get_tree().get_nodes_in_group(&"destructible_props"):
		var prop: DestructibleProp = node as DestructibleProp
		if prop != null and not prop.is_fractured:
			var dist: float = prop.global_position.distance_to(global_position)
			if dist <= blast_radius:
				prop.apply_spell_impact(
					global_position,
					spell.destruction_force,
					spell.school,
					spell.get_scaled_damage(spell_power)
				)
				hit_any = true

	for node: Node in get_tree().get_nodes_in_group(&"environmental_hazards"):
		var hazard: EnvironmentalHazard = node as EnvironmentalHazard
		if hazard != null and hazard.global_position.distance_to(global_position) <= blast_radius:
			if hazard.apply_spell_impact(
				global_position,
				spell.destruction_force,
				spell.school,
				spell.get_scaled_damage(spell_power)
			):
				hit_any = true

	if hit_any and caster.has_node("SpellCaster"):
		var sc: SpellCaster = caster.get_node("SpellCaster") as SpellCaster
		if sc != null:
			sc.trigger_hitstop(0.04, 0.25)


func _process(delta: float) -> void:
	_elapsed += delta
	var t: float = clampf(_elapsed / _duration, 0.0, 1.0)
	if _ring_mesh != null:
		var s: float = lerpf(0.5, blast_radius * 0.9, t)
		_ring_mesh.scale = Vector3(s, 1.0, s)
		var mat: StandardMaterial3D = _ring_mesh.material_override as StandardMaterial3D
		if mat != null:
			mat.albedo_color.a = 1.0 - t
	if _light != null:
		_light.light_energy = lerpf(3.4, 0.0, t)
	if _elapsed >= _duration:
		queue_free()
