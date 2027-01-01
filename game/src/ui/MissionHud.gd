class_name MissionHud
extends RefCounted
## One call wires a mission scene to the HUD:  MissionHud.attach(self)  (in the mission's _ready,
## after the player exists). Works with any node that has `player` and the mission signals
## (objective_changed(key, text), progress_changed(kos, total), checkpoint_saved(id)).
## Mission text is looked up again in the player's language, so the HUD follows Settings.

static func attach(mission: Node, sector_name: String = "VALLEY", sector_number: int = 1) -> MechHUD:
	Loc.install()
	var ob: Node = mission.get_node("/root/Objectives")
	ob.set_sector(sector_name, sector_number)
	var hud := MechHUD.new()
	mission.add_child(hud)
	var player: MechBody = mission.get("player")
	if player != null:
		hud.bind(player)
	mission.add_child(PauseMenu.new())
	if mission.has_signal(&"objective_changed"):
		mission.connect(&"objective_changed", func(key: StringName, text: String):
			var lang: String = mission.get_node("/root/Settings").effective_language()
			var mt: Script = load("res://src/mission/MissionText.gd")
			ob.set_objective(mt.get_text(key, lang) if mt != null else text))
	if mission.has_signal(&"progress_changed"):
		mission.connect(&"progress_changed", func(kos: int, total: int): ob.set_progress(kos, total))
	if mission.has_signal(&"checkpoint_saved"):
		mission.connect(&"checkpoint_saved", func(_id): ob.toast(Loc.t("TOAST_CHECKPOINT")))
	return hud
