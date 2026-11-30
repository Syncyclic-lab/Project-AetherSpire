class_name SpellCaster
extends Node

const STARTER_SPELL_PATHS: Array[String] = [
	"res://spells/data/pyre_ember_bolt.tres",
	"res://spells/data/frost_glacier_lance.tres",
	"res://spells/data/tempest_arc_beam.tres",
	"res://spells/data/astral_star_orb.tres",
	"res://spells/data/pyre_cinder_nova.tres",
	"res://spells/data/frost_rime_zone.tres",
	"res://spells/data/tempest_storm_burst.tres",
	"res://spells/data/astral_gravity_well.tres",
]

const PROJECTILE_SCENE_PATH: String = "res://spells/vfx/spell_projectile.tscn"
const BEAM_SCENE_PATH: String = "res://spells/vfx/spell_beam.tscn"
const NOVA_SCENE_PATH: String = "res://spells/vfx/spell_nova.tscn"
const GROUND_ZONE_SCENE_PATH: String = "res://spells/vfx/spell_ground_zone.tscn"
const SIGIL_SCENE_PATH: String = "res://spells/vfx/ground_sigil.tscn"

var spell_catalog: Array[SpellData] = []
var active_slot_spells: Array[SpellData] = []
var active_slot_index: int = 0
var _cooldowns: Dictionary = {} # StringName -> float
var _hitstop_timer: float = 0.0


func _ready() -> void:
	_load_starter_catalog()
	select_slot(0)


func _process(delta: float) -> void:
	if _hitstop_timer > 0.0:
		_hitstop_timer -= delta
		if _hitstop_timer <= 0.0:
			Engine.time_scale = 1.0

	for i: int in range(active_slot_spells.size()):
		var spell: SpellData = active_slot_spells[i]
		if spell == null:
			continue
		var rem: float = float(_cooldowns.get(spell.id, 0.0))
		if rem > 0.0:
			rem = maxf(rem - delta, 0.0)
			_cooldowns[spell.id] = rem
			EventBus.spell_cooldown_updated.emit(i, rem, spell.cooldown_sec)


func get_active_spell() -> SpellData:
	if active_slot_index < 0 or active_slot_index >= active_slot_spells.size():
		return null
	return active_slot_spells[active_slot_index]


func select_slot(slot_index: int) -> void:
	if active_slot_spells.is_empty():
		return
	active_slot_index = clampi(slot_index, 0, active_slot_spells.size() - 1)
	var spell: SpellData = active_slot_spells[active_slot_index]
	EventBus.active_spell_slot_changed.emit(active_slot_index, spell)


func cycle_slot_variant(slot_index: int) -> void:
	if slot_index < 0 or slot_index >= active_slot_spells.size():
		return
	var current: SpellData = active_slot_spells[slot_index]
	if current == null:
		return
	var school_spells: Array[SpellData] = []
	for s: SpellData in spell_catalog:
		if s.school == current.school:
			school_spells.append(s)
	if school_spells.size() <= 1:
		return
	var idx: int = school_spells.find(current)
	var next_spell: SpellData = school_spells[(idx + 1) % school_spells.size()]
	active_slot_spells[slot_index] = next_spell
	if slot_index == active_slot_index:
		EventBus.active_spell_slot_changed.emit(active_slot_index, next_spell)


func try_cast_active(
	caster: Node3D,
	origin: Vector3,
	aim_target: Vector3,
	use_secondary_variant: bool = false
) -> bool:
	var spell: SpellData = get_active_spell()
	if use_secondary_variant:
		spell = _get_secondary_for_school(spell.school if spell != null else SpellData.School.PYRE)
	if spell == null:
		return false

	var remaining_cd: float = float(_cooldowns.get(spell.id, 0.0))
	if remaining_cd > 0.0:
		return false
	if not GameState.spend_mana(spell.mana_cost):
		return false

	_cooldowns[spell.id] = spell.cooldown_sec
	EventBus.spell_cast_started.emit(caster, spell, origin)
	_spawn_ground_sigil(caster, spell)
	_execute_delivery(caster, spell, origin, aim_target)
	EventBus.spell_cast_completed.emit(caster, spell, aim_target)
	return true


func trigger_hitstop(duration_sec: float = 0.045, scale: float = 0.2) -> void:
	if Engine.is_editor_hint() or DisplayServer.get_name() == "headless":
		return
	Engine.time_scale = scale
	_hitstop_timer = duration_sec


func _get_secondary_for_school(school: SpellData.School) -> SpellData:
	var current: SpellData = get_active_spell()
	for s: SpellData in spell_catalog:
		if s.school == school and s != current:
			return s
	return current


func _spawn_ground_sigil(caster: Node3D, spell: SpellData) -> void:
	if caster == null or not caster.is_inside_tree():
		return
	var packed: PackedScene = load(SIGIL_SCENE_PATH) as PackedScene
	if packed == null:
		return
	var sigil: Node3D = packed.instantiate() as Node3D
	if sigil == null:
		return
	var root_scene: Node = caster.get_tree().current_scene if caster.get_tree().current_scene != null else caster.get_parent()
	if root_scene == null:
		sigil.queue_free()
		return
	root_scene.add_child(sigil)
	sigil.global_position = caster.global_position + Vector3(0.0, 0.04, 0.0)
	if sigil.has_method("configure"):
		sigil.call("configure", SpellData.get_school_color(spell.school), 1.35)


func _execute_delivery(
	caster: Node3D,
	spell: SpellData,
	origin: Vector3,
	aim_target: Vector3
) -> void:
	var root_scene: Node = caster.get_tree().current_scene if caster.get_tree().current_scene != null else caster.get_parent()
	if root_scene == null:
		return
	var scene_path: String = spell.vfx_scene_path
	if scene_path == "":
		match spell.delivery:
			SpellData.DeliveryType.PROJECTILE:
				scene_path = PROJECTILE_SCENE_PATH
			SpellData.DeliveryType.BEAM:
				scene_path = BEAM_SCENE_PATH
			SpellData.DeliveryType.AOE_NOVA:
				scene_path = NOVA_SCENE_PATH
			_:
				scene_path = GROUND_ZONE_SCENE_PATH

	var packed: PackedScene = load(scene_path) as PackedScene
	if packed == null:
		return
	var vfx_node: Node3D = packed.instantiate() as Node3D
	if vfx_node == null:
		return
	root_scene.add_child(vfx_node)

	var direction: Vector3 = (aim_target - origin).normalized()
	if direction.length_squared() < 0.001:
		direction = -caster.global_transform.basis.z.normalized()

	if vfx_node.has_method("launch"):
		vfx_node.call(
			"launch",
			spell,
			caster,
			origin,
			direction,
			aim_target,
			GameState.get_spell_power(),
			GameState.get_crit_chance()
		)


func _load_starter_catalog() -> void:
	spell_catalog.clear()
	active_slot_spells.clear()
	for path: String in STARTER_SPELL_PATHS:
		var res: SpellData = load(path) as SpellData
		if res != null:
			spell_catalog.append(res)
			if not GameState.unlocked_spells.has(res.id):
				GameState.unlocked_spells.append(res.id)

	# Default hotbar: 1 spell per starter school (Pyre, Frost, Tempest, Astral)
	for school_idx: int in [
		SpellData.School.PYRE,
		SpellData.School.FROST,
		SpellData.School.TEMPEST,
		SpellData.School.ASTRAL,
	]:
		for s: SpellData in spell_catalog:
			if s.school == school_idx:
				active_slot_spells.append(s)
				break
