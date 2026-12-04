class_name EnemyActor
extends DamageableTarget

enum AIState { IDLE, CHASE, TELEGRAPH, ATTACK, RECOVER }

@export var profile: EnemyProfile
@export var aggro_radius: float = 16.0
@export var faction_alert_radius: float = 12.0

var ai_state: AIState = AIState.IDLE
var _state_timer: float = 0.0
var _aggro_target: Node3D = null
var _telegraph_ring: MeshInstance3D = null
var _animator: StorybookAnimator = null


func _ready() -> void:
	_apply_profile()
	super._ready()
	add_to_group(&"enemies")
	_telegraph_ring = get_node_or_null("TelegraphRing") as MeshInstance3D
	if _telegraph_ring != null:
		_telegraph_ring.visible = false
	_mount_storybook_enemy_model()


func _mount_storybook_enemy_model() -> void:
	var vis: Node3D = get_node_or_null("VisualRoot") as Node3D
	if vis == null:
		return
	for legacy_name: String in ["Torso", "Core", "Head", "BodyMesh"]:
		var legacy: Node3D = vis.get_node_or_null(legacy_name) as Node3D
		if legacy != null:
			legacy.visible = false

	var pid: String = String(profile.id).to_lower() if profile != null else ""
	var model_path: String = "res://assets/characters/enemy_cinder_sentinel_v4.glb"
	if pid.contains("briar") or pid.contains("sylva") or pid.contains("vine") or pid.contains("frost") or pid.contains("vespera") or pid.contains("glacier"):
		model_path = "res://assets/characters/enemy_briar_stalker_v4.glb"
	elif pid.contains("void") or pid.contains("wraith") or pid.contains("astral") or pid.contains("malakor") or pid.contains("star"):
		model_path = "res://assets/characters/enemy_void_wraith_v4.glb"
	elif profile != null:
		match profile.school_affinity:
			SpellData.School.FROST:
				model_path = "res://assets/characters/enemy_briar_stalker_v4.glb"
			SpellData.School.ASTRAL:
				model_path = "res://assets/characters/enemy_void_wraith_v4.glb"
			_:
				model_path = "res://assets/characters/enemy_cinder_sentinel_v4.glb"

	var packed: PackedScene = load(model_path) as PackedScene
	if packed == null:
		return
	var inst: Node3D = packed.instantiate() as Node3D
	if inst == null:
		return
	inst.name = "StorybookEnemyModel"
	vis.add_child(inst)
	var tint: Color = Color.WHITE.lerp(profile.primary_color.lightened(0.40), 0.25) if profile != null else Color.WHITE
	StorybookStyleLibrary.apply_inked_style(inst, true, tint)

	_animator = StorybookAnimator.new()
	_animator.name = "StorybookAnimator"
	add_child(_animator)
	_animator.bind_model(inst)


func _physics_process(delta: float) -> void:
	super._physics_process(delta)
	if is_defeated or profile == null:
		return
	_tick_ai(delta)


func apply_spell_hit(
	spell: SpellData,
	spell_power: float,
	crit_chance: float,
	hit_dir: Vector3
) -> float:
	if is_defeated or spell == null:
		return 0.0

	var school_mult: float = get_school_damage_multiplier(spell.school)
	var is_crit: bool = randf() < crit_chance
	var raw_damage: float = spell.get_scaled_damage(spell_power) * school_mult
	if is_crit:
		raw_damage *= 1.5

	var combo_info: Dictionary = status_component.process_spell_hit(self, spell)
	var combo_bonus: float = float(combo_info.get("bonus_damage", 0.0))
	var total_damage: float = raw_damage + combo_bonus

	_alert_faction_allies()
	if _animator != null:
		_animator.trigger_hit_react()
	_apply_damage(total_damage, spell.school, is_crit, hit_dir * 5.0)
	return total_damage


func get_school_damage_multiplier(incoming_school: SpellData.School) -> float:
	if profile == null:
		return 1.0
	if incoming_school == profile.weak_school:
		return 1.35
	if incoming_school == profile.school_affinity:
		return 0.75
	return 1.0


func alert_from_ally(target_node: Node3D) -> void:
	if not is_defeated and target_node != null:
		_aggro_target = target_node
		if ai_state == AIState.IDLE:
			ai_state = AIState.CHASE


func _tick_ai(delta: float) -> void:
	if _aggro_target == null or not is_instance_valid(_aggro_target):
		_aggro_target = _find_player_in_range(aggro_radius)

	if _aggro_target == null:
		ai_state = AIState.IDLE
		if _telegraph_ring != null:
			_telegraph_ring.visible = false
		return

	var to_player: Vector3 = _aggro_target.global_position - global_position
	var flat_dist: float = Vector2(to_player.x, to_player.z).length()

	match ai_state:
		AIState.IDLE:
			if flat_dist <= aggro_radius:
				ai_state = AIState.CHASE
		AIState.CHASE:
			if flat_dist <= profile.attack_range:
				ai_state = AIState.TELEGRAPH
				_state_timer = profile.telegraph_sec
				if _telegraph_ring != null:
					_telegraph_ring.visible = true
			else:
				var dir: Vector3 = Vector3(to_player.x, 0.0, to_player.z).normalized()
				velocity.x = dir.x * profile.move_speed
				velocity.z = dir.z * profile.move_speed
				rotation.y = lerp_angle(rotation.y, atan2(-dir.x, -dir.z), delta * 8.0)
		AIState.TELEGRAPH:
			_state_timer -= delta
			if _animator != null:
				_animator.set_telegraphing(true)
			if _telegraph_ring != null:
				var pulse: float = 1.0 + 0.15 * sin(float(Time.get_ticks_msec()) * 0.025)
				_telegraph_ring.scale = Vector3(pulse, 1.0, pulse)
			if _state_timer <= 0.0:
				ai_state = AIState.ATTACK
		AIState.ATTACK:
			if _animator != null:
				_animator.set_telegraphing(false)
				_animator.trigger_cast_or_attack()
			if _telegraph_ring != null:
				_telegraph_ring.visible = false
			if flat_dist <= profile.attack_range + 1.5:
				GameState.apply_player_damage(get_effective_attack_damage())
			ai_state = AIState.RECOVER
			_state_timer = profile.attack_cooldown_sec
		AIState.RECOVER:
			_state_timer -= delta
			if _state_timer <= 0.0:
				ai_state = AIState.CHASE

	if _animator != null:
		var spd: float = Vector2(velocity.x, velocity.z).length()
		_animator.set_locomotion(spd, false, is_on_floor(), false)
		if ai_state != AIState.TELEGRAPH:
			_animator.set_telegraphing(false)


func get_effective_attack_damage() -> float:
	return profile.attack_damage if profile != null else 12.0


func _on_defeated() -> void:
	if _animator != null:
		_animator.set_telegraphing(false)
		_animator.set_defeated(true)
	if _telegraph_ring != null:
		_telegraph_ring.visible = false
	ai_state = AIState.IDLE
	super._on_defeated()
	if profile != null and is_inside_tree():
		GameState.add_gold(profile.gold_reward)
		var dropped: ItemData = _roll_defeat_loot()
		if dropped != null:
			GameState.add_to_inventory(dropped)
		EventBus.loot_dropped.emit(dropped, profile.gold_reward, global_position)


func _roll_defeat_loot() -> ItemData:
	if profile == null:
		return null
	return ItemRegistry.roll_loot_drop(profile.base_level, 0)


func _alert_faction_allies() -> void:
	if profile == null or not is_inside_tree():
		return
	var player: Node3D = get_tree().get_first_node_in_group(&"player") as Node3D
	if player == null:
		return
	_aggro_target = player
	for node: Node in get_tree().get_nodes_in_group(&"enemies"):
		var ally: EnemyActor = node as EnemyActor
		if ally != null and ally != self and ally.profile != null:
			if ally.profile.faction == profile.faction:
				if ally.global_position.distance_to(global_position) <= faction_alert_radius:
					ally.alert_from_ally(player)


func _find_player_in_range(radius: float) -> Node3D:
	if not is_inside_tree():
		return null
	var player: Node3D = get_tree().get_first_node_in_group(&"player") as Node3D
	if player != null and player.global_position.distance_to(global_position) <= radius:
		return player
	return null


func _apply_profile() -> void:
	if profile == null:
		return
	display_name = "%s (Lv %d)" % [profile.display_name, profile.base_level]
	max_hp = profile.max_hp
	current_hp = max_hp
	xp_reward = profile.xp_reward
	var vis: Node3D = get_node_or_null("VisualRoot") as Node3D
	if vis != null:
		vis.scale = Vector3.ONE * profile.scale_factor
		var torso: MeshInstance3D = vis.get_node_or_null("Torso") as MeshInstance3D
		if torso != null:
			var pmat: StandardMaterial3D = StandardMaterial3D.new()
			pmat.albedo_color = profile.primary_color
			pmat.roughness = 0.6
			torso.material_override = pmat
		var core: MeshInstance3D = vis.get_node_or_null("Core") as MeshInstance3D
		if core != null:
			var amat: StandardMaterial3D = StandardMaterial3D.new()
			amat.albedo_color = profile.accent_color
			amat.emission_enabled = true
			amat.emission = profile.accent_color
			amat.emission_energy_multiplier = 2.4
			core.material_override = amat
