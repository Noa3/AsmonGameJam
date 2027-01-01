class_name EnemyModels
extends RefCounted
## Real models for the regular enemies (assets/models/enemies). Models face +Z, the game's
## forward is -Z, so they are turned by 180 degrees. Falls back to nothing (capsule stays).

const DIR := "res://assets/models/enemies/"
const REGULAR: Array[String] = ["mob_soldier", "mob_soldier", "mob_shield", "mob_spear"]
const ELITE := "mob_commander"

## Returns true when a model was attached; the caller then hides its capsule.
static func attach(mob: Node3D, elite: bool, seed_value: int) -> bool:
	var file := ELITE if elite else REGULAR[abs(seed_value) % REGULAR.size()]
	var path := DIR + file + ".glb"
	if not ResourceLoader.exists(path):
		return false
	var ps := load(path) as PackedScene
	if ps == null:
		return false
	var vis := ps.instantiate() as Node3D
	vis.name = "Model"
	vis.rotation.y = PI
	if elite:
		vis.scale = Vector3(0.69, 0.69, 0.69)   # mob scale is 1.3, so an elite stands about 2.6 m
	mob.add_child(vis)
	return true
