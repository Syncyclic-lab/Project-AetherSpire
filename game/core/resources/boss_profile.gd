class_name BossProfile
extends EnemyProfile

@export var phase_thresholds: Array[float] = [0.66, 0.33]
@export var phase_names: Array[String] = ["Awakened", "Fractured", "Cataclysm"]
@export var guaranteed_mythic_item_id: StringName = &""
@export var arena_fracture_radius: float = 11.0
@export var district_id: StringName = &"sunspire_academy"
