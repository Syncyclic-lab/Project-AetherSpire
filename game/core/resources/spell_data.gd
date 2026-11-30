class_name SpellData
extends Resource

enum School { PYRE, FROST, TEMPEST, ASTRAL }
enum DeliveryType { PROJECTILE, BEAM, AOE_NOVA, GROUND_ZONE, SELF_BUFF }

@export var id: StringName = &""
@export var display_name: String = ""
@export var school: School = School.PYRE
@export var delivery: DeliveryType = DeliveryType.PROJECTILE
@export_range(1, 4) var rank: int = 1                  # 1=Apprentice, 2=Adept, 3=Archmage, 4=Mythic
@export var mana_cost: float = 15.0
@export var cast_time_sec: float = 0.45
@export var cooldown_sec: float = 1.5
@export var base_damage: float = 25.0
@export var destruction_force: float = 12.0 # Compared against DestructibleProp.fracture_threshold
@export var applies_status: StringName = &""      # e.g. &"chilled", &"ignited", &"shocked"
@export var combo_triggers: Dictionary = {}      # e.g. { &"chilled": &"shatter_shock" }
@export var sigil_decal_path: String = ""
@export var vfx_scene_path: String = ""
@export_multiline var description: String = ""


func get_scaled_damage(spell_power: float) -> float:
	var rank_mult: float = 1.0 + float(maxi(rank - 1, 0)) * 0.25
	return (base_damage + spell_power * 0.85) * rank_mult


static func get_school_color(target_school: School) -> Color:
	match target_school:
		School.PYRE:
			return Color(1.0, 0.416, 0.102, 1.0)
		School.FROST:
			return Color(0.220, 0.851, 0.961, 1.0)
		School.TEMPEST:
			return Color(0.710, 0.282, 1.0, 1.0)
		School.ASTRAL:
			return Color(0.388, 0.400, 0.945, 1.0)
	return Color.WHITE


static func get_school_name(target_school: School) -> String:
	match target_school:
		School.PYRE:
			return "Pyre"
		School.FROST:
			return "Frost"
		School.TEMPEST:
			return "Tempest"
		School.ASTRAL:
			return "Astral"
	return "Unknown"
