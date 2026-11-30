class_name WizardIKRig
extends Skeleton3D

var right_arm_ik: TwoBoneIK3D = null
var left_foot_ik: TwoBoneIK3D = null
var right_foot_ik: TwoBoneIK3D = null
var head_look_at: LookAtModifier3D = null

var _staff_target: Marker3D = null
var _left_foot_target: Marker3D = null
var _right_foot_target: Marker3D = null
var _head_target: Marker3D = null
var _recoil_offset: float = 0.0
var _staff_hand_idx: int = -1


func _ready() -> void:
	_build_wizard_skeleton()
	_setup_ik_modifiers()


func _physics_process(delta: float) -> void:
	if _recoil_offset > 0.0:
		_recoil_offset = maxf(_recoil_offset - delta * 3.8, 0.0)
	_update_foot_ground_ik()


func set_aim_world_target(world_pos: Vector3, is_aiming: bool) -> void:
	if _head_target != null:
		_head_target.global_position = world_pos
	if _staff_target == null:
		return

	var base_local: Vector3 = Vector3(0.48, 1.15, -0.52) if is_aiming else Vector3(0.46, 1.02, -0.35)
	var to_aim: Vector3 = (to_local(world_pos) - base_local).normalized()
	var aim_pull: Vector3 = to_aim * (0.28 if is_aiming else 0.12)
	var recoil_vec: Vector3 = Vector3(0.0, _recoil_offset * 0.18, _recoil_offset * 0.24)
	_staff_target.position = base_local + aim_pull + recoil_vec


func trigger_cast_recoil() -> void:
	_recoil_offset = 1.0


func get_staff_hand_global_transform() -> Transform3D:
	if _staff_hand_idx >= 0:
		return global_transform * get_bone_global_pose(_staff_hand_idx)
	return global_transform


func _build_wizard_skeleton() -> void:
	if get_bone_count() > 0:
		_staff_hand_idx = find_bone("StaffHandR")
		return

	var root_idx: int = _add_bone_with_rest("Root", -1, Vector3.ZERO)
	var hips_idx: int = _add_bone_with_rest("Hips", root_idx, Vector3(0.0, 0.85, 0.0))
	var spine_idx: int = _add_bone_with_rest("Spine", hips_idx, Vector3(0.0, 0.42, 0.0))
	_add_bone_with_rest("Head", spine_idx, Vector3(0.0, 0.34, 0.0))

	var upper_arm_r: int = _add_bone_with_rest("UpperArmR", spine_idx, Vector3(0.28, 0.14, 0.0))
	var lower_arm_r: int = _add_bone_with_rest("LowerArmR", upper_arm_r, Vector3(0.18, -0.22, -0.14))
	_staff_hand_idx = _add_bone_with_rest("StaffHandR", lower_arm_r, Vector3(0.06, -0.10, -0.22))

	var upper_leg_l: int = _add_bone_with_rest("UpperLegL", hips_idx, Vector3(-0.15, -0.10, 0.0))
	var lower_leg_l: int = _add_bone_with_rest("LowerLegL", upper_leg_l, Vector3(0.0, -0.38, 0.0))
	_add_bone_with_rest("FootL", lower_leg_l, Vector3(0.0, -0.35, -0.04))

	var upper_leg_r: int = _add_bone_with_rest("UpperLegR", hips_idx, Vector3(0.15, -0.10, 0.0))
	var lower_leg_r: int = _add_bone_with_rest("LowerLegR", upper_leg_r, Vector3(0.0, -0.38, 0.0))
	_add_bone_with_rest("FootR", lower_leg_r, Vector3(0.0, -0.35, -0.04))

	reset_bone_poses()


func _add_bone_with_rest(b_name: String, parent_idx: int, offset: Vector3) -> int:
	var idx: int = add_bone(b_name)
	if parent_idx >= 0:
		set_bone_parent(idx, parent_idx)
	set_bone_rest(idx, Transform3D(Basis.IDENTITY, offset))
	return idx


func _setup_ik_modifiers() -> void:
	_staff_target = _ensure_marker("StaffIKTarget", Vector3(0.46, 1.02, -0.35))
	_left_foot_target = _ensure_marker("LeftFootIKTarget", Vector3(-0.15, 0.05, -0.04))
	_right_foot_target = _ensure_marker("RightFootIKTarget", Vector3(0.15, 0.05, -0.04))
	_head_target = _ensure_marker("HeadAimTarget", Vector3(0.0, 1.65, -6.0))

	right_arm_ik = TwoBoneIK3D.new()
	right_arm_ik.name = "RightArmIK"
	right_arm_ik.setting_count = 1
	right_arm_ik.set_root_bone_name(0, "UpperArmR")
	right_arm_ik.set_middle_bone_name(0, "LowerArmR")
	right_arm_ik.set_end_bone_name(0, "StaffHandR")
	add_child(right_arm_ik)
	right_arm_ik.set_target_node(0, right_arm_ik.get_path_to(_staff_target))

	left_foot_ik = TwoBoneIK3D.new()
	left_foot_ik.name = "LeftFootIK"
	left_foot_ik.setting_count = 1
	left_foot_ik.set_root_bone_name(0, "UpperLegL")
	left_foot_ik.set_middle_bone_name(0, "LowerLegL")
	left_foot_ik.set_end_bone_name(0, "FootL")
	add_child(left_foot_ik)
	left_foot_ik.set_target_node(0, left_foot_ik.get_path_to(_left_foot_target))

	right_foot_ik = TwoBoneIK3D.new()
	right_foot_ik.name = "RightFootIK"
	right_foot_ik.setting_count = 1
	right_foot_ik.set_root_bone_name(0, "UpperLegR")
	right_foot_ik.set_middle_bone_name(0, "LowerLegR")
	right_foot_ik.set_end_bone_name(0, "FootR")
	add_child(right_foot_ik)
	right_foot_ik.set_target_node(0, right_foot_ik.get_path_to(_right_foot_target))

	head_look_at = LookAtModifier3D.new()
	head_look_at.name = "HeadLookAt"
	head_look_at.bone_name = "Head"
	head_look_at.duration = 0.15
	head_look_at.use_angle_limitation = true
	head_look_at.primary_limit_angle = deg_to_rad(55.0)
	add_child(head_look_at)
	head_look_at.target_node = head_look_at.get_path_to(_head_target)


func _ensure_marker(m_name: String, local_pos: Vector3) -> Marker3D:
	var existing: Marker3D = get_node_or_null(m_name) as Marker3D
	if existing != null:
		return existing
	var m: Marker3D = Marker3D.new()
	m.name = m_name
	m.position = local_pos
	add_child(m)
	return m


func _update_foot_ground_ik() -> void:
	if not is_inside_tree():
		return
	var space: PhysicsDirectSpaceState3D = get_world_3d().direct_space_state
	if space == null:
		return
	_snap_foot_marker(space, _left_foot_target, Vector3(-0.15, 0.55, -0.04))
	_snap_foot_marker(space, _right_foot_target, Vector3(0.15, 0.55, -0.04))


func _snap_foot_marker(
	space: PhysicsDirectSpaceState3D,
	marker: Marker3D,
	local_origin: Vector3
) -> void:
	if marker == null:
		return
	var from_world: Vector3 = to_global(local_origin)
	var to_world: Vector3 = from_world + Vector3(0.0, -0.85, 0.0)
	var query: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(from_world, to_world, 1)
	var hit: Dictionary = space.intersect_ray(query)
	if not hit.is_empty():
		var hit_pos: Vector3 = hit["position"] as Vector3
		marker.global_position = hit_pos + Vector3(0.0, 0.05, 0.0)
	else:
		marker.position = Vector3(local_origin.x, 0.05, local_origin.z)
