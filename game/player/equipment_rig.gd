class_name EquipmentRig
extends Node3D

const CAST_GLOW_DURATION: float = 0.28
const CAST_GLOW_PEAK_ENERGY: float = 2.6

@export var hat_slot_path: NodePath = ^"VisualPivot/HatSlot"
@export var robe_slot_path: NodePath = ^"VisualPivot/RobeSlot"
@export var staff_slot_path: NodePath = ^"VisualPivot/StaffSlot"
@export var boots_slot_path: NodePath = ^"VisualPivot/BootsSlot"
@export var mantle_slot_path: NodePath = ^"VisualPivot/MantleSlot"
@export var staff_tip_path: NodePath = ^"VisualPivot/StaffSlot/StaffTip"

var animator: StorybookAnimator = null
var _model_root: Node3D = null
var _skeleton: Skeleton3D = null
var _weapon_bone_idx: int = -1
var _cast_glow_light: OmniLight3D = null
var _cast_glow_timer: float = 0.0

var _hat_mat: StandardMaterial3D
var _robe_mat: StandardMaterial3D
var _staff_mat: StandardMaterial3D
var _boots_mat: StandardMaterial3D
var _mantle_mat: StandardMaterial3D
var _crystal_mat: StandardMaterial3D


func _ready() -> void:
	_setup_legacy_materials()
	_setup_cast_glow_light()
	animator = StorybookAnimator.new()
	animator.name = "StorybookAnimator"
	add_child(animator)
	EventBus.equipment_changed.connect(_on_equipment_changed)
	EventBus.appearance_changed.connect(_on_appearance_changed)
	rebuild_character_model()
	refresh_all_slots()


func _process(delta: float) -> void:
	if _cast_glow_light == null or _cast_glow_timer <= 0.0:
		return
	_cast_glow_timer = maxf(_cast_glow_timer - delta, 0.0)
	var frac: float = _cast_glow_timer / CAST_GLOW_DURATION
	if _cast_glow_light.is_inside_tree():
		_cast_glow_light.global_position = _get_live_weapon_tip_world()
	_cast_glow_light.light_energy = CAST_GLOW_PEAK_ENERGY * frac * frac
	if _cast_glow_timer <= 0.0:
		_cast_glow_light.visible = false


func trigger_cast_glow(school_color: Color) -> void:
	if _cast_glow_light == null:
		return
	_cast_glow_light.light_color = school_color
	_cast_glow_light.light_energy = CAST_GLOW_PEAK_ENERGY
	_cast_glow_light.visible = true
	if _cast_glow_light.is_inside_tree():
		_cast_glow_light.global_position = _get_live_weapon_tip_world()
	_cast_glow_timer = CAST_GLOW_DURATION


func get_staff_tip_position() -> Vector3:
	var pivot: Node3D = get_node_or_null("VisualPivot") as Node3D
	if pivot != null:
		if GameState.selected_lineage == &"battlewitch":
			return pivot.to_global(Vector3(0.38, 1.36, -0.96))
		return pivot.to_global(Vector3(0.45, 1.55, -0.55))
	var tip: Marker3D = get_node_or_null(staff_tip_path) as Marker3D
	if tip != null:
		return tip.global_position
	return global_position + Vector3(0.45, 1.45, -0.5)


func _get_live_weapon_tip_world() -> Vector3:
	if _skeleton != null and is_instance_valid(_skeleton) and _skeleton.is_inside_tree() and _weapon_bone_idx >= 0:
		var bone_xform: Transform3D = _skeleton.global_transform * _skeleton.get_bone_global_pose(_weapon_bone_idx)
		var tip_dist: float = 1.15 if GameState.selected_lineage == &"battlewitch" else 0.55
		return bone_xform.origin + bone_xform.basis.y.normalized() * tip_dist
	return get_staff_tip_position()


func _setup_cast_glow_light() -> void:
	_cast_glow_light = OmniLight3D.new()
	_cast_glow_light.name = "CastFocusLight"
	_cast_glow_light.omni_range = 3.2
	_cast_glow_light.omni_attenuation = 1.6
	_cast_glow_light.light_energy = 0.0
	_cast_glow_light.shadow_enabled = false
	_cast_glow_light.visible = false
	add_child(_cast_glow_light)


func rebuild_character_model() -> void:
	var pivot: Node3D = get_node_or_null("VisualPivot") as Node3D
	if pivot == null:
		return

	# Hide legacy primitive meshes while keeping node paths intact for WizardIKRig/tests
	for path: NodePath in [hat_slot_path, robe_slot_path, staff_slot_path, boots_slot_path, mantle_slot_path]:
		var legacy: Node3D = get_node_or_null(path) as Node3D
		if legacy != null:
			legacy.visible = false

	_skeleton = null
	_weapon_bone_idx = -1
	if _model_root != null and is_instance_valid(_model_root):
		_model_root.queue_free()
		_model_root = null

	var glb_path: String = StorybookStyleLibrary.get_lineage_model_path(GameState.selected_lineage)
	var packed: PackedScene = load(glb_path) as PackedScene
	if packed == null:
		return

	var inst: Node3D = packed.instantiate() as Node3D
	if inst == null:
		return
	inst.name = "CharacterModelRoot"
	pivot.add_child(inst)
	_model_root = inst
	_skeleton = _model_root.find_child("Skeleton3D", true, false) as Skeleton3D
	_weapon_bone_idx = _skeleton.find_bone(&"Weapon.R") if _skeleton != null else -1

	StorybookStyleLibrary.apply_inked_style(_model_root, true, _compute_combined_tint())
	if animator != null:
		animator.bind_model(_model_root)


func refresh_all_slots() -> void:
	for slot_val: int in [
		ItemData.Slot.HAT,
		ItemData.Slot.ROBE,
		ItemData.Slot.STAFF,
		ItemData.Slot.BOOTS,
		ItemData.Slot.MANTLE,
	]:
		var item: ItemData = GameState.equipped_items.get(slot_val, null) as ItemData
		if item != null:
			_apply_slot_item(slot_val, item)


func _on_appearance_changed(_lineage_id: StringName, _dye_index: int) -> void:
	rebuild_character_model()


func _on_equipment_changed(slot: int, item: ItemData) -> void:
	_apply_slot_item(slot, item)
	if _model_root != null and is_instance_valid(_model_root):
		StorybookStyleLibrary.apply_inked_style(_model_root, true, _compute_combined_tint())


func _compute_combined_tint() -> Color:
	var base_tint: Color = StorybookStyleLibrary.get_dye_tint(GameState.dye_palette_index)
	var robe_item: ItemData = GameState.equipped_items.get(ItemData.Slot.ROBE, null) as ItemData
	if robe_item != null and GameState.dye_palette_index == 0:
		return base_tint.lerp(robe_item.primary_color.lightened(0.35), 0.22)
	return base_tint


func _apply_slot_item(slot: int, item: ItemData) -> void:
	if item == null:
		return
	match slot:
		ItemData.Slot.HAT:
			if _hat_mat != null:
				_hat_mat.albedo_color = item.primary_color
		ItemData.Slot.ROBE:
			if _robe_mat != null:
				_robe_mat.albedo_color = item.primary_color
		ItemData.Slot.STAFF:
			if _staff_mat != null:
				_staff_mat.albedo_color = item.primary_color
			if _crystal_mat != null:
				_crystal_mat.albedo_color = item.accent_color
				_crystal_mat.emission = item.accent_color
		ItemData.Slot.BOOTS:
			if _boots_mat != null:
				_boots_mat.albedo_color = item.primary_color
		ItemData.Slot.MANTLE:
			if _mantle_mat != null:
				_mantle_mat.albedo_color = item.primary_color


func _setup_legacy_materials() -> void:
	_hat_mat = _assign_slot_material(hat_slot_path, Color(0.45, 0.20, 0.62))
	_robe_mat = _assign_slot_material(robe_slot_path, Color(0.42, 0.16, 0.56))
	_staff_mat = _assign_slot_material(staff_slot_path, Color(0.36, 0.22, 0.14))
	_boots_mat = _assign_slot_material(boots_slot_path, Color(0.28, 0.14, 0.36))
	_mantle_mat = _assign_slot_material(mantle_slot_path, Color(0.18, 0.62, 0.85))
	var orb: MeshInstance3D = get_node_or_null("VisualPivot/StaffSlot/StaffOrb") as MeshInstance3D
	if orb != null:
		_crystal_mat = StandardMaterial3D.new()
		_crystal_mat.albedo_color = Color(0.85, 0.48, 1.0)
		_crystal_mat.emission_enabled = true
		_crystal_mat.emission = Color(0.85, 0.48, 1.0)
		orb.material_override = _crystal_mat


func _assign_slot_material(slot_path: NodePath, albedo: Color) -> StandardMaterial3D:
	var node: MeshInstance3D = get_node_or_null(slot_path) as MeshInstance3D
	if node == null:
		return null
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_color = albedo
	node.material_override = mat
	return mat
