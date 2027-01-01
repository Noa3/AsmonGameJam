class_name MainMenu
extends Control
## Main menu (Continue / New game / Settings / Quit). Deliberately plain: the title image,
## intro and airship live in the "start and intro" task and can sit behind this Control.
##
## Hook-up: that task either sets `MainMenu.start_scene` (the scene to load on Start) or
## connects `start_requested(new_game: bool)` and does its own thing (e.g. plays the intro).
## With no listener it just loads `start_scene`.

signal start_requested(new_game: bool)

const START_CANDIDATES := ["res://scenes/intro/Intro.tscn", "res://scenes/mission_01/Mission01.tscn", "res://scenes/test/FlightTest.tscn"]

static var start_scene: String = ""

var _menu: VBoxContainer
var _settings: SettingsPanel
var _confirm: VBoxContainer
var _first: Button

func _ready() -> void:
	Loc.install()
	UiInput.ensure_actions()
	MechInput.ensure_actions()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	get_tree().paused = false
	_audio_menu(true)
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.color = Color(0.04, 0.06, 0.1)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)
	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 140)
	margin.add_theme_constant_override("margin_top", 100)
	margin.add_theme_constant_override("margin_bottom", 100)
	add_child(margin)
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 12)
	col.alignment = BoxContainer.ALIGNMENT_CENTER
	margin.add_child(col)
	var title := HudStyle.make_label(Loc.t("MENU_TITLE"), 120)
	title.add_theme_color_override("font_color", HudStyle.c_gold())
	col.add_child(title)
	var sub := HudStyle.make_label(Loc.t("MENU_SUBTITLE"), 36)
	col.add_child(sub)
	var gap := Control.new()
	gap.custom_minimum_size = Vector2(0, 30)
	col.add_child(gap)
	_menu = VBoxContainer.new()
	_menu.add_theme_constant_override("separation", 10)
	col.add_child(_menu)
	var sv := get_node_or_null("/root/SaveSystem")
	var has_save: bool = sv != null and sv.has_save()
	if has_save:
		_first = _button(_menu, Loc.t("MENU_CONTINUE"), func(): _start(false))
		_button(_menu, Loc.t("MENU_NEW_GAME"), _ask_new)
	else:
		_first = _button(_menu, Loc.t("MENU_START"), func(): _start(true))
	_button(_menu, Loc.t("MENU_WORKSHOP"), _show_workshop)
	_button(_menu, Loc.t("MENU_SETTINGS"), _show_settings)
	_button(_menu, Loc.t("MENU_QUIT"), func(): get_tree().quit())
	_confirm = VBoxContainer.new()
	_confirm.visible = false
	var q := HudStyle.make_label(Loc.t("MENU_CONFIRM_NEW"), 24)
	q.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	q.custom_minimum_size = Vector2(700, 0)
	_confirm.add_child(q)
	_button(_confirm, Loc.t("MENU_NO"), func():
		_confirm.visible = false
		_menu.visible = true
		_first.grab_focus())
	_button(_confirm, Loc.t("MENU_YES"), func(): _start(true))
	col.add_child(_confirm)
	_settings = SettingsPanel.new()
	_settings.visible = false
	_settings.closed.connect(func():
		_settings.visible = false
		_menu.visible = true
		_first.grab_focus())
	col.add_child(_settings)
	_first.call_deferred("grab_focus")

func _input(event: InputEvent) -> void:
	Prompts.note_event(event)

func _button(parent: Control, text: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = text
	UiInput.style_button(b)
	b.pressed.connect(cb)
	parent.add_child(b)
	return b

func _show_workshop() -> void:
	var ws := Workshop.new()
	ws.closed.connect(func():
		ws.queue_free()
		_menu.visible = true
		_first.grab_focus())
	_menu.visible = false
	add_child(ws)

func _show_settings() -> void:
	_menu.visible = false
	_settings.visible = true
	_settings._rebuild()

func _ask_new() -> void:
	_menu.visible = false
	_confirm.visible = true
	_confirm.get_child(1).grab_focus()

static func resolve_start_scene() -> String:
	if start_scene != "" and ResourceLoader.exists(start_scene):
		return start_scene
	for p in START_CANDIDATES:
		if ResourceLoader.exists(p):
			return p
	return ""

func _audio_menu(on: bool) -> void:
	var a := get_node_or_null("/root/Audio")
	if a != null:
		a.set_situation({"menu": on})

func _start(new_game: bool) -> void:
	_audio_menu(false)
	var sv := get_node_or_null("/root/SaveSystem")
	if new_game:
		if sv != null:
			sv.reset()
			sv.save_game()
		get_node("/root/Settings").reset_hints()
	if not start_requested.get_connections().is_empty():
		start_requested.emit(new_game)
		return
	var path := resolve_start_scene()
	if path != "":
		get_tree().change_scene_to_file(path)
