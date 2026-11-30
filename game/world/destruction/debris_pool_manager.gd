extends Node

const MAX_ACTIVE_DEBRIS: int = 160
const DISSOLVE_DURATION_SEC: float = 0.6

var _active_shards: Array[Dictionary] = []


func _process(delta: float) -> void:
	if _active_shards.is_empty():
		return

	var remaining: Array[Dictionary] = []
	for entry: Dictionary in _active_shards:
		var body: RigidBody3D = entry.get("body", null) as RigidBody3D
		if body == null or not is_instance_valid(body):
			continue

		var age: float = float(entry["age"]) + delta
		entry["age"] = age
		var lifetime: float = float(entry["lifetime"])
		var dissolving: bool = bool(entry["dissolving"])

		if not dissolving and age >= lifetime:
			dissolving = true
			entry["dissolving"] = true
			entry["dissolve_age"] = 0.0

		if dissolving:
			var d_age: float = float(entry["dissolve_age"]) + delta
			entry["dissolve_age"] = d_age
			var t: float = clampf(d_age / DISSOLVE_DURATION_SEC, 0.0, 1.0)
			_apply_dissolve_visual(body, t)
			if t >= 1.0:
				body.queue_free()
				continue

		remaining.append(entry)

	_active_shards = remaining


func register_shard(body: RigidBody3D, lifetime_sec: float = 6.0) -> void:
	if body == null:
		return
	_active_shards.append({
		"body": body,
		"age": 0.0,
		"lifetime": maxf(lifetime_sec, 1.0),
		"dissolving": false,
		"dissolve_age": 0.0,
	})
	_enforce_pool_cap()


func get_active_count() -> int:
	var valid_count: int = 0
	for entry: Dictionary in _active_shards:
		var body: Variant = entry.get("body", null)
		if is_instance_valid(body):
			valid_count += 1
	return valid_count


func clear_all() -> void:
	for entry: Dictionary in _active_shards:
		var body: RigidBody3D = entry.get("body", null) as RigidBody3D
		if body != null and is_instance_valid(body):
			body.queue_free()
	_active_shards.clear()


func _enforce_pool_cap() -> void:
	if _active_shards.size() <= MAX_ACTIVE_DEBRIS:
		return
	var excess: int = _active_shards.size() - MAX_ACTIVE_DEBRIS
	var evicted: int = 0
	for entry: Dictionary in _active_shards:
		if evicted >= excess:
			break
		if not bool(entry["dissolving"]):
			entry["dissolving"] = true
			entry["dissolve_age"] = 0.0
			evicted += 1


func _apply_dissolve_visual(body: RigidBody3D, progress: float) -> void:
	var s: float = maxf(1.0 - progress, 0.05)
	for child: Node in body.get_children():
		if child is MeshInstance3D:
			var mesh_inst: MeshInstance3D = child as MeshInstance3D
			mesh_inst.scale = Vector3.ONE * s
			var mat: ShaderMaterial = mesh_inst.material_override as ShaderMaterial
			if mat != null:
				mat.set_shader_parameter(&"dissolve_amount", progress)
