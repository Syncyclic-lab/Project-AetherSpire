class_name SpellWheelUI
extends Control

const WHEEL_RADIUS: float = 195.0
const BUTTON_SIZE: Vector2 = Vector2(156.0, 58.0)

var is_open: bool = false
var _wheel_spells: Array[SpellData] = []
var _buttons: Array[Button] = []

@onready var _ring_root: Control = $RingRoot
@onready var _center_label: Label = $RingRoot/CenterLabel


func _ready() -> void:
	visible = false
	_populate_wheel()


func toggle_wheel() -> void:
	if is_open:
		close_wheel()
	else:
		open_wheel()


func open_wheel() -> void:
	if _wheel_spells.is_empty():
		_populate_wheel()
	is_open = true
	visible = true
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		Engine.time_scale = 0.25
	EventBus.ui_modal_toggled.emit(&"spell_wheel", true)


func close_wheel() -> void:
	if not is_open:
		return
	is_open = false
	visible = false
	if DisplayServer.get_name() != "headless":
		Engine.time_scale = 1.0
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	EventBus.ui_modal_toggled.emit(&"spell_wheel", false)


func _populate_wheel() -> void:
	for btn: Button in _buttons:
		if is_instance_valid(btn):
			btn.queue_free()
	_buttons.clear()
	_wheel_spells.clear()

	# Pick 2 featured spells per school (8 radial wedges)
	for school_idx: int in [
		SpellData.School.PYRE,
		SpellData.School.FROST,
		SpellData.School.TEMPEST,
		SpellData.School.ASTRAL,
	]:
		var list: Array[SpellData] = SpellRegistry.get_by_school(school_idx)
		for i: int in range(mini(2, list.size())):
			_wheel_spells.append(list[i])

	var count: int = _wheel_spells.size()
	if count == 0:
		return

	for i: int in range(count):
		var spell: SpellData = _wheel_spells[i]
		var angle: float = (TAU * float(i) / float(count)) - PI * 0.5
		var pos: Vector2 = Vector2(cos(angle), sin(angle)) * WHEEL_RADIUS - BUTTON_SIZE * 0.5

		var btn: Button = Button.new()
		btn.custom_minimum_size = BUTTON_SIZE
		btn.size = BUTTON_SIZE
		btn.position = pos
		btn.text = "%s\n%s • R%d • %d MP" % [
			spell.display_name,
			SpellData.get_school_name(spell.school),
			spell.rank,
			int(spell.mana_cost),
		]
		btn.modulate = SpellData.get_school_color(spell.school).lerp(Color.WHITE, 0.35)
		btn.pressed.connect(_on_wedge_pressed.bind(spell))
		_ring_root.add_child(btn)
		_buttons.append(btn)

	if _center_label != null:
		_center_label.text = "SPELL WHEEL\nClick to Bind"


func _on_wedge_pressed(spell: SpellData) -> void:
	var player: Node = get_tree().get_first_node_in_group(&"player")
	if player != null:
		var caster: SpellCaster = player.get_node_or_null("SpellCaster") as SpellCaster
		if caster != null:
			caster.assign_spell_to_slot(caster.active_slot_index, spell)
	close_wheel()
