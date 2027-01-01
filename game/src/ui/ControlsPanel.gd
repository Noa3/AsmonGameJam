class_name ControlsPanel
extends VBoxContainer
## Rebinding screen: one row per action with a keyboard/mouse button and a gamepad button.
## Click (or press A/Enter) on a field, then press the new key or button. Esc cancels.

signal closed

var _listening_action: StringName = &""
var _listening_kind: Remap.Kind = Remap.Kind.KEYBOARD
var _buttons: Dictionary = {}   ## "action|kind" -> Button
var _hint: Label

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_theme_constant_override("separation", 6)
	rebuild()

func rebuild() -> void:
	for c in get_children():
		c.queue_free()
	_buttons.clear()
	_listening_action = &""
	var head := HBoxContainer.new()
	for t in [["", 330], [Loc.t("CTRL_KEYBOARD"), 230], [Loc.t("CTRL_GAMEPAD"), 200]]:
		var l := HudStyle.make_label(t[0], 20, HudStyle.c_gold())
		l.custom_minimum_size = Vector2(t[1], 0)
		head.add_child(l)
	add_child(head)
	var first: Button = null
	for a in Remap.ACTIONS:
		var row := HBoxContainer.new()
		var l := HudStyle.make_label(Loc.t("ACT_" + String(a)), 20)
		l.custom_minimum_size = Vector2(330, 0)
		row.add_child(l)
		for kind in [Remap.Kind.KEYBOARD, Remap.Kind.PAD]:
			var b := Button.new()
			b.custom_minimum_size = Vector2(220 if kind == Remap.Kind.KEYBOARD else 190, 36)
			b.add_theme_font_size_override("font_size", 20)
			var hover := HudStyle.panel_style(0.95, HudStyle.c_gold())
			b.add_theme_stylebox_override("normal", HudStyle.panel_style(0.85, Color(1, 1, 1, 0.3)))
			b.add_theme_stylebox_override("hover", hover)
			b.add_theme_stylebox_override("focus", hover)
			b.add_theme_stylebox_override("pressed", hover)
			if Remap.can_rebind(a, kind):
				b.pressed.connect(_start_listen.bind(a, kind))
			else:
				b.disabled = true
			_buttons["%s|%d" % [a, kind]] = b
			row.add_child(b)
			if first == null and not b.disabled:
				first = b
		add_child(row)
	_hint = HudStyle.make_label(Loc.t("CTRL_HINT"), 18, Color(0.85, 0.9, 1))
	add_child(_hint)
	var reset := Button.new()
	reset.text = Loc.t("CTRL_RESET")
	UiInput.style_button(reset, 22)
	reset.custom_minimum_size = Vector2(420, 44)
	reset.pressed.connect(func():
		get_node("/root/Settings").reset_bindings()
		refresh())
	add_child(reset)
	var back := Button.new()
	back.text = Loc.t("MENU_BACK")
	UiInput.style_button(back)
	back.pressed.connect(func(): closed.emit())
	add_child(back)
	refresh()
	if first != null:
		first.call_deferred("grab_focus")

func refresh() -> void:
	for key: String in _buttons:
		var parts := key.split("|")
		var a := StringName(parts[0])
		var kind: Remap.Kind = int(parts[1]) as Remap.Kind
		var b: Button = _buttons[key]
		if b.disabled and Remap.current(a, kind) == null:
			b.text = Loc.t("CTRL_STICK")
		else:
			b.text = _name(Remap.current(a, kind))

func _name(e: InputEvent) -> String:
	if e == null:
		return "–"
	if e is InputEventKey:
		return Prompts._key_name(e)
	if e is InputEventMouseButton:
		return "LMB" if e.button_index == MOUSE_BUTTON_LEFT else ("RMB" if e.button_index == MOUSE_BUTTON_RIGHT else ("MMB" if e.button_index == MOUSE_BUTTON_MIDDLE else "Mouse %d" % e.button_index))
	if e is InputEventJoypadButton:
		return Prompts.JOY_NAMES.get(e.button_index, "Btn %d" % e.button_index)
	return "?"

func _start_listen(action: StringName, kind: Remap.Kind) -> void:
	_listening_action = action
	_listening_kind = kind
	var b: Button = _buttons["%s|%d" % [action, kind]]
	b.text = Loc.t("CTRL_PRESS" if kind == Remap.Kind.KEYBOARD else "CTRL_PRESS_PAD")

func _input(event: InputEvent) -> void:
	if not visible:
		return
	if _listening_action == &"":
		if event.is_action_pressed(&"ui_cancel") or event.is_action_pressed(&"pause"):
			get_viewport().set_input_as_handled()
			closed.emit()
		return
	if not event.is_pressed() or event.is_echo():
		return
	var ok: bool = Remap.is_kind(event, _listening_kind)
	if event is InputEventMouseButton and _listening_kind != Remap.Kind.KEYBOARD:
		ok = false
	if event is InputEventKey and event.physical_keycode == KEY_ESCAPE:
		get_viewport().set_input_as_handled()
		_listening_action = &""
		refresh()
		return
	if not ok:
		return
	get_viewport().set_input_as_handled()
	Remap.bind(_listening_action, _listening_kind, event.duplicate())
	get_node("/root/Settings").store_bindings()
	var b: Button = _buttons["%s|%d" % [_listening_action, _listening_kind]]
	_listening_action = &""
	refresh()
	b.grab_focus()
