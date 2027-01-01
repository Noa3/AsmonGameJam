class_name Mission01
extends Node3D
## Mission 1 "Valley of the Sword" (~15 min, GDD 8 + docs/MISSIONS.md).
## Flow: DROP -> ZONE_A -> TRAVERSE (+optional CAMP) -> ZONE_B -> BOSS -> DONE
## Interfaces for other tasks:
##   signal objective_changed(key, text)      HUD: always show `text` (MissionText keys)
##   signal progress_changed(kos, total)       HUD: K.O. counter of the current zone
##   signal section_changed(section)           music/sound: switch layers per section
##   signal boss_fight_requested(spawn, arena) boss task: spawn Iron Paladin at `spawn`, centre `arena`
##   func boss_defeated()                      called on the boss' reward_done (after the reward choice)
##   signal mission_completed                  SaveSystem.complete_mission is already called
##   MissionCheckpoint nodes in group "checkpoint"; respawn_at_checkpoint() after player death

enum Section { DROP, ZONE_A, TRAVERSE, ZONE_B, BOSS, DONE }

signal objective_changed(key: StringName, text: String)
signal progress_changed(kos: int, total: int)
signal section_changed(section: int)
signal checkpoint_saved(id: StringName)
signal camp_looted
signal boss_fight_requested(spawn: Vector3, arena: Vector3)
signal mission_completed

const MISSION_ID := &"m1_valley"
## Hand-over point for the intro/drop task: the mission begins when the player lands.
## The intro places the mech anywhere above LANDING_POINT (fall path is free of terrain),
## e.g. Vector3(0, DROP_HEIGHT, 0), and the DROP section ends on MechBody.landed.
const LANDING_POINT := Vector3(0, 0, -20)
const DROP_HEIGHT := 260.0
## Same world for the intro drop (Noa: no new arena after the jump): DropSequence builds
## ValleyTerrain at these coordinates, the airship hovers at DROP_SHIP_POS (above the valley, inside
## the 420 m wide gorge, 90 m walls), the mech falls to LANDING_POINT and the mission carries on there.
const DROP_SHIP_POS := Vector3(0, 430, 150)
const LANDING_YAW := 0.0   # facing -Z, toward the castle on the far hill
const ZONE_A_WAVES := [{"mobs": 8, "elites": 0}, {"mobs": 9, "elites": 3}, {"mobs": 10, "elites": 4}]
const ZONE_B_WAVES := [{"mobs": 12, "elites": 2}, {"mobs": 12, "elites": 4}, {"mobs": 14, "elites": 6}]
const FTUE_PASSIVE_SECONDS := 90.0   # GDD 9: first 90 s enemies do not attack

@export var spawn_boss := true   ## false: another scene spawns the boss via boss_fight_requested
var section: int = Section.DROP
var terrain: ValleyTerrain
var player: MechBody
var camera: MechCamera
var spawner_a: WaveSpawner
var spawner_b: WaveSpawner
var camp_done := false
var lang := "de"
var checkpoints := {}   # id -> MissionCheckpoint

func _ready() -> void:
	MechInput.ensure_actions()
	terrain = ValleyTerrain.new()
	terrain.name = "Terrain"
	add_child(terrain)
	terrain.build()
	terrain.apply_realistic_materials()
	_build_triggers()
	_spawn_player()
	_build_bounds()
	MissionHud.attach(self)   # HUD, pause menu, goal banner (src/ui/MissionHud.gd)
	var resume: StringName = SaveSystem.current_checkpoint(MISSION_ID)
	# After the intro drop (GameFlow) the mech has already landed: start on the ground at
	# the landing point in Zone A instead of dropping a second time.
	var handoff := GameFlow.consume_drop_handoff()
	match resume:
		&"zone_b": _enter(Section.ZONE_B, true)
		&"boss": _enter(Section.BOSS, true)
		_:
			if handoff.get("from_drop", false):
				# same world as the intro drop: continue exactly where the mech landed
				player.global_position = handoff.get("pos", LANDING_POINT + Vector3(0, 0.3, 0))
				player.velocity = Vector3.ZERO
				camera.yaw = float(handoff.get("cam_yaw", LANDING_YAW))
				_enter(Section.ZONE_A)
			else:
				_enter(Section.DROP)

# ------------------------------------------------------------ setup
var bounds: PlayBounds

func _build_bounds() -> void:
	bounds = PlayBounds.new()
	bounds.name = "PlayBounds"
	bounds.rect = Rect2(-270, ValleyTerrain.BOSS_Z - 130.0, 540, 1000)
	bounds.ceiling = 220.0
	bounds.mission = self
	bounds.player = player
	bounds.active_fn = func() -> bool: return section != Section.DROP and section != Section.DONE
	bounds.marker_fn = _marker_target
	add_child(bounds)

func _marker_target() -> Variant:
	match section:
		Section.ZONE_A, Section.ZONE_B:
			var e: Node3D = PlayBounds.nearest_enemy(player.global_position, [spawner_a, spawner_b])
			if e != null:
				return e
			return Vector3(0, 0, ValleyTerrain.ZONE_A_Z if section == Section.ZONE_A else ValleyTerrain.ZONE_B_Z)
		Section.TRAVERSE: return Vector3(0, 0, ValleyTerrain.RIVER_Z - 45.0)
		Section.BOSS:
			if boss != null and is_instance_valid(boss):
				return boss
			return Vector3(0, 0, ValleyTerrain.BOSS_Z + 60.0)
	return null

func _spawn_player() -> void:
	var cls: Script = Klinge
	match str(SaveSystem.data.get("mech", "klinge")):
		"falke": cls = Falke
		"bastion": cls = Bastion
	player = cls.new()
	add_child(player)
	var c: Dictionary = SaveSystem.data.get("colors", {})
	player.set_colors(Color(c.get("primary", "#EDE3C7")), Color(c.get("accent", "#D9A833")))
	var combat := MechCombat.new()
	combat.body = player
	player.add_child(combat)
	camera = MechCamera.new()
	add_child(camera)
	camera.target = player
	player.global_position = LANDING_POINT + Vector3(0, DROP_HEIGHT, 0)

func _build_triggers() -> void:
	_checkpoint(&"landing", LANDING_POINT + Vector3(0, 0, -10), 25.0, Vector3.ZERO, func(): return section == Section.DROP).reached.connect(func(_i): _on_landed(0.0))
	_checkpoint(&"zone_b", Vector3(0, 0, ValleyTerrain.RIVER_Z - 45.0), 40.0, Vector3(ValleyTerrain.WIDTH, 80, 30), func(): return section == Section.TRAVERSE).reached.connect(func(_i): _on_crossed())
	_checkpoint(&"boss", Vector3(0, 0, ValleyTerrain.BOSS_Z + 60.0), 30.0, Vector3(110, 60, 20), func(): return section == Section.BOSS).reached.connect(func(_i): _on_boss_gate())
	var camp := MissionCheckpoint.new()   # reuse as plain trigger; does not save
	camp.id = &"camp"
	camp.radius = 8.0
	camp.position = ValleyTerrain.CAMP_POS + Vector3(8, 1, 2)
	add_child(camp)
	camp.reached.connect(func(_i): _on_camp())
	camp.set_meta(&"no_save", true)
	camp_done = bool(SaveSystem.data.get("flags", {}).get("m1_camp_looted", false))
	spawner_a = _spawner(Vector3(0, 0, ValleyTerrain.ZONE_A_Z), ZONE_A_WAVES, FTUE_PASSIVE_SECONDS)
	spawner_b = _spawner(Vector3(0, 0, ValleyTerrain.ZONE_B_Z), ZONE_B_WAVES, 0.0)
	spawner_a.cleared.connect(func(): _enter(Section.TRAVERSE))
	spawner_b.cleared.connect(func(): _enter(Section.BOSS))
	spawner_a.progress.connect(func(k, t): progress_changed.emit(k, t))
	spawner_b.progress.connect(func(k, t): progress_changed.emit(k, t))

func _checkpoint(id: StringName, pos: Vector3, radius: float, box := Vector3.ZERO, cond := Callable()) -> MissionCheckpoint:
	var cp := MissionCheckpoint.new()
	cp.mission = MISSION_ID
	cp.id = id
	cp.radius = radius
	cp.box_size = box
	cp.condition = cond
	cp.position = pos
	cp.add_to_group(&"checkpoint")
	add_child(cp)
	checkpoints[id] = cp
	return cp

func _spawner(pos: Vector3, waves: Array, passive: float) -> WaveSpawner:
	var s := WaveSpawner.new()
	s.position = pos
	s.passive_seconds = passive
	add_child(s)
	s.configure(waves)
	return s

# ------------------------------------------------------------ flow
func _enter(s: int, resumed := false) -> void:
	section = s
	section_changed.emit(s)
	match s:
		Section.DROP:
			_objective(&"obj_drop")
			player.landed.connect(_on_landed, CONNECT_ONE_SHOT)
		Section.ZONE_A:
			_objective(&"obj_zone_a")
			spawner_a.start()
		Section.TRAVERSE:
			_objective(&"obj_traverse")
		Section.ZONE_B:
			if resumed:
				player.global_position = checkpoints[&"zone_b"].respawn_position()
			_objective(&"obj_zone_b")
			spawner_b.start()
		Section.BOSS:
			if resumed:
				player.global_position = checkpoints[&"boss"].respawn_position()
			_objective(&"obj_boss")
		Section.DONE:
			_objective(&"obj_done")

func _objective(key: StringName) -> void:
	objective_changed.emit(key, MissionText.get_text(key, lang))

func _on_landed(_speed: float) -> void:
	if section != Section.DROP:
		return
	_enter(Section.ZONE_A)

func _on_crossed() -> void:
	if section == Section.TRAVERSE:
		_enter(Section.ZONE_B)

var boss: IronPaladin

func _on_boss_gate() -> void:
	if section == Section.BOSS:
		SaveSystem.reach_checkpoint(MISSION_ID, &"boss")
		var spawn := Vector3(0, 0.2, ValleyTerrain.BOSS_Z - 20.0)
		boss_fight_requested.emit(spawn, Vector3(0, 0, ValleyTerrain.BOSS_Z))
		if boss == null and spawn_boss:
			boss = IronPaladin.new()
			add_child(boss)
			boss.global_position = spawn
			boss.reward_done.connect(func(_p): boss_defeated())   # mission ends after the reward choice

func _on_camp() -> void:
	if camp_done:
		return
	camp_done = true
	# Loot (blue-tier chest, GDD 8.3): a full Aether Gel refill, remembered in the save.
	if player.parts != null:
		player.parts.refill_gel()
	SaveSystem.data["flags"]["m1_camp_looted"] = true
	SaveSystem.save_game()
	camp_looted.emit()

func boss_defeated() -> void:
	if section != Section.BOSS:
		return
	SaveSystem.complete_mission(MISSION_ID)
	_enter(Section.DONE)
	mission_completed.emit()

func respawn_at_checkpoint() -> void:
	var id: StringName = SaveSystem.current_checkpoint(MISSION_ID)
	var cp: MissionCheckpoint = checkpoints.get(id, checkpoints[&"landing"])
	player.global_position = cp.respawn_position()
	player.velocity = Vector3.ZERO
