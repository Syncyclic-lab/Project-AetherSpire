extends GutTest

const EXPECTED_ASSETS: Array[String] = [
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
	# 6 World Ambiance Props
	"res://assets/environment/gnarled_fantasy_tree.glb",
	"res://assets/environment/giant_glow_mushroom_cluster.glb",
	"res://assets/environment/mossy_boulder_cliff.glb",
	"res://assets/environment/storybook_lamp_post.glb",
	"res://assets/environment/floating_sky_island.glb",
	"res://assets/environment/stone_garden_wall_arch.glb",
]


func test_all_storybook_glb_assets_load() -> void:
	for path: String in EXPECTED_ASSETS:
		var packed: PackedScene = load(path) as PackedScene
		assert_not_null(packed, "Expected storybook GLB to import & load: " + path)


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

	# Restore original state
	GameState.set_lineage(orig_lineage)
	GameState.set_dye_palette(orig_dye)


func test_storybook_animator_indexes_and_transitions() -> void:
	var packed: PackedScene = load("res://assets/prototypes/v4/lineage_battlewitch_v4.glb") as PackedScene
	assert_not_null(packed)
	var model: Node3D = packed.instantiate() as Node3D
	add_child_autofree(model)

	var anim: StorybookAnimator = StorybookAnimator.new()
	model.add_child(anim)
	anim.bind_model(model)

	anim.set_locomotion(0.85, false, true, false)
	anim.trigger_cast_or_attack()
	anim._process(0.05)
	assert_gt(anim.get_bound_part_count(), 0, "Animator should bind named character parts")

	anim.trigger_hit_react()
	anim._process(0.05)
	anim.set_defeated(true)
	anim._process(0.05)
	assert_true(anim.is_defeated())


func test_district_ambiance_decorator_populates_and_is_idempotent() -> void:
	var root: Node3D = Node3D.new()
	add_child_autofree(root)

	var dec1: DistrictAmbianceDecorator = DistrictAmbianceDecorator.decorate_district(root, &"bramble_market")
	assert_not_null(dec1)
	assert_gt(dec1.prop_count, 20, "DistrictAmbianceDecorator should populate rich biome props")

	var dec2: DistrictAmbianceDecorator = DistrictAmbianceDecorator.decorate_district(root, &"bramble_market")
	assert_eq(dec1, dec2, "decorate_district must be idempotent")
