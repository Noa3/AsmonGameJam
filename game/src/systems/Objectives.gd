extends Node
## Autoload "Objectives". The HUD always shows the current goal (design compass: a streamer
## must know what to do next). Mission scripts only call this; they never touch HUD nodes.
##
##   Objectives.set_sector("VALLEY", 7)              # top-left label "SECTOR 07 / VALLEY"
##   Objectives.set_objective("Clear the pass", {})   # or a tr() key from Loc / your own table
##   Objectives.set_progress(12, 40)                  # optional "12 / 40" after the goal
##   Objectives.set_marker_node(boss)  /  set_marker_position(Vector3)   # on-screen waypoint
##   Objectives.clear_marker()
##   Objectives.toast("Checkpoint saved")             # short message under the goal
##   Objectives.subtitle("Kite", "Hold on!")          # cutscene/voice subtitle, queued, any scene
##   Objectives.clear_subtitles()                     # e.g. when a cutscene is skipped

signal objective_changed
signal marker_changed
signal toast_requested(text: String)

var text_key: String = ""
var text_args: Dictionary = {}
var progress_now: int = -1
var progress_total: int = 0
var sector_name: String = ""
var sector_number: int = 0
var marker_node: Node3D
var marker_pos: Vector3
var marker_active: bool = false
var subtitles: SubtitleLayer

func _ready() -> void:
	subtitles = SubtitleLayer.new()
	subtitles.name = "Subtitles"
	add_child(subtitles)

func subtitle(speaker: String, text: String, duration: float = -1.0) -> void:
	subtitles.say(speaker, text, duration)

func clear_subtitles() -> void:
	subtitles.clear()

func set_sector(sector: String, number: int = 0) -> void:
	sector_name = sector
	sector_number = number
	objective_changed.emit()

func set_objective(key: String, args: Dictionary = {}) -> void:
	text_key = key
	text_args = args
	progress_now = -1
	objective_changed.emit()

func set_progress(now: int, total: int) -> void:
	progress_now = now
	progress_total = total
	objective_changed.emit()

func clear() -> void:
	text_key = ""
	text_args = {}
	progress_now = -1
	clear_marker()
	objective_changed.emit()

func set_marker_node(n: Node3D) -> void:
	marker_node = n
	marker_active = n != null
	marker_changed.emit()

func set_marker_position(p: Vector3) -> void:
	marker_node = null
	marker_pos = p
	marker_active = true
	marker_changed.emit()

func clear_marker() -> void:
	marker_node = null
	marker_active = false
	marker_changed.emit()

func marker_world_position() -> Vector3:
	if marker_node != null and is_instance_valid(marker_node):
		return marker_node.global_position
	return marker_pos

func toast(text: String) -> void:
	toast_requested.emit(text)

## Goal text ready to display.
func goal_text() -> String:
	if text_key == "":
		return ""
	var s := Loc.t(text_key, text_args)
	if progress_now >= 0:
		s += "   %d / %d" % [progress_now, progress_total]
	return s

func sector_text() -> String:
	if sector_name == "" and sector_number == 0:
		return ""
	if sector_number > 0:
		return "%s / %s" % [Loc.t("HUD_SECTOR", {"n": "%02d" % sector_number}), sector_name]
	return sector_name
