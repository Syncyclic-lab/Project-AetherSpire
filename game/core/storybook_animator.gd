class_name StorybookAnimator
extends Node

var _model_root: Node3D = null
var _base_root_pos: Vector3 = Vector3.ZERO
var _base_root_rot: Vector3 = Vector3.ZERO
var _base_root_scale: Vector3 = Vector3.ONE

var _parts_leg_l: Array[Node3D] = []
var _parts_leg_r: Array[Node3D] = []
var _parts_arm_l: Array[Node3D] = []
var _parts_arm_r: Array[Node3D] = []
var _parts_weapon: Array[Node3D] = []
var _parts_head: Array[Node3D] = []
var _parts_cloak: Array[Node3D] = []
var _parts_gears: Array[Node3D] = []
var _rest_rot: Dictionary = {} # Node3D -> Vector3

var _time: float = 0.0
var _stride_phase: float = 0.0
var _speed: float = 0.0
var _is_sprinting: bool = false
var _is_grounded: bool = true
var _is_dashing: bool = false
var _is_telegraphing: bool = false
var _is_defeated: bool = false
var _cast_timer: float = 0.0
var _hit_timer: float = 0.0
var _npc_activity: StringName = &""


func bind_model(model_root: Node3D) -> void:
	_model_root = model_root
	_parts_leg_l.clear()
	_parts_leg_r.clear()
	_parts_arm_l.clear()
	_parts_arm_r.clear()
	_parts_weapon.clear()
	_parts_head.clear()
	_parts_cloak.clear()
	_parts_gears.clear()
	_rest_rot.clear()

	if _model_root == null:
		return
	_base_root_pos = _model_root.position
	_base_root_rot = _model_root.rotation
	_base_root_scale = _model_root.scale
	_index_parts(_model_root)


func set_locomotion(horizontal_speed: float, is_sprinting: bool, is_grounded: bool, is_dashing: bool) -> void:
	_speed = horizontal_speed
	_is_sprinting = is_sprinting
	_is_grounded = is_grounded
	_is_dashing = is_dashing


func trigger_cast_or_attack() -> void:
	_cast_timer = 0.36


func trigger_hit_react() -> void:
	_hit_timer = 0.24


func set_telegraphing(active: bool) -> void:
	_is_telegraphing = active


func set_defeated(defeated: bool) -> void:
	_is_defeated = defeated


func set_npc_activity(activity: StringName) -> void:
	_npc_activity = activity


func get_bound_part_count() -> int:
	return _rest_rot.size()


func is_defeated() -> bool:
	return _is_defeated


func _process(delta: float) -> void:
	if _model_root == null or not is_instance_valid(_model_root):
		return

	_time += delta
	if _cast_timer > 0.0:
		_cast_timer = maxf(_cast_timer - delta, 0.0)
	if _hit_timer > 0.0:
		_hit_timer = maxf(_hit_timer - delta, 0.0)

	# Spin any 3D clockwork gears continuously!
	for g: Node3D in _parts_gears:
		if is_instance_valid(g):
			g.rotate_z(delta * 2.4)

	if _is_defeated:
		_model_root.rotation.x = lerpf(_model_root.rotation.x, -1.38, delta * 7.0)
		_model_root.position.y = lerpf(_model_root.position.y, _base_root_pos.y - 0.35, delta * 7.0)
		return

	var move_blend: float = clampf(_speed / 5.5, 0.0, 1.35)
	var freq: float = 11.5 if _is_sprinting else 8.2
	if move_blend > 0.05 and _is_grounded:
		_stride_phase += delta * freq * clampf(move_blend, 0.5, 1.4)

	# Root breathing, stride bounce, dash lean, telegraph squat & hit recoil
	var breath: float = sin(_time * 2.4) * 0.022
	var bounce: float = absf(sin(_stride_phase)) * 0.095 * minf(move_blend, 1.0) if _is_grounded else 0.0
	var target_y: float = _base_root_pos.y + breath + bounce
	var target_pitch: float = _base_root_rot.x
	var target_roll: float = sin(_stride_phase) * 0.045 * minf(move_blend, 1.0)
	var target_scale: Vector3 = _base_root_scale

	if _is_dashing:
		target_pitch -= 0.34
		target_scale = _base_root_scale * Vector3(0.92, 0.96, 1.12)
	elif not _is_grounded:
		target_pitch -= 0.12
		target_scale = _base_root_scale * Vector3(0.94, 1.08, 0.94)
	elif _is_telegraphing:
		var pulse: float = 0.5 + 0.5 * sin(_time * 16.0)
		target_y -= 0.14
		target_pitch += 0.16
		target_scale = _base_root_scale * Vector3(1.08 + pulse * 0.05, 0.88 - pulse * 0.04, 1.08 + pulse * 0.05)
	elif move_blend > 0.1:
		target_pitch -= (0.14 if _is_sprinting else 0.07) * minf(move_blend, 1.0)

	if _cast_timer > 0.0:
		var cast_t: float = 1.0 - (_cast_timer / 0.36)
		var swing_arc: float = sin(cast_t * PI)
		target_pitch -= swing_arc * 0.18
		_apply_group_rot(_parts_weapon, Vector3(-swing_arc * 0.65, swing_arc * 0.28, 0.0))
		_apply_group_rot(_parts_arm_r, Vector3(-swing_arc * 0.58, 0.0, 0.0))
	else:
		var arm_swing: float = sin(_stride_phase) * 0.38 * minf(move_blend, 1.0)
		_apply_group_rot(_parts_arm_r, Vector3(-arm_swing, 0.0, 0.0))
		_apply_group_rot(_parts_weapon, Vector3(-arm_swing * 0.35 + sin(_time * 2.0) * 0.04, 0.0, 0.0))

	if _hit_timer > 0.0:
		var h_arc: float = sin((_hit_timer / 0.24) * PI)
		target_pitch += h_arc * 0.28

	# Counter-swinging legs, left arm, head/hat bob & scarf/cloak billow
	var leg_swing: float = sin(_stride_phase) * 0.42 * minf(move_blend, 1.0)
	_apply_group_rot(_parts_leg_l, Vector3(leg_swing, 0.0, 0.0))
	_apply_group_rot(_parts_leg_r, Vector3(-leg_swing, 0.0, 0.0))
	_apply_group_rot(_parts_arm_l, Vector3(leg_swing * 0.78, 0.0, 0.0))

	var head_nod: float = sin(_time * 1.8) * 0.045
	if _npc_activity == &"stargazing":
		head_nod -= 0.18
	_apply_group_rot(_parts_head, Vector3(head_nod + bounce * 0.6, sin(_time * 1.1) * 0.05, target_roll * 0.8))
	_apply_group_rot(_parts_cloak, Vector3(0.08 * move_blend + sin(_time * 3.2) * 0.05, 0.0, sin(_stride_phase) * 0.08 * move_blend))

	_model_root.position.y = lerpf(_model_root.position.y, target_y, delta * 14.0)
	_model_root.rotation.x = lerpf(_model_root.rotation.x, target_pitch, delta * 14.0)
	_model_root.rotation.z = lerpf(_model_root.rotation.z, target_roll, delta * 12.0)
	_model_root.scale = _model_root.scale.lerp(target_scale, delta * 12.0)


func _apply_group_rot(group: Array[Node3D], offset: Vector3) -> void:
	for part: Node3D in group:
		if is_instance_valid(part) and _rest_rot.has(part):
			var base_r: Vector3 = _rest_rot[part] as Vector3
			part.rotation = base_r + offset


func _index_parts(node: Node) -> void:
	if node is Node3D and node != _model_root:
		var n3d: Node3D = node as Node3D
		var lower: String = n3d.name.to_lower()
		var matched: bool = false
		if lower.contains("gear") or lower.contains("astro"):
			_parts_gears.append(n3d)
			matched = true
		elif lower.contains("staff") or lower.contains("glaive") or lower.contains("broom") or lower.contains("hammer") or lower.contains("maul") or lower.contains("sceptre") or lower.contains("lantern") or lower.contains("halberd"):
			_parts_weapon.append(n3d)
			matched = true
		elif (lower.contains("leg") or lower.contains("boot") or lower.contains("greave") or lower.contains("thigh") or lower.contains("knee")) and lower.ends_with("_l"):
			_parts_leg_l.append(n3d)
			matched = true
		elif (lower.contains("leg") or lower.contains("boot") or lower.contains("greave") or lower.contains("thigh") or lower.contains("knee")) and lower.ends_with("_r"):
			_parts_leg_r.append(n3d)
			matched = true
		elif (lower.contains("arm") or lower.contains("sleeve") or lower.contains("glove") or lower.contains("hand") or lower.contains("bandage")) and (lower.ends_with("_l") or lower.contains("_l_")):
			_parts_arm_l.append(n3d)
			matched = true
		elif (lower.contains("arm") or lower.contains("sleeve") or lower.contains("glove") or lower.contains("hand") or lower.contains("bandage")) and (lower.ends_with("_r") or lower.contains("_r_")):
			_parts_arm_r.append(n3d)
			matched = true
		elif lower.contains("hat") or lower.contains("cap") or lower.contains("head") or lower.contains("hood") or lower.contains("mask") or lower.contains("antler"):
			_parts_head.append(n3d)
			matched = true
		elif lower.contains("scarf") or lower.contains("cape") or lower.contains("cloak") or lower.contains("tail"):
			_parts_cloak.append(n3d)
			matched = true

		if matched:
			_rest_rot[n3d] = n3d.rotation

	for child: Node in node.get_children():
		_index_parts(child)
