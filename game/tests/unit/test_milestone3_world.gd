extends GutTest


func before_each() -> void:
	GameState.current_district = &"sunspire_academy"
	GameState.world_time_hour = 17.5
	GameState.discovered_waystones = [&"sunspire_academy"]


func test_all_six_districts_load_with_valid_scenes() -> void:
	var streamer: DistrictStreamer = add_child_autofree(DistrictStreamer.new()) as DistrictStreamer
	var districts: Array[DistrictData] = streamer.get_all_districts()
	assert_eq(districts.size(), 6, "Open world must register all 6 districts")

	var seen_ids: Dictionary = {}
	for d: DistrictData in districts:
		assert_not_null(d)
		assert_ne(d.id, &"")
		assert_false(seen_ids.has(d.id), "Duplicate district id: " + String(d.id))
		seen_ids[d.id] = true
		assert_true(ResourceLoader.exists(d.scene_path), "Missing district scene: " + d.scene_path)


func test_terrain_chunk_builder_generates_mesh_and_heightmap_collision() -> void:
	var chunk: TerrainChunkBuilder = add_child_autofree(TerrainChunkBuilder.new()) as TerrainChunkBuilder
	assert_not_null(chunk.mesh_instance, "TerrainChunkBuilder must create MeshInstance3D")
	assert_not_null(chunk.mesh_instance.mesh, "TerrainChunkBuilder must generate ArrayMesh")
	assert_gt(chunk.mesh_instance.mesh.get_surface_count(), 0)

	assert_not_null(chunk.collision_shape, "TerrainChunkBuilder must create CollisionShape3D")
	var hm: HeightMapShape3D = chunk.collision_shape.shape as HeightMapShape3D
	assert_not_null(hm, "Collision shape must be built-in HeightMapShape3D (zero external DLLs)")
	assert_gt(hm.map_width, 4)
	assert_gt(hm.map_depth, 4)
	assert_eq(hm.map_data.size(), hm.map_width * hm.map_depth)


func test_district_streamer_loads_and_switches_districts() -> void:
	var streamer: DistrictStreamer = add_child_autofree(DistrictStreamer.new()) as DistrictStreamer
	var first: Node3D = streamer.load_district_immediate(&"sunspire_academy")
	assert_not_null(first)
	assert_eq(streamer.active_district_id, &"sunspire_academy")

	var second: Node3D = streamer.load_district_immediate(&"bramble_market")
	assert_not_null(second)
	assert_eq(streamer.active_district_id, &"bramble_market")
	assert_true(GameState.is_waystone_discovered(&"bramble_market"))

	var sixth: Node3D = streamer.load_district_immediate(&"shattered_observatory")
	assert_not_null(sixth)
	assert_eq(streamer.active_district_id, &"shattered_observatory")


func test_day_night_cycle_phases_and_npc_schedule() -> void:
	assert_eq(DayNightCycle.get_phase_name(6.5), &"dawn")
	assert_eq(DayNightCycle.get_phase_name(12.0), &"day")
	assert_eq(DayNightCycle.get_phase_name(18.0), &"twilight")
	assert_eq(DayNightCycle.get_phase_name(23.0), &"night")

	var npc_scene: PackedScene = load("res://world/systems/scheduled_npc.tscn") as PackedScene
	var npc: ScheduledNPC = add_child_autofree(npc_scene.instantiate()) as ScheduledNPC
	var cycle: DayNightCycle = add_child_autofree(DayNightCycle.new()) as DayNightCycle

	cycle.set_time_hour(12.0)
	assert_eq(npc.current_activity, &"tending_post")
	cycle.set_time_hour(22.5)
	assert_eq(npc.current_activity, &"lantern_watch")


func test_waystone_discovery_and_save_roundtrip() -> void:
	assert_true(GameState.discover_waystone(&"clockwork_canal", "Clockwork Canal"))
	assert_false(GameState.discover_waystone(&"clockwork_canal", "Clockwork Canal"), "Duplicate discovery returns false")
	GameState.world_time_hour = 9.25

	var saved: Dictionary = GameState.to_save_dict()
	GameState.discovered_waystones.clear()
	GameState.world_time_hour = 0.0

	GameState.from_save_dict(saved)
	assert_true(GameState.is_waystone_discovered(&"clockwork_canal"))
	assert_almost_eq(GameState.world_time_hour, 9.25, 0.01)
