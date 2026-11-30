extends SceneTree

const TARGET_SCENE: String = "res://world/districts/sunspire_courtyard.tscn"
const OUTPUT_DIR: String = "res://../artifacts/visual_checkpoints"


func _initialize() -> void:
	call_deferred("_run_capture")


func _run_capture() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUTPUT_DIR))
	var packed: PackedScene = load(TARGET_SCENE)
	if packed == null:
		push_error("Failed to load target scene: " + TARGET_SCENE)
		quit(1)
		return

	var instance: Node = packed.instantiate()
	root.add_child(instance)
	await process_frame
	await process_frame

	var captured: int = 0
	for i: int in range(1, 9):
		var cam_name: String = "VisualCheckpoint_%d" % i
		var cam: Camera3D = instance.find_child(cam_name, true, false) as Camera3D
		if cam == null:
			push_warning("Missing checkpoint camera: " + cam_name)
			continue
		cam.current = true
		await process_frame
		await process_frame
		var img: Image = root.get_viewport().get_texture().get_image()
		if img != null:
			var out_path: String = ProjectSettings.globalize_path(
				"%s/checkpoint_%d.png" % [OUTPUT_DIR, i]
			)
			img.save_png(out_path)
			print("[visual-checkpoint] Saved ", out_path)
			captured += 1

	print("[visual-checkpoint] Captured %d/8 viewpoints." % captured)
	quit(0)
