class_name SubtitleLayer
extends CanvasLayer
## Subtitles for cutscenes and voice lines. Lives as a child of the Objectives autoload, so
## it works in every scene (intro, boss entrances, missions), also without a HUD.
## Lines queue up; each is shown for `duration` seconds (default from text length).
## Respects Settings.subtitles. Speaker name is coloured and always in front.

var _panel: PanelContainer
var _speaker: Label
var _text: Label
var _queue: Array = []
var _time_left := 0.0
var current_text := ""

func _init() -> void:
	layer = 70
	process_mode = Node.PROCESS_MODE_ALWAYS

func _ready() -> void:
	_panel = PanelContainer.new()
	_panel.add_theme_stylebox_override("panel", HudStyle.panel_style(0.8, Color(1, 1, 1, 0.3)))
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var v := VBoxContainer.new()
	_panel.add_child(v)
	_speaker = HudStyle.make_label("", 22, HudStyle.c_gold())
	_text = HudStyle.make_label("", 30)
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.custom_minimum_size = Vector2(1100, 0)
	v.add_child(_speaker)
	v.add_child(_text)
	_panel.visible = false
	add_child(_panel)

func say(speaker: String, text: String, duration: float = -1.0) -> void:
	if duration <= 0.0:
		duration = clampf(1.5 + text.length() * 0.055, 2.0, 9.0)
	_queue.append({"speaker": speaker, "text": text, "duration": duration})
	if current_text == "":
		_next()

func clear() -> void:
	_queue.clear()
	_time_left = 0.0
	current_text = ""
	_panel.visible = false

func _next() -> void:
	if _queue.is_empty():
		current_text = ""
		_panel.visible = false
		return
	var l: Dictionary = _queue.pop_front()
	current_text = l["text"]
	_time_left = l["duration"]
	var settings := get_node_or_null("/root/Settings")
	var enabled: bool = settings == null or settings.subtitles
	_speaker.text = l["speaker"]
	_speaker.visible = l["speaker"] != ""
	_text.text = l["text"]
	_panel.visible = enabled
	_panel.size = Vector2.ZERO
	await get_tree().process_frame
	var vp := get_viewport().get_visible_rect().size
	_panel.position = Vector2(vp.x * 0.5 - _panel.size.x * 0.5, vp.y * 0.95 - _panel.size.y)

func _process(delta: float) -> void:
	if current_text == "":
		return
	_time_left -= delta
	if _time_left <= 0.0:
		_next()
