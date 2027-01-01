class_name Remap
extends RefCounted
## Key / button rebinding. Only the "primary" event of each kind is replaced:
## keyboard row = first key or mouse button of the action, gamepad row = first pad button.
## Stick axes (movement, camera) stay as they are. Saved by the Settings autoload.

const ACTIONS: Array[StringName] = [&"move_forward", &"move_back", &"move_left", &"move_right",
	&"thrust", &"boost", &"attack_light", &"attack_heavy", &"special", &"repair",
	&"camera_recenter", &"pause"]

enum Kind { KEYBOARD, PAD }

static func is_kind(e: InputEvent, kind: Kind) -> bool:
	if kind == Kind.KEYBOARD:
		return e is InputEventKey or e is InputEventMouseButton
	return e is InputEventJoypadButton

static func current(action: StringName, kind: Kind) -> InputEvent:
	for e in InputMap.action_get_events(action):
		if is_kind(e, kind):
			return e
	return null

static func can_rebind(action: StringName, kind: Kind) -> bool:
	if kind == Kind.PAD:
		return current(action, kind) != null or not String(action).begins_with("move_")
	return true

static func same(a: InputEvent, b: InputEvent) -> bool:
	if a == null or b == null:
		return false
	if a is InputEventKey and b is InputEventKey:
		return a.physical_keycode == b.physical_keycode
	if a is InputEventMouseButton and b is InputEventMouseButton:
		return a.button_index == b.button_index
	if a is InputEventJoypadButton and b is InputEventJoypadButton:
		return a.button_index == b.button_index
	return false

static func _replace(action: StringName, kind: Kind, ev: InputEvent) -> void:
	var old := current(action, kind)
	if old != null:
		InputMap.action_erase_event(action, old)
	if ev != null:
		InputMap.action_add_event(action, ev)

## Binds `ev` to `action`. If another action already uses it, the two swap.
static func bind(action: StringName, kind: Kind, ev: InputEvent) -> void:
	var mine := current(action, kind)
	for other in ACTIONS:
		if other != action and same(current(other, kind), ev):
			_replace(other, kind, mine.duplicate() if mine != null else null)
	_replace(action, kind, ev)

static func serialize() -> Dictionary:
	var d := {}
	for a in ACTIONS:
		var row := {}
		for kind in [Kind.KEYBOARD, Kind.PAD]:
			var e := current(a, kind)
			if e is InputEventKey:
				row["%d" % kind] = ["key", e.physical_keycode]
			elif e is InputEventMouseButton:
				row["%d" % kind] = ["mouse", e.button_index]
			elif e is InputEventJoypadButton:
				row["%d" % kind] = ["pad", e.button_index]
		d[String(a)] = row
	return d

static func deserialize(d: Dictionary) -> void:
	for a in d:
		var action := StringName(a)
		if not InputMap.has_action(action):
			continue
		var row: Dictionary = d[a]
		for k in row:
			var kind: Kind = int(k) as Kind
			var spec: Array = row[k]
			if spec.size() != 2:
				continue
			var ev: InputEvent
			match spec[0]:
				"key":
					var ke := InputEventKey.new()
					ke.physical_keycode = int(spec[1]) as Key
					ev = ke
				"mouse":
					var me := InputEventMouseButton.new()
					me.button_index = int(spec[1]) as MouseButton
					ev = me
				"pad":
					var je := InputEventJoypadButton.new()
					je.button_index = int(spec[1]) as JoyButton
					ev = je
			if ev != null:
				_replace(action, kind, ev)
