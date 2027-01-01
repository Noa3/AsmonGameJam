@tool
extends EditorScenePostImport
## Gives imported models their shared material by the material name in the .glb file.
##
## Registered in project.godot under [importer_defaults], so it also works for new files without
## any .import file in the repository.

const MATERIALS := {
	"mech_part": "res://assets/materials/mech_part.tres",
	"machine": "res://assets/materials/machine.tres",
	"env": "res://assets/materials/env.tres",
	"foliage": "res://assets/materials/foliage.tres",
	"toon": "res://assets/materials/toon.tres",
}


func _post_import(scene: Node) -> Object:
	for mi: Node in scene.find_children("*", "", true, false) + [scene]:
		if mi is MeshInstance3D and mi.mesh != null:
			for i in mi.mesh.get_surface_count():
				var m: Material = mi.mesh.surface_get_material(i)
				var key := "" if m == null else m.resource_name.get_slice(".", 0)
				if MATERIALS.has(key) and ResourceLoader.exists(MATERIALS[key]):
					mi.mesh.surface_set_material(i, load(MATERIALS[key]))
	return scene
