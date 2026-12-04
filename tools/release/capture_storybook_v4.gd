extends SceneTree

const TARGET_SCENE: String = "res://world/inked_storybook_showcase.tscn"
const OUTPUT_DIR: String = "res://../artifacts/art_showcase_v4"


func _initialize() -> void:
	call_deferred("_run_capture")


func _run_capture() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUTPUT_DIR))
	var packed: PackedScene = load(TARGET_SCENE) as PackedScene
	if packed == null:
		push_error("[storybook-v4] Failed to load scene: " + TARGET_SCENE)
		quit(1)
		return

	var instance: Node = packed.instantiate()
	root.add_child(instance)
	await _wait_frames(6)

	var views: Array[Array] = [
		["Cam_Sporekin", "01_sporekin_mageknight.png"],
		["Cam_BattleWitch", "02_battlewitch_broomglaive.png"],
		["Cam_Owlkin", "03_owlkin_arcanist.png"],
		["Cam_Clockwork", "04_clockwork_alchemist.png"],
		["Cam_ThirdPersonWorld", "05_third_person_inked_world.png"],
	]

	for entry: Array in views:
		var cam_name: String = str(entry[0])
		var filename: String = str(entry[1])
		var cam: Camera3D = instance.find_child(cam_name, true, false) as Camera3D
		if cam == null:
			push_warning("[storybook-v4] Missing camera: " + cam_name)
			continue
		cam.current = true
		await _wait_frames(4)
		var img: Image = root.get_viewport().get_texture().get_image()
		if img != null:
			var out_path: String = ProjectSettings.globalize_path("%s/%s" % [OUTPUT_DIR, filename])
			img.save_png(out_path)
			print("[storybook-v4] Saved ", out_path)

	instance.queue_free()
	await _wait_frames(2)
	print("[storybook-v4] All 5 renders complete.")
	quit(0)


func _wait_frames(count: int) -> void:
	for _i: int in range(count):
		await process_frame
