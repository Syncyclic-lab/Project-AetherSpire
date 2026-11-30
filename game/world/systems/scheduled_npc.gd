class_name ScheduledNPC
extends CharacterBody3D

@export var npc_id: StringName = &"academy_scholar"
@export var display_name: String = "Scholar Elara"
@export var dialogue_id: StringName = &"companion_elara"
@export var robe_color: Color = Color(0.28, 0.46, 0.78, 1.0)
@export var move_speed: float = 2.4
@export var dawn_offset: Vector3 = Vector3(-2.0, 0.0, 0.0)
@export var day_offset: Vector3 = Vector3(2.0, 0.0, -2.0)
@export var twilight_offset: Vector3 = Vector3(0.0, 0.0, 0.0)
@export var night_offset: Vector3 = Vector3(-1.5, 0.0, 2.0)

var current_activity: StringName = &"studying"
var _home_origin: Vector3 = Vector3.ZERO
var _target_position: Vector3 = Vector3.ZERO
var _player_in_range: bool = false

@onready var _label: Label3D = get_node_or_null("NameLabel3D") as Label3D
@onready var _robe_mesh: MeshInstance3D = get_node_or_null("RobeMesh") as MeshInstance3D
@onready var _talk_area: Area3D = get_node_or_null("TalkArea") as Area3D


func _ready() -> void:
	collision_layer = 64 # InteractableTrigger
	collision_mask = 1
	_home_origin = global_position
	_target_position = _home_origin
	_apply_robe_color()
	if _talk_area != null:
		_talk_area.body_entered.connect(_on_talk_entered)
		_talk_area.body_exited.connect(_on_talk_exited)
	EventBus.time_of_day_changed.connect(_on_time_of_day_changed)
	_on_time_of_day_changed(
		GameState.world_time_hour,
		DayNightCycle.get_phase_name(GameState.world_time_hour)
	)


func _unhandled_input(event: InputEvent) -> void:
	if _player_in_range and dialogue_id != &"" and event.is_action_pressed(&"interact"):
		EventBus.ui_modal_toggled.emit(StringName("dialogue_request:" + String(dialogue_id)), true)


func _on_talk_entered(body: Node3D) -> void:
	if body.is_in_group(&"player"):
		_player_in_range = true
		_update_label()


func _on_talk_exited(body: Node3D) -> void:
	if body.is_in_group(&"player"):
		_player_in_range = false
		_update_label()


func _physics_process(delta: float) -> void:
	var to_goal: Vector3 = _target_position - global_position
	to_goal.y = 0.0
	if to_goal.length() > 0.25:
		var dir: Vector3 = to_goal.normalized()
		velocity.x = dir.x * move_speed
		velocity.z = dir.z * move_speed
		rotation.y = lerp_angle(rotation.y, atan2(-dir.x, -dir.z), delta * 6.0)
	else:
		velocity.x = 0.0
		velocity.z = 0.0
	if not is_on_floor():
		velocity.y -= 18.0 * delta
	else:
		velocity.y = 0.0
	move_and_slide()


func _on_time_of_day_changed(_hour_24: float, phase_name: StringName) -> void:
	match phase_name:
		&"dawn":
			_target_position = _home_origin + dawn_offset
			current_activity = &"morning_study"
		&"day":
			_target_position = _home_origin + day_offset
			current_activity = &"tending_post"
		&"twilight":
			_target_position = _home_origin + twilight_offset
			current_activity = &"stargazing"
		_:
			_target_position = _home_origin + night_offset
			current_activity = &"lantern_watch"

	if is_inside_tree():
		EventBus.npc_schedule_phase_changed.emit(npc_id, current_activity)
	_update_label()


func _update_label() -> void:
	if _label != null:
		var prompt: String = "\n[F] Talk" if (_player_in_range and dialogue_id != &"") else ""
		_label.text = "%s\n[%s]%s" % [
			display_name,
			String(current_activity).replace("_", " ").capitalize(),
			prompt,
		]


func _apply_robe_color() -> void:
	if _robe_mesh == null:
		return
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_color = robe_color
	mat.roughness = 0.62
	_robe_mesh.material_override = mat
