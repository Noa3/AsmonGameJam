class_name MechInput
extends RefCounted
## Registers the default input actions at runtime so project.godot stays small.
## Keyboard+mouse and gamepad. Remapping UI comes in Milestone 4.

const ACTIONS := {
	&"move_forward": [KEY_W, JOY_AXIS_LEFT_Y, -1.0],
	&"move_back": [KEY_S, JOY_AXIS_LEFT_Y, 1.0],
	&"move_left": [KEY_A, JOY_AXIS_LEFT_X, -1.0],
	&"move_right": [KEY_D, JOY_AXIS_LEFT_X, 1.0],
}

static func ensure_actions() -> void:
	if InputMap.has_action(&"select_mech_3"):
		return   # already registered (keeps player rebinding intact)
	for action: StringName in ACTIONS:
		var d: Array = ACTIONS[action]
		_add_action(action)
		_add_key(action, d[0])
		_add_axis(action, d[1], d[2])
	_add_action(&"thrust")        # jump / launch / hold to hover-rise
	_add_key(&"thrust", KEY_SPACE)
	_add_button(&"thrust", JOY_BUTTON_A)
	_add_action(&"boost")         # sprint
	_add_key(&"boost", KEY_SHIFT)
	_add_button(&"boost", JOY_BUTTON_LEFT_STICK)
	_add_action(&"camera_recenter")
	_add_key(&"camera_recenter", KEY_C)
	_add_button(&"camera_recenter", JOY_BUTTON_RIGHT_STICK)
	for a in [[&"camera_left", JOY_AXIS_RIGHT_X, -1.0], [&"camera_right", JOY_AXIS_RIGHT_X, 1.0],
			[&"camera_up", JOY_AXIS_RIGHT_Y, -1.0], [&"camera_down", JOY_AXIS_RIGHT_Y, 1.0]]:
		_add_action(a[0])
		_add_axis(a[0], a[1], a[2])
	_add_action(&"attack_light")
	_add_mouse(&"attack_light", MOUSE_BUTTON_LEFT)
	_add_button(&"attack_light", JOY_BUTTON_X)
	_add_action(&"attack_heavy")
	_add_mouse(&"attack_heavy", MOUSE_BUTTON_RIGHT)
	_add_button(&"attack_heavy", JOY_BUTTON_Y)
	_add_action(&"repair")        # hold to use repair gel
	_add_key(&"repair", KEY_R)
	_add_button(&"repair", JOY_BUTTON_DPAD_DOWN)
	_add_action(&"special")
	_add_key(&"special", KEY_Q)
	_add_button(&"special", JOY_BUTTON_B)
	for i in 3:
		_add_action(StringName("select_mech_%d" % (i + 1)))
		_add_key(StringName("select_mech_%d" % (i + 1)), KEY_1 + i)

static func _add_action(action: StringName) -> void:
	if not InputMap.has_action(action):
		InputMap.add_action(action, 0.2)

static func _add_key(action: StringName, keycode: Key) -> void:
	var ev := InputEventKey.new()
	ev.physical_keycode = keycode
	InputMap.action_add_event(action, ev)

static func _add_button(action: StringName, button: JoyButton) -> void:
	var ev := InputEventJoypadButton.new()
	ev.button_index = button
	InputMap.action_add_event(action, ev)

static func _add_axis(action: StringName, axis: JoyAxis, value: float) -> void:
	var ev := InputEventJoypadMotion.new()
	ev.axis = axis
	ev.axis_value = value
	InputMap.action_add_event(action, ev)

static func _add_mouse(action: StringName, button: MouseButton) -> void:
	var ev := InputEventMouseButton.new()
	ev.button_index = button
	InputMap.action_add_event(action, ev)
