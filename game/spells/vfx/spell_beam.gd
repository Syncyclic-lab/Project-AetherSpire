extends Node3D

var _duration: float = 0.28
var _elapsed: float = 0.0

@onready var _beam_mesh: MeshInstance3D = $BeamMesh
@onready var _light: OmniLight3D = $BeamLight


func launch(
	spell: SpellData,
	caster: Node3D,
	origin: Vector3,
	direction: Vector3,
	aim_target: Vector3,
	spell_power: float,
	crit_chance: float
) -> void:
	var max_range: float = 30.0
	var dir: Vector3 = direction.normalized()
	var end_point: Vector3 = origin + dir * max_range

	var space: PhysicsDirectSpaceState3D = caster.get_world_3d().direct_space_state
	var query: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(
		origin,
		end_point,
		1 | 4 | 16
	)
	query.exclude = [caster.get_rid()]
	var hit: Dictionary = space.intersect_ray(query)
	if not hit.is_empty():
		end_point = hit["position"] as Vector3
		var collider: Variant = hit.get("collider", null)
		if collider is DamageableTarget:
			(collider as DamageableTarget).apply_spell_hit(spell, spell_power, crit_chance, dir)
		elif collider is DestructibleProp:
			(collider as DestructibleProp).apply_spell_impact(
				end_point,
				spell.destruction_force,
				spell.school,
				spell.get_scaled_damage(spell_power)
			)
		elif collider is EnvironmentalHazard:
			(collider as EnvironmentalHazard).apply_spell_impact(
				end_point,
				spell.destruction_force,
				spell.school,
				spell.get_scaled_damage(spell_power)
			)
	elif aim_target.distance_to(origin) < max_range:
		end_point = aim_target

	var length: float = maxf(origin.distance_to(end_point), 0.5)
	global_position = (origin + end_point) * 0.5
	look_at(end_point, Vector3.UP)

	var col: Color = SpellData.get_school_color(spell.school)
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_color = col
	mat.emission_enabled = true
	mat.emission = col
	mat.emission_energy_multiplier = 3.2
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color.a = 0.88

	if _beam_mesh != null:
		_beam_mesh.scale = Vector3(1.0, length, 1.0)
		_beam_mesh.material_override = mat
	if _light != null:
		_light.light_color = col


func _process(delta: float) -> void:
	_elapsed += delta
	var t: float = clampf(_elapsed / _duration, 0.0, 1.0)
	if _beam_mesh != null:
		_beam_mesh.scale.x = lerpf(1.0, 0.1, t)
		_beam_mesh.scale.z = lerpf(1.0, 0.1, t)
	if _light != null:
		_light.light_energy = lerpf(3.0, 0.0, t)
	if _elapsed >= _duration:
		queue_free()
