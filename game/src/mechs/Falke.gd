class_name Falke
extends MechBody
## Skirmisher. 7 m, wide arcs. Hook/winch on M (range 40 m):
##  terrain          -> self-zip to the contact point
##  enemy < 4 m      -> pull the enemy to Falke
##  enemy >= 4 m     -> self-zip to the enemy, then auto aerial light attack

signal hook_fired(hit_kind: StringName, point: Vector3)   # &"terrain", &"enemy_pull", &"enemy_zip", &"miss"

const HOOK_RANGE := 40.0
const PULL_DISTANCE := 4.0
const ZIP_SPEED := 45.0
const ZIP_STOP := 2.5
const ZIP_TIMEOUT := 1.5

var zipping: bool = false
var zip_target: Vector3
var zip_chase: Node3D
var _zip_time: float = 0.0

func _configure() -> void:
	mech_name = &"Falke"
	height_m = 7.0
	run_speed = 10.0
	glide_speed = 20.0
	max_boost_speed = 28.0
	glide_drag = 1.2
	glide_sink = 2.0
	thruster_power = 38.0
	mass_kg = 1.4
	max_thrust = 110.0

func on_special() -> void:
	var dir := Basis(Vector3.UP, view_yaw) * Basis(Vector3.RIGHT, view_pitch) * Vector3.FORWARD
	fire_hook(dir)

## Returns what was hit. `dir` is the aim direction (camera forward).
func fire_hook(dir: Vector3) -> StringName:
	if action_locked or zipping:
		return &"miss"
	var origin := global_position + Vector3.UP * height_m * 0.7
	var query := PhysicsRayQueryParameters3D.create(origin, origin + dir.normalized() * HOOK_RANGE)
	query.exclude = [get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		hook_fired.emit(&"miss", origin + dir.normalized() * HOOK_RANGE)
		return &"miss"
	var point: Vector3 = hit["position"]
	var collider := hit["collider"] as Node
	if collider != null and collider.is_in_group(&"enemy"):
		var dist := global_position.distance_to((collider as Node3D).global_position)
		if dist < PULL_DISTANCE:
			if collider.has_method(&"pull_toward"):
				collider.pull_toward(global_position, 18.0)
			hook_fired.emit(&"enemy_pull", point)
			return &"enemy_pull"
		_start_zip(point, collider as Node3D)
		hook_fired.emit(&"enemy_zip", point)
		return &"enemy_zip"
	_start_zip(point, null)
	hook_fired.emit(&"terrain", point)
	return &"terrain"

func _start_zip(point: Vector3, chase: Node3D) -> void:
	zipping = true
	zip_target = point
	zip_chase = chase
	_zip_time = 0.0

func _motion_override(delta: float) -> bool:
	if not zipping:
		return false
	_zip_time += delta
	if zip_chase != null and is_instance_valid(zip_chase):
		zip_target = zip_chase.global_position + Vector3.UP
	var to := zip_target - (global_position + Vector3.UP * height_m * 0.5)
	if to.length() <= ZIP_STOP or _zip_time >= ZIP_TIMEOUT:
		zipping = false
		velocity *= 0.3
		if zip_chase != null and is_instance_valid(zip_chase):
			var combat: MechCombat = null
			for c in get_children():
				if c is MechCombat:
					combat = c
			if combat != null:
				combat.press(MechCombat.Kind.LIGHT)   # auto aerial light follow-up
		zip_chase = null
		return false
	velocity = to.normalized() * ZIP_SPEED
	if _air() == false and state != State.LAUNCH:
		_set_state(State.GLIDE)
	return true
