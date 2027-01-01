class_name TitleScreen
extends Node3D
## Title screen: the airship drifting through warm clouds, logo, and a minimal start menu.
## The full main menu (settings, workshop) belongs to the HUD task; it can replace
## `_build_menu()` and keep calling GameFlow.new_game() / GameFlow.continue_game().

var cam: Camera3D
var ship: AirshipModel
var _t: float = 0.0
var _buttons: Array[Button] = []
var _confirm_timer: float = 0.0
var _new_btn: Button

func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	AudioBridge.situation({"menu": true})   # docs/AUDIO.md
	SkyStage.build(self)
	SkyStage.add_clouds(self, Vector3(0, -60, 0), 800.0, 60)
	ship = AirshipModel.new()
	add_child(ship)
	ship.set_bay_open(1.0)
	cam = Camera3D.new()
	cam.current = true
	cam.far = 6000.0
	cam.fov = 48.0
	add_child(cam)
	_build_ui()
	_orbit(0.0)

func _build_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var shade := ColorRect.new()   # left-side darkening so the logo reads on any sky
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var grad := Gradient.new()
	grad.colors = PackedColorArray([Color(0.05, 0.04, 0.05, 0.75), Color(0, 0, 0, 0)])
	grad.offsets = PackedFloat32Array([0.0, 0.7])
	var gt := GradientTexture2D.new()
	gt.gradient = grad
	gt.fill_from = Vector2(0, 0.5)
	gt.fill_to = Vector2(1, 0.5)
	var tr := TextureRect.new()
	tr.texture = gt
	tr.set_anchors_preset(Control.PRESET_FULL_RECT)
	tr.stretch_mode = TextureRect.STRETCH_SCALE
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(tr)
	var box := VBoxContainer.new()
	box.position = Vector2(120, 200)
	box.custom_minimum_size = Vector2(620, 0)
	box.add_theme_constant_override("separation", 10)
	layer.add_child(box)
	box.add_child(_label("AEGIS", 150, Color(1.0, 0.92, 0.75)))
	box.add_child(_label("THE THIRTEENTH STRIKE", 34, Color(0.85, 0.66, 0.2)))
	var gap := Control.new()
	gap.custom_minimum_size = Vector2(0, 50)
	box.add_child(gap)
	_build_menu(box)
	var ver := _label("Game Jam build", 16, Color(1, 1, 1, 0.5))
	ver.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	ver.position = Vector2(24, -36)
	layer.add_child(ver)

func _label(text: String, size: int, color: Color) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	l.add_theme_constant_override("outline_size", maxi(4, size / 12))
	return l

func _build_menu(box: VBoxContainer) -> void:
	var progress := GameFlow.has_progress()
	if progress:
		_add_button(box, "Continue", GameFlow.continue_game)
		_new_btn = _add_button(box, "New Game", _on_new_pressed)
	else:
		_add_button(box, "Start", GameFlow.new_game)
	if not OS.has_feature("web"):
		_add_button(box, "Quit", func() -> void: get_tree().quit())
	_buttons[0].grab_focus()

func _add_button(box: VBoxContainer, text: String, action: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(340, 64)
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.add_theme_font_size_override("font_size", 30)
	b.pressed.connect(func() -> void:
		AudioBridge.sfx(&"ui_confirm", Vector3.ZERO)
		action.call())
	b.focus_entered.connect(func() -> void: AudioBridge.sfx(&"ui_click", Vector3.ZERO))
	b.mouse_entered.connect(b.grab_focus)
	box.add_child(b)
	_buttons.append(b)
	return b

## Overwriting a save needs a second press, so a misclick cannot wipe progress.
func _on_new_pressed() -> void:
	if _confirm_timer > 0.0:
		GameFlow.new_game()
		return
	_confirm_timer = 3.0
	_new_btn.text = "Erase progress? Press again"

func _process(delta: float) -> void:
	_t += delta
	_orbit(_t)
	if _confirm_timer > 0.0:
		_confirm_timer -= delta
		if _confirm_timer <= 0.0 and _new_btn != null:
			_new_btn.text = "New Game"

func _orbit(t: float) -> void:
	ship.position = Vector3(0, 0, -t * 6.0)
	var a := -0.55 + sin(t * 0.08) * 0.12
	var r := 120.0
	cam.global_position = ship.position + Vector3(sin(a) * r, 2.0 + sin(t * 0.13) * 3.0, cos(a) * r)
	cam.look_at(ship.position + Vector3(-18, 6, 0), Vector3.UP)
