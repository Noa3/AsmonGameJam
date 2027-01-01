class_name PlayBounds
extends Node
## Soft play-area limit plus goal marker for a mission. Nobody is punished for leaving:
## beyond the rect the player is gently steered back (no damage, no reset, no timer) and
## told once via a toast. Falling out of the world respawns at the last checkpoint.
## Inactive while `active_fn` returns false (drop section, airship menu, disabled player),
## so nothing happens at airship altitude. The marker points at the nearest remaining
## enemy (or the next goal) so the player always sees where to go.

@export var rect := Rect2(-260, -880, 520, 1000)   ## x/z play area (x = world x, y = world z)
@export var ceiling := 200.0
@export var floor_y := -120.0
@export var push := 70.0
@export var marker_interval := 0.4

var mission: Node
var player: MechBody
var active_fn := Callable()
var marker_fn := Callable()       ## returns Node3D, Vector3 or null
var respawn_on_fall := true
var outside := false
var warnings := 0
var _marker_t := 0.0
var _toast_cool := 0.0

func _physics_process(delta: float) -> void:
	if player == null or not is_instance_valid(player):
		return
	if player.process_mode == Node.PROCESS_MODE_DISABLED:
		return
	if active_fn.is_valid() and not bool(active_fn.call()):
		if outside:
			outside = false
		return
	_toast_cool -= delta
	_marker_t -= delta
	if _marker_t <= 0.0:
		_marker_t = marker_interval
		_update_marker()
	var p := player.global_position
	if respawn_on_fall and p.y < floor_y and mission != null and mission.has_method("respawn_at_checkpoint"):
		mission.call("respawn_at_checkpoint")
		return
	var steer := Vector3.ZERO
	var over := 0.0
	if p.x < rect.position.x:
		steer.x = 1.0
		over = maxf(over, rect.position.x - p.x)
	elif p.x > rect.end.x:
		steer.x = -1.0
		over = maxf(over, p.x - rect.end.x)
	if p.z < rect.position.y:
		steer.z = 1.0
		over = maxf(over, rect.position.y - p.z)
	elif p.z > rect.end.y:
		steer.z = -1.0
		over = maxf(over, p.z - rect.end.y)
	if p.y > ceiling:
		steer.y = -1.0
		over = maxf(over, p.y - ceiling)
	var now_out := over > 0.0
	if now_out:
		# gentle, growing push back; cancel the outward part of the velocity
		var v := player.velocity
		for axis in 3:
			if steer[axis] != 0.0 and v[axis] * steer[axis] < 0.0:
				v[axis] = lerpf(v[axis], 0.0, clampf(delta * 3.0, 0.0, 1.0))
		player.velocity = v + steer.normalized() * push * (1.0 + over / 30.0) * delta
		if not outside and _toast_cool <= 0.0:
			_toast_cool = 6.0
			warnings += 1
			_obj().call("toast", MissionText.get_text(&"bounds_back", "de"))
	outside = now_out

func _obj() -> Node:
	return get_node("/root/Objectives")

func _update_marker() -> void:
	if not marker_fn.is_valid():
		return
	var t: Variant = marker_fn.call()
	if t is Node3D and is_instance_valid(t):
		_obj().call("set_marker_node", t as Node3D)
	elif t is Vector3:
		_obj().call("set_marker_position", t as Vector3)
	else:
		_obj().call("clear_marker")

## nearest living mob of the spawners (or null)
static func nearest_enemy(from: Vector3, spawners: Array) -> Node3D:
	var best: Node3D = null
	var bd := INF
	for s in spawners:
		var sp := s as WaveSpawner
		if sp == null or not sp.active:
			continue
		for m in sp.alive:
			if is_instance_valid(m):
				var d := from.distance_squared_to((m as Node3D).global_position)
				if d < bd:
					bd = d
					best = m as Node3D
	return best
