class_name SettingsPanel
extends PanelContainer
## Options screen (GDD Task 4.3). Every change applies and saves at once through the
## Settings autoload. Fully usable with keyboard / gamepad (focus navigation).

signal closed

var _box: VBoxContainer
var _first: Control
var _controls: ControlsPanel

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_theme_stylebox_override("panel", HudStyle.panel_style(0.94, Color(1, 1, 1, 0.3)))
	_box = VBoxContainer.new()
	_box.add_theme_constant_override("separation", 10)
	add_child(_box)
	_controls = ControlsPanel.new()
	_controls.visible = false
	_controls.closed.connect(func():
		_controls.visible = false
		_box.visible = true
		_rebuild())
	add_child(_controls)
	_rebuild()

func _settings() -> Node:
	return get_node("/root/Settings")

func _rebuild() -> void:
	for c in _box.get_children():
		c.queue_free()
	var s := _settings()
	_first = null
	var langs := ["", "en", "de"]
	var lang_names := ["Auto", Loc.t("LANG_EN"), Loc.t("LANG_DE")]
	_row_option(Loc.t("SET_LANGUAGE"), lang_names, langs.find(s.language), func(i: int): 
		s.set_option(&"language", langs[i])
		_rebuild.call_deferred())
	_row_slider(Loc.t("SET_MASTER"), s.master_volume, func(v: float): s.set_option(&"master_volume", v))
	_row_slider(Loc.t("SET_MUSIC"), s.music_volume, func(v: float): s.set_option(&"music_volume", v))
	_row_slider(Loc.t("SET_SFX"), s.sfx_volume, func(v: float): s.set_option(&"sfx_volume", v))
	_row_slider(Loc.t("SET_UI_SCALE"), (s.ui_scale - 0.8) / 0.8, func(v: float): s.set_option(&"ui_scale", 0.8 + v * 0.8))
	_row_check(Loc.t("SET_COLORBLIND"), s.colorblind, func(b: bool): s.set_option(&"colorblind", b))
	_row_check(Loc.t("SET_MOTION"), s.motion_comfort, func(b: bool): s.set_option(&"motion_comfort", b))
	_row_check(Loc.t("SET_HINTS"), s.hints_enabled, func(b: bool): s.set_option(&"hints_enabled", b))
	_row_check(Loc.t("SET_SUBTITLES"), s.subtitles, func(b: bool): s.set_option(&"subtitles", b))
	_row_check(Loc.t("SET_FULLSCREEN"), s.fullscreen, func(b: bool): s.set_option(&"fullscreen", b))
	var res_names: Array = []
	for r: Vector2i in s.RESOLUTIONS:
		res_names.append("%d × %d" % [r.x, r.y])
	_row_option(Loc.t("SET_RESOLUTION"), res_names, s.resolution, func(i: int): s.set_option(&"resolution", i))
	_row_option(Loc.t("SET_QUALITY"), [Loc.t("QUALITY_LOW"), Loc.t("QUALITY_MEDIUM"), Loc.t("QUALITY_HIGH"), Loc.t("QUALITY_ULTRA")], s.quality, func(i: int): s.set_option(&"quality", i))
	var ctrl := Button.new()
	ctrl.text = Loc.t("MENU_CONTROLS")
	UiInput.style_button(ctrl, 22)
	ctrl.custom_minimum_size = Vector2(420, 44)
	ctrl.pressed.connect(func():
		_box.visible = false
		_controls.visible = true
		_controls.rebuild())
	_box.add_child(ctrl)
	var reset := Button.new()
	reset.text = Loc.t("SET_RESET_TIPS")
	UiInput.style_button(reset, 22)
	reset.custom_minimum_size = Vector2(420, 44)
	reset.pressed.connect(func(): s.reset_hints())
	_box.add_child(reset)
	var back := Button.new()
	back.text = Loc.t("MENU_BACK")
	UiInput.style_button(back)
	back.pressed.connect(func(): closed.emit())
	_box.add_child(back)
	if _first != null:
		_first.call_deferred("grab_focus")

func _row(label_text: String, control: Control) -> void:
	var h := HBoxContainer.new()
	var l := HudStyle.make_label(label_text, 22)
	l.custom_minimum_size = Vector2(430, 0)
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	h.add_child(l)
	h.add_child(control)
	_box.add_child(h)
	if _first == null:
		_first = control

func _row_slider(text: String, value: float, cb: Callable) -> void:
	var sl := HSlider.new()
	sl.min_value = 0.0
	sl.max_value = 1.0
	sl.step = 0.05
	sl.value = value
	sl.custom_minimum_size = Vector2(320, 34)
	sl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	sl.value_changed.connect(cb)
	_row(text, sl)

func _row_check(text: String, value: bool, cb: Callable) -> void:
	var c := CheckButton.new()
	c.button_pressed = value
	c.toggled.connect(cb)
	_row(text, c)

func _row_option(text: String, items: Array, selected: int, cb: Callable) -> void:
	var o := OptionButton.new()
	for it in items:
		o.add_item(it)
	o.select(maxi(selected, 0))
	o.add_theme_font_size_override("font_size", 22)
	o.custom_minimum_size = Vector2(320, 40)
	o.item_selected.connect(cb)
	_row(text, o)

func _unhandled_input(event: InputEvent) -> void:
	if visible and _box.visible and (event.is_action_pressed(&"ui_cancel") or event.is_action_pressed(&"pause")):
		get_viewport().set_input_as_handled()
		closed.emit()
