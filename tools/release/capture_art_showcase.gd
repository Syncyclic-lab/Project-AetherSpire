extends SceneTree

const TARGET_SCENE: String = "res://world/art_style_showcase.tscn"
const OUTPUT_DIR: String = "res://../artifacts/art_showcase"


func _initialize() -> void:
	call_deferred("_run_capture")


func _run_capture() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUTPUT_DIR))
	var packed: PackedScene = load(TARGET_SCENE) as PackedScene
	if packed == null:
		push_error("[art-showcase] Failed to load scene: " + TARGET_SCENE)
		quit(1)
		return

	var instance: Node = packed.instantiate()
	root.add_child(instance)
	await _wait_frames(6)

	var views: Array[Array] = [
		["ShowcaseCam_ThirdPerson", "01_third_person_wizard_view.png"],
		["ShowcaseCam_HeroClose", "02_wizard_hero_turnaround.png"],
		["ShowcaseCam_GearTiers", "03_gear_progression_tiers.png"],
		["ShowcaseCam_WorldProps", "04_architecture_and_props.png"],
	]

	for entry: Array in views:
		var cam_name: String = str(entry[0])
		var filename: String = str(entry[1])
		var cam: Camera3D = instance.find_child(cam_name, true, false) as Camera3D
		if cam == null:
			push_warning("[art-showcase] Missing camera: " + cam_name)
			continue
		cam.current = true
		await _wait_frames(4)
		var img: Image = root.get_viewport().get_texture().get_image()
		if img != null:
			var out_path: String = ProjectSettings.globalize_path("%s/%s" % [OUTPUT_DIR, filename])
			img.save_png(out_path)
			print("[art-showcase] Saved ", out_path)

	instance.queue_free()
	await _wait_frames(2)
	print("[art-showcase] All 4 showcase renders complete.")
	quit(0)


func _wait_frames(count: int) -> void:
	for _i: int in range(count):
		await process_frame
