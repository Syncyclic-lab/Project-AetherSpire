extends SceneTree

const OUTPUT_DIR: String = "res://../docs/screenshots"


func _initialize() -> void:
	call_deferred("_run_capture")


func _run_capture() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUTPUT_DIR))

	# 1. Title Screen
	var title_packed: PackedScene = load("res://ui/title_screen.tscn") as PackedScene
	if title_packed != null:
		var title_node: Node = title_packed.instantiate()
		root.add_child(title_node)
		await _wait_frames(4)
		_save_viewport("01_title_screen.png")
		title_node.queue_free()
		await _wait_frames(2)

	# 2. Live Spellcasting, Ground Sigil & Jolt Destruction in Sunspire Courtyard
	var courtyard_packed: PackedScene = load("res://world/districts/sunspire_courtyard.tscn") as PackedScene
	if courtyard_packed != null:
		var courtyard: Node = courtyard_packed.instantiate()
		root.add_child(courtyard)
		await _wait_frames(4)

		var cam1: Camera3D = courtyard.find_child("VisualCheckpoint_1", true, false) as Camera3D
		if cam1 != null:
			cam1.current = true

		var player: Node3D = courtyard.find_child("WizardController", true, false) as Node3D
		var caster: Node = courtyard.find_child("SpellCaster", true, false)
		if player != null and caster != null and caster.has_method("try_cast_active"):
			caster.call("select_slot", 2) # Tempest Arc Beam
			caster.call(
				"try_cast_active",
				player,
				player.global_position + Vector3(0.0, 1.35, 0.0),
				Vector3(0.0, 1.3, -10.0),
				false
			)
			Engine.time_scale = 1.0

		var destructible: Node3D = _find_first_destructible(courtyard)
		if destructible != null:
			destructible.call(
				"apply_spell_impact",
				destructible.global_position + Vector3(0.0, 0.2, 0.0),
				25.0,
				2, # SpellData.School.TEMPEST
				999.0
			)

		await _wait_frames(5)
		Engine.time_scale = 1.0
		_save_viewport("02_spellcasting_destruction.png")

		# 4. Grimoire Codex UI over Sunspire Courtyard
		var grimoire: Node = courtyard.find_child("GrimoireUI", true, false)
		if grimoire != null and grimoire.has_method("open_grimoire"):
			grimoire.call("open_grimoire")
			if grimoire.has_method("_on_spell_selected"):
				grimoire.call("_on_spell_selected", 0)
			await _wait_frames(3)
			_save_viewport("04_grimoire_codex.png")
			grimoire.call("close_grimoire")

		var debris_mgr: Node = root.get_node_or_null("DebrisPoolManager")
		if debris_mgr != null and debris_mgr.has_method("clear_all"):
			debris_mgr.call("clear_all")
		courtyard.queue_free()
		await _wait_frames(3)

	# 3. Open World Exploration (Sunspire Academy District)
	var game_state: Node = root.get_node_or_null("GameState")
	if game_state != null:
		game_state.set("current_district", &"sunspire_academy")
	var world_packed: PackedScene = load("res://world/aetherspire_world.tscn") as PackedScene
	if world_packed != null:
		var world: Node = world_packed.instantiate()
		root.add_child(world)
		await _wait_frames(8)
		_save_viewport("03_open_world_exploration.png")

		# 5. Character Sheet, 5-Slot Gear & Mastery Trees
		var item_reg: Node = root.get_node_or_null("ItemRegistry")
		if item_reg != null and game_state != null and item_reg.has_method("get_all_items"):
			var all_items: Array = item_reg.call("get_all_items") as Array
			var inv: Array = game_state.get("inventory") as Array
			var added: int = 0
			for item_var: Variant in all_items:
				if added >= 8:
					break
				var item: Resource = item_var as Resource
				if item != null and not inv.has(item):
					game_state.call("add_to_inventory", item)
					added += 1
			game_state.set("mastery_points", 3)

		var char_sheet: Node = world.find_child("CharacterSheetUI", true, false)
		if char_sheet != null and char_sheet.has_method("open_sheet"):
			char_sheet.call("open_sheet")
			await _wait_frames(3)
			_save_viewport("05_character_sheet_gear.png")
			char_sheet.call("close_sheet")

		# 6. Branching Campaign Dialogue UI
		var dialogue_ui: Node = world.find_child("DialogueUI", true, false)
		if dialogue_ui != null and dialogue_ui.has_method("open_dialogue"):
			dialogue_ui.call("open_dialogue", &"act1_council_briefing")
			await _wait_frames(3)
			_save_viewport("06_branching_dialogue.png")
			dialogue_ui.call("close_dialogue")

		# 7. Waystone Fast-Travel Map UI (All 6 Districts)
		var waystone_ui: Node = world.find_child("WaystoneMapUI", true, false)
		if waystone_ui != null and waystone_ui.has_method("open_map"):
			waystone_ui.call("open_map")
			await _wait_frames(3)
			_save_viewport("07_waystone_map.png")
			waystone_ui.call("close_map")

		world.queue_free()
		await _wait_frames(2)

	print("[readme-screenshots] Capture complete.")
	quit(0)


func _wait_frames(count: int) -> void:
	for _i: int in range(count):
		await process_frame


func _save_viewport(filename: String) -> void:
	var img: Image = root.get_viewport().get_texture().get_image()
	if img == null:
		push_warning("[readme-screenshots] Failed to grab viewport image for " + filename)
		return
	var out_path: String = ProjectSettings.globalize_path("%s/%s" % [OUTPUT_DIR, filename])
	img.save_png(out_path)
	print("[readme-screenshots] Saved ", out_path)


func _find_first_destructible(node: Node) -> Node3D:
	if node is Node3D and node.has_method("apply_spell_impact"):
		return node as Node3D
	for child: Node in node.get_children():
		var found: Node3D = _find_first_destructible(child)
		if found != null:
			return found
	return null
