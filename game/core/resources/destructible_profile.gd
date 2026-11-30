class_name DestructibleProfile
extends Resource

enum MaterialType { WOOD, MASONRY, ARCANE_CRYSTAL }

@export var id: StringName = &""
@export var material_type: MaterialType = MaterialType.WOOD
@export var max_hp: float = 40.0
@export var fracture_threshold: float = 10.0
@export var crush_damage_multiplier: float = 2.0
@export var burnable: bool = true
@export var freezeable: bool = true
@export var intact_mesh_path: String = ""
@export var fractured_scene_path: String = ""
@export_range(2, 32) var shard_count: int = 8
@export var debris_lifetime_sec: float = 6.0
@export var radial_impulse_scale: float = 1.0
