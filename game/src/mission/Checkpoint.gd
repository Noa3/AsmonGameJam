class_name MissionCheckpoint
extends Area3D
## Autosave trigger (Noa 2027-01-01: save before the boss). Touching it once writes the
## checkpoint via SaveSystem. respawn_position() is where the player restarts.

signal reached(id: StringName)

@export var mission: StringName = &"m1_valley"
@export var id: StringName = &"landing"
@export var radius: float = 12.0
@export var box_size: Vector3 = Vector3.ZERO   ## non-zero: a full-width gate instead of a sphere
## Only when this returns true the gate is used up and saved; a player who runs through
## too early triggers it later, while still standing in it or on the next pass.
var condition: Callable
var triggered := false

func _ready() -> void:
	collision_layer = 0
	collision_mask = 0xFFFFFFFF
	var cs := CollisionShape3D.new()
	if box_size != Vector3.ZERO:
		var bs := BoxShape3D.new()
		bs.size = box_size
		cs.shape = bs
	else:
		var sh := SphereShape3D.new()
		sh.radius = radius
		cs.shape = sh
	add_child(cs)
	body_entered.connect(_on_body)

func _on_body(body: Node3D) -> void:
	if body.is_in_group(&"player"):
		_try()

func _physics_process(_delta: float) -> void:
	if triggered or condition.is_null():
		return
	for b in get_overlapping_bodies():   # waiting inside the gate until the mission is ready for it
		if b.is_in_group(&"player"):
			_try()
			return

func _try() -> void:
	if triggered or (not condition.is_null() and not condition.call()):
		return
	trigger()

func trigger() -> void:
	if triggered:
		return
	triggered = true
	var ss := get_node_or_null("/root/SaveSystem")
	if ss != null and not has_meta(&"no_save"):
		ss.reach_checkpoint(mission, id)
	reached.emit(id)

func respawn_position() -> Vector3:
	return global_position + Vector3(0, 1.0, 0)
