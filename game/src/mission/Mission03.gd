class_name Mission03
extends Node3D
## Mission 3 "The Thirteenth Strike" (~13 min) blockout. Flow: DROP -> DOCKS -> BRIDGE -> FINALE -> DONE.
## Finale = FinaleEncounter (Crimson Claw + Blue Rapier, then the Æther core). The mission ends on
## the encounter's `finished` (after the last reward choice). Same HUD signals as Mission01/02.

enum Section { DROP, DOCKS, BRIDGE, FINALE, DONE }

signal objective_changed(key: StringName, text: String)
signal progress_changed(kos: int, total: int)
signal section_changed(section: int)
signal finale_started(encounter: FinaleEncounter)
signal mission_completed

const MISSION_ID := &"m3_fortress"
const LANDING_POINT := FortressTerrain.LANDING
const DROP_HEIGHT := 200.0
const DOCK_WAVES := [{"mobs": 10, "elites": 0}, {"mobs": 12, "elites": 4}, {"mobs": 12, "elites": 6}]

@export var spawn_finale := true
var section: int = Section.DROP
var terrain: FortressTerrain
var player: MechBody
var camera: MechCamera
var spawner: WaveSpawner
var encounter: FinaleEncounter
var checkpoints := {}
var lang := "de"

func _ready() -> void:
	MechInput.ensure_actions()
	terrain = FortressTerrain.new()
	add_child(terrain)
	terrain.build()
	_spawn_player()
	_cp(&"landing", LANDING_POINT + Vector3(0, 0, -10), 25.0).reached.connect(func(_i): _on_landed())
	_cp(&"courtyard", Vector3(0, 0, FortressTerrain.COURTYARD_Z + 70), 30.0).reached.connect(func(_i): _on_courtyard())
	spawner = WaveSpawner.new()
	spawner.position = Vector3(0, 0, FortressTerrain.DOCKS_Z)
	spawner.ring_min = 30.0
	spawner.ring_max = 70.0
	add_child(spawner)
	spawner.configure(DOCK_WAVES)
	spawner.cleared.connect(func(): _enter(Section.BRIDGE))
	spawner.progress.connect(func(k, t): progress_changed.emit(k, t))
	match SaveSystem.current_checkpoint(MISSION_ID):
		&"courtyard": _enter(Section.FINALE, true)
		_: _enter(Section.DROP)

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

func _cp(id: StringName, pos: Vector3, radius: float) -> MissionCheckpoint:
	var cp := MissionCheckpoint.new()
	cp.mission = MISSION_ID
	cp.id = id
	cp.radius = radius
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
		Section.BRIDGE: _objective(&"m3_obj_bridge")
		Section.FINALE:
			if resumed:
				player.global_position = checkpoints[&"courtyard"].respawn_position()
			_objective(&"m3_obj_finale")
		Section.DONE: _objective(&"obj_done")

func _objective(key: StringName) -> void:
	objective_changed.emit(key, MissionText.get_text(key, lang))

func _on_landed() -> void:
	if section == Section.DROP:
		_enter(Section.DOCKS)

func _on_courtyard() -> void:
	if section != Section.BRIDGE and section != Section.FINALE:
		return
	if section == Section.BRIDGE:
		_enter(Section.FINALE)
	SaveSystem.reach_checkpoint(MISSION_ID, &"courtyard")
	if encounter == null and spawn_finale:
		encounter = FinaleEncounter.new()
		add_child(encounter)
		encounter.start(Vector3(0, 0, FortressTerrain.FINALE_Z))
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
