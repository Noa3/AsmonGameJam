class_name SkipHold
extends Control
## "Hold any key to skip" helper for cutscenes. Fires `skipped` after `hold_time` seconds of a
## held key / mouse button / pad button. Starts counting only for presses seen after the scene
## began, so the Enter that started the scene cannot skip it. The hint fades in on the first
## press so it does not clutter the shot.

signal skipped

@export var hold_time: float = 0.7
var _down: Dictionary = {}
var _progress: float = 0.0
var _bar: ColorRect
var _label: Label
var _done := false
var _show_time := 0.0

func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_label = Label.new()
	_label.text = "Hold any key to skip"
	_label.add_theme_font_size_override("font_size", 20)
	_label.add_theme_color_override("font_outline_color", Color.BLACK)
	_label.add_theme_constant_override("outline_size", 6)
	_label.modulate.a = 0.0
	_label.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	_label.position = Vector2(-340, -66)
	add_child(_label)
	_bar = ColorRect.new()
	_bar.color = Color(1.0, 0.85, 0.45)
	_bar.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_bar.size = Vector2(0, 5)
	_bar.position = Vector2(0, -5)
	add_child(_bar)

func _input(event: InputEvent) -> void:
	var key := ""
	var pressed := false
	if event is InputEventKey and not event.echo:
		key = "k%d" % event.physical_keycode
		pressed = event.pressed
	elif event is InputEventMouseButton:
		key = "m%d" % event.button_index
		pressed = event.pressed
	elif event is InputEventJoypadButton:
		key = "j%d" % event.button_index
		pressed = event.pressed
	else:
		return
	if pressed:
		_down[key] = true
		_show_time = 3.0
	else:
		_down.erase(key)

func _process(delta: float) -> void:
	if _done:
		return
	_show_time = maxf(0.0, _show_time - delta)
	_label.modulate.a = move_toward(_label.modulate.a, 1.0 if _show_time > 0.0 else 0.0, delta * 4.0)
	if not _down.is_empty():
		_progress += delta
	else:
		_progress = maxf(0.0, _progress - delta * 2.0)
	_bar.size.x = get_viewport_rect().size.x * clampf(_progress / hold_time, 0.0, 1.0)
	if _progress >= hold_time:
		_done = true
		skipped.emit()
