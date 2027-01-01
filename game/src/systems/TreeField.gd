class_name TreeField
extends Node3D
## Scatters trees as MultiMesh chunks with three levels of detail, chosen by distance.
##
## Level 0 (near) holds the detailed mesh, level 1 (mid, about 30 m) the reduced copy and level 2
## (far, about 90 m and beyond) three crossed pictures. Every level gets the same positions; a
## chunk draws its instances only while the chunk centre lies in its level's distance band, with
## an overlap and GeometryInstance3D distance fade, so a tree never changes model with a pop.
## Trees of a level share one MultiMesh per chunk, which keeps draw calls low.
##
##     var t := TreeField.new()
##     t.area = Rect2(-60, -60, 130, 130)
##     t.count = 130
##     t.near_mesh = TreeField.mesh_of("pine_a")
##     t.mid_mesh = TreeField.mesh_of("pine_a_lod1")
##     t.far_mesh = TreeField.mesh_of("pine_a_far")
##     t.height_fn = func(x, z): return height(x, z)
##     t.mask_fn = func(x, z): return wood_chance(x, z)
##     add_child(t)
##     t.build()

## Detailed tree for close range (e.g. pine_a). Null: level skipped.
@export var near_mesh: Mesh
## Reduced tree from about 30 m (e.g. pine_a_lod1). Null: level skipped.
@export var mid_mesh: Mesh
## Crossed pictures for far distance (e.g. pine_a_far). Null: level skipped.
@export var far_mesh: Mesh
## How many trees to try to place in the area (before the mask rejects places).
@export var count := 200
## World area on the X/Z plane (x, z of the near-left corner, width and depth in metres).
@export var area := Rect2(-60.0, -60.0, 130.0, 130.0)
## Edge length of one MultiMesh chunk in metres. The distances below count from the edge of a chunk.
@export_range(8.0, 120.0, 1.0) var chunk_size := 16.0
@export var seed := 1
## Distance at which the detailed mesh hands over to the reduced one, in metres.
@export_range(5.0, 200.0, 1.0) var near_distance := 36.0
## Distance at which the reduced mesh hands over to the far pictures, in metres.
@export_range(10.0, 500.0, 1.0) var mid_distance := 110.0
## End of the far level and of every tree, in metres (beyond it fog and the sky take over).
@export_range(50.0, 2000.0, 5.0) var far_distance := 600.0
## Both levels stay drawn this many metres into the next band (with engine distance fade).
@export_range(0.0, 30.0, 0.5) var overlap := 4.0
@export_range(0.0, 5.0, 0.05) var sink := 0.05
@export var scale_range := Vector2(0.75, 1.15)
## Trees within near_distance cast sun shadows.
@export var near_shadows := true
## The reduced trees cast shadows too: without them a wood in the middle distance seems to float.
@export var mid_shadows := true

## func(x: float, z: float) -> float: ground height. Flat at y = 0 when unset.
var height_fn: Callable
## func(x: float, z: float) -> float in 0..1: chance that a tree grows there.
var mask_fn: Callable

const ENV := "res://assets/models/env/%s.glb"


## Mesh of an exported tree model, or null when the file is missing.
static func mesh_of(asset_name: String) -> Mesh:
	var path := ENV % asset_name
	if not ResourceLoader.exists(path):
		return null
	var o: Node = (load(path) as PackedScene).instantiate()
	var mi: MeshInstance3D = o.find_children("*", "MeshInstance3D", true, false)[0]
	var m := mi.mesh
	o.free()
	return m


## Places the trees and returns the number of accepted positions.
func build() -> int:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	var placed: Array[Transform3D] = []
	for i in count:
		var x := rng.randf_range(area.position.x, area.end.x)
		var z := rng.randf_range(area.position.y, area.end.y)
		var chance: float = mask_fn.call(x, z) if mask_fn.is_valid() else 1.0
		if rng.randf() >= chance:
			continue
		var y: float = height_fn.call(x, z) if height_fn.is_valid() else 0.0
		var s := rng.randf_range(scale_range.x, scale_range.y)
		var basis := Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * s)
		placed.append(Transform3D(basis, Vector3(x, y - sink, z)))
	var levels := [
		{"mesh": near_mesh, "begin": 0.0, "end": near_distance, "shadow": near_shadows},
		{"mesh": mid_mesh, "begin": maxf(0.0, near_distance - overlap), "end": mid_distance, "shadow": mid_shadows},
		{"mesh": far_mesh, "begin": maxf(0.0, mid_distance - overlap), "end": far_distance, "shadow": false},
	]
	var nx := maxi(1, ceili(area.size.x / chunk_size))
	var nz := maxi(1, ceili(area.size.y / chunk_size))
	for li in levels.size():
		var lv: Dictionary = levels[li]
		var mesh: Mesh = lv["mesh"]
		if mesh == null:
			continue
		for iz in nz:
			for ix in nx:
				var x0 := area.position.x + ix * chunk_size
				var z0 := area.position.y + iz * chunk_size
				var cw := minf(chunk_size, area.end.x - x0)
				var cd := minf(chunk_size, area.end.y - z0)
				if cw <= 0.0 or cd <= 0.0:
					continue
				var list: Array[Transform3D] = []
				for t in placed:
					if t.origin.x >= x0 and t.origin.x < x0 + cw and t.origin.z >= z0 and t.origin.z < z0 + cd:
						list.append(t)
				if list.is_empty():
					continue
				var mm := MultiMesh.new()
				mm.transform_format = MultiMesh.TRANSFORM_3D
				mm.mesh = mesh
				mm.instance_count = list.size()
				for i in list.size():
					mm.set_instance_transform(i, list[i])
				var mi := MultiMeshInstance3D.new()
				mi.name = "lod%d_%d_%d" % [li, ix, iz]
				mi.multimesh = mm
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if lv["shadow"] else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				var reach := Vector2(cw, cd).length() * 0.5      # the engine measures to the middle of the chunk
				mi.visibility_range_begin = lv["begin"] + (reach if li > 0 else 0.0)
				mi.visibility_range_end = lv["end"] + reach
				mi.visibility_range_begin_margin = overlap
				mi.visibility_range_end_margin = overlap if li < levels.size() - 1 else 0.0
				mi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
				var box := mesh.get_aabb()
				mi.custom_aabb = AABB(Vector3(x0, (height_fn.call(x0 + cw * 0.5, z0 + cd * 0.5) if height_fn.is_valid() else 0.0) - sink - 1.0, z0),
						Vector3(cw, box.position.y + box.size.y + 2.0, cd))
				add_child(mi)
	return placed.size()
