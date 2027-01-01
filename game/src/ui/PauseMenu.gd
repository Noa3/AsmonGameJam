class_name PauseMenu
extends CanvasLayer
## Pause menu. Add one to a mission scene:  add_child(PauseMenu.new()).
## Esc / gamepad Start toggles it and pauses the tree. While paused it shows the current goal
## and the controls, so a viewer (or the player after a break) knows what to do next.
## Mission code can connect `restart_requested` / `main_menu_requested`; without listeners the
## defaults reload the current scene / open the main menu scene.

signal resumed
signal restart_requested
signal main_menu_requested

const MAIN_MENU_SCENE := "res://scenes/ui/MainMenu.tscn"

var _root: Control
var _menu: VBoxContainer
var _settings: SettingsPanel
var _goal: Label
var _controls: Label
var _confirm: VBoxContainer
var _first_btn: Button
var open: bool = false

func _init() -> void:
	layer = 60
	process_mode = Node.PROCESS_MODE_ALWAYS

func _ready() -> void:
	Loc.install()
	UiInput.ensure_actions()
	_build()
	_set_open(false)

func _build() -> void:
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_root)
	var dim := ColorRect.new()
	dim.color = Color(0, 0.01, 0.03, 0.72)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.add_child(dim)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.add_child(center)
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 12)
	center.add_child(col)
	var title := HudStyle.make_label(Loc.t("HUD_PAUSED"), 56)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	col.add_child(title)
	_goal = HudStyle.make_label("", 24, HudStyle.c_gold())
	_goal.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	col.add_child(_goal)
	_menu = VBoxContainer.new()
	_menu.add_theme_constant_override("separation", 10)
	col.add_child(_menu)
	_first_btn = _button(_menu, Loc.t("MENU_RESUME"), close)
	_button(_menu, Loc.t("MENU_SETTINGS"), _show_settings)
	_button(_menu, Loc.t("MENU_RESTART_CP"), _on_restart)
	_button(_menu, Loc.t("MENU_MAIN"), _ask_main)
	_button(_menu, Loc.t("MENU_QUIT"), func(): get_tree().quit())
	_controls = HudStyle.make_label("", 20, Color(0.85, 0.9, 1))
	_controls.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_controls.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_controls.custom_minimum_size = Vector2(900, 0)
	col.add_child(_controls)
	_confirm = VBoxContainer.new()
	_confirm.visible = false
	var q := HudStyle.make_label(Loc.t("MENU_CONFIRM_MAIN"), 24)
	q.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	q.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	q.custom_minimum_size = Vector2(700, 0)
	_confirm.add_child(q)
	_button(_confirm, Loc.t("MENU_NO"), func():
		_confirm.visible = false
		_menu.visible = true
		_first_btn.grab_focus())
	_button(_confirm, Loc.t("MENU_YES"), _on_main)
	col.add_child(_confirm)
	_settings = SettingsPanel.new()
	_settings.visible = false
	_settings.closed.connect(func():
		_settings.visible = false
		_menu.visible = true
		_first_btn.grab_focus())
	col.add_child(_settings)

func _button(parent: Control, text: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = text
	UiInput.style_button(b)
	b.pressed.connect(cb)
	parent.add_child(b)
	return b

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"pause"):
		get_viewport().set_input_as_handled()
		if open:
			if _settings.visible or _confirm.visible:
				return   # those screens handle Esc themselves
			close()
		else:
			open_menu()

func open_menu() -> void:
	_set_open(true)

func close() -> void:
	_set_open(false)
	resumed.emit()

func _set_open(v: bool) -> void:
	open = v
	_root.visible = v
	get_tree().paused = v
	var a := get_node_or_null("/root/Audio")
	if a != null:
		a.set_situation({"menu": v})
	if v:
		_menu.visible = true
		_settings.visible = false
		_confirm.visible = false
		var ob := get_node_or_null("/root/Objectives")
		var g: String = ob.goal_text() if ob != null else ""
		_goal.text = "%s: %s" % [Loc.t("HUD_GOAL"), g] if g != "" else ""
		_controls.text = Loc.t("MENU_CONTROLS_PAD" if Prompts.gamepad else "MENU_CONTROLS_KB")
		_first_btn.call_deferred("grab_focus")
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

func _show_settings() -> void:
	_menu.visible = false
	_settings.visible = true
	_settings._rebuild()

func _ask_main() -> void:
	_menu.visible = false
	_confirm.visible = true
	_confirm.get_child(1).grab_focus()

func _on_restart() -> void:
	_set_open(false)
	if restart_requested.get_connections().is_empty():
		get_tree().reload_current_scene()
	else:
		restart_requested.emit()

func _on_main() -> void:
	_set_open(false)
	if main_menu_requested.get_connections().is_empty():
		get_tree().change_scene_to_file(MAIN_MENU_SCENE)
	else:
		main_menu_requested.emit()
