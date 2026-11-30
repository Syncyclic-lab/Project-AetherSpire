extends Area3D

@export var speed: float = 34.0
@export var max_lifetime: float = 2.4

var _spell: SpellData = null
var _caster: Node3D = null
var _direction: Vector3 = Vector3.FORWARD
var _spell_power: float = 12.0
var _crit_chance: float = 0.08
var _elapsed: float = 0.0
var _impacted: bool = false

@onready var _core_mesh: MeshInstance3D = $CoreMesh
@onready var _particles: GPUParticles3D = $TrailParticles
@onready var _light: OmniLight3D = $FlashLight


func _ready() -> void:
	collision_layer = 8 # Layer 4: SpellHitbox
	collision_mask = 1 | 4 | 16 # WorldStatic + Enemy + DestructibleIntact
	body_entered.connect(_on_body_entered)


func launch(
	spell: SpellData,
	caster: Node3D,
	origin: Vector3,
	direction: Vector3,
	_aim_target: Vector3,
	spell_power: float,
	crit_chance: float
) -> void:
	_spell = spell
	_caster = caster
	_direction = direction.normalized()
	_spell_power = spell_power
	_crit_chance = crit_chance
	global_position = origin
	look_at(origin + _direction, Vector3.UP)

	var col: Color = SpellData.get_school_color(spell.school)
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_color = col
	mat.emission_enabled = true
	mat.emission = col
	mat.emission_energy_multiplier = 3.0
	if _core_mesh != null:
		_core_mesh.material_override = mat
	if _light != null:
		_light.light_color = col
	if _particles != null:
		var pmat: ParticleProcessMaterial = _particles.process_material as ParticleProcessMaterial
		if pmat != null:
			pmat.color = col
		_particles.emitting = true


func _physics_process(delta: float) -> void:
	if _impacted:
		return
	_elapsed += delta
	global_position += _direction * speed * delta
	if _elapsed >= max_lifetime:
		queue_free()


func _on_body_entered(body: Node3D) -> void:
	if _impacted or body == _caster or _spell == null:
		return
	_impacted = true

	if body is DamageableTarget:
		var target: DamageableTarget = body as DamageableTarget
		target.apply_spell_hit(_spell, _spell_power, _crit_chance, _direction)
	elif body is DestructibleProp:
		var prop: DestructibleProp = body as DestructibleProp
		prop.apply_spell_impact(
			global_position,
			_spell.destruction_force,
			_spell.school,
			_spell.get_scaled_damage(_spell_power)
		)
	elif body is EnvironmentalHazard:
		var hazard: EnvironmentalHazard = body as EnvironmentalHazard
		hazard.apply_spell_impact(
			global_position,
			_spell.destruction_force,
			_spell.school,
			_spell.get_scaled_damage(_spell_power)
		)

	# Small splash check for nearby destructibles on heavy projectiles
	if _spell.destruction_force >= 12.0:
		_apply_radial_prop_splash(global_position, 2.2)

	queue_free()


func _apply_radial_prop_splash(center: Vector3, radius: float) -> void:
	for node: Node in get_tree().get_nodes_in_group(&"destructible_props"):
		var prop: DestructibleProp = node as DestructibleProp
		if prop != null and not prop.is_fractured:
			if prop.global_position.distance_to(center) <= radius:
				prop.apply_spell_impact(
					center,
					_spell.destruction_force * 0.85,
					_spell.school,
					_spell.get_scaled_damage(_spell_power) * 0.65
				)
