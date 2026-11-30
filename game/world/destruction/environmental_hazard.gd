class_name EnvironmentalHazard
extends StaticBody3D

enum HazardKind { BURNABLE_BARRICADE, FREEZEABLE_WATER }

@export var hazard_id: StringName = &"env_hazard"
@export var kind: HazardKind = HazardKind.BURNABLE_BARRICADE
@export var freeze_duration_sec: float = 12.0

var is_cleared: bool = false
var is_frozen: bool = false
var _freeze_timer: float = 0.0

@onready var _visual: MeshInstance3D = get_node_or_null("HazardMesh") as MeshInstance3D
@onready var _collider: CollisionShape3D = get_node_or_null("CollisionShape3D") as CollisionShape3D


func _ready() -> void:
	add_to_group(&"environmental_hazards")
	if kind == HazardKind.BURNABLE_BARRICADE:
		collision_layer = 16 # DestructibleIntact
		collision_mask = 1 | 2 | 4 | 8
	else:
		# Liquid water is targetable by spells (Layer 5) but not solid to Player yet
		collision_layer = 16
		collision_mask = 8


func _process(delta: float) -> void:
	if kind == HazardKind.FREEZEABLE_WATER and is_frozen:
		_freeze_timer -= delta
		if _freeze_timer <= 0.0:
			_thaw_water()


func apply_spell_impact(
	_hit_pos: Vector3,
	_force: float,
	school: SpellData.School,
	_damage: float
) -> bool:
	if kind == HazardKind.BURNABLE_BARRICADE:
		if is_cleared or school != SpellData.School.PYRE:
			return false
		is_cleared = true
		collision_layer = 0
		collision_mask = 0
		if _collider != null:
			_collider.disabled = true
		if _visual != null:
			_visual.visible = false
		if is_inside_tree():
			EventBus.environmental_reaction_triggered.emit(hazard_id, &"incinerated", global_position)
		return true

	# FREEZEABLE_WATER
	if school == SpellData.School.FROST:
		is_frozen = true
		_freeze_timer = freeze_duration_sec
		collision_layer = 1 | 16 | 128 # WorldStatic + Spell-targetable + CameraBlock
		collision_mask = 1 | 2 | 4 | 8
		_set_surface_color(Color(0.58, 0.92, 1.0, 1.0), Color(0.32, 0.86, 1.0, 1.0), 1.4)
		if is_inside_tree():
			EventBus.environmental_reaction_triggered.emit(hazard_id, &"frozen_bridge", global_position)
		return true
	elif school == SpellData.School.PYRE and is_frozen:
		_thaw_water()
		return true

	return false


func _thaw_water() -> void:
	if not is_frozen:
		return
	is_frozen = false
	_freeze_timer = 0.0
	collision_layer = 16
	collision_mask = 8
	_set_surface_color(Color(0.14, 0.42, 0.72, 1.0), Color(0.1, 0.3, 0.55, 1.0), 0.35)
	if is_inside_tree():
		EventBus.environmental_reaction_triggered.emit(hazard_id, &"thawed", global_position)


func _set_surface_color(albedo: Color, emission_col: Color, emission_str: float) -> void:
	if _visual == null:
		return
	var smat: ShaderMaterial = _visual.material_override as ShaderMaterial
	if smat != null:
		smat.set_shader_parameter(&"albedo_color", albedo)
		smat.set_shader_parameter(&"emission_color", emission_col)
		smat.set_shader_parameter(&"emission_strength", emission_str)
		return
	var std: StandardMaterial3D = StandardMaterial3D.new()
	std.albedo_color = albedo
	std.emission_enabled = true
	std.emission = emission_col
	std.emission_energy_multiplier = emission_str
	_visual.material_override = std
