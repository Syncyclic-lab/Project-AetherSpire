class_name DistrictStreamer
extends Node3D

const DISTRICT_DATA_PATHS: Array[String] = [
	"res://world/data/sunspire_academy.tres",
	"res://world/data/bramble_market.tres",
	"res://world/data/clockwork_canal.tres",
	"res://world/data/frostglass_terrace.tres",
	"res://world/data/cinder_foundry.tres",
	"res://world/data/shattered_observatory.tres",
]

var district_catalog: Array[DistrictData] = []
var _by_id: Dictionary = {} # StringName -> DistrictData
var active_district_id: StringName = &""
var active_district_node: Node3D = null
var _pending_async_id: StringName = &""
var _pending_async_path: String = ""


func _ready() -> void:
	_load_district_catalog()
	EventBus.fast_travel_requested.connect(_on_fast_travel_requested)


func _process(_delta: float) -> void:
	if _pending_async_path == "":
		return
	var status: ResourceLoader.ThreadLoadStatus = ResourceLoader.load_threaded_get_status(_pending_async_path)
	if status == ResourceLoader.THREAD_LOAD_LOADED:
		var packed: PackedScene = ResourceLoader.load_threaded_get(_pending_async_path) as PackedScene
		var target_id: StringName = _pending_async_id
		_pending_async_id = &""
		_pending_async_path = ""
		if packed != null:
			_mount_district_scene(target_id, packed)
	elif status == ResourceLoader.THREAD_LOAD_FAILED or status == ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
		push_warning("DistrictStreamer: async load failed for " + _pending_async_path)
		_pending_async_id = &""
		_pending_async_path = ""


func get_all_districts() -> Array[DistrictData]:
	if district_catalog.is_empty():
		_load_district_catalog()
	return district_catalog.duplicate()


func get_district_data(district_id: StringName) -> DistrictData:
	if district_catalog.is_empty():
		_load_district_catalog()
	return _by_id.get(district_id, null) as DistrictData


func request_district_async(district_id: StringName) -> bool:
	var data: DistrictData = get_district_data(district_id)
	if data == null or data.scene_path == "":
		return false
	if active_district_id == district_id and active_district_node != null:
		return true
	_pending_async_id = district_id
	_pending_async_path = data.scene_path
	EventBus.district_stream_state_changed.emit(district_id, &"loading")
	var err: Error = ResourceLoader.load_threaded_request(data.scene_path)
	if err != OK:
		_pending_async_id = &""
		_pending_async_path = ""
		return load_district_immediate(district_id) != null
	return true


func load_district_immediate(district_id: StringName) -> Node3D:
	var data: DistrictData = get_district_data(district_id)
	if data == null or data.scene_path == "":
		return null
	var packed: PackedScene = load(data.scene_path) as PackedScene
	if packed == null:
		return null
	return _mount_district_scene(district_id, packed)


func _mount_district_scene(district_id: StringName, packed: PackedScene) -> Node3D:
	if active_district_node != null and is_instance_valid(active_district_node):
		var old_id: StringName = active_district_id
		active_district_node.queue_free()
		active_district_node = null
		if old_id != &"":
			EventBus.district_stream_state_changed.emit(old_id, &"unloaded")

	var instance: Node3D = packed.instantiate() as Node3D
	if instance == null:
		return null
	add_child(instance)
	active_district_node = instance
	active_district_id = district_id
	DistrictAmbianceDecorator.decorate_district(instance, district_id)

	var data: DistrictData = get_district_data(district_id)
	GameState.current_district = district_id
	if data != null:
		GameState.discover_waystone(district_id, data.display_name)
		EventBus.combat_intensity_changed.emit(data.music_intensity)
		_reposition_player(data.waystone_position)

	EventBus.district_stream_state_changed.emit(district_id, &"loaded")
	EventBus.district_entered.emit(district_id)
	return instance


func _reposition_player(spawn_pos: Vector3) -> void:
	if not is_inside_tree():
		return
	var player: Node3D = get_tree().get_first_node_in_group(&"player") as Node3D
	if player != null:
		player.global_position = spawn_pos


func _on_fast_travel_requested(district_id: StringName) -> void:
	load_district_immediate(district_id)


func _load_district_catalog() -> void:
	district_catalog.clear()
	_by_id.clear()
	for path: String in DISTRICT_DATA_PATHS:
		var data: DistrictData = load(path) as DistrictData
		if data != null and data.id != &"":
			district_catalog.append(data)
			_by_id[data.id] = data
