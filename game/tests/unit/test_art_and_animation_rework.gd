extends GutTest

const RIGGED_CHARACTER_ASSETS: Array[String] = [
	# 4 High-Poly Playable Lineages
	"res://assets/prototypes/v4/lineage_battlewitch_v4.glb",
	"res://assets/prototypes/v4/lineage_sporekin_v4.glb",
	"res://assets/prototypes/v4/lineage_owlkin_v4.glb",
	"res://assets/prototypes/v4/lineage_clockwork_v4.glb",
	# 5 Supporting NPCs & Enemies/Bosses
	"res://assets/characters/npc_merchant_pip_v4.glb",
	"res://assets/characters/npc_runesmith_korr_v4.glb",
	"res://assets/characters/enemy_briar_stalker_v4.glb",
	"res://assets/characters/enemy_cinder_sentinel_v4.glb",
	"res://assets/characters/enemy_void_wraith_v4.glb",
]

const ENVIRONMENT_ASSETS: Array[String] = [
	"res://assets/environment/gnarled_fantasy_tree.glb",
	"res://assets/environment/giant_glow_mushroom_cluster.glb",
	"res://assets/environment/mossy_boulder_cliff.glb",
	"res://assets/environment/storybook_lamp_post.glb",
	"res://assets/environment/floating_sky_island.glb",
	"res://assets/environment/stone_garden_wall_arch.glb",
]

const REQUIRED_ANIMS: Array[StringName] = [
	&"Idle",
	&"Walk",
	&"Run",
	&"Jump",
	&"Dash",
	&"Cast",
	&"HitReact",
	&"Defeat",
]


func test_all_storybook_glb_assets_load_with_skeletal_rigs_and_8_animations() -> void:
	for path: String in RIGGED_CHARACTER_ASSETS:
		var packed: PackedScene = load(path) as PackedScene
		assert_not_null(packed, "Expected rigged storybook GLB to load: " + path)
		var inst: Node3D = packed.instantiate() as Node3D
		add_child_autofree(inst)
		var skel: Skeleton3D = inst.find_child("Skeleton3D", true, false) as Skeleton3D
		var ap: AnimationPlayer = inst.find_child("AnimationPlayer", true, false) as AnimationPlayer
		assert_not_null(skel, "Expected Skeleton3D in " + path)
		assert_not_null(ap, "Expected AnimationPlayer in " + path)
		if skel != null:
			assert_gte(skel.get_bone_count(), 18, "Expected full anatomical bone hierarchy in " + path)
		if ap != null:
			for anim_name: StringName in REQUIRED_ANIMS:
				assert_true(ap.has_animation(anim_name), "Expected animation '%s' in %s" % [String(anim_name), path])

	for env_path: String in ENVIRONMENT_ASSETS:
		var env_packed: PackedScene = load(env_path) as PackedScene
		assert_not_null(env_packed, "Expected environment GLB to load: " + env_path)


func test_lineage_and_dye_save_roundtrip() -> void:
	var orig_lineage: StringName = GameState.selected_lineage
	var orig_dye: int = GameState.dye_palette_index

	GameState.set_lineage(&"sporekin")
	GameState.set_dye_palette(3)
	assert_eq(GameState.selected_lineage, &"sporekin")
	assert_eq(GameState.dye_palette_index, 3)

	var saved: Dictionary = GameState.to_save_dict()
	GameState.set_lineage(&"clockwork")
	GameState.set_dye_palette(0)

	GameState.from_save_dict(saved)
	assert_eq(GameState.selected_lineage, &"sporekin")
	assert_eq(GameState.dye_palette_index, 3)

	GameState.set_lineage(orig_lineage)
	GameState.set_dye_palette(orig_dye)


func test_storybook_animator_drives_skeletal_state_machine() -> void:
	var packed: PackedScene = load("res://assets/prototypes/v4/lineage_battlewitch_v4.glb") as PackedScene
	assert_not_null(packed)
	var model: Node3D = packed.instantiate() as Node3D
	add_child_autofree(model)

	var anim: StorybookAnimator = StorybookAnimator.new()
	model.add_child(anim)
	anim.bind_model(model)

	assert_true(anim.has_skeletal_animations(), "Animator should bind real skeletal AnimationPlayer")
	assert_gt(anim.get_bound_part_count(), 20, "Animator should bind bones + 8 clips")

	anim.set_locomotion(8.5, true, true, false)
	anim._process(0.05)
	anim.trigger_cast_or_attack()
	anim._process(0.05)
	anim.trigger_hit_react()
	anim._process(0.05)
	anim.set_defeated(true)
	anim._process(0.05)
	assert_true(anim.is_defeated())


func test_terrain_perimeter_boundary_and_void_fall_recovery() -> void:
	var terrain: TerrainChunkBuilder = TerrainChunkBuilder.new()
	terrain.chunk_size = 64.0
	add_child_autofree(terrain)

	var boundary: StaticBody3D = terrain.get_node_or_null("PerimeterBoundary") as StaticBody3D
	assert_not_null(boundary, "TerrainChunkBuilder must build PerimeterBoundary")
	if boundary != null:
		assert_eq(boundary.get_child_count(), 4, "PerimeterBoundary must have 4 walls (N/S/E/W)")
		assert_eq(boundary.collision_layer, 1, "PerimeterBoundary must block player (Layer 1) without blocking camera")

	var center_h: float = terrain.get_height_at(0.0, 0.0)
	var rim_h: float = terrain.get_height_at(31.0, 0.0)
	assert_gt(rim_h, center_h + 4.0, "Outer rim should rise into natural canyon bluffs")

	var player_packed: PackedScene = load("res://player/wizard_player.tscn") as PackedScene
	var player: WizardController = player_packed.instantiate() as WizardController
	add_child_autofree(player)
	player.global_position = Vector3(2.0, -15.0, 2.0)
	player.recover_from_void_fall()
	assert_gt(player.global_position.y, -1.0, "Void-fall recovery must return player to safe ground")


func test_district_ambiance_decorator_populates_and_is_idempotent() -> void:
	var root: Node3D = Node3D.new()
	add_child_autofree(root)

	var dec1: DistrictAmbianceDecorator = DistrictAmbianceDecorator.decorate_district(root, &"bramble_market")
	assert_not_null(dec1)
	assert_gt(dec1.prop_count, 20, "DistrictAmbianceDecorator should populate rich biome props")

	var dec2: DistrictAmbianceDecorator = DistrictAmbianceDecorator.decorate_district(root, &"bramble_market")
	assert_eq(dec1, dec2, "decorate_district must be idempotent")
