extends Node3D

const STARTER_ITEM_PATHS: Array[String] = [
	"res://rpg/data/items/apprentice_traveler_hat.tres",
	"res://rpg/data/items/apprentice_sky_robe.tres",
	"res://rpg/data/items/apprentice_oak_staff.tres",
]

@onready var _streamer: DistrictStreamer = $DistrictStreamer


func _ready() -> void:
	for path: String in STARTER_ITEM_PATHS:
		var item: ItemData = load(path) as ItemData
		if item != null:
			GameState.equip_item(item)
	if _streamer != null:
		_streamer.load_district_immediate(GameState.current_district)
