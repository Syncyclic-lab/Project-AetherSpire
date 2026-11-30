extends GutTest


func after_each() -> void:
	SettingsManager.reset_defaults()
	SettingsManager.save_settings()


func test_settings_manager_save_load_and_defaults() -> void:
	SettingsManager.fov = 78.0
	SettingsManager.invert_y = true
	SettingsManager.music_volume = 0.45
	SettingsManager.fps_cap = 120
	assert_true(SettingsManager.save_settings())

	SettingsManager.fov = 60.0
	SettingsManager.invert_y = false
	SettingsManager.music_volume = 0.9
	SettingsManager.fps_cap = 60

	assert_true(SettingsManager.load_settings())
	assert_almost_eq(SettingsManager.fov, 78.0, 0.01)
	assert_true(SettingsManager.invert_y)
	assert_almost_eq(SettingsManager.music_volume, 0.45, 0.01)
	assert_eq(SettingsManager.fps_cap, 120)


func test_platform_bridge_achievements_and_oss_fallback() -> void:
	assert_eq(PlatformBridge.ACHIEVEMENTS.size(), 12)
	assert_false(PlatformBridge.is_steam_active, "Headless OSS build defaults to Standalone OSS backend")
	PlatformBridge.unlocked_achievements.clear()
	assert_true(PlatformBridge.unlock_achievement(&"ach_first_cast"))
	assert_true(PlatformBridge.is_achievement_unlocked(&"ach_first_cast"))
	assert_false(PlatformBridge.unlock_achievement(&"ach_first_cast"), "Duplicate unlock returns false")


func test_title_pause_and_settings_scenes_instantiate_cleanly() -> void:
	var scene_paths: Array[String] = [
		"res://ui/title_screen.tscn",
		"res://ui/pause_menu_ui.tscn",
		"res://ui/settings_menu_ui.tscn",
		"res://world/aetherspire_world.tscn",
	]
	for p: String in scene_paths:
		var packed: PackedScene = load(p) as PackedScene
		assert_not_null(packed, "Failed to load scene: " + p)
		var inst: Node = add_child_autofree(packed.instantiate())
		assert_not_null(inst, "Failed to instantiate scene: " + p)


func test_single_exe_export_safety_zero_gdextensions() -> void:
	assert_false(FileAccess.file_exists("res://addons/terrain_3d/terrain.gdextension"), "Zero native GDExtension DLLs allowed in single-EXE release")
	assert_eq(SpellRegistry.get_all_spells().size(), 44)
	assert_eq(ItemRegistry.get_all_items().size(), 126)
	assert_eq(QuestManager.get_all_quests().size(), 57)
