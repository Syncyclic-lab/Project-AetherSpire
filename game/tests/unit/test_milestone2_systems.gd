extends GutTest


func test_environmental_hazards_burn_and_freeze_reactions() -> void:
	var vines_scene: PackedScene = load("res://world/destruction/burnable_vines.tscn") as PackedScene
	var vines: EnvironmentalHazard = add_child_autofree(vines_scene.instantiate()) as EnvironmentalHazard

	assert_false(vines.apply_spell_impact(Vector3.ZERO, 10.0, SpellData.School.FROST, 20.0))
	assert_false(vines.is_cleared)
	assert_true(vines.apply_spell_impact(Vector3.ZERO, 10.0, SpellData.School.PYRE, 20.0))
	assert_true(vines.is_cleared)
	assert_eq(vines.collision_layer, 0)

	var canal_scene: PackedScene = load("res://world/destruction/freezeable_canal.tscn") as PackedScene
	var canal: EnvironmentalHazard = add_child_autofree(canal_scene.instantiate()) as EnvironmentalHazard

	assert_false(canal.is_frozen)
	assert_true(canal.apply_spell_impact(Vector3.ZERO, 10.0, SpellData.School.FROST, 20.0))
	assert_true(canal.is_frozen)
	assert_true((canal.collision_layer & 1) != 0, "Frozen water must become walkable WorldStatic")

	assert_true(canal.apply_spell_impact(Vector3.ZERO, 10.0, SpellData.School.PYRE, 20.0))
	assert_false(canal.is_frozen, "Pyre spell must thaw frozen canal")


func test_wizard_ik_rig_configures_godot_47_ik_modifiers() -> void:
	var rig: WizardIKRig = add_child_autofree(WizardIKRig.new()) as WizardIKRig
	assert_gte(rig.get_bone_count(), 12, "WizardIKRig must construct humanoid skeleton bones")
	assert_not_null(rig.right_arm_ik, "RightArmIK TwoBoneIK3D must be configured")
	assert_not_null(rig.left_foot_ik, "LeftFootIK TwoBoneIK3D must be configured")
	assert_not_null(rig.right_foot_ik, "RightFootIK TwoBoneIK3D must be configured")
	assert_not_null(rig.head_look_at, "HeadLookAt LookAtModifier3D must be configured")
	rig.set_aim_world_target(Vector3(0.0, 2.0, -10.0), true)
	rig.trigger_cast_recoil()
	assert_true(true)


func test_audio_manager_intensity_and_velocity_foley_curve() -> void:
	AudioManager.set_intensity(&"combat")
	assert_eq(AudioManager.current_intensity, &"combat")
	AudioManager.set_intensity(&"boss")
	assert_eq(AudioManager.current_intensity, &"boss")
	AudioManager.set_intensity(&"exploration")
	assert_eq(AudioManager.current_intensity, &"exploration")

	var quiet_db: float = AudioManager.compute_velocity_db(2.0)
	var loud_db: float = AudioManager.compute_velocity_db(14.0)
	assert_gt(loud_db, quiet_db, "Faster Jolt debris impacts must map to louder dB")


func test_spell_caster_assign_spell_to_slot() -> void:
	var caster: SpellCaster = add_child_autofree(SpellCaster.new()) as SpellCaster
	var mythic: SpellData = SpellRegistry.get_by_id(&"astral_supernova_nova")
	assert_not_null(mythic)
	assert_true(caster.assign_spell_to_slot(2, mythic))
	caster.select_slot(2)
	assert_eq(caster.get_active_spell(), mythic)
