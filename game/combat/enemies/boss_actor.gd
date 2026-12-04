class_name BossActor
extends EnemyActor

@export var boss_profile: BossProfile

var current_phase: int = 1
var max_phases: int = 3
var _boss_engaged: bool = false


func _ready() -> void:
	if boss_profile != null:
		profile = boss_profile
		max_phases = boss_profile.phase_thresholds.size() + 1
	respawn_delay_sec = -1.0 # Bosses do not auto-respawn immediately
	super._ready()
	add_to_group(&"bosses")
	var vis: Node3D = get_node_or_null("VisualRoot") as Node3D
	if vis != null:
		var boss_scale: float = maxf(vis.scale.x, 1.55)
		vis.scale = Vector3.ONE * boss_scale


func get_effective_attack_damage() -> float:
	var base: float = super.get_effective_attack_damage()
	return base * (1.0 + float(current_phase - 1) * 0.22)


func _apply_damage(
	amount: float,
	school: SpellData.School,
	is_crit: bool,
	knockback: Vector3
) -> void:
	if not _boss_engaged and is_inside_tree():
		_boss_engaged = true
		EventBus.combat_intensity_changed.emit(&"boss")

	super._apply_damage(amount, school, is_crit, knockback * 0.25)

	if not is_defeated and boss_profile != null:
		var hp_ratio: float = current_hp / maxf(max_hp, 1.0)
		var target_phase: int = 1
		for threshold: float in boss_profile.phase_thresholds:
			if hp_ratio <= threshold:
				target_phase += 1
		if target_phase > current_phase:
			current_phase = target_phase
			_trigger_phase_arena_shockwave()
		if is_inside_tree():
			EventBus.boss_phase_changed.emit(
				boss_profile.display_name,
				current_phase,
				max_phases,
				current_hp,
				max_hp
			)


func _trigger_phase_arena_shockwave() -> void:
	if boss_profile == null or not is_inside_tree():
		return
	var radius: float = boss_profile.arena_fracture_radius
	for node: Node in get_tree().get_nodes_in_group(&"destructible_props"):
		var prop: DestructibleProp = node as DestructibleProp
		if prop != null and not prop.is_fractured:
			if prop.global_position.distance_to(global_position) <= radius:
				prop.apply_spell_impact(
					global_position,
					28.0,
					boss_profile.school_affinity,
					60.0
				)


func _roll_defeat_loot() -> ItemData:
	if boss_profile != null and boss_profile.guaranteed_mythic_item_id != &"":
		var mythic: ItemData = ItemRegistry.get_by_id(boss_profile.guaranteed_mythic_item_id)
		if mythic != null:
			return mythic
	return ItemRegistry.roll_loot_drop(profile.base_level if profile != null else 10, ItemData.Rarity.MYTHIC)


func _on_defeated() -> void:
	super._on_defeated()
	if boss_profile != null and is_inside_tree():
		EventBus.boss_defeated.emit(boss_profile.id, boss_profile.display_name)
		EventBus.combat_intensity_changed.emit(&"exploration")
