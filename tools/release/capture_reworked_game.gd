extends SceneTree

const OUT_DIR: String = "res://../artifacts/rework_preview/"


func _initialize() -> void:
	call_deferred("_run_capture")


func _run_capture() -> void:
	var abs_out: String = ProjectSettings.globalize_path(OUT_DIR)
	DirAccess.make_dir_recursive_absolute(abs_out)

	var game_state: Node = root.get_node_or_null("GameState")
	var style_script: Script = load("res://core/storybook_style_library.gd") as Script

	# Load main overworld scene
	var world_packed: PackedScene = load("res://world/aetherspire_world.tscn") as PackedScene
	if world_packed == null:
		push_error("Failed to load res://world/aetherspire_world.tscn")
		quit(1)
		return

	var world: Node3D = world_packed.instantiate() as Node3D
	root.add_child(world)
	await _wait_frames(8)

	var streamer: Node = world.get_node_or_null("DistrictStreamer")
	var day_night: Node = world.get_node_or_null("DayNightCycle")
	var player: Node3D = world.get_node_or_null("WizardPlayer") as Node3D
	var hud: Node = world.get_node_or_null("HUD")

	# Hide HUD for scenic world shots 1-4
	if hud != null and hud is CanvasLayer:
		(hud as CanvasLayer).visible = false

	# Dedicated framing camera so every 3rd-person shot has ideal cinematic composition
	var cam: Camera3D = Camera3D.new()
	cam.name = "CaptureCamera"
	cam.fov = 52.0
	cam.far = 250.0
	world.add_child(cam)
	cam.current = true

	# --- SHOT 1: Sunspire Academy (Battle-Witch, golden afternoon) ---
	if game_state != null:
		game_state.call("set_lineage", &"battlewitch")
		game_state.call("set_dye_palette", 0)
	if day_night != null:
		day_night.set("paused", true)
		day_night.call("set_time_hour", 14.2)
	if streamer != null:
		streamer.call("load_district_immediate", &"sunspire_academy")
	await _wait_frames(10)
	if player != null:
		player.global_position = Vector3(0.0, 0.05, 5.5)
		var vp: Node3D = player.get_node_or_null("VisualPivot") as Node3D
		if vp != null:
			vp.rotation.y = PI
	cam.look_at_from_position(Vector3(3.2, 2.75, 11.2), Vector3(-0.6, 1.85, -4.0), Vector3.UP)
	await _wait_frames(8)
	await _save_shot(abs_out + "01_sunspire_academy_reworked.png")

	# --- SHOT 2: Bramble Market (Sporekin Mage-Knight, glowing mushrooms + Merchant Pip) ---
	if game_state != null:
		game_state.call("set_lineage", &"sporekin")
		game_state.call("set_dye_palette", 1)
	if day_night != null:
		day_night.call("set_time_hour", 15.8)
	if streamer != null:
		streamer.call("load_district_immediate", &"bramble_market")
	await _wait_frames(10)
	if player != null:
		player.global_position = Vector3(-1.2, 0.05, 4.0)
		var vp2: Node3D = player.get_node_or_null("VisualPivot") as Node3D
		if vp2 != null:
			vp2.rotation.y = PI * 0.88
	cam.look_at_from_position(Vector3(2.8, 2.6, 9.8), Vector3(-2.5, 1.5, -3.5), Vector3.UP)
	await _wait_frames(8)
	await _save_shot(abs_out + "02_bramble_market_reworked.png")

	# --- SHOT 3: Cinder Foundry (Clockwork Alchemist, twilight embers + Runesmith Korr) ---
	if game_state != null:
		game_state.call("set_lineage", &"clockwork")
		game_state.call("set_dye_palette", 3)
	if day_night != null:
		day_night.call("set_time_hour", 17.6)
	if streamer != null:
		streamer.call("load_district_immediate", &"cinder_foundry")
	await _wait_frames(10)
	if player != null:
		player.global_position = Vector3(0.5, 0.05, 5.2)
		var vp3: Node3D = player.get_node_or_null("VisualPivot") as Node3D
		if vp3 != null:
			vp3.rotation.y = PI
	cam.look_at_from_position(Vector3(-3.8, 2.8, 10.6), Vector3(0.4, 1.8, -5.0), Vector3.UP)
	await _wait_frames(8)
	await _save_shot(abs_out + "03_cinder_foundry_reworked.png")

	# --- SHOT 4: Shattered Observatory (Owlfolk Arcanist, floating islands + Void Wraith/Boss) ---
	if game_state != null:
		game_state.call("set_lineage", &"owlkin")
		game_state.call("set_dye_palette", 4)
	if day_night != null:
		day_night.call("set_time_hour", 18.6)
	if streamer != null:
		streamer.call("load_district_immediate", &"shattered_observatory")
	await _wait_frames(10)
	if player != null:
		player.global_position = Vector3(0.0, 0.05, 6.2)
		var vp4: Node3D = player.get_node_or_null("VisualPivot") as Node3D
		if vp4 != null:
			vp4.rotation.y = PI
	cam.look_at_from_position(Vector3(4.2, 3.2, 12.2), Vector3(0.0, 2.2, -6.0), Vector3.UP)
	await _wait_frames(8)
	await _save_shot(abs_out + "04_shattered_observatory_boss.png")

	# --- SHOT 6 (captured while world is loaded): Live CharacterSheetUI Lineage & Dye Selector ---
	if game_state != null:
		game_state.call("set_lineage", &"battlewitch")
		game_state.call("set_dye_palette", 2)
	if day_night != null:
		day_night.call("set_time_hour", 14.5)
	if streamer != null:
		streamer.call("load_district_immediate", &"sunspire_academy")
	await _wait_frames(10)
	if player != null:
		player.global_position = Vector3(2.4, 0.05, 5.2)
		var vp6: Node3D = player.get_node_or_null("VisualPivot") as Node3D
		if vp6 != null:
			vp6.rotation.y = 0.45
		var rig: Node = player.get_node_or_null("EquipmentRig")
		if rig != null:
			var anim: Variant = rig.get("animator")
			if anim != null and anim is Object:
				(anim as Object).call("trigger_cast_or_attack")
	cam.look_at_from_position(Vector3(4.6, 1.9, 8.6), Vector3(1.5, 1.25, 4.8), Vector3.UP)
	if hud != null and hud is CanvasLayer:
		(hud as CanvasLayer).visible = true
		var sheet: Node = hud.find_child("CharacterSheetUI", true, false)
		if sheet != null and sheet is Control:
			(sheet as Control).visible = true
			if sheet.has_method("_refresh_ui"):
				sheet.call("_refresh_ui")
	await _wait_frames(8)
	await _save_shot(abs_out + "06_customization_and_combat_anim.png")

	# --- SHOT 5: Clean Studio Lineup of the 5 New Supporting NPC & Enemy/Boss Models ---
	world.queue_free()
	await _wait_frames(4)

	var studio: Node3D = Node3D.new()
	studio.name = "CastStudio"
	root.add_child(studio)

	var env_node: WorldEnvironment = WorldEnvironment.new()
	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.92, 0.87, 0.78, 1.0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.88, 0.85, 0.80, 1.0)
	env.ambient_light_energy = 0.78
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 0.98
	env.glow_enabled = true
	env.glow_hdr_threshold = 1.80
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
	plane.size = Vector2(28.0, 16.0)
	floor_mesh.mesh = plane
	var floor_mat: StandardMaterial3D = StandardMaterial3D.new()
	floor_mat.albedo_color = Color(0.86, 0.81, 0.72, 1.0)
	floor_mat.roughness = 0.92
	floor_mesh.material_override = floor_mat
	studio.add_child(floor_mesh)

	var cast_paths: Array[String] = [
		"res://assets/characters/npc_merchant_pip_v4.glb",
		"res://assets/characters/npc_runesmith_korr_v4.glb",
		"res://assets/characters/enemy_briar_stalker_v4.glb",
		"res://assets/characters/enemy_cinder_sentinel_v4.glb",
		"res://assets/characters/enemy_void_wraith_v4.glb",
	]
	var cast_xs: Array[float] = [-4.6, -2.35, 0.0, 2.45, 4.85]
	var cast_scales: Array[float] = [1.0, 1.0, 1.05, 0.95, 1.02]
	for i: int in range(cast_paths.size()):
		var p: PackedScene = load(cast_paths[i]) as PackedScene
		if p != null:
			var m: Node3D = p.instantiate() as Node3D
			m.position = Vector3(cast_xs[i], 0.0, 0.0)
			m.rotation.y = PI + (0.22 if i < 2 else -0.20)
			m.scale = Vector3.ONE * cast_scales[i]
			studio.add_child(m)
			if style_script != null:
				style_script.call("apply_inked_style", m, true, Color.WHITE)

	var studio_cam: Camera3D = Camera3D.new()
	studio_cam.fov = 38.0
	studio.add_child(studio_cam)
	studio_cam.current = true
	studio_cam.look_at_from_position(Vector3(0.0, 1.95, 10.6), Vector3(0.0, 1.25, 0.0), Vector3.UP)

	await _wait_frames(10)
	await _save_shot(abs_out + "05_cast_and_supporting_npcs.png")

	# --- SHOT 7: Skeletal Animation Pose Verification Sheet (Idle / Run / Jump / Cast) ---
	studio.queue_free()
	await _wait_frames(4)

	var anim_studio: Node3D = Node3D.new()
	anim_studio.name = "AnimPoseStudio"
	root.add_child(anim_studio)

	var a_env_node: WorldEnvironment = WorldEnvironment.new()
	a_env_node.environment = env
	anim_studio.add_child(a_env_node)

	var a_sun: DirectionalLight3D = DirectionalLight3D.new()
	a_sun.light_color = Color(1.0, 0.96, 0.88)
	a_sun.light_energy = 1.45
	a_sun.shadow_enabled = true
	a_sun.rotation_degrees = Vector3(-36.0, 32.0, 0.0)
	anim_studio.add_child(a_sun)

	var a_floor: MeshInstance3D = MeshInstance3D.new()
	a_floor.mesh = plane
	a_floor.material_override = floor_mat
	anim_studio.add_child(a_floor)

	var pose_specs: Array = [
		["res://assets/prototypes/v4/lineage_battlewitch_v4.glb", "Idle", 0.4, -3.6, 0.0, PI + 0.30],
		["res://assets/prototypes/v4/lineage_battlewitch_v4.glb", "Run", 0.05, -1.2, 0.0, PI + 0.72],
		["res://assets/prototypes/v4/lineage_battlewitch_v4.glb", "Cast", 0.30, 1.2, 0.0, PI + 0.42],
		["res://assets/prototypes/v4/lineage_sporekin_v4.glb", "Run", 0.05, 3.6, 0.0, PI - 0.65],
	]
	for spec: Array in pose_specs:
		var ps: PackedScene = load(str(spec[0])) as PackedScene
		if ps != null:
			var inst: Node3D = ps.instantiate() as Node3D
			inst.position = Vector3(float(spec[3]), float(spec[4]), 0.0)
			inst.rotation.y = float(spec[5])
			anim_studio.add_child(inst)
			if style_script != null:
				style_script.call("apply_inked_style", inst, true, Color.WHITE)
			var ap: AnimationPlayer = inst.find_child("AnimationPlayer", true, false) as AnimationPlayer
			if ap != null and ap.has_animation(StringName(str(spec[1]))):
				ap.play(StringName(str(spec[1])))
				ap.seek(float(spec[2]), true)
				ap.pause()

	var anim_cam: Camera3D = Camera3D.new()
	anim_cam.fov = 38.0
	anim_studio.add_child(anim_cam)
	anim_cam.current = true
	anim_cam.look_at_from_position(Vector3(0.0, 1.75, 9.2), Vector3(0.0, 1.15, 0.0), Vector3.UP)

	await _wait_frames(10)
	await _save_shot(abs_out + "07_animation_poses_sheet.png")

	print("[capture_reworked_game] Saved 7 screenshots to " + abs_out)
	quit(0)


func _wait_frames(count: int) -> void:
	for _i: int in range(count):
		await process_frame


func _save_shot(abs_path: String) -> void:
	var img: Image = root.get_texture().get_image()
	if img != null:
		img.save_png(abs_path)
		print("[capture_reworked_game] Captured: " + abs_path)
