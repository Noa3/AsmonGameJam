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
	"hulk": "res://assets/materials/hulk.tres",
	"foliage": "res://assets/materials/foliage.tres",
	"repair_gel": "res://assets/materials/repair_gel.tres",
	"repair_gel_empty": "res://assets/materials/repair_gel_empty.tres",
	"repair_gel_tank": "res://assets/materials/repair_gel_tank.tres",
	"creature": "res://assets/materials/creature.tres",
	"creature_fur": "res://assets/materials/creature_fur.tres",
	"creature_boar": "res://assets/materials/creature_boar.tres",
	"creature_boar_fur": "res://assets/materials/creature_boar_fur.tres",
	"aether_core": "res://assets/materials/aether_core.tres",
	"membrane": "res://assets/materials/membrane.tres",
	"toon_skin": "res://assets/materials/toon_skin.tres",
	"toon_skin_deep": "res://assets/materials/toon_skin_deep.tres",
	"toon_hair": "res://assets/materials/toon_hair.tres",
	"toon_cloth": "res://assets/materials/toon_cloth.tres",
	"toon_softleather": "res://assets/materials/toon_softleather.tres",
	"toon_leather": "res://assets/materials/toon_leather.tres",
	"toon_metal": "res://assets/materials/toon_metal.tres",
	"toon_eye": "res://assets/materials/toon_eye.tres",
	"toon_crystal": "res://assets/materials/toon_crystal.tres",
	"toon_drape": "res://assets/materials/toon_drape.tres",
	"toon_twill": "res://assets/materials/toon_twill.tres",
	"toon_hair_pale": "res://assets/materials/toon_hair_pale.tres",
	"toon_hair_warm": "res://assets/materials/toon_hair_warm.tres",
}


func _post_import(scene: Node) -> Object:
	for mi: Node in scene.find_children("*", "", true, false) + [scene]:
		if mi is MeshInstance3D and mi.mesh != null:
			if String(mi.name).ends_with("_shells"):   # layers of short fur: the skin below casts the shadow
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				mi.visibility_range_end = clampf(mi.mesh.get_aabb().size.y * 18.0, 15.0, 70.0)   # cat 70 m, boar about 25 m
			for i in mi.mesh.get_surface_count():
				var m: Material = mi.mesh.surface_get_material(i)
				var key := "" if m == null else m.resource_name.get_slice(".", 0)
				if MATERIALS.has(key) and ResourceLoader.exists(MATERIALS[key]):
					mi.mesh.surface_set_material(i, load(MATERIALS[key]))
	return scene
