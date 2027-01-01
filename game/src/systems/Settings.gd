extends Node
## Autoload "Settings". Player options persisted in user://settings.cfg (GDD Task 4.3).
## Also remembers which first-play tips were already shown.

signal changed(key: StringName)

const PATH := "user://settings.cfg"
const RESOLUTIONS: Array[Vector2i] = [Vector2i(1280, 720), Vector2i(1600, 900), Vector2i(1920, 1080), Vector2i(2560, 1440)]
const QUALITY_SCALE := [0.67, 0.83, 1.0, 1.0]

var path: String = PATH
var language: String = ""           ## "" = follow the OS
var master_volume: float = 1.0
var music_volume: float = 0.8
var sfx_volume: float = 1.0
var ui_scale: float = 1.0
var colorblind: bool = false
var motion_comfort: bool = false
var hints_enabled: bool = true
var subtitles: bool = true
var fullscreen: bool = false
var quality: int = 2
var resolution: int = 2             ## index into RESOLUTIONS (windowed mode only)
var hints_seen: Array = []
var bindings: Dictionary = {}       ## Remap.serialize() of user changes, empty = defaults

func _ready() -> void:
	Loc.install()
	MechInput.ensure_actions()
	UiInput.ensure_actions()
	load_settings()
	apply_all()
	if not bindings.is_empty():
		Remap.deserialize(bindings)

func load_settings() -> void:
	var cf := ConfigFile.new()
	if cf.load(path) != OK:
		return
	language = cf.get_value("ui", "language", language)
	master_volume = clampf(cf.get_value("audio", "master", master_volume), 0.0, 1.0)
	music_volume = clampf(cf.get_value("audio", "music", music_volume), 0.0, 1.0)
	sfx_volume = clampf(cf.get_value("audio", "sfx", sfx_volume), 0.0, 1.0)
	ui_scale = clampf(cf.get_value("ui", "scale", ui_scale), 0.8, 1.6)
	colorblind = cf.get_value("ui", "colorblind", colorblind)
	motion_comfort = cf.get_value("ui", "motion_comfort", motion_comfort)
	hints_enabled = cf.get_value("ui", "hints", hints_enabled)
	subtitles = cf.get_value("ui", "subtitles", subtitles)
	fullscreen = cf.get_value("video", "fullscreen", fullscreen)
	quality = clampi(cf.get_value("video", "quality", quality), 0, 3)
	resolution = clampi(cf.get_value("video", "resolution", resolution), 0, RESOLUTIONS.size() - 1)
	hints_seen = cf.get_value("ui", "hints_seen", hints_seen)
	bindings = cf.get_value("input", "bindings", bindings)

func save_settings() -> void:
	var cf := ConfigFile.new()
	cf.set_value("ui", "language", language)
	cf.set_value("audio", "master", master_volume)
	cf.set_value("audio", "music", music_volume)
	cf.set_value("audio", "sfx", sfx_volume)
	cf.set_value("ui", "scale", ui_scale)
	cf.set_value("ui", "colorblind", colorblind)
	cf.set_value("ui", "motion_comfort", motion_comfort)
	cf.set_value("ui", "hints", hints_enabled)
	cf.set_value("ui", "subtitles", subtitles)
	cf.set_value("video", "fullscreen", fullscreen)
	cf.set_value("video", "quality", quality)
	cf.set_value("video", "resolution", resolution)
	cf.set_value("ui", "hints_seen", hints_seen)
	cf.set_value("input", "bindings", bindings)
	cf.save(path)

func effective_language() -> String:
	if language in Loc.LOCALES:
		return language
	var os_lang := OS.get_locale_language()
	return os_lang if os_lang in Loc.LOCALES else "en"

func apply_all() -> void:
	TranslationServer.set_locale(effective_language())
	_set_bus(&"Master", master_volume)
	_set_bus(&"Music", music_volume)
	_set_bus(&"SFX", sfx_volume)
	var win := get_window()
	if win != null:
		win.content_scale_factor = ui_scale
		win.scaling_3d_scale = QUALITY_SCALE[quality]
		if DisplayServer.get_name() != "headless":
			win.mode = Window.MODE_FULLSCREEN if fullscreen else Window.MODE_WINDOWED
			if not fullscreen and win.size != RESOLUTIONS[resolution]:
				win.size = RESOLUTIONS[resolution]

func _set_bus(bus: StringName, linear: float) -> void:
	var idx := AudioServer.get_bus_index(bus)
	if idx >= 0:
		AudioServer.set_bus_volume_db(idx, linear_to_db(maxf(linear, 0.0001)))
		AudioServer.set_bus_mute(idx, linear <= 0.001)

## Change one option by name, apply it, save it.
func set_option(key: StringName, value: Variant) -> void:
	set(key, value)
	apply_all()
	save_settings()
	changed.emit(key)

## Camera code can multiply its shake by this (motion comfort toggle).
func shake_scale() -> float:
	return 0.25 if motion_comfort else 1.0

func mark_hint_seen(id: StringName) -> void:
	if not hints_seen.has(String(id)):
		hints_seen.append(String(id))
		save_settings()

func hint_seen(id: StringName) -> bool:
	return hints_seen.has(String(id))

func reset_hints() -> void:
	hints_seen.clear()
	save_settings()

## Call after the player changed a binding in the controls screen.
func store_bindings() -> void:
	bindings = Remap.serialize()
	save_settings()

func reset_bindings() -> void:
	bindings = {}
	for a in Remap.ACTIONS:
		InputMap.action_erase_events(a)
	InputMap.load_from_project_settings()
	MechInput.ensure_actions()
	UiInput.ensure_actions()
	save_settings()
