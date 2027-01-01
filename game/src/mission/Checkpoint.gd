class_name MissionCheckpoint
extends Area3D
## Autosave trigger (Noa 2027-01-01: save before the boss). Touching it once writes the
## checkpoint via SaveSystem. respawn_position() is where the player restarts.

signal reached(id: StringName)

@export var mission: StringName = &"m1_valley"
@export var id: StringName = &"landing"
@export var radius: float = 12.0
var triggered := false

func _ready() -> void:
	collision_layer = 0
	collision_mask = 0xFFFFFFFF
	var cs := CollisionShape3D.new()
	var sh := SphereShape3D.new()
	sh.radius = radius
	cs.shape = sh
	add_child(cs)
	body_entered.connect(_on_body)

func _on_body(body: Node3D) -> void:
	if triggered or not body.is_in_group(&"player"):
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
