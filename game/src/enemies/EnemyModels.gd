class_name EnemyModels
extends RefCounted
## Real models for the regular enemies (assets/models/enemies). Models face +Z, the game's
## forward is -Z, so they are turned by 180 degrees. Falls back to nothing (capsule stays).

const DIR := "res://assets/models/enemies/"
const REGULAR: Array[String] = ["mob_soldier", "mob_soldier", "mob_shield", "mob_spear"]
const ELITE := "mob_commander"
const FAR_METRES := 30.0   ## from here on the light _lod1 mesh is drawn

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
	_add_far_version(vis, DIR + file + "_lod1.glb")
	# cloth tone, soot, rust and missing loose parts differ per soldier (mech_part.gdshader), same draw call
	var look := float(absi(hash(seed_value)) % 1000) / 1000.0
	for mi: MeshInstance3D in vis.find_children("*", "MeshInstance3D", true, false):
		mi.set_instance_shader_parameter("variant", look)
	return true


## Hangs the mesh of the _lod1 file on the skeleton of the near figure: same bones, one pose for both.
static func _add_far_version(vis: Node3D, path: String) -> void:
	if not ResourceLoader.exists(path):
		return
	var near := vis.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var source := (load(path) as PackedScene).instantiate()
	var far := source.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	far.owner = null
	far.get_parent().remove_child(far)
	far.name = "Far"
	near.get_parent().add_child(far)
	far.skeleton = near.skeleton
	source.free()
	near.visibility_range_end = FAR_METRES
	far.visibility_range_begin = FAR_METRES
