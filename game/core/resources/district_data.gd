class_name DistrictData
extends Resource

@export var id: StringName = &""
@export var display_name: String = ""
@export var scene_path: String = ""
@export var world_offset: Vector3 = Vector3.ZERO
@export var waystone_position: Vector3 = Vector3(0.0, 0.2, 4.0)
@export_range(1, 40) var recommended_level: int = 1
@export var sky_top_color: Color = Color(0.18, 0.16, 0.42, 1.0)
@export var sky_horizon_color: Color = Color(0.76, 0.56, 0.72, 1.0)
@export var music_intensity: StringName = &"exploration"
@export_multiline var summary: String = ""
