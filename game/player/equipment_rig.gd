class_name EquipmentRig
extends Node3D

@export var hat_slot_path: NodePath = ^"VisualPivot/HatSlot"
@export var robe_slot_path: NodePath = ^"VisualPivot/RobeSlot"
@export var staff_slot_path: NodePath = ^"VisualPivot/StaffSlot"
@export var boots_slot_path: NodePath = ^"VisualPivot/BootsSlot"
@export var mantle_slot_path: NodePath = ^"VisualPivot/MantleSlot"
@export var staff_tip_path: NodePath = ^"VisualPivot/StaffSlot/StaffTip"

var _hat_mat: StandardMaterial3D
var _robe_mat: StandardMaterial3D
var _staff_mat: StandardMaterial3D
var _boots_mat: StandardMaterial3D
var _mantle_mat: StandardMaterial3D
var _crystal_mat: StandardMaterial3D


func _ready() -> void:
	_setup_materials()
	EventBus.equipment_changed.connect(_on_equipment_changed)
	refresh_all_slots()


func get_staff_tip_position() -> Vector3:
	var tip: Marker3D = get_node_or_null(staff_tip_path) as Marker3D
	if tip != null:
		return tip.global_position
	return global_position + Vector3(0.45, 1.35, -0.5)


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


func _on_equipment_changed(slot: int, item: ItemData) -> void:
	_apply_slot_item(slot, item)


func _apply_slot_item(slot: int, item: ItemData) -> void:
	if item == null:
		return
	match slot:
		ItemData.Slot.HAT:
			if _hat_mat != null:
				_hat_mat.albedo_color = item.primary_color
				_hat_mat.emission = item.accent_color * (0.25 if item.rarity >= ItemData.Rarity.RARE else 0.05)
		ItemData.Slot.ROBE:
			if _robe_mat != null:
				_robe_mat.albedo_color = item.primary_color
				_robe_mat.emission = item.accent_color * (0.18 if item.rarity >= ItemData.Rarity.EPIC else 0.02)
		ItemData.Slot.STAFF:
			if _staff_mat != null:
				_staff_mat.albedo_color = item.primary_color
			if _crystal_mat != null:
				_crystal_mat.albedo_color = item.accent_color
				_crystal_mat.emission = item.accent_color
				_crystal_mat.emission_energy_multiplier = 1.6 + float(item.rarity) * 0.45
		ItemData.Slot.BOOTS:
			if _boots_mat != null:
				_boots_mat.albedo_color = item.primary_color
		ItemData.Slot.MANTLE:
			if _mantle_mat != null:
				_mantle_mat.albedo_color = item.primary_color
				_mantle_mat.emission = item.accent_color * 0.3


func _setup_materials() -> void:
	_hat_mat = _assign_slot_material(hat_slot_path, Color(0.45, 0.20, 0.62), Color(0.95, 0.78, 0.25), 0.1)
	_robe_mat = _assign_slot_material(robe_slot_path, Color(0.42, 0.16, 0.56), Color(0.18, 0.66, 0.88), 0.05)
	_staff_mat = _assign_slot_material(staff_slot_path, Color(0.36, 0.22, 0.14), Color(0.95, 0.78, 0.25), 0.08)
	_boots_mat = _assign_slot_material(boots_slot_path, Color(0.28, 0.14, 0.36), Color(0.85, 0.65, 0.22), 0.0)
	_mantle_mat = _assign_slot_material(mantle_slot_path, Color(0.18, 0.62, 0.85), Color(0.95, 0.78, 0.25), 0.15)

	var orb: MeshInstance3D = get_node_or_null("VisualPivot/StaffSlot/StaffOrb") as MeshInstance3D
	if orb != null:
		_crystal_mat = StandardMaterial3D.new()
		_crystal_mat.albedo_color = Color(0.85, 0.48, 1.0)
		_crystal_mat.emission_enabled = true
		_crystal_mat.emission = Color(0.85, 0.48, 1.0)
		_crystal_mat.emission_energy_multiplier = 2.2
		_crystal_mat.roughness = 0.2
		orb.material_override = _crystal_mat


func _assign_slot_material(
	slot_path: NodePath,
	albedo: Color,
	emission_col: Color,
	emission_strength: float
) -> StandardMaterial3D:
	var slot_node: Node3D = get_node_or_null(slot_path) as Node3D
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_color = albedo
	mat.roughness = 0.55
	mat.metallic = 0.12
	mat.emission_enabled = true
	mat.emission = emission_col
	mat.emission_energy_multiplier = emission_strength
	if slot_node != null:
		for child: Node in slot_node.get_children():
			if child is MeshInstance3D and child.name != "StaffOrb":
				(child as MeshInstance3D).material_override = mat
	return mat
