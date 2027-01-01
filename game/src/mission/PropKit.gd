class_name PropKit
extends RefCounted
## Places imported kit models (assets/models/...) in the mission levels. Returns null when the
## file is missing, so a level still builds with its primitive placeholder underneath.

static func exists(path: String) -> bool:
	return ResourceLoader.exists(path)

## Instance `path` at `pos`, turned `yaw` radians, uniformly scaled. `collide`: adds one box
## collider from the model's bounds (good enough for ruins, crates, towers).
static func place(parent: Node, path: String, pos: Vector3, yaw := 0.0, scale := 1.0, collide := false) -> Node3D:
	if not ResourceLoader.exists(path):
		return null
	var ps := load(path) as PackedScene
	if ps == null:
		return null
	var inst := ps.instantiate() as Node3D
	if inst == null:
		return null
	var holder: Node3D = StaticBody3D.new() if collide else Node3D.new()
	holder.position = pos
	holder.rotation.y = yaw
	holder.scale = Vector3(scale, scale, scale)
	holder.add_child(inst)
	if collide:
		var bb := bounds(inst)
		var cs := CollisionShape3D.new()
		var sh := BoxShape3D.new()
		sh.size = bb.size
		cs.shape = sh
		cs.position = bb.get_center()
		holder.add_child(cs)
	parent.add_child(holder)
	return holder

static func bounds(n: Node3D) -> AABB:
	var out := AABB()
	var first := true
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		var t := Transform3D.IDENTITY
		var cur: Node = m
		while cur != null and cur != n:
			t = (cur as Node3D).transform * t
			cur = cur.get_parent()
		var bb := t * m.get_aabb()
		out = bb if first else out.merge(bb)
		first = false
	return out

## Exact collision from the model's own triangles (bridges, ramps). Use sparingly: static only.
static func add_mesh_collision(n: Node3D) -> void:
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).create_trimesh_collision()
