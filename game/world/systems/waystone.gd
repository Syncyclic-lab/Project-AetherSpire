class_name Waystone
extends Node3D

@export var district_id: StringName = &"sunspire_academy"
@export var waystone_name: String = "Sunspire Courtyard Waystone"

var _player_in_range: bool = false

@onready var _trigger: Area3D = $TriggerArea
@onready var _prompt_label: Label3D = $PromptLabel3D
@onready var _crystal: MeshInstance3D = $CrystalMesh


func _ready() -> void:
	if _trigger != null:
		_trigger.collision_layer = 64 # Layer 7: InteractableTrigger
		_trigger.collision_mask = 2   # Layer 2: Player
		_trigger.body_entered.connect(_on_body_entered)
		_trigger.body_exited.connect(_on_body_exited)
	if _prompt_label != null:
		_prompt_label.text = "%s\n[F] Fast Travel" % waystone_name
		_prompt_label.visible = false


func _process(delta: float) -> void:
	if _crystal != null:
		_crystal.rotate_y(delta * 1.1)


func _unhandled_input(event: InputEvent) -> void:
	if _player_in_range and event.is_action_pressed(&"interact"):
		EventBus.ui_modal_toggled.emit(&"waystone_map_request", true)


func _on_body_entered(body: Node3D) -> void:
	if body.is_in_group(&"player"):
		_player_in_range = true
		GameState.discover_waystone(district_id, waystone_name)
		if _prompt_label != null:
			_prompt_label.visible = true


func _on_body_exited(body: Node3D) -> void:
	if body.is_in_group(&"player"):
		_player_in_range = false
		if _prompt_label != null:
			_prompt_label.visible = false
