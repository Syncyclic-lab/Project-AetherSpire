extends Node

const VOICE_POOL_SIZE: int = 12
const STEM_FADE_SPEED: float = 2.5
const SILENT_DB: float = -42.0
const ACTIVE_STEM_DB: float = -8.0

const STEM_PATHS: Dictionary = {
	&"exploration": "res://assets/audio/stem_exploration.wav",
	&"combat": "res://assets/audio/stem_combat.wav",
	&"boss": "res://assets/audio/stem_boss.wav",
}

const CAST_SFX_PATHS: Dictionary = {
	0: "res://assets/audio/sfx_cast_pyre.wav",
	1: "res://assets/audio/sfx_cast_frost.wav",
	2: "res://assets/audio/sfx_cast_tempest.wav",
	3: "res://assets/audio/sfx_cast_astral.wav",
}

const DEBRIS_SFX_PATHS: Dictionary = {
	0: "res://assets/audio/sfx_debris_wood.wav",
	1: "res://assets/audio/sfx_debris_masonry.wav",
	2: "res://assets/audio/sfx_debris_crystal.wav",
}

var current_intensity: StringName = &"exploration"
var _stem_players: Dictionary = {} # StringName -> AudioStreamPlayer
var _voice_pool: Array[AudioStreamPlayer3D] = []
var _voice_cursor: int = 0
var _is_headless: bool = false


func _ready() -> void:
	_is_headless = DisplayServer.get_name() == "headless"
	_setup_stems()
	_setup_voice_pool()

	EventBus.combat_intensity_changed.connect(set_intensity)
	EventBus.spell_cast_started.connect(_on_spell_cast_started)
	EventBus.elemental_combo_triggered.connect(_on_combo_triggered)
	EventBus.debris_impact_sound.connect(play_debris_foley)
	EventBus.prop_fractured.connect(_on_prop_fractured)


func _process(delta: float) -> void:
	var music_db_offset: float = linear_to_db(maxf(SettingsManager.music_volume, 0.0001))
	for state_key: Variant in _stem_players.keys():
		var state_id: StringName = state_key as StringName
		var player: AudioStreamPlayer = _stem_players[state_id] as AudioStreamPlayer
		if player == null:
			continue
		var target_db: float = (ACTIVE_STEM_DB + music_db_offset) if state_id == current_intensity else SILENT_DB
		player.volume_db = lerpf(player.volume_db, target_db, minf(delta * STEM_FADE_SPEED, 1.0))


func set_intensity(state: StringName) -> void:
	if STEM_PATHS.has(state):
		current_intensity = state


static func compute_velocity_db(speed: float) -> float:
	var clamped: float = clampf(speed, 1.5, 16.0)
	return lerpf(-16.0, 0.0, (clamped - 1.5) / (16.0 - 1.5))


func play_debris_foley(material_type: int, impact_speed: float, world_pos: Vector3) -> void:
	var path: String = str(DEBRIS_SFX_PATHS.get(material_type, DEBRIS_SFX_PATHS[0]))
	var vol_db: float = compute_velocity_db(impact_speed) + linear_to_db(maxf(SettingsManager.foley_volume, 0.0001))
	var pitch: float = randf_range(0.88, 1.16)
	_play_3d_one_shot(path, world_pos, vol_db, pitch)


func _on_spell_cast_started(_caster: Node3D, spell: SpellData, origin: Vector3) -> void:
	if spell == null:
		return
	var path: String = str(CAST_SFX_PATHS.get(int(spell.school), CAST_SFX_PATHS[0]))
	var sfx_offset: float = linear_to_db(maxf(SettingsManager.sfx_volume, 0.0001))
	_play_3d_one_shot(path, origin, -4.0 + sfx_offset, randf_range(0.94, 1.08))


func _on_combo_triggered(
	target: Node3D,
	_combo_id: StringName,
	_source_status: StringName,
	_trigger_school: SpellData.School,
	_bonus_damage: float
) -> void:
	var pos: Vector3 = target.global_position if target != null else Vector3.ZERO
	_play_3d_one_shot("res://assets/audio/sfx_combo_burst.wav", pos, -1.5, 1.0)


func _on_prop_fractured(_prop_id: StringName, world_pos: Vector3, _shard_count: int, material_type: int) -> void:
	play_debris_foley(material_type, 12.0, world_pos)


func _play_3d_one_shot(stream_path: String, world_pos: Vector3, volume_db: float, pitch_scale: float) -> void:
	if _is_headless or _voice_pool.is_empty():
		return
	if not ResourceLoader.exists(stream_path):
		return
	var stream: AudioStream = load(stream_path) as AudioStream
	if stream == null:
		return
	var voice: AudioStreamPlayer3D = _voice_pool[_voice_cursor]
	_voice_cursor = (_voice_cursor + 1) % _voice_pool.size()
	voice.global_position = world_pos
	voice.stream = stream
	voice.volume_db = volume_db
	voice.pitch_scale = pitch_scale
	voice.play()


func _setup_stems() -> void:
	for state_key: Variant in STEM_PATHS.keys():
		var state_id: StringName = state_key as StringName
		var path: String = str(STEM_PATHS[state_id])
		var player: AudioStreamPlayer = AudioStreamPlayer.new()
		player.name = "Stem_" + String(state_id)
		player.volume_db = ACTIVE_STEM_DB if state_id == current_intensity else SILENT_DB
		if ResourceLoader.exists(path):
			var wav: AudioStreamWAV = load(path) as AudioStreamWAV
			if wav != null:
				wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
				player.stream = wav
		add_child(player)
		if not _is_headless and player.stream != null:
			player.play()
		_stem_players[state_id] = player


func _setup_voice_pool() -> void:
	for i: int in range(VOICE_POOL_SIZE):
		var p3d: AudioStreamPlayer3D = AudioStreamPlayer3D.new()
		p3d.name = "Voice3D_%02d" % i
		p3d.max_distance = 36.0
		add_child(p3d)
		_voice_pool.append(p3d)
