extends GutTest

const ENEMY_PATHS: Array[String] = [
	"res://rpg/data/enemies/enemy_academy_sentinel.tres",
	"res://rpg/data/enemies/enemy_rogue_tome_swarm.tres",
	"res://rpg/data/enemies/enemy_bramble_briarling.tres",
	"res://rpg/data/enemies/enemy_market_mimic_crate.tres",
	"res://rpg/data/enemies/enemy_clockwork_automaton.tres",
	"res://rpg/data/enemies/enemy_canal_steam_drake.tres",
	"res://rpg/data/enemies/enemy_frostglass_wisp.tres",
	"res://rpg/data/enemies/enemy_glacier_prism_golem.tres",
	"res://rpg/data/enemies/enemy_cinder_imp.tres",
	"res://rpg/data/enemies/enemy_obsidian_kiln_brute.tres",
	"res://rpg/data/enemies/enemy_void_acolyte.tres",
	"res://rpg/data/enemies/enemy_starlight_stalker.tres",
]

const BOSS_PATHS: Array[String] = [
	"res://rpg/data/bosses/boss_bramble_matriarch.tres",
	"res://rpg/data/bosses/boss_arch_artificer_chronos.tres",
	"res://rpg/data/bosses/boss_glacier_sovereign.tres",
	"res://rpg/data/bosses/boss_ignis_colossus.tres",
	"res://rpg/data/bosses/boss_fractured_archon.tres",
]


func before_each() -> void:
	GameState.level = 1
	GameState.xp = 0
	GameState.gold = 50
	GameState.mastery_points = 2
	GameState.school_mastery_ranks = { 0: 0, 1: 0, 2: 0, 3: 0 }
	GameState.inventory.clear()
	GameState.equipped_items.clear()
	GameState.active_buffs.clear()
	GameState.shield_hp = 0.0
	GameState.recalculate_and_clamp_resources(true)


func after_each() -> void:
	DebrisPool.clear_all()
	GameState.active_buffs.clear()
	GameState.shield_hp = 0.0


func test_item_registry_loads_126_items_across_all_slots_and_rarities() -> void:
	ItemRegistry.reload_catalog()
	var items: Array[ItemData] = ItemRegistry.get_all_items()
	assert_gte(items.size(), 120, "Must have at least 120 gear items")
	assert_eq(items.size(), 126, "Expected 126 ItemData resources")

	var slots_seen: Dictionary = {}
	var rarities_seen: Dictionary = {}
	for it: ItemData in items:
		slots_seen[int(it.slot)] = true
		rarities_seen[int(it.rarity)] = true
	assert_eq(slots_seen.size(), 5, "All 5 equipment slots must be populated")
	assert_eq(rarities_seen.size(), 5, "All 5 rarity tiers must be populated")


func test_mastery_tree_and_inventory_save_roundtrip() -> void:
	assert_true(GameState.invest_mastery_point(SpellData.School.PYRE))
	assert_eq(GameState.get_school_mastery_rank(SpellData.School.PYRE), 1)
	assert_almost_eq(GameState.get_school_damage_multiplier(SpellData.School.PYRE), 1.08, 0.001)
	assert_lt(GameState.get_school_mana_cost_multiplier(SpellData.School.PYRE), 1.0)

	var mythic: ItemData = ItemRegistry.get_by_id(&"mythic_astral_robe")
	assert_not_null(mythic)
	GameState.add_to_inventory(mythic)
	var saved: Dictionary = GameState.to_save_dict()

	GameState.school_mastery_ranks = { 0: 0, 1: 0, 2: 0, 3: 0 }
	GameState.inventory.clear()
	GameState.from_save_dict(saved)
	assert_eq(GameState.get_school_mastery_rank(SpellData.School.PYRE), 1)
	assert_eq(GameState.inventory.size(), 1)
	assert_eq(GameState.inventory[0].id, &"mythic_astral_robe")


func test_bestiary_12_enemy_families_and_5_bosses_load_cleanly() -> void:
	var families: Dictionary = {}
	for path: String in ENEMY_PATHS:
		var ep: EnemyProfile = load(path) as EnemyProfile
		assert_not_null(ep, "Failed to load EnemyProfile: " + path)
		families[ep.family_id] = true
	assert_eq(families.size(), 12, "Must have 12 distinct enemy families")

	for bpath: String in BOSS_PATHS:
		var bp: BossProfile = load(bpath) as BossProfile
		assert_not_null(bp, "Failed to load BossProfile: " + bpath)
		var mythic: ItemData = ItemRegistry.get_by_id(bp.guaranteed_mythic_item_id)
		assert_not_null(mythic, "Boss Mythic drop missing: " + String(bp.guaranteed_mythic_item_id))
		assert_eq(mythic.rarity, ItemData.Rarity.MYTHIC)


func test_enemy_actor_weakness_resistance_and_loot_drop() -> void:
	var enemy_scene: PackedScene = load("res://combat/enemies/enemy_actor.tscn") as PackedScene
	var enemy: EnemyActor = enemy_scene.instantiate() as EnemyActor
	enemy.profile = load("res://rpg/data/enemies/enemy_glacier_prism_golem.tres") as EnemyProfile
	add_child_autofree(enemy)

	assert_almost_eq(enemy.get_school_damage_multiplier(SpellData.School.TEMPEST), 1.35, 0.001)
	assert_almost_eq(enemy.get_school_damage_multiplier(SpellData.School.FROST), 0.75, 0.001)

	var gold_before: int = GameState.gold
	var bolt: SpellData = SpellRegistry.get_by_id(&"tempest_arc_beam")
	enemy.apply_spell_hit(bolt, 9999.0, 0.0, Vector3.FORWARD)
	assert_true(enemy.is_defeated)
	assert_gt(GameState.gold, gold_before)
	assert_gt(GameState.inventory.size(), 0)


func test_boss_actor_three_phases_arena_fracture_and_mythic_drop() -> void:
	var crate_scene: PackedScene = load("res://world/destruction/wood_crate_prop.tscn") as PackedScene
	var crate: DestructibleProp = add_child_autofree(crate_scene.instantiate()) as DestructibleProp
	crate.global_position = Vector3(2.0, 0.0, 0.0)

	var boss_scene: PackedScene = load("res://combat/enemies/boss_actor.tscn") as PackedScene
	var boss: BossActor = boss_scene.instantiate() as BossActor
	boss.boss_profile = load("res://rpg/data/bosses/boss_bramble_matriarch.tres") as BossProfile
	add_child_autofree(boss)

	assert_eq(boss.current_phase, 1)
	var spell: SpellData = SpellRegistry.get_by_id(&"pyre_ember_bolt")
	# Drop below 66% -> Phase 2 + arena fracture shockwave
	boss._apply_damage(boss.max_hp * 0.40, SpellData.School.PYRE, false, Vector3.ZERO)
	assert_eq(boss.current_phase, 2)
	assert_true(crate.is_fractured, "Boss phase transition shockwave must fracture nearby arena props")

	# Drop below 33% -> Phase 3
	boss._apply_damage(boss.max_hp * 0.35, SpellData.School.PYRE, false, Vector3.ZERO)
	assert_eq(boss.current_phase, 3)

	# Finish boss -> guaranteed Mythic drop
	boss.apply_spell_hit(spell, 99999.0, 0.0, Vector3.FORWARD)
	assert_true(boss.is_defeated)
	var got_mythic: bool = false
	for item: ItemData in GameState.inventory:
		if item.id == &"mythic_bramble_crown_hat":
			got_mythic = true
	assert_true(got_mythic, "Defeating Bramble Matriarch must drop guaranteed Mythic crown")
