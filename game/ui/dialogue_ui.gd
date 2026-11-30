class_name DialogueUI
extends Control

var is_open: bool = false
var _engine: DialogueEngine = null

@onready var _speaker_label: Label = $BottomPanel/Margin/VBox/SpeakerLabel
@onready var _body_label: Label = $BottomPanel/Margin/VBox/BodyLabel
@onready var _choices_box: VBoxContainer = $BottomPanel/Margin/VBox/ChoicesVBox


func _ready() -> void:
	visible = false
	_engine = DialogueEngine.new()
	_engine.name = "DialogueEngine"
	add_child(_engine)
	EventBus.ui_modal_toggled.connect(_on_modal_event)


func open_dialogue(dialogue_id: StringName) -> void:
	var view: Dictionary = _engine.start_dialogue(dialogue_id)
	if view.is_empty():
		return
	is_open = true
	visible = true
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	EventBus.ui_modal_toggled.emit(&"dialogue", true)
	_render_view(view)


func close_dialogue() -> void:
	if not is_open:
		return
	_engine.end_dialogue()
	is_open = false
	visible = false
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	EventBus.ui_modal_toggled.emit(&"dialogue", false)


func _on_modal_event(modal_name: StringName, opened: bool) -> void:
	if String(modal_name).begins_with("dialogue_request:") and opened:
		var did: String = String(modal_name).trim_prefix("dialogue_request:")
		open_dialogue(StringName(did))


func _render_view(view: Dictionary) -> void:
	_speaker_label.text = str(view.get("speaker", "Wizard"))
	_body_label.text = str(view.get("text", ""))

	for child: Node in _choices_box.get_children():
		child.queue_free()

	var choices: Array = view.get("choices", []) as Array
	if choices.is_empty():
		var close_btn: Button = Button.new()
		close_btn.text = "Continue"
		close_btn.pressed.connect(close_dialogue)
		_choices_box.add_child(close_btn)
		return

	for i: int in range(choices.size()):
		var ch: Dictionary = choices[i] as Dictionary
		var btn: Button = Button.new()
		btn.text = "%d. %s" % [i + 1, str(ch.get("label", "..."))]
		btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
		btn.pressed.connect(_on_choice_pressed.bind(i))
		_choices_box.add_child(btn)


func _on_choice_pressed(index: int) -> void:
	var next_view: Dictionary = _engine.choose(index)
	if next_view.is_empty() or not _engine.is_active():
		close_dialogue()
	else:
		_render_view(next_view)
