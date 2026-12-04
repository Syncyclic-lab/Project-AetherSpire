class_name WizardController
extends CharacterBody3D

@export var walk_speed: float = 6.2
@export var sprint_speed: float = 9.4
@export var jump_velocity: float = 7.4
@export var gravity: float = 20.0
@export var dash_speed: float = 19.0
@export var dash_duration: float = 0.20
@export var dash_cooldown: float = 1.1
@export var mouse_sensitivity: float = 0.0028
@export var lock_on_max_range: float = 28.0

var _yaw: float = 0.0
var _pitch: float = -0.22
var _is_aiming: bool = false
var _dash_timer: float = 0.0
var _dash_cd_timer: float = 0.0
var _dash_dir: Vector3 = Vector3.ZERO
var _locked_target: DamageableTarget = null
var _ui_modal_open: bool = false
var _last_safe_pos: Vector3 = Vector3(0.0, 0.5, 4.0)
var _cast_fov_punch: float = 0.0

@onready var _camera_pivot: Node3D = $CameraPivot
@onready var _spring_arm: SpringArm3D = $CameraPivot/SpringArm3D
@onready var _camera: Camera3D = $CameraPivot/SpringArm3D/Camera3D
@onready var _visual_pivot: Node3D = $EquipmentRig/VisualPivot
@onready var _equipment_rig: EquipmentRig = $EquipmentRig
@onready var _spell_caster: SpellCaster = $SpellCaster
@onready var _ik_rig: WizardIKRig = get_node_or_null("EquipmentRig/VisualPivot/WizardIKRig") as WizardIKRig


func _ready() -> void:
	collision_layer = 2 # Layer 2: Player
	collision_mask = 1 | 4 | 16 | 64 # WorldStatic + Enemy + DestructibleIntact + InteractableTrigger
	add_to_group(&"player")
	EventBus.ui_modal_toggled.connect(_on_ui_modal_toggled)
	EventBus.settings_changed.connect(_on_settings_changed)
	_on_settings_changed()
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _on_settings_changed() -> void:
	mouse_sensitivity = SettingsManager.mouse_sensitivity


func _on_ui_modal_toggled(_modal_name: StringName, is_open: bool) -> void:
	_ui_modal_open = is_open


func _unhandled_input(event: InputEvent) -> void:
	if _ui_modal_open or get_tree().paused:
		return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var mm: InputEventMouseMotion = event as InputEventMouseMotion
		var y_sign: float = 1.0 if SettingsManager.invert_y else -1.0
		_yaw -= mm.relative.x * mouse_sensitivity
		_pitch = clampf(_pitch + mm.relative.y * mouse_sensitivity * y_sign, -1.15, 0.72)

	if event.is_action_pressed(&"spell_slot_1"):
		_spell_caster.select_slot(0)
	elif event.is_action_pressed(&"spell_slot_2"):
		_spell_caster.select_slot(1)
	elif event.is_action_pressed(&"spell_slot_3"):
		_spell_caster.select_slot(2)
	elif event.is_action_pressed(&"spell_slot_4"):
		_spell_caster.select_slot(3)
	elif event.is_action_pressed(&"lock_on"):
		_toggle_lock_on()
	elif event.is_action_pressed(&"cast_primary"):
		_cast(false)
	elif event.is_action_pressed(&"cast_secondary"):
		_cast(true)


func _physics_process(delta: float) -> void:
	GameState.restore_mana(GameState.get_mana_regen() * delta)

	_is_aiming = Input.is_action_pressed(&"aim")
	_update_camera_rig(delta)

	if _dash_cd_timer > 0.0:
		_dash_cd_timer = maxf(_dash_cd_timer - delta, 0.0)

	if Input.is_action_just_pressed(&"dash") and _dash_cd_timer <= 0.0 and _dash_timer <= 0.0:
		_start_dash()

	if _dash_timer > 0.0:
		_dash_timer -= delta
		velocity = _dash_dir * dash_speed
		move_and_slide()
		if _equipment_rig != null and _equipment_rig.animator != null:
			_equipment_rig.animator.set_locomotion(dash_speed, true, is_on_floor(), true)
		if _ik_rig != null:
			_ik_rig.set_aim_world_target(_resolve_aim_point(), _is_aiming)
		return

	if not is_on_floor():
		velocity.y -= gravity * delta
		_try_ledge_mantle()
	elif Input.is_action_just_pressed(&"jump"):
		velocity.y = jump_velocity

	var input_vec: Vector2 = Input.get_vector(&"move_left", &"move_right", &"move_forward", &"move_back")
	var cam_basis: Basis = Basis(Vector3.UP, _yaw)
	var move_dir: Vector3 = (cam_basis * Vector3(input_vec.x, 0.0, input_vec.y)).normalized()
	var target_speed: float = sprint_speed if Input.is_action_pressed(&"sprint") else walk_speed

	if move_dir.length_squared() > 0.001:
		velocity.x = move_dir.x * target_speed
		velocity.z = move_dir.z * target_speed
		if not _is_aiming and _locked_target == null:
			var target_angle: float = atan2(-move_dir.x, -move_dir.z)
			_visual_pivot.rotation.y = lerp_angle(_visual_pivot.rotation.y, target_angle, delta * 12.0)
	else:
		velocity.x = move_toward(velocity.x, 0.0, target_speed * delta * 8.0)
		velocity.z = move_toward(velocity.z, 0.0, target_speed * delta * 8.0)

	if _is_aiming or _locked_target != null:
		var look_yaw: float = _yaw
		if _locked_target != null and not _locked_target.is_defeated:
			var to_target: Vector3 = _locked_target.global_position - global_position
			look_yaw = atan2(-to_target.x, -to_target.z)
		_visual_pivot.rotation.y = lerp_angle(_visual_pivot.rotation.y, look_yaw, delta * 16.0)

	move_and_slide()
	if is_on_floor() and global_position.y > -2.0:
		_last_safe_pos = global_position
	elif global_position.y < -10.0:
		recover_from_void_fall()

	if _equipment_rig != null and _equipment_rig.animator != null:
		var flat_spd: float = Vector2(velocity.x, velocity.z).length()
		_equipment_rig.animator.set_locomotion(
			flat_spd,
			Input.is_action_pressed(&"sprint"),
			is_on_floor(),
			false
		)
	if _ik_rig != null:
		_ik_rig.set_aim_world_target(_resolve_aim_point(), _is_aiming)


func recover_from_void_fall() -> void:
	global_position = _last_safe_pos + Vector3(0.0, 0.5, 0.0)
	velocity = Vector3.ZERO


func _start_dash() -> void:
	var input_vec: Vector2 = Input.get_vector(&"move_left", &"move_right", &"move_forward", &"move_back")
	var cam_basis: Basis = Basis(Vector3.UP, _yaw)
	var dir: Vector3 = (cam_basis * Vector3(input_vec.x, 0.0, input_vec.y)).normalized()
	if dir.length_squared() < 0.01:
		dir = -_visual_pivot.global_transform.basis.z.normalized()
	_dash_dir = dir
	_dash_timer = dash_duration
	_dash_cd_timer = dash_cooldown


func _try_ledge_mantle() -> void:
	if velocity.y > 0.5:
		return
	var space: PhysicsDirectSpaceState3D = get_world_3d().direct_space_state
	var forward: Vector3 = -_visual_pivot.global_transform.basis.z.normalized()
	var chest_pos: Vector3 = global_position + Vector3(0.0, 1.0, 0.0)
	var head_pos: Vector3 = global_position + Vector3(0.0, 2.0, 0.0)

	var chest_query: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(
		chest_pos,
		chest_pos + forward * 0.85,
		1
	)
	var head_query: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(
		head_pos,
		head_pos + forward * 0.95,
		1
	)
	var chest_hit: Dictionary = space.intersect_ray(chest_query)
	var head_hit: Dictionary = space.intersect_ray(head_query)
	if not chest_hit.is_empty() and head_hit.is_empty():
		velocity.y = 6.5


func _update_camera_rig(delta: float) -> void:
	if _locked_target != null:
		if not is_instance_valid(_locked_target) or _locked_target.is_defeated:
			_locked_target = null
			EventBus.target_lock_changed.emit(null)
		elif global_position.distance_to(_locked_target.global_position) > lock_on_max_range:
			_locked_target = null
			EventBus.target_lock_changed.emit(null)
		else:
			var dir: Vector3 = (_locked_target.get_lock_on_position() - _camera_pivot.global_position).normalized()
			var desired_yaw: float = atan2(-dir.x, -dir.z)
			_yaw = lerp_angle(_yaw, desired_yaw, delta * 7.5)

	# Gamepad / Steam Deck right-stick camera look
	var joy_rx: float = Input.get_joy_axis(0, JOY_AXIS_RIGHT_X)
	var joy_ry: float = Input.get_joy_axis(0, JOY_AXIS_RIGHT_Y)
	if absf(joy_rx) > 0.18:
		_yaw -= joy_rx * 2.4 * delta
	if absf(joy_ry) > 0.18:
		var y_sign: float = 1.0 if SettingsManager.invert_y else -1.0
		_pitch = clampf(_pitch + joy_ry * 1.9 * delta * y_sign, -1.15, 0.72)

	_camera_pivot.rotation = Vector3(_pitch, _yaw, 0.0)
	var base_fov: float = SettingsManager.fov
	if _cast_fov_punch > 0.0:
		_cast_fov_punch = maxf(_cast_fov_punch - delta * 18.0, 0.0)
	var target_fov: float = (maxf(base_fov - 14.0, 46.0) if _is_aiming else base_fov) + _cast_fov_punch
	var target_arm: float = 3.2 if _is_aiming else 4.6
	var target_offset: Vector3 = Vector3(0.85, 1.65, 0.0) if _is_aiming else Vector3(0.55, 1.55, 0.0)
	_camera.fov = lerpf(_camera.fov, target_fov, delta * 10.0)
	_spring_arm.spring_length = lerpf(_spring_arm.spring_length, target_arm, delta * 10.0)
	_camera_pivot.position = _camera_pivot.position.lerp(target_offset, delta * 10.0)


func _toggle_lock_on() -> void:
	if _locked_target != null:
		_locked_target = null
		EventBus.target_lock_changed.emit(null)
		return

	var best_target: DamageableTarget = null
	var best_dist: float = lock_on_max_range
	for node: Node in get_tree().get_nodes_in_group(&"damageable_targets"):
		var target: DamageableTarget = node as DamageableTarget
		if target == null or target.is_defeated:
			continue
		var dist: float = global_position.distance_to(target.global_position)
		if dist < best_dist:
			best_dist = dist
			best_target = target

	_locked_target = best_target
	EventBus.target_lock_changed.emit(_locked_target)


func _cast(use_secondary: bool) -> void:
	var origin: Vector3 = _equipment_rig.get_staff_tip_position()
	var aim_point: Vector3 = _resolve_aim_point()
	var active_spell: SpellData = _spell_caster.get_active_spell()
	if _spell_caster.try_cast_active(self, origin, aim_point, use_secondary):
		var school: SpellData.School = active_spell.school if active_spell != null else SpellData.School.PYRE
		if _equipment_rig != null:
			if _equipment_rig.animator != null:
				_equipment_rig.animator.trigger_spell_cast(school)
			_equipment_rig.trigger_cast_glow(SpellData.get_school_color(school))
		_cast_fov_punch = 4.5
		if _ik_rig != null:
			_ik_rig.trigger_cast_recoil()


func _resolve_aim_point() -> Vector3:
	if _locked_target != null and not _locked_target.is_defeated:
		return _locked_target.get_lock_on_position()
	var ray_origin: Vector3 = _camera.global_position
	var ray_dir: Vector3 = -_camera.global_transform.basis.z.normalized()
	var ray_end: Vector3 = ray_origin + ray_dir * 60.0
	var space: PhysicsDirectSpaceState3D = get_world_3d().direct_space_state
	var query: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(
		ray_origin,
		ray_end,
		1 | 4 | 16
	)
	query.exclude = [get_rid()]
	var hit: Dictionary = space.intersect_ray(query)
	if not hit.is_empty():
		return hit["position"] as Vector3
	return ray_end
