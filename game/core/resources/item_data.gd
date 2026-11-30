class_name ItemData
extends Resource

enum Slot { HAT, ROBE, STAFF, BOOTS, MANTLE }
enum Rarity { COMMON, UNCOMMON, RARE, EPIC, MYTHIC }

@export var id: StringName = &""
@export var display_name: String = ""
@export var slot: Slot = Slot.ROBE
@export var rarity: Rarity = Rarity.COMMON
@export_range(1, 40) var level_req: int = 1
@export var spell_power: float = 0.0
@export var max_health_bonus: float = 0.0
@export var max_mana_bonus: float = 0.0
@export var mana_regen_bonus: float = 0.0
@export_range(0.0, 1.0) var crit_chance: float = 0.0
@export var gold_value: int = 10
@export var visual_scene_path: String = ""
@export var primary_color: Color = Color(0.27, 0.51, 0.78, 1.0)
@export var accent_color: Color = Color(0.88, 0.71, 0.28, 1.0)
@export_multiline var description: String = ""


static func get_rarity_color(target_rarity: Rarity) -> Color:
	match target_rarity:
		Rarity.COMMON:
			return Color(0.76, 0.78, 0.82, 1.0)
		Rarity.UNCOMMON:
			return Color(0.28, 0.84, 0.46, 1.0)
		Rarity.RARE:
			return Color(0.24, 0.62, 1.0, 1.0)
		Rarity.EPIC:
			return Color(0.72, 0.34, 0.98, 1.0)
		Rarity.MYTHIC:
			return Color(1.0, 0.68, 0.16, 1.0)
	return Color.WHITE
