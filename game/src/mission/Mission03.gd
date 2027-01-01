class_name Mission03
extends Node3D
## Mission 3 "The Thirteenth Strike" (~13 min). Flow: DROP -> DOCKS -> BRIDGE -> COURTYARD -> FINALE -> DONE.
## Finale = FinaleEncounter (Crimson Claw + Blue Rapier, then the Æther core). The mission ends on
## the encounter's `finished` (after the last reward choice). Same HUD signals as Mission01/02.

enum Section { DROP, DOCKS, BRIDGE, COURTYARD, FINALE, DONE }

signal objective_changed(key: StringName, text: String)
signal progress_changed(kos: int, total: int)
signal section_changed(section: int)
signal finale_started(encounter: FinaleEncounter)
signal mission_completed

const MISSION_ID := &"m3_fortress"
const LANDING_POINT := FortressTerrain.LANDING
const DROP_HEIGHT := 200.0
const DOCK_WAVES := [{"mobs": 10, "elites": 0}, {"mobs": 12, "elites": 4}, {"mobs": 12, "elites": 6}]
const COURTYARD_WAVES := [{"mobs": 10, "elites": 0}, {"mobs": 10, "elites": 4}, {"mobs": 8, "elites": 4}]   # 44 + 36 = 80

@export var spawn_finale := true
var section: int = Section.DROP
var terrain: FortressTerrain
var player: MechBody
var camera: MechCamera
var spawner: WaveSpawner
var spawner_court: WaveSpawner
var encounter: FinaleEncounter
var checkpoints := {}
var lang := "de"

func _ready() -> void:
	MechInput.ensure_actions()
	terrain = FortressTerrain.new()
	add_child(terrain)
	terrain.build()
	_spawn_player()
	_build_bounds()
	terrain.start_storm()   # async: the sky fills in after about a second
	_cp(&"landing", LANDING_POINT + Vector3(0, 0, -10), 25.0, Vector3.ZERO, func(): return section == Section.DROP).reached.connect(func(_i): _on_landed())
	_cp(&"bridge", Vector3(0, 0, FortressTerrain.BRIDGE1_Z), 30.0, Vector3(64, 40, 58), func(): return section == Section.BRIDGE)
	_cp(&"courtyard", Vector3(0, 0, FortressTerrain.COURTYARD_Z + 75), 30.0, Vector3(200, 60, 20), func(): return section == Section.BRIDGE).reached.connect(func(_i): _enter(Section.COURTYARD))
	_cp(&"finale", Vector3(0, FortressTerrain.FINALE_Y, FortressTerrain.FINALE_Z + 55.0), 30.0, Vector3(130, 40, 20), func(): return section == Section.FINALE).reached.connect(func(_i): _start_finale())
	spawner = _spawner(Vector3(0, 0, FortressTerrain.DOCKS_Z), DOCK_WAVES)
	spawner_court = _spawner(Vector3(0, 0, FortressTerrain.COURTYARD_Z), COURTYARD_WAVES)
	spawner.cleared.connect(func(): _enter(Section.BRIDGE))
	spawner_court.cleared.connect(func(): _enter(Section.FINALE))
	spawner.progress.connect(func(k, t): progress_changed.emit(k, t))
	spawner_court.progress.connect(func(k, t): progress_changed.emit(k, t))
	match SaveSystem.current_checkpoint(MISSION_ID):
		&"bridge": _enter(Section.BRIDGE, true)
		&"courtyard": _enter(Section.COURTYARD, true)
		&"finale":
			_enter(Section.FINALE, true)
			_start_finale()
		_: _enter(Section.DROP)

var bounds: PlayBounds

func _build_bounds() -> void:
	bounds = PlayBounds.new()
	bounds.name = "PlayBounds"
	bounds.rect = Rect2(-260, FortressTerrain.FINALE_Z - 130.0, 520, 1000)
	bounds.ceiling = 260.0
	bounds.floor_y = FortressTerrain.FALL_Y   # falling is handled here (respawn at checkpoint, no penalty)
	bounds.mission = self
	bounds.player = player
	bounds.active_fn = func() -> bool: return section != Section.DROP and section != Section.DONE
	bounds.marker_fn = _marker_target
	add_child(bounds)

func _marker_target() -> Variant:
	match section:
		Section.DOCKS, Section.COURTYARD:
			var e: Node3D = PlayBounds.nearest_enemy(player.global_position, [spawner, spawner_court])
			if e != null:
				return e
			return Vector3(0, 0, FortressTerrain.DOCKS_Z if section == Section.DOCKS else FortressTerrain.COURTYARD_Z)
		Section.BRIDGE: return Vector3(0, 0, FortressTerrain.COURTYARD_Z + 75.0)
		Section.FINALE: return Vector3(0, FortressTerrain.FINALE_Y, FortressTerrain.FINALE_Z + 55.0)
	return null

func _spawner(pos: Vector3, waves: Array) -> WaveSpawner:
	var sp := WaveSpawner.new()
	sp.position = pos
	sp.ring_min = 30.0
	sp.ring_max = 75.0
	add_child(sp)
	sp.configure(waves)
	return sp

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

func _physics_process(_delta: float) -> void:
	if player != null and player.global_position.y < FortressTerrain.FALL_Y:
		respawn_at_checkpoint()   # fell off the fortress

func _enter(s: int, resumed := false) -> void:
	section = s
	section_changed.emit(s)
	match s:
		Section.DROP: _objective(&"m3_obj_drop")
		Section.DOCKS: _objective(&"m3_obj_docks"); spawner.start()
		Section.BRIDGE:
			if resumed: player.global_position = checkpoints[&"bridge"].respawn_position()
			_objective(&"m3_obj_bridge")
		Section.COURTYARD:
			if resumed: player.global_position = checkpoints[&"courtyard"].respawn_position()
			_objective(&"m3_obj_courtyard"); spawner_court.start()
		Section.FINALE:
			if resumed: player.global_position = checkpoints[&"finale"].respawn_position()
			_objective(&"m3_obj_finale")
		Section.DONE: _objective(&"obj_done")

func _objective(key: StringName) -> void:
	objective_changed.emit(key, MissionText.get_text(key, lang))

func _on_landed() -> void:
	if section == Section.DROP:
		_enter(Section.DOCKS)

func _start_finale() -> void:
	if encounter != null or not spawn_finale:
		return
	encounter = FinaleEncounter.new()
	add_child(encounter)
	encounter.start(Vector3(0, FortressTerrain.FINALE_Y, FortressTerrain.FINALE_Z))
	encounter.finished.connect(finale_finished)
	finale_started.emit(encounter)

func finale_finished() -> void:
	if section != Section.FINALE:
		return
	SaveSystem.complete_mission(MISSION_ID)   # the game is finished after this (SaveSystem.is_game_finished)
	_enter(Section.DONE)
	mission_completed.emit()

func respawn_at_checkpoint() -> void:
	var id: StringName = SaveSystem.current_checkpoint(MISSION_ID)
	var cp: MissionCheckpoint = checkpoints.get(id, checkpoints[&"landing"])
	player.global_position = cp.respawn_position()
	player.velocity = Vector3.ZERO
