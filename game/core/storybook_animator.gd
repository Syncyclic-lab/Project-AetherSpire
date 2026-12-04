class_name StorybookAnimator
extends Node

const LOOP_ANIMS: Array[StringName] = [&"Idle", &"Walk", &"Run", &"Jump", &"Dash"]

var _model_root: Node3D = null
var _anim_player: AnimationPlayer = null
var _skeleton: Skeleton3D = null
var _base_root_pos: Vector3 = Vector3.ZERO
var _base_root_scale: Vector3 = Vector3.ONE

var _current_anim: StringName = &""
var _time: float = 0.0
var _speed: float = 0.0
var _is_sprinting: bool = false
var _is_grounded: bool = true
var _is_dashing: bool = false
var _is_telegraphing: bool = false
var _is_defeated: bool = false
var _cast_timer: float = 0.0
var _hit_timer: float = 0.0
var _npc_activity: StringName = &""


func bind_model(model_root: Node3D) -> void:
	_model_root = model_root
	_anim_player = null
	_skeleton = null
	_current_anim = &""

	if _model_root == null:
		return

	_base_root_pos = _model_root.position
	_base_root_scale = _model_root.scale
	_anim_player = _model_root.find_child("AnimationPlayer", true, false) as AnimationPlayer
	_skeleton = _model_root.find_child("Skeleton3D", true, false) as Skeleton3D

	if _anim_player != null:
		for anim_name: StringName in _anim_player.get_animation_list():
			var anim: Animation = _anim_player.get_animation(anim_name)
			if anim != null:
				anim.loop_mode = Animation.LOOP_LINEAR if anim_name in LOOP_ANIMS else Animation.LOOP_NONE
		if _anim_player.has_animation(&"Idle"):
			_play_state(&"Idle", 0.0, 1.0)


func set_locomotion(horizontal_speed: float, is_sprinting: bool, is_grounded: bool, is_dashing: bool) -> void:
	_speed = horizontal_speed
	_is_sprinting = is_sprinting
	_is_grounded = is_grounded
	_is_dashing = is_dashing


func trigger_cast_or_attack() -> void:
	_cast_timer = 0.58
	if _anim_player != null and _anim_player.has_animation(&"Cast"):
		_current_anim = &"Cast"
		_anim_player.speed_scale = 1.05
		_anim_player.play(&"Cast", 0.06)
		_anim_player.seek(0.0, true)


func trigger_spell_cast(school: int) -> void:
	var target_anim: StringName = &"Cast"
	var duration: float = 0.58
	var rate: float = 1.05
	if school == SpellData.School.PYRE:
		target_anim = &"CastPyre"
		duration = 0.72
		rate = 1.0
	elif school == SpellData.School.FROST:
		target_anim = &"CastFrost"
		duration = 0.78
		rate = 1.0

	if _anim_player != null and not _anim_player.has_animation(target_anim):
		target_anim = &"Cast"
		duration = 0.58
		rate = 1.05

	_cast_timer = duration
	if _anim_player != null and _anim_player.has_animation(target_anim):
		_current_anim = target_anim
		_anim_player.speed_scale = rate
		_anim_player.play(target_anim, 0.06)
		_anim_player.seek(0.0, true)


func trigger_hit_react() -> void:
	_hit_timer = 0.36
	if _anim_player != null and _anim_player.has_animation(&"HitReact") and not _is_defeated:
		_current_anim = &"HitReact"
		_anim_player.speed_scale = 1.0
		_anim_player.play(&"HitReact", 0.05)
		_anim_player.seek(0.0, true)


func set_telegraphing(active: bool) -> void:
	_is_telegraphing = active


func set_defeated(defeated: bool) -> void:
	if _is_defeated == defeated:
		return
	_is_defeated = defeated
	if _anim_player != null:
		if _is_defeated and _anim_player.has_animation(&"Defeat"):
			_current_anim = &"Defeat"
			_anim_player.speed_scale = 1.0
			_anim_player.play(&"Defeat", 0.08)
		elif not _is_defeated and _anim_player.has_animation(&"Idle"):
			_play_state(&"Idle", 0.12, 1.0)


func set_npc_activity(activity: StringName) -> void:
	_npc_activity = activity


func get_bound_part_count() -> int:
	var count: int = 0
	if _anim_player != null:
		count += _anim_player.get_animation_list().size()
	if _skeleton != null:
		count += _skeleton.get_bone_count()
	return count


func has_skeletal_animations() -> bool:
	return _anim_player != null and _skeleton != null and _anim_player.has_animation(&"Idle") and _anim_player.has_animation(&"Run")


func is_defeated() -> bool:
	return _is_defeated


func _process(delta: float) -> void:
	if _model_root == null or not is_instance_valid(_model_root):
		return

	_time += delta
	if _cast_timer > 0.0:
		_cast_timer = maxf(_cast_timer - delta, 0.0)
	if _hit_timer > 0.0:
		_hit_timer = maxf(_hit_timer - delta, 0.0)

	# Telegraph subtle squash/pulse on enemies/bosses
	var target_scale: Vector3 = _base_root_scale
	if _is_telegraphing and not _is_defeated:
		var pulse: float = 0.5 + 0.5 * sin(_time * 16.0)
		target_scale = _base_root_scale * Vector3(1.06 + pulse * 0.04, 0.92 - pulse * 0.03, 1.06 + pulse * 0.04)
	_model_root.scale = _model_root.scale.lerp(target_scale, minf(delta * 12.0, 1.0))

	if _anim_player == null:
		# Safe fallback for non-rigged models: gentle whole-root breathing only (never detach parts)
		_model_root.position.y = _base_root_pos.y + sin(_time * 2.2) * 0.02
		return

	if _is_defeated:
		if _current_anim != &"Defeat" and _anim_player.has_animation(&"Defeat"):
			_play_state(&"Defeat", 0.08, 1.0)
		return

	if _hit_timer > 0.0:
		return

	if _cast_timer > 0.0:
		return

	if _is_dashing and _anim_player.has_animation(&"Dash"):
		_play_state(&"Dash", 0.06, 1.0)
		return

	if not _is_grounded and _anim_player.has_animation(&"Jump"):
		_play_state(&"Jump", 0.10, 1.0)
		return

	if (_speed > 6.8 or (_is_sprinting and _speed > 2.0)) and _anim_player.has_animation(&"Run"):
		var run_rate: float = clampf(_speed / 8.0, 0.85, 1.45)
		_play_state(&"Run", 0.14, run_rate)
		return

	if _speed > 0.30 and _anim_player.has_animation(&"Walk"):
		var walk_rate: float = clampf(_speed / 4.8, 0.72, 1.45)
		_play_state(&"Walk", 0.15, walk_rate)
		return

	if _anim_player.has_animation(&"Idle"):
		_play_state(&"Idle", 0.20, 1.0)


func _play_state(anim_name: StringName, blend_time: float, rate: float) -> void:
	if _anim_player == null:
		return
	_anim_player.speed_scale = rate
	if _current_anim != anim_name:
		_current_anim = anim_name
		_anim_player.play(anim_name, blend_time)
