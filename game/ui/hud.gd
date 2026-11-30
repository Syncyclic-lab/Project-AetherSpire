extends CanvasLayer

var _show_debug: bool = false
var _combo_timer: float = 0.0
var _locked_target: Node3D = null

@onready var _level_label: Label = $MarginContainer/TopLeftVBox/LevelLabel
@onready var _hp_bar: ProgressBar = $MarginContainer/TopLeftVBox/HPBar
@onready var _hp_text: Label = $MarginContainer/TopLeftVBox/HPBar/HPText
@onready var _mana_bar: ProgressBar = $MarginContainer/TopLeftVBox/ManaBar
@onready var _mana_text: Label = $MarginContainer/TopLeftVBox/ManaBar/ManaText
@onready var _combo_banner: Label = $ComboBanner
@onready var _lock_reticle: Label = $LockReticle
@onready var _debug_label: Label = $DebugLabel
@onready var _hotbar_boxes: Array[PanelContainer] = [
	$BottomBar/HotbarHBox/Slot0,
	$BottomBar/HotbarHBox/Slot1,
	$BottomBar/HotbarHBox/Slot2,
	$BottomBar/HotbarHBox/Slot3,
]
@onready var _spell_wheel: SpellWheelUI = get_node_or_null("SpellWheel") as SpellWheelUI
@onready var _grimoire_ui: GrimoireUI = get_node_or_null("GrimoireUI") as GrimoireUI
@onready var _waystone_map: WaystoneMapUI = get_node_or_null("WaystoneMapUI") as WaystoneMapUI
@onready var _char_sheet: CharacterSheetUI = get_node_or_null("CharacterSheetUI") as CharacterSheetUI
@onready var _dialogue_ui: DialogueUI = get_node_or_null("DialogueUI") as DialogueUI
@onready var _quest_journal: QuestJournalUI = get_node_or_null("QuestJournalUI") as QuestJournalUI
@onready var _pause_menu: PauseMenuUI = get_node_or_null("PauseMenuUI") as PauseMenuUI
@onready var _boss_bar_box: VBoxContainer = get_node_or_null("BossBarVBox") as VBoxContainer
@onready var _boss_name_label: Label = get_node_or_null("BossBarVBox/BossNameLabel") as Label
@onready var _boss_hp_bar: ProgressBar = get_node_or_null("BossBarVBox/BossHPBar") as ProgressBar


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	EventBus.player_stats_changed.connect(_on_stats_changed)
	EventBus.active_spell_slot_changed.connect(_on_active_slot_changed)
	EventBus.spell_equipped_to_slot.connect(_on_spell_equipped_to_slot)
	EventBus.spell_cooldown_updated.connect(_on_cooldown_updated)
	EventBus.elemental_combo_triggered.connect(_on_combo_triggered)
	EventBus.target_lock_changed.connect(_on_target_lock_changed)
	EventBus.boss_phase_changed.connect(_on_boss_phase_changed)
	EventBus.boss_defeated.connect(_on_boss_defeated)
	EventBus.loot_dropped.connect(_on_loot_dropped)
	EventBus.campaign_ending_reached.connect(_on_campaign_ending_reached)
	EventBus.achievement_unlocked.connect(_on_achievement_unlocked)

	_combo_banner.visible = false
	_lock_reticle.visible = false
	_debug_label.visible = _show_debug
	_on_stats_changed(
		GameState.level,
		GameState.current_hp,
		GameState.get_max_hp(),
		GameState.current_mana,
		GameState.get_max_mana()
	)
	_refresh_hotbar_titles()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"ui_cancel") and _pause_menu != null:
		if _spell_wheel != null and _spell_wheel.is_open:
			_spell_wheel.close_wheel()
			return
		if _grimoire_ui != null and _grimoire_ui.is_open:
			_grimoire_ui.close_grimoire()
			return
		if _waystone_map != null and _waystone_map.is_open:
			_waystone_map.close_map()
			return
		if _char_sheet != null and _char_sheet.is_open:
			_char_sheet.close_sheet()
			return
		if _quest_journal != null and _quest_journal.is_open:
			_quest_journal.close_journal()
			return
		if _dialogue_ui != null and _dialogue_ui.is_open:
			_dialogue_ui.close_dialogue()
			return
		_pause_menu.toggle_pause()
		return

	if get_tree().paused:
		return

	if event.is_action_pressed(&"spell_wheel") and _spell_wheel != null:
		if _grimoire_ui != null and _grimoire_ui.is_open:
			_grimoire_ui.close_grimoire()
		_spell_wheel.toggle_wheel()
		return
	if event.is_action_pressed(&"grimoire") and _grimoire_ui != null:
		if _spell_wheel != null and _spell_wheel.is_open:
			_spell_wheel.close_wheel()
		_grimoire_ui.toggle_grimoire()
		return

	if event is InputEventKey:
		var key_ev: InputEventKey = event as InputEventKey
		if key_ev.pressed and not key_ev.echo:
			if key_ev.keycode == KEY_F3:
				_show_debug = not _show_debug
				_debug_label.visible = _show_debug
			elif key_ev.keycode == KEY_M and _waystone_map != null:
				if _spell_wheel != null and _spell_wheel.is_open:
					_spell_wheel.close_wheel()
				if _grimoire_ui != null and _grimoire_ui.is_open:
					_grimoire_ui.close_grimoire()
				if _char_sheet != null and _char_sheet.is_open:
					_char_sheet.close_sheet()
				_waystone_map.toggle_map()
			elif key_ev.keycode == KEY_C and _char_sheet != null:
				if _spell_wheel != null and _spell_wheel.is_open:
					_spell_wheel.close_wheel()
				if _grimoire_ui != null and _grimoire_ui.is_open:
					_grimoire_ui.close_grimoire()
				if _waystone_map != null and _waystone_map.is_open:
					_waystone_map.close_map()
				if _quest_journal != null and _quest_journal.is_open:
					_quest_journal.close_journal()
				_char_sheet.toggle_sheet()
			elif key_ev.keycode == KEY_J and _quest_journal != null:
				if _spell_wheel != null and _spell_wheel.is_open:
					_spell_wheel.close_wheel()
				if _grimoire_ui != null and _grimoire_ui.is_open:
					_grimoire_ui.close_grimoire()
				if _waystone_map != null and _waystone_map.is_open:
					_waystone_map.close_map()
				if _char_sheet != null and _char_sheet.is_open:
					_char_sheet.close_sheet()
				_quest_journal.toggle_journal()


func _process(delta: float) -> void:
	if _combo_timer > 0.0:
		_combo_timer -= delta
		if _combo_timer <= 0.0:
			_combo_banner.visible = false

	if _locked_target != null and is_instance_valid(_locked_target):
		var cam: Camera3D = get_viewport().get_camera_3d()
		if cam != null:
			var world_pos: Vector3 = _locked_target.global_position + Vector3(0.0, 1.25, 0.0)
			if not cam.is_position_behind(world_pos):
				_lock_reticle.visible = true
				_lock_reticle.position = cam.unproject_position(world_pos) - Vector2(20.0, 20.0)
			else:
				_lock_reticle.visible = false
	else:
		_lock_reticle.visible = false

	if _show_debug:
		_debug_label.text = "FPS: %d\nActive Jolt Debris: %d / %d\nDistrict: %s" % [
			Engine.get_frames_per_second(),
			DebrisPool.get_active_count(),
			DebrisPool.MAX_ACTIVE_DEBRIS,
			String(GameState.current_district),
		]


func _on_stats_changed(
	lvl: int,
	cur_hp: float,
	max_hp: float,
	cur_mana: float,
	max_mana: float
) -> void:
	_level_label.text = "Archmage Apprentice • Lv %d" % lvl
	_hp_bar.max_value = max_hp
	_hp_bar.value = cur_hp
	_hp_text.text = "%d / %d HP" % [int(round(cur_hp)), int(round(max_hp))]
	_mana_bar.max_value = max_mana
	_mana_bar.value = cur_mana
	_mana_text.text = "%d / %d Mana" % [int(round(cur_mana)), int(round(max_mana))]


func _on_active_slot_changed(slot_index: int, _spell: SpellData) -> void:
	_refresh_hotbar_titles()
	for i: int in range(_hotbar_boxes.size()):
		var box: PanelContainer = _hotbar_boxes[i]
		box.modulate = Color(1.18, 1.15, 0.92, 1.0) if i == slot_index else Color(0.76, 0.78, 0.85, 0.9)


func _on_spell_equipped_to_slot(_slot_index: int, _spell: SpellData) -> void:
	_refresh_hotbar_titles()


func _on_cooldown_updated(slot_index: int, remaining_sec: float, _total_sec: float) -> void:
	if slot_index < 0 or slot_index >= _hotbar_boxes.size():
		return
	var cd_lbl: Label = _hotbar_boxes[slot_index].get_node_or_null("VBox/CooldownLabel") as Label
	if cd_lbl != null:
		cd_lbl.text = "%.1fs" % remaining_sec if remaining_sec > 0.05 else "READY"


func _on_combo_triggered(
	_target: Node3D,
	combo_id: StringName,
	_source_status: StringName,
	trigger_school: SpellData.School,
	bonus_damage: float
) -> void:
	_combo_banner.text = "COMBO: %s (+%d DMG)" % [
		String(combo_id).to_upper().replace("_", " "),
		int(round(bonus_damage)),
	]
	_combo_banner.modulate = SpellData.get_school_color(trigger_school)
	_combo_banner.visible = true
	_combo_timer = 2.0


func _on_target_lock_changed(locked_target: Node3D) -> void:
	_locked_target = locked_target


func _on_boss_phase_changed(
	boss_name: String,
	phase: int,
	max_phases: int,
	current_hp: float,
	max_hp: float
) -> void:
	if _boss_bar_box != null:
		_boss_bar_box.visible = true
	if _boss_name_label != null:
		_boss_name_label.text = "%s • Phase %d / %d" % [boss_name, phase, max_phases]
	if _boss_hp_bar != null:
		_boss_hp_bar.max_value = max_hp
		_boss_hp_bar.value = current_hp


func _on_boss_defeated(_boss_id: StringName, boss_name: String) -> void:
	if _boss_bar_box != null:
		_boss_bar_box.visible = false
	_combo_banner.text = "BOSS VANQUISHED: %s" % boss_name.to_upper()
	_combo_banner.modulate = Color(1.0, 0.78, 0.25, 1.0)
	_combo_banner.visible = true
	_combo_timer = 3.0


func _on_loot_dropped(item: ItemData, gold_amount: int, _world_pos: Vector3) -> void:
	if item != null:
		_combo_banner.text = "LOOT: %s (+%d Gold)" % [item.display_name, gold_amount]
		_combo_banner.modulate = ItemData.get_rarity_color(item.rarity)
		_combo_banner.visible = true
		_combo_timer = 2.4


func _on_campaign_ending_reached(_ending_id: StringName, ending_title: String) -> void:
	_combo_banner.text = "CAMPAIGN ENDING: %s" % ending_title.to_upper()
	_combo_banner.modulate = Color(1.0, 0.85, 0.35, 1.0)
	_combo_banner.visible = true
	_combo_timer = 5.0


func _on_achievement_unlocked(_ach_id: StringName, title: String) -> void:
	_combo_banner.text = "ACHIEVEMENT: %s" % title
	_combo_banner.modulate = Color(0.58, 0.94, 1.0, 1.0)
	_combo_banner.visible = true
	_combo_timer = 3.2


func _refresh_hotbar_titles() -> void:
	var player: Node = get_tree().get_first_node_in_group(&"player")
	if player == null:
		return
	var caster: SpellCaster = player.get_node_or_null("SpellCaster") as SpellCaster
	if caster == null:
		return
	for i: int in range(mini(_hotbar_boxes.size(), caster.active_slot_spells.size())):
		var spell: SpellData = caster.active_slot_spells[i]
		var name_lbl: Label = _hotbar_boxes[i].get_node_or_null("VBox/SpellName") as Label
		var school_lbl: Label = _hotbar_boxes[i].get_node_or_null("VBox/SchoolTag") as Label
		if spell != null and name_lbl != null and school_lbl != null:
			name_lbl.text = "[%d] %s" % [i + 1, spell.display_name]
			school_lbl.text = "%s • %d MP" % [SpellData.get_school_name(spell.school), int(spell.mana_cost)]
			school_lbl.modulate = SpellData.get_school_color(spell.school)
