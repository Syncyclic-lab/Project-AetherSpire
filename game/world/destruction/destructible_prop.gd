class_name DestructibleProp
extends StaticBody3D

@export var profile: DestructibleProfile
@export var intact_visual_path: NodePath = ^"IntactVisual"
@export var fracture_origin_path: NodePath = ^"FractureOrigin"
@export var shard_color: Color = Color(0.55, 0.36, 0.22, 1.0)
@export var shard_size: Vector3 = Vector3(0.32, 0.32, 0.32)

var current_hp: float = 40.0
var is_fractured: bool = false
var is_chilled: bool = false
var is_burning: bool = false
var _burn_timer: float = 0.0


func _ready() -> void:
	collision_layer = 16 # Layer 5: DestructibleIntact
	collision_mask = 1 | 2 | 4 | 8
	add_to_group(&"destructible_props")
	if profile != null:
		current_hp = profile.max_hp


func _process(delta: float) -> void:
	if is_fractured or not is_burning:
		return
	_burn_timer -= delta
	if _burn_timer <= 0.0:
		is_burning = false
		return
	apply_spell_impact(global_position, 0.0, SpellData.School.PYRE, 8.0 * delta)


func apply_spell_impact(
	hit_pos: Vector3,
	destruction_force: float,
	school: SpellData.School,
	damage: float
) -> bool:
	if is_fractured:
		return false

	var threshold: float = profile.fracture_threshold if profile != null else 10.0
	var is_burnable: bool = profile.burnable if profile != null else true
	var is_freezeable: bool = profile.freezeable if profile != null else true

	var effective_damage: float = damage
	var effective_force: float = destruction_force

	if school == SpellData.School.FROST and is_freezeable:
		is_chilled = true
	if is_chilled:
		effective_force *= 2.0
		effective_damage *= 1.65

	if school == SpellData.School.PYRE and is_burnable:
		is_burning = true
		_burn_timer = 4.0
		effective_damage *= 1.5

	current_hp -= effective_damage

	# Multi-stage visual crack indicator
	if current_hp > 0.0 and effective_force < threshold:
		_show_cracked_stage()
		return false

	_fracture(hit_pos, maxf(effective_force, threshold))
	return true


func _show_cracked_stage() -> void:
	var visual: Node3D = get_node_or_null(intact_visual_path) as Node3D
	if visual != null:
		visual.scale = Vector3(0.97, 0.97, 0.97)
		visual.rotation_degrees.z = randf_range(-2.5, 2.5)


func _fracture(hit_pos: Vector3, impact_force: float) -> void:
	if is_fractured:
		return
	is_fractured = true
	collision_layer = 0
	collision_mask = 0

	var visual: Node3D = get_node_or_null(intact_visual_path) as Node3D
	if visual != null:
		visual.visible = false

	var origin_node: Node3D = get_node_or_null(fracture_origin_path) as Node3D
	var center: Vector3 = origin_node.global_position if origin_node != null else global_position

	var shard_count: int = profile.shard_count if profile != null else 8
	var lifetime_sec: float = profile.debris_lifetime_sec if profile != null else 6.0
	var impulse_scale: float = profile.radial_impulse_scale if profile != null else 1.0
	var crush_mult: float = profile.crush_damage_multiplier if profile != null else 2.0

	var root_scene: Node = get_tree().current_scene if (is_inside_tree() and get_tree().current_scene != null) else get_parent()
	if root_scene != null:
		_spawn_debris_shards(
			root_scene,
			center,
			hit_pos,
			shard_count,
			impact_force * impulse_scale,
			lifetime_sec,
			crush_mult
		)

	if is_inside_tree():
		var prop_id: StringName = profile.id if profile != null else StringName(name)
		var mat_type: int = int(profile.material_type) if profile != null else 0
		EventBus.prop_fractured.emit(prop_id, center, shard_count, mat_type)

	# Queue intact hull cleanup after emitting event
	queue_free()


func _spawn_debris_shards(
	parent_node: Node,
	center: Vector3,
	hit_pos: Vector3,
	shard_count: int,
	force: float,
	lifetime_sec: float,
	crush_mult: float
) -> void:
	var shader: Shader = load("res://shaders/stylized_pbr.gdshader") as Shader
	for i: int in range(shard_count):
		var shard: RigidBody3D = RigidBody3D.new()
		shard.collision_layer = 32 # Layer 6: DestructibleDebris
		shard.collision_mask = 1 | 4 | 32 # WorldStatic + Enemy + DestructibleDebris (excludes Player & CameraBlock)
		shard.mass = 1.6
		shard.can_sleep = true
		shard.contact_monitor = true
		shard.max_contacts_reported = 2

		var col_shape: CollisionShape3D = CollisionShape3D.new()
		var box_shape: BoxShape3D = BoxShape3D.new()
		box_shape.size = shard_size * randf_range(0.7, 1.25)
		col_shape.shape = box_shape
		shard.add_child(col_shape)

		var mesh_inst: MeshInstance3D = MeshInstance3D.new()
		var box_mesh: BoxMesh = BoxMesh.new()
		box_mesh.size = box_shape.size
		mesh_inst.mesh = box_mesh
		if shader != null:
			var smat: ShaderMaterial = ShaderMaterial.new()
			smat.shader = shader
			smat.set_shader_parameter(&"albedo_color", shard_color)
			smat.set_shader_parameter(&"dissolve_amount", 0.0)
			if is_chilled:
				smat.set_shader_parameter(&"rim_color", Color(0.3, 0.9, 1.0, 1.0))
			mesh_inst.material_override = smat
		shard.add_child(mesh_inst)

		var offset: Vector3 = Vector3(
			randf_range(-0.45, 0.45),
			randf_range(0.1, 0.85),
			randf_range(-0.45, 0.45)
		)
		parent_node.add_child(shard)
		shard.global_position = center + offset

		var blast_dir: Vector3 = ((shard.global_position - hit_pos) + Vector3(0.0, 0.45, 0.0)).normalized()
		if blast_dir.length_squared() < 0.01:
			blast_dir = Vector3.UP
		shard.apply_central_impulse(blast_dir * clampf(force * 0.42, 4.0, 16.0))
		shard.apply_torque_impulse(Vector3(
			randf_range(-3.0, 3.0),
			randf_range(-3.0, 3.0),
			randf_range(-3.0, 3.0)
		))

		shard.body_entered.connect(_on_shard_body_entered.bind(shard, crush_mult))
		if is_inside_tree():
			DebrisPool.register_shard(shard, lifetime_sec)


func _on_shard_body_entered(
	other: Node,
	shard: RigidBody3D,
	crush_mult: float
) -> void:
	var speed: float = shard.linear_velocity.length()
	if speed >= 1.5 and is_inside_tree():
		var now_ms: int = Time.get_ticks_msec()
		var last_ms: int = int(shard.get_meta(&"last_foley_ms", 0))
		if now_ms - last_ms >= 120:
			shard.set_meta(&"last_foley_ms", now_ms)
			var mat_type: int = int(profile.material_type) if profile != null else 0
			EventBus.debris_impact_sound.emit(mat_type, speed, shard.global_position)

	if other is DamageableTarget:
		var target: DamageableTarget = other as DamageableTarget
		if speed >= 2.5:
			var dmg: float = speed * shard.mass * crush_mult
			target.apply_crush_damage(dmg, shard.linear_velocity.normalized())
