extends SceneTree

const TARGET_SCENE: String = "res://world/character_hd_showcase.tscn"
const OUTPUT_DIR: String = "res://../artifacts/art_showcase_v3"


func _initialize() -> void:
	call_deferred("_run_capture")


func _run_capture() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUTPUT_DIR))
	var packed: PackedScene = load(TARGET_SCENE) as PackedScene
	if packed == null:
		push_error("[hd-showcase] Failed to load scene: " + TARGET_SCENE)
		quit(1)
		return

	var instance: Node = packed.instantiate()
	root.add_child(instance)
	await _wait_frames(6)

	var views: Array[Array] = [
		["Cam_HeroFront", "01_hero_wizard_front_closeup.png"],
		["Cam_HeroThirdPerson", "02_hero_wizard_back_third_person.png"],
		["Cam_ElaraFront", "03_companion_elara_hd.png"],
		["Cam_GolemFront", "04_arcane_golem_hd.png"],
	]

	for entry: Array in views:
		var cam_name: String = str(entry[0])
		var filename: String = str(entry[1])
		var cam: Camera3D = instance.find_child(cam_name, true, false) as Camera3D
		if cam == null:
			push_warning("[hd-showcase] Missing camera: " + cam_name)
			continue
		cam.current = true
		await _wait_frames(4)
		var img: Image = root.get_viewport().get_texture().get_image()
		if img != null:
			var out_path: String = ProjectSettings.globalize_path("%s/%s" % [OUTPUT_DIR, filename])
			img.save_png(out_path)
			print("[hd-showcase] Saved ", out_path)

	instance.queue_free()
	await _wait_frames(2)
	print("[hd-showcase] All 4 HD character renders complete.")
	quit(0)


func _wait_frames(count: int) -> void:
	for _i: int in range(count):
		await process_frame
