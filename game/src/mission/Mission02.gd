class_name Mission02
extends Node3D
## Mission 2 "The Brass Foundry" (~12 min) blockout: same interface as Mission01
## (objective_changed, progress_changed, section_changed, boss_fight_requested, boss_defeated,
## mission_completed, respawn_at_checkpoint). Flow: DROP -> YARD -> CRANES -> HALL -> BOSS -> DONE.
## The Foundry Colossus is built by the boss task: connect boss_fight_requested, spawn it at `spawn`.

enum Section { DROP, YARD, CRANES, HALL, BOSS, DONE }

signal objective_changed(key: StringName, text: String)
signal progress_changed(kos: int, total: int)
signal section_changed(section: int)
signal boss_fight_requested(spawn: Vector3, arena: Vector3)
signal mission_completed

const MISSION_ID := &"m2_foundry"
const LANDING_POINT := FoundryTerrain.LANDING
const DROP_HEIGHT := 240.0
const YARD_WAVES := [{"mobs": 8, "elites": 0}, {"mobs": 9, "elites": 3}, {"mobs": 10, "elites": 4}]
const HALL_WAVES := [{"mobs": 12, "elites": 2}, {"mobs": 12, "elites": 4}, {"mobs": 14, "elites": 6}]
const SLAG_DPS := 25.0

@export var spawn_boss := true
var boss: FoundryColossus
var section: int = Section.DROP
var terrain: FoundryTerrain
var player: MechBody
var camera: MechCamera
var spawner_yard: WaveSpawner
var spawner_hall: WaveSpawner
var checkpoints := {}
var lang := "de"
var _in_slag := 0

func _ready() -> void:
	MechInput.ensure_actions()
	terrain = FoundryTerrain.new()
	add_child(terrain)
	terrain.build()
	for a in terrain.slag_zones:
		a.body_entered.connect(_on_slag_entered)
		a.body_exited.connect(func(b): if b.is_in_group(&"player"): _in_slag = maxi(0, _in_slag - 1))
	_spawn_player()
	_build_triggers()
	_build_bounds()
	var resume: StringName = SaveSystem.current_checkpoint(MISSION_ID)
	match resume:
		&"hall": _enter(Section.HALL, true)
		&"boss": _enter(Section.BOSS, true)
		_: _enter(Section.DROP)

var bounds: PlayBounds

func _build_bounds() -> void:
	bounds = PlayBounds.new()
	bounds.name = "PlayBounds"
	bounds.rect = Rect2(-230, FoundryTerrain.BOSS_Z - 130.0, 460, 1000)
	bounds.ceiling = 220.0
	bounds.mission = self
	bounds.player = player
	bounds.active_fn = func() -> bool: return section != Section.DROP and section != Section.DONE
	bounds.marker_fn = _marker_target
	add_child(bounds)

func _marker_target() -> Variant:
	match section:
		Section.YARD, Section.HALL:
			var e: Node3D = PlayBounds.nearest_enemy(player.global_position, [spawner_yard, spawner_hall])
			if e != null:
				return e
			return Vector3(0, 0, FoundryTerrain.YARD_Z if section == Section.YARD else FoundryTerrain.HALL_Z)
		Section.CRANES: return Vector3(0, 0, FoundryTerrain.CRANES_Z - 90.0)
		Section.BOSS: return Vector3(0, 0, FoundryTerrain.BOSS_Z + 70.0)
	return null

func _on_slag_entered(b: Node3D) -> void:
	if b.is_in_group(&"player"):
		_in_slag += 1
		(b as MechBody).velocity.y = 32.0   # thrown back out of the slag

func _spawn_player() -> void:
	var cls: Script = Klinge
	match str(SaveSystem.data.get("mech", "klinge")):
		"falke": cls = Falke
		"bastion": cls = Bastion
	player = cls.new()
	add_child(player)
	var combat := MechCombat.new()
	combat.body = player
	player.add_child(combat)
	camera = MechCamera.new()
	add_child(camera)
	camera.target = player
	player.global_position = LANDING_POINT + Vector3(0, DROP_HEIGHT, 0)

func _build_triggers() -> void:
	_cp(&"landing", LANDING_POINT + Vector3(0, 0, -10), 25.0, Vector3.ZERO, func(): return section == Section.DROP).reached.connect(func(_i): _on_landed())
	_cp(&"hall", Vector3(0, 0, FoundryTerrain.CRANES_Z - 90), 40.0, Vector3(FoundryTerrain.WIDTH, 80, 30), func(): return section == Section.CRANES).reached.connect(func(_i): _on_crossed())
	_cp(&"boss", Vector3(0, 0, FoundryTerrain.BOSS_Z + 70), 30.0, Vector3(120, 60, 20), func(): return section == Section.BOSS).reached.connect(func(_i): _on_boss_gate())
	spawner_yard = _spawner(Vector3(0, 0, FoundryTerrain.YARD_Z), YARD_WAVES, 0.0)
	spawner_hall = _spawner(Vector3(0, 0, FoundryTerrain.HALL_Z), HALL_WAVES, 0.0)
	spawner_yard.cleared.connect(func(): _enter(Section.CRANES))
	spawner_hall.cleared.connect(func(): _enter(Section.BOSS))
	spawner_yard.progress.connect(func(k, t): progress_changed.emit(k, t))
	spawner_hall.progress.connect(func(k, t): progress_changed.emit(k, t))

func _cp(id: StringName, pos: Vector3, radius: float, box := Vector3.ZERO, cond := Callable()) -> MissionCheckpoint:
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

func _physics_process(delta: float) -> void:
	if _in_slag > 0 and player != null:
		player.take_damage(SLAG_DPS * delta, player.global_position + Vector3.DOWN)

func _enter(s: int, resumed := false) -> void:
	section = s
	section_changed.emit(s)
	match s:
		Section.DROP: _objective(&"m2_obj_drop")
		Section.YARD: _objective(&"m2_obj_yard"); spawner_yard.start()
		Section.CRANES: _objective(&"m2_obj_cranes")
		Section.HALL:
			if resumed: player.global_position = checkpoints[&"hall"].respawn_position()
			_objective(&"m2_obj_hall"); spawner_hall.start()
		Section.BOSS:
			if resumed: player.global_position = checkpoints[&"boss"].respawn_position()
			_objective(&"m2_obj_boss")
		Section.DONE: _objective(&"obj_done")

func _objective(key: StringName) -> void:
	objective_changed.emit(key, MissionText.get_text(key, lang))

func _on_landed() -> void:
	if section == Section.DROP:
		_enter(Section.YARD)

func _on_crossed() -> void:
	if section == Section.CRANES:
		_enter(Section.HALL)

func _on_boss_gate() -> void:
	if section == Section.BOSS:
		SaveSystem.reach_checkpoint(MISSION_ID, &"boss")
		var spawn := Vector3(0, 0.2, FoundryTerrain.BOSS_Z - 10.0)
		boss_fight_requested.emit(spawn, Vector3(0, 0, FoundryTerrain.BOSS_Z))
		if boss == null and spawn_boss:
			boss = FoundryColossus.new()
			add_child(boss)
			boss.global_position = spawn
			boss.reward_done.connect(func(_p): boss_defeated())   # mission ends after the reward choice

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
