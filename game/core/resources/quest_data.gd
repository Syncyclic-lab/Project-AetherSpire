class_name QuestData
extends Resource

enum Act { ACT_1, ACT_2, ACT_3, SIDE, COMPANION }

@export var id: StringName = &""
@export var title: String = ""
@export var act: Act = Act.ACT_1
@export var district_id: StringName = &"sunspire_academy"
@export var prerequisite_flags: Array[StringName] = []
@export var objective_ids: Array[StringName] = []
@export var completion_flag: StringName = &""
@export var reward_xp: int = 100
@export var reward_gold: int = 25
@export var reward_item_ids: Array[StringName] = []
@export_multiline var summary: String = ""
