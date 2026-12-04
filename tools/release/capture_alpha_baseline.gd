extends SceneTree

const OUT_DIR: String = "res://../artifacts/alpha_baseline/"


func _initialize() -> void:
	call_deferred("_run_capture")


func _run_capture() -> void:
	var abs_out: String = ProjectSettings.globalize_path(OUT_DIR)
	DirAccess.make_dir_recursive_absolute(abs_out)

	var game_state: Node = root.get_node_or_null("GameState")
	var style_script: Script = load("res://core/storybook_style_library.gd") as Script

	var world_packed: PackedScene = load("res://world/aetherspire_world.tscn") as PackedScene
	if world_packed == null:
		push_error("Failed to load res://world/aetherspire_world.tscn")
		quit(1)
		return

	var world: Node3D = world_packed.instantiate() as Node3D
	root.add_child(world)
	await _wait_frames(10)

	var streamer: Node = world.get_node_or_null("DistrictStreamer")
	var day_night: Node = world.get_node_or_null("DayNightCycle")
	var player: Node3D = world.get_node_or_null("WizardPlayer") as Node3D
	var hud: Node = world.get_node_or_null("HUD")

	if hud != null and hud is CanvasLayer:
		(hud as CanvasLayer).visible = false

	if game_state != null:
		game_state.call("set_lineage", &"battlewitch")
		game_state.call("set_dye_palette", 0)
	if day_night != null:
		day_night.set("paused", true)
		day_night.call("set_time_hour", 13.6)
	if streamer != null:
		streamer.call("load_district_immediate", &"sunspire_academy")
	await _wait_frames(12)

	var cam: Camera3D = Camera3D.new()
	cam.name = "AlphaCaptureCamera"
	cam.fov = 50.0
	cam.far = 260.0
	world.add_child(cam)
	cam.current = true

	var vp: Node3D = player.get_node_or_null("EquipmentRig/VisualPivot") as Node3D if player != null else null
	var caster: Node = player.get_node_or_null("SpellCaster") if player != null else null
	var rig: Node = player.get_node_or_null("EquipmentRig") if player != null else null

	# --- SHOT 1: Iconic 3rd-Person Sunspire Academy Hero Vista ---
	if player != null:
		player.global_position = Vector3(0.2, 0.05, 5.2)
		if vp != null:
			vp.rotation.y = 0.0
	cam.fov = 52.0
	cam.look_at_from_position(Vector3(3.4, 2.55, 10.6), Vector3(-1.2, 2.25, -4.5), Vector3.UP)
	await _wait_frames(12)
	await _save_shot(abs_out + "alpha_01_sunspire_hero_vista.png")

	# --- SHOT 2: Front-3/4 Hero Close-Up Detail Portrait ---
	if player != null:
		player.global_position = Vector3(0.0, 0.05, 4.8)
		if vp != null:
			vp.rotation.y = PI * 0.86
	cam.fov = 38.0
	cam.look_at_from_position(Vector3(1.15, 1.55, 7.35), Vector3(0.0, 1.18, 4.8), Vector3.UP)
	await _wait_frames(10)
	await _save_shot(abs_out + "alpha_02_hero_closeup_detail.png")

	# --- SHOT 3: LIVE Mid-Action Pyre Cast (CastPyre + Solar Ground Sigil + Sunfire Comet Bolt) ---
	if player != null:
		player.global_position = Vector3(-0.6, 0.05, 4.8)
		if vp != null:
			vp.rotation.y = 0.0
	if caster != null:
		caster.call("select_slot", 0)
		var origin_p: Vector3 = rig.call("get_staff_tip_position") as Vector3 if rig != null else Vector3(-0.2, 1.4, 3.8)
		var target_p: Vector3 = Vector3(0.0, 1.35, -9.5)
		caster.call("try_cast_active", player, origin_p, target_p, false)
	if rig != null:
		var anim_p: Variant = rig.get("animator")
		if anim_p != null and anim_p is Object:
			(anim_p as Object).call("trigger_spell_cast", 0)
		rig.call("trigger_cast_glow", Color(1.0, 0.52, 0.14))
	# Advance ~10 frames so CastPyre hits peak cleave, sigil springs open, and comet bolt streaks mid-air!
	cam.fov = 50.0
	cam.look_at_from_position(Vector3(4.2, 2.25, 8.6), Vector3(-0.4, 1.45, -1.2), Vector3.UP)
	await _wait_frames(10)
	await _save_shot(abs_out + "alpha_03_pyre_spell_cast_action.png")

	# Wait briefly so Pyre sigil/projectile clears before Frost shot
	await _wait_frames(22)

	# --- SHOT 4: LIVE Mid-Action Frost Cast (CastFrost + Glacial 6-Point Sigil + Prism Spear) ---
	if player != null:
		player.global_position = Vector3(0.6, 0.05, 4.8)
		if vp != null:
			vp.rotation.y = 0.0
	if caster != null:
		caster.call("select_slot", 1)
		var origin_f: Vector3 = rig.call("get_staff_tip_position") as Vector3 if rig != null else Vector3(1.0, 1.4, 3.8)
		var target_f: Vector3 = Vector3(0.0, 1.35, -9.5)
		caster.call("try_cast_active", player, origin_f, target_f, false)
	if rig != null:
		var anim_f: Variant = rig.get("animator")
		if anim_f != null and anim_f is Object:
			(anim_f as Object).call("trigger_spell_cast", 1)
		rig.call("trigger_cast_glow", Color(0.32, 0.86, 1.0))
	cam.fov = 50.0
	cam.look_at_from_position(Vector3(-3.9, 2.25, 8.8), Vector3(0.4, 1.45, -1.2), Vector3.UP)
	await _wait_frames(10)
	await _save_shot(abs_out + "alpha_04_frost_spell_cast_action.png")

	# --- SHOT 6: Wide Elevated Sunspire Academy Valley Panorama ---
	if player != null:
		player.global_position = Vector3(0.0, 0.05, 5.2)
		if vp != null:
			vp.rotation.y = 0.0
	cam.fov = 56.0
	cam.look_at_from_position(Vector3(0.0, 11.2, 14.5), Vector3(0.0, 2.6, -9.0), Vector3.UP)
	await _wait_frames(10)
	await _save_shot(abs_out + "alpha_06_sunspire_courtyard_panorama.png")

	# --- SHOT 5: 5-Pose Battle-Witch Studio Animation Reel (Idle, Run, Dash, CastPyre, CastFrost) ---
	world.queue_free()
	await _wait_frames(4)

	var studio: Node3D = Node3D.new()
	studio.name = "AlphaAnimStudio"
	root.add_child(studio)

	var env_node: WorldEnvironment = WorldEnvironment.new()
	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.92, 0.88, 0.80, 1.0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.88, 0.86, 0.82, 1.0)
	env.ambient_light_energy = 0.78
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 0.98
	env.glow_enabled = true
	env.glow_hdr_threshold = 1.75
	env_node.environment = env
	studio.add_child(env_node)

	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.96, 0.88)
	sun.light_energy = 1.45
	sun.shadow_enabled = true
	sun.rotation_degrees = Vector3(-36.0, 32.0, 0.0)
	studio.add_child(sun)

	var floor_mesh: MeshInstance3D = MeshInstance3D.new()
	var plane: PlaneMesh = PlaneMesh.new()
	plane.size = Vector2(32.0, 18.0)
	floor_mesh.mesh = plane
	var floor_mat: StandardMaterial3D = StandardMaterial3D.new()
	floor_mat.albedo_color = Color(0.86, 0.82, 0.74, 1.0)
	floor_mat.roughness = 0.92
	floor_mesh.material_override = floor_mat
	studio.add_child(floor_mesh)

	var bw_packed: PackedScene = load("res://assets/prototypes/v4/lineage_battlewitch_v4.glb") as PackedScene
	var poses: Array = [
		["Idle", 0.60, -4.6, PI + 0.28],
		["Run", 0.06, -2.3, PI + 0.68],
		["Dash", 0.20, 0.0, PI + 0.78],
		["CastPyre", 0.34, 2.3, PI + 0.40],
		["CastFrost", 0.36, 4.6, PI - 0.42],
	]
	for spec: Array in poses:
		if bw_packed != null:
			var inst: Node3D = bw_packed.instantiate() as Node3D
			inst.position = Vector3(float(spec[2]), 0.0, 0.0)
			inst.rotation.y = float(spec[3])
			studio.add_child(inst)
			if style_script != null:
				style_script.call("apply_inked_style", inst, true, Color.WHITE)
			var ap: AnimationPlayer = inst.find_child("AnimationPlayer", true, false) as AnimationPlayer
			if ap != null and ap.has_animation(StringName(str(spec[0]))):
				ap.play(StringName(str(spec[0])))
				ap.seek(float(spec[1]), true)
				ap.pause()

	var studio_cam: Camera3D = Camera3D.new()
	studio_cam.fov = 38.0
	studio.add_child(studio_cam)
	studio_cam.current = true
	studio_cam.look_at_from_position(Vector3(0.0, 1.85, 11.2), Vector3(0.0, 1.15, 0.0), Vector3.UP)

	await _wait_frames(10)
	await _save_shot(abs_out + "alpha_05_animation_reel_sheet.png")

	print("[capture_alpha_baseline] Saved 6 Alpha Baseline screenshots to " + abs_out)
	quit(0)


func _wait_frames(count: int) -> void:
	for _i: int in range(count):
		await process_frame


func _save_shot(abs_path: String) -> void:
	var img: Image = root.get_texture().get_image()
	if img != null:
		img.save_png(abs_path)
		print("[capture_alpha_baseline] Captured: " + abs_path)
