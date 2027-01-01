class_name Prompts
extends RefCounted
## Input labels for on-screen prompts. Shows the keyboard/mouse label or the gamepad
## button, depending on what the player touched last.

static var gamepad: bool = false

const JOY_NAMES := {
	JOY_BUTTON_A: "A", JOY_BUTTON_B: "B", JOY_BUTTON_X: "X", JOY_BUTTON_Y: "Y",
	JOY_BUTTON_LEFT_STICK: "L3", JOY_BUTTON_RIGHT_STICK: "R3",
	JOY_BUTTON_START: "Start", JOY_BUTTON_BACK: "Back",
	JOY_BUTTON_DPAD_DOWN: "D-Pad ↓", JOY_BUTTON_DPAD_UP: "D-Pad ↑",
	JOY_BUTTON_LEFT_SHOULDER: "LB", JOY_BUTTON_RIGHT_SHOULDER: "RB",
}

static func note_event(event: InputEvent) -> void:
	if event is InputEventJoypadButton or (event is InputEventJoypadMotion and absf(event.axis_value) > 0.5):
		gamepad = true
	elif event is InputEventKey or event is InputEventMouseButton:
		gamepad = false

static func label(action: StringName) -> String:
	if not InputMap.has_action(action):
		return String(action).to_upper()
	var fallback := ""
	for e in InputMap.action_get_events(action):
		if gamepad and e is InputEventJoypadButton:
			return JOY_NAMES.get(e.button_index, "Btn %d" % e.button_index)
		if not gamepad:
			if e is InputEventKey:
				return _key_name(e)
			if e is InputEventMouseButton:
				return "LMB" if e.button_index == MOUSE_BUTTON_LEFT else ("RMB" if e.button_index == MOUSE_BUTTON_RIGHT else "Mouse %d" % e.button_index)
		if fallback == "":
			if e is InputEventJoypadButton:
				fallback = JOY_NAMES.get(e.button_index, "Btn %d" % e.button_index)
			elif e is InputEventKey:
				fallback = _key_name(e)
	return fallback if fallback != "" else String(action).to_upper()

static func _key_name(e: InputEventKey) -> String:
	var code: Key = e.physical_keycode
	if DisplayServer.get_name() != "headless":
		var k := DisplayServer.keyboard_get_keycode_from_physical(code)
		if k != KEY_NONE:
			code = k
	var s := OS.get_keycode_string(code)
	return "SPACE" if s == "Space" else s.to_upper()

## BBCode key cap for RichTextLabel.
static func cap(action: StringName) -> String:
	return "[bgcolor=#ffffff44][b] %s [/b][/bgcolor]" % label(action)
