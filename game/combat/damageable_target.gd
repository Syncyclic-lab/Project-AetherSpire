class_name DamageableTarget
extends CharacterBody3D

@export var display_name: String = "Arcane Construct"
@export var max_hp: float = 180.0
@export var respawn_delay_sec: float = 5.0
@export var xp_reward: int = 35
@export var lock_on_height_offset: float = 1.25

var current_hp: float = 180.0
var is_defeated: bool = false
var _knockback_velocity: Vector3 = Vector3.ZERO
var _respawn_timer: float = 0.0
var _flash_timer: float = 0.0
var _target_animator: StorybookAnimator = null

@onready var status_component: StatusComponent = _ensure_status_component()
@onready var _mesh_root: Node3D = get_node_or_null("VisualRoot") as Node3D
@onready var _hp_label: Label3D = get_node_or_null("StatusLabel3D") as Label3D


func _ready() -> void:
	current_hp = max_hp
	collision_layer = 4 # Layer 3: Enemy
	collision_mask = 1 | 2 | 4 | 16 | 32
	add_to_group(&"damageable_targets")
	_mount_default_storybook_construct()
	_update_label()


func _mount_default_storybook_construct() -> void:
	# Subclasses (EnemyActor/BossActor) mount their own tailored storybook models
	if get_script() != preload("res://combat/damageable_target.gd"):
		return
	if _mesh_root == null:
		return
	for child: Node in _mesh_root.get_children():
		if child is Node3D and child.name != "StorybookConstructModel":
			(child as Node3D).visible = false
	var glb_path: String = "res://assets/characters/enemy_cinder_sentinel_v4.glb"
	if display_name.to_lower().contains("bramble") or display_name.to_lower().contains("briar"):
		glb_path = "res://assets/characters/enemy_briar_stalker_v4.glb"
	var packed: PackedScene = load(glb_path) as PackedScene
	if packed == null:
		return
	var model: Node3D = packed.instantiate() as Node3D
	if model == null:
		return
	model.name = "StorybookConstructModel"
	_mesh_root.add_child(model)
	StorybookStyleLibrary.apply_inked_style(model, true, Color.WHITE)
	_target_animator = StorybookAnimator.new()
	_target_animator.name = "TargetStorybookAnimator"
	add_child(_target_animator)
	_target_animator.bind_model(model)


func _physics_process(delta: float) -> void:
	if is_defeated:
		_respawn_timer -= delta
		if _respawn_timer <= 0.0 and respawn_delay_sec > 0.0:
			_respawn()
		return

	if not is_on_floor():
		velocity.y -= 18.0 * delta
	else:
		velocity.y = 0.0

	_knockback_velocity = _knockback_velocity.lerp(Vector3.ZERO, minf(delta * 8.0, 1.0))
	velocity.x = _knockback_velocity.x
	velocity.z = _knockback_velocity.z
	move_and_slide()

	if _flash_timer > 0.0:
		_flash_timer -= delta
		if _flash_timer <= 0.0 and _mesh_root != null:
			_mesh_root.scale = Vector3.ONE


func apply_spell_hit(
	spell: SpellData,
	spell_power: float,
	crit_chance: float,
	hit_dir: Vector3
) -> float:
	if is_defeated or spell == null:
		return 0.0

	var is_crit: bool = randf() < crit_chance
	var raw_damage: float = spell.get_scaled_damage(spell_power)
	if is_crit:
		raw_damage *= 1.5

	var combo_info: Dictionary = status_component.process_spell_hit(self, spell)
	var combo_bonus: float = float(combo_info.get("bonus_damage", 0.0))
	var total_damage: float = raw_damage + combo_bonus

	_apply_damage(total_damage, spell.school, is_crit, hit_dir * 6.0)
	return total_damage


func apply_crush_damage(amount: float, impulse_dir: Vector3) -> void:
	if is_defeated or amount <= 0.0:
		return
	_apply_damage(amount, SpellData.School.ASTRAL, true, impulse_dir * 4.5)


func get_lock_on_position() -> Vector3:
	return global_position + Vector3(0.0, lock_on_height_offset, 0.0)


func _apply_damage(
	amount: float,
	school: SpellData.School,
	is_crit: bool,
	knockback: Vector3
) -> void:
	current_hp = maxf(current_hp - amount, 0.0)
	_knockback_velocity += Vector3(knockback.x, 0.0, knockback.z)
	_flash_timer = 0.12
	if _mesh_root != null:
		_mesh_root.scale = Vector3(1.08, 0.92, 1.08)
	if _target_animator != null:
		_target_animator.trigger_hit_react()

	if is_inside_tree():
		EventBus.entity_damaged.emit(self, amount, school, is_crit)

	if current_hp <= 0.0:
		_on_defeated()
	else:
		_update_label()


func _on_defeated() -> void:
	is_defeated = true
	_respawn_timer = respawn_delay_sec
	status_component.clear_statuses()
	if _target_animator != null:
		_target_animator.set_defeated(true)
	if is_inside_tree():
		GameState.add_xp(xp_reward)
	if _mesh_root != null:
		_mesh_root.visible = false
	collision_layer = 0
	_update_label()


func _respawn() -> void:
	is_defeated = false
	current_hp = max_hp
	_knockback_velocity = Vector3.ZERO
	collision_layer = 4
	if _target_animator != null:
		_target_animator.set_defeated(false)
	if _mesh_root != null:
		_mesh_root.visible = true
		_mesh_root.scale = Vector3.ONE
	_update_label()


func _update_label() -> void:
	if _hp_label == null:
		return
	if is_defeated:
		_hp_label.text = "%s\n[REFORMING]" % display_name
		return
	var statuses: Array[StringName] = status_component.get_active_statuses()
	var status_str: String = ""
	if not statuses.is_empty():
		var tags: PackedStringArray = PackedStringArray()
		for s: StringName in statuses:
			tags.append(String(s).to_upper())
		status_str = "\n[" + ", ".join(tags) + "]"
	_hp_label.text = "%s\n%d / %d HP%s" % [
		display_name,
		int(round(current_hp)),
		int(round(max_hp)),
		status_str,
	]


func _ensure_status_component() -> StatusComponent:
	var existing: StatusComponent = get_node_or_null("StatusComponent") as StatusComponent
	if existing != null:
		return existing
	var created: StatusComponent = StatusComponent.new()
	created.name = "StatusComponent"
	add_child(created)
	return created
