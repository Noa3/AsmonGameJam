extends Node
## Autoload "SaveSystem". Persistent progress in user:// (never the game folder, GDD §14.6).
##
## Stores: finished missions, current mission, latest checkpoint, chosen mech, colours,
## gel canisters, K.O. total. Autosave points (proposal, Noa 2027-01-01):
## start of every section and right before each boss; after a defeat the player resumes at
## the checkpoint and can skip the boss entrance on the second attempt.
## "Special decisions" are undecided, so there is no decision storage yet (`flags` is reserved).
## Writes are atomic (temp file + rename) with a .bak copy, so a crash cannot corrupt the save.

signal saved
signal checkpoint_reached(mission: StringName, checkpoint: StringName)

const VERSION := 1
const MISSIONS: Array[StringName] = [&"m1_valley", &"m2_foundry", &"m3_fortress"]

var save_path: String = "user://save.json"
var data: Dictionary = {}

func _ready() -> void:
	load_game()

func _default() -> Dictionary:
	return {
		"version": VERSION,
		"missions_done": [],
		"current_mission": MISSIONS[0],
		"checkpoint": {},          # {"mission": id, "id": id}
		"mech": "klinge",
		"colors": {"primary": "#EDE3C7", "accent": "#D9A833"},
		"gel": 3,
		"ko_total": 0,
		"boss_seen": [],           # boss ids whose entrance was watched (skippable next time)
		"abilities": {},           # boss id -> chosen ability id (permanent, one of two)
		"flags": {},               # reserved for story decisions
	}

func reset() -> void:
	data = _default()

func load_game() -> bool:
	for path in [save_path, save_path + ".bak"]:
		if FileAccess.file_exists(path):
			var f := FileAccess.open(path, FileAccess.READ)
			if f != null:
				var parsed: Variant = JSON.parse_string(f.get_as_text())
				if parsed is Dictionary and parsed.get("version", 0) <= VERSION:
					data = _default()
					data.merge(parsed, true)
					return true
	data = _default()
	return false

func save_game() -> bool:
	var tmp := save_path + ".tmp"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	if f == null:
		push_warning("SaveSystem: cannot write %s" % tmp)
		return false
	f.store_string(JSON.stringify(data, "\t"))
	f.close()
	if FileAccess.file_exists(save_path):
		DirAccess.copy_absolute(save_path, save_path + ".bak")
	var dir := DirAccess.open(save_path.get_base_dir())
	if dir == null or dir.rename(tmp, save_path) != OK:
		return false
	saved.emit()
	return true

func has_save() -> bool:
	return FileAccess.file_exists(save_path)

func is_mission_done(mission: StringName) -> bool:
	return mission in data["missions_done"]

## Call when the mission's end is reached. Unlocks the next mission and clears the checkpoint.
func complete_mission(mission: StringName) -> void:
	if not is_mission_done(mission):
		data["missions_done"].append(String(mission))
	var i := MISSIONS.find(mission)
	if i >= 0 and i + 1 < MISSIONS.size():
		data["current_mission"] = String(MISSIONS[i + 1])
	data["checkpoint"] = {}
	save_game()

func is_unlocked(mission: StringName) -> bool:
	var i := MISSIONS.find(mission)
	return i == 0 or (i > 0 and is_mission_done(MISSIONS[i - 1]))

func is_game_finished() -> bool:
	return is_mission_done(MISSIONS[MISSIONS.size() - 1])

## Autosave at the start of a section and before a boss.
func reach_checkpoint(mission: StringName, checkpoint: StringName) -> void:
	data["checkpoint"] = {"mission": String(mission), "id": String(checkpoint)}
	save_game()
	checkpoint_reached.emit(mission, checkpoint)

func current_checkpoint(mission: StringName) -> StringName:
	var c: Dictionary = data["checkpoint"]
	if c.get("mission", "") == String(mission):
		return StringName(c.get("id", ""))
	return &""

func mark_boss_seen(boss: StringName) -> void:
	if not (String(boss) in data["boss_seen"]):
		data["boss_seen"].append(String(boss))
		save_game()

## First attempt shows the entrance; later attempts may skip it.
func can_skip_boss_entrance(boss: StringName) -> bool:
	return String(boss) in data["boss_seen"]

## ---- boss rewards: after each boss the player keeps ONE of two permanent abilities ----
## The pair per boss is defined in docs/BOSS-REWARDS.md / the reward table (later data file).
func choose_ability(boss: StringName, ability: StringName) -> bool:
	if data["abilities"].has(String(boss)):
		return false   # the choice is final for this playthrough
	data["abilities"][String(boss)] = String(ability)
	save_game()
	return true

func ability_for(boss: StringName) -> StringName:
	return StringName(data["abilities"].get(String(boss), ""))

func has_ability(ability: StringName) -> bool:
	return String(ability) in data["abilities"].values()

func reward_pending(boss: StringName) -> bool:
	return String(boss) in data["boss_seen"] and not data["abilities"].has(String(boss))
