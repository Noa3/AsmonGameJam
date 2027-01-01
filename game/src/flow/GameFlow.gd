class_name GameFlow
extends RefCounted
## Start flow: Title -> (New Game) Intro -> Drop -> Mission 1.   Title -> (Continue) mission.
## Scene switching lives here so the title menu (HUD task), the intro and the mission levels
## only know one-line calls. Missions that do not exist yet fall back to the test arena.

const TITLE := "res://scenes/intro/Title.tscn"
const INTRO := "res://scenes/cutscenes/Intro.tscn"
const DROP := "res://scenes/cutscenes/Drop.tscn"
const FALLBACK := "res://scenes/test/FlightTest.tscn"
const MISSION_SCENES := {
	&"m1_valley": "res://scenes/mission_01/Mission01.tscn",
	&"m2_foundry": "res://scenes/mission_02/Mission02.tscn",
	&"m3_fortress": "res://scenes/mission_03/Mission03.tscn",
}

## Set by the drop, read once by the mission level: {"from_drop": true, "mech": "klinge"}.
## A mission scene calls GameFlow.consume_drop_handoff() in _ready to know it starts after the
## landing (skip its own intro, play the "LIGHT ATTACK" hint, first enemies approach slowly).
static var drop_handoff: Dictionary = {}

static func _tree() -> SceneTree:
	return Engine.get_main_loop() as SceneTree

static func _overlay() -> FadeOverlay:
	var root := _tree().root
	var o := root.get_node_or_null("FadeOverlay") as FadeOverlay
	if o == null:
		o = FadeOverlay.new()
		root.add_child(o)
	return o

static func change_scene(path: String, color: Color = Color.BLACK, t_out: float = 0.5, t_in: float = 0.6) -> void:
	_overlay().transition(path, color, t_out, t_in)

## True when there is something to continue (a finished mission or a checkpoint).
static func has_progress() -> bool:
	if not Autoloads.save().has_save():
		return false
	return not (Autoloads.save().data["missions_done"] as Array).is_empty() \
			or not (Autoloads.save().data["checkpoint"] as Dictionary).is_empty()

static func new_game() -> void:
	Autoloads.save().reset()
	Autoloads.save().save_game()
	drop_handoff = {}
	change_scene(INTRO, Color.BLACK, 0.7, 0.8)

static func continue_game() -> void:
	goto_mission(StringName(Autoloads.save().data["current_mission"]))

static func goto_mission(id: StringName, color: Color = Color.BLACK) -> void:
	change_scene(mission_scene_path(id), color)

static func mission_scene_path(id: StringName) -> String:
	var p: String = MISSION_SCENES.get(id, "")
	if p != "" and ResourceLoader.exists(p):
		return p
	return FALLBACK

static func goto_drop() -> void:
	change_scene(DROP, Color.WHITE, 0.25, 0.7)

## Called by the drop after the landing. The mission starts where the mech stands.
static func finish_drop() -> void:
	drop_handoff = {"from_drop": true, "mech": Autoloads.save().data["mech"]}
	Autoloads.save().reach_checkpoint(&"m1_valley", &"landing")
	goto_mission(&"m1_valley", Color(0.85, 0.78, 0.66))

static func consume_drop_handoff() -> Dictionary:
	var d := drop_handoff
	drop_handoff = {}
	return d
