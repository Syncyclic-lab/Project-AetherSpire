extends GutTest


func after_each() -> void:
	DebrisPool.clear_all()


func test_destructible_prop_fractures_above_threshold_and_enforces_pool() -> void:
	var crate_scene: PackedScene = load("res://world/destruction/wood_crate_prop.tscn") as PackedScene
	var crate: DestructibleProp = add_child_autofree(crate_scene.instantiate()) as DestructibleProp

	# Light tap below threshold & below HP should crack, not fracture
	var fractured_early: bool = crate.apply_spell_impact(
		Vector3.ZERO,
		2.0,
		SpellData.School.FROST,
		5.0
	)
	assert_false(fractured_early, "Low-force hit should not fracture immediately")
	assert_true(crate.is_chilled, "Frost hit should chill freezeable prop")

	# Follow-up hit benefits from brittle 2x multiplier and fractures
	var fractured_now: bool = crate.apply_spell_impact(
		Vector3.ZERO,
		8.0,
		SpellData.School.TEMPEST,
		20.0
	)
	assert_true(fractured_now, "Brittle chilled prop should fracture on follow-up hit")
	assert_gt(DebrisPool.get_active_count(), 0, "DebrisPool should track spawned shards")


func test_debris_pool_evicts_excess_shards() -> void:
	for i: int in range(DebrisPool.MAX_ACTIVE_DEBRIS + 20):
		var rb: RigidBody3D = add_child_autofree(RigidBody3D.new()) as RigidBody3D
		DebrisPool.register_shard(rb, 10.0)

	# Process one dissolve cycle to allow eviction
	DebrisPool._process(1.0)
	assert_lte(
		DebrisPool.get_active_count(),
		DebrisPool.MAX_ACTIVE_DEBRIS,
		"DebrisPool must never exceed MAX_ACTIVE_DEBRIS after eviction"
	)
