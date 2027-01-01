class_name WaveSpawner
extends Node3D
## Spawns waves of mobs around this node. Next wave starts once the living count falls to
## `advance_at` (GDD 8.1: "advance on K.O. threshold"). Caps simultaneous enemies.
## waves: Array of Dictionaries {"mobs": int, "elites": int}

signal wave_started(index: int, total: int)
signal cleared   # all waves done and no enemy left
signal progress(kos: int, total: int)

@export var ring_min: float = 35.0
@export var ring_max: float = 60.0
@export var advance_at: int = 3
@export var max_alive: int = 14
@export var passive_seconds: float = 0.0   ## FTUE: enemies do not attack this long after start
@export var aggro_range: float = 500.0   ## enemies always converge on the player (fast flight must not shake them)
@export var use_navigation: bool = true

var waves: Array = []
var wave_index := -1
var total := 0
var killed := 0
var pending := 0   ## mobs of started waves not yet spawned
var alive: Array = []
var active := false
var _elapsed := 0.0
var _cooldown := 0.0
var _rng := RandomNumberGenerator.new()

func configure(w: Array) -> void:
	waves = w
	total = 0
	for x in waves:
		total += int(x.get("mobs", 0)) + int(x.get("elites", 0))

func start() -> void:
	_rng.seed = 1337
	active = true
	_elapsed = 0.0
	_next_wave()

func _next_wave() -> void:
	wave_index += 1
	if wave_index >= waves.size():
		return
	pending += int(waves[wave_index].get("mobs", 0)) + int(waves[wave_index].get("elites", 0))
	wave_started.emit(wave_index, waves.size())

func _physics_process(delta: float) -> void:
	if not active:
		return
	_elapsed += delta
	_cooldown -= delta
	alive = alive.filter(func(m): return is_instance_valid(m) and m.state != MobSoldier.State.DEAD)
	if pending > 0 and alive.size() < max_alive and _cooldown <= 0.0:
		_cooldown = 0.25
		_spawn_one()
	if pending == 0 and alive.size() <= advance_at and wave_index + 1 < waves.size():
		_next_wave()
	if pending == 0 and alive.is_empty() and wave_index + 1 >= waves.size():
		active = false
		cleared.emit()

func _spawn_one() -> void:
	var w: Dictionary = waves[wave_index]
	var elite: bool = pending <= int(w.get("elites", 0))   # last ones of a wave are elites
	var mob := MobSoldier.new()
	if elite:
		mob.max_ap = 150
		mob.attack_damage = 10
		mob.move_speed = 5.0
	mob.aggro_range = aggro_range
	mob.passive = _elapsed < passive_seconds
	mob.died.connect(_on_died)
	get_parent().add_child(mob)
	var ang := _rng.randf() * TAU
	var r := _rng.randf_range(ring_min, ring_max)
	mob.global_position = global_position + Vector3(cos(ang) * r, 0.3, sin(ang) * r)
	if elite:
		mob.scale = Vector3(1.3, 1.3, 1.3)
	if use_navigation:
		var agent := NavigationAgent3D.new()
		agent.path_desired_distance = 1.5
		agent.target_desired_distance = 1.5
		mob.add_child(agent)
		mob.nav_agent = agent
	alive.append(mob)
	pending -= 1

func _on_died(_m) -> void:
	killed += 1
	progress.emit(killed, total)
