extends Node3D

const STARTER_ITEM_PATHS: Array[String] = [
	"res://rpg/data/items/apprentice_traveler_hat.tres",
	"res://rpg/data/items/apprentice_sky_robe.tres",
	"res://rpg/data/items/apprentice_oak_staff.tres",
]


func _ready() -> void:
	GameState.current_district = &"sunspire_academy"
	DistrictAmbianceDecorator.decorate_district(self, &"sunspire_academy")
	EventBus.district_entered.emit(&"sunspire_academy")
	for path: String in STARTER_ITEM_PATHS:
		var item: ItemData = load(path) as ItemData
		if item != null:
			GameState.equip_item(item)
