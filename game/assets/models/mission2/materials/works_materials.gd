extends RefCounted
## Puts the weathered materials of Mission 2 on everything below `root`. Call once per level, after
## `await SurfaceLibrary.load_all()`:  preload("res://assets/models/mission2/materials/works_materials.gd").apply(hall)
##
## Without this call the models still work: they fall back to machine.tres, env.tres and plain glass.
## Only models from assets/models/mission2 change; cliffs from assets/models/env get the sooty rock material.

const DIR := "res://assets/models/mission2/materials/"
## Stains lie in world space on buildings and in object space on everything that moves.
const MOVING: Array[String] = ["foundry_crane.", "foundry_fan.", "crane.", "crane_lod1.", "wagon_", "locomotive.", "tender."]
const MOVING_NODES: Array[String] = ["leaf_", "door_", "wheel", "lever"]


static func apply(root: Node) -> void:
	var iron: ShaderMaterial = load(DIR + "works_iron.tres")
	var rolling: ShaderMaterial = load(DIR + "works_rolling.tres")
	var brick: ShaderMaterial = load(DIR + "works_brick.tres")
	var glass: ShaderMaterial = load(DIR + "window_glass.tres")
	var rock: ShaderMaterial = load(DIR + "gorge_rock.tres")
	SurfaceLibrary.apply_to(iron)
	SurfaceLibrary.apply_to(rolling)
	SurfaceLibrary.apply_env_to(rock)
	for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		var file := mi.mesh.resource_path
		for i in mi.mesh.get_surface_count():
			var m: Material = mi.mesh.surface_get_material(i)
			if m == null:
				continue
			if file.contains("/models/env/"):
				mi.set_surface_override_material(i, rock)
			elif not file.contains("/models/mission2/"):
				continue
			elif m.resource_path.ends_with("machine.tres"):
				mi.set_surface_override_material(i, rolling if _moves(file.get_file(), mi.name) else iron)
			elif m.resource_path.ends_with("env.tres"):
				mi.set_surface_override_material(i, brick)
			else:
				mi.set_surface_override_material(i, glass)
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


static func _moves(file: String, node: String) -> bool:
	return MOVING.any(func(p: String) -> bool: return file.begins_with(p)) \
			or MOVING_NODES.any(func(p: String) -> bool: return node.begins_with(p))
