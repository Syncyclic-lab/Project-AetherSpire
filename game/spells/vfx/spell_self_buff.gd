extends Node3D

var _caster: Node3D = null
var _duration: float = 1.2
var _elapsed: float = 0.0

@onready var _halo_mesh: MeshInstance3D = $AuraHalo
@onready var _particles: GPUParticles3D = $AuraParticles
@onready var _light: OmniLight3D = $AuraLight


func launch(
	spell: SpellData,
	caster: Node3D,
	_origin: Vector3,
	_direction: Vector3,
	_aim_target: Vector3,
	spell_power: float,
	_crit_chance: float
) -> void:
	_caster = caster
	if _caster != null:
		global_position = _caster.global_position + Vector3(0.0, 1.0, 0.0)

	var col: Color = SpellData.get_school_color(spell.school)
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_color = col
	mat.emission_enabled = true
	mat.emission = col
	mat.emission_energy_multiplier = 3.0
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color.a = 0.85

	if _halo_mesh != null:
		_halo_mesh.material_override = mat
	if _light != null:
		_light.light_color = col
	if _particles != null:
		_particles.emitting = true

	var buff_duration: float = 10.0 + float(spell.rank - 1) * 2.0
	var sp_bonus: float = spell.base_damage * 0.45
	var shield_amt: float = (spell.base_damage + spell_power * 0.5) * 1.4
	var regen_bonus: float = 2.5 + float(spell.rank) * 0.8
	GameState.apply_self_buff(spell.id, buff_duration, sp_bonus, shield_amt, regen_bonus)
	EventBus.self_buff_applied.emit(caster, spell.id, buff_duration)


func _process(delta: float) -> void:
	_elapsed += delta
	if _caster != null and is_instance_valid(_caster):
		global_position = _caster.global_position + Vector3(0.0, 1.0, 0.0)
	if _halo_mesh != null:
		_halo_mesh.rotate_y(delta * 3.2)
		_halo_mesh.rotate_x(delta * 1.4)

	var t: float = clampf(_elapsed / _duration, 0.0, 1.0)
	if _light != null:
		_light.light_energy = lerpf(2.8, 0.0, t)
	if _elapsed >= _duration:
		queue_free()
