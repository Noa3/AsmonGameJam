class_name FoliageField
extends Node3D
## Scatters grass, flowers, ferns and bushes as MultiMesh chunks with distance bands.
##
## What the real level needs: dense plants only near the camera, a cheap mesh with fewer
## instances in the middle distance, and no cards at all far away (the ground colour takes
## over). Each chunk is one MultiMeshInstance3D with a visibility range, so the renderer culls
## whole chunks behind the camera. Inside a chunk, foliage.gdshader fades every instance by its
## own distance to the camera (`fade_start`/`fade_end`), so there is no popping at band borders.
##
## Usage (from a level script or a review scene):
##     var f := FoliageField.new()
##     f.area = Rect2(-24, 0, 70, 62)
##     f.bands = [
##         FoliageField.band("grass_a", 6.0, 28.0, 6.0),
##         FoliageField.band("grass_lod", 1.5, 70.0, 14.0),
##     ]
##     f.height_fn = func(x, z): return height(x, z)
##     f.mask_fn = func(x, z): return meadow_chance(x, z)
##     add_child(f)
##     f.build()
## The same chunking works for any plant mesh with an opaque or alpha-tested material; only
## meshes with a ShaderMaterial get the shader fade (other materials fall back to chunk ranges).

## Distance bands, near to far. Instances of every band are independent, so a cheap mid band
## may cover the same ground as a detailed near band.
@export var bands: Array[FoliageBand] = []
## World area on the X/Z plane (x, z of the near-left corner, width and depth in metres).
@export var area := Rect2(-20.0, 0.0, 60.0, 60.0)
## Edge length of one MultiMesh chunk in metres. 12-20 m culls well and keeps draw calls low.
@export_range(4.0, 80.0, 1.0) var chunk_size := 16.0
## Seed of the placement; the same seed always gives the same field.
@export var seed := 1
## Plants sit this deep below the ground so their roots never float, in metres.
@export_range(0.0, 0.5, 0.01) var sink := 0.03
## Random scale range of one plant.
@export var scale_range := Vector2(0.7, 1.3)

## func(x: float, z: float) -> float: ground height. Flat at y = 0 when unset.
var height_fn: Callable
## func(x: float, z: float) -> float in 0..1: chance that a plant grows there (river banks, woods).
var mask_fn: Callable

const ENV := "res://assets/models/env/%s.glb"


## Mesh of an exported plant model, or null when the file is missing.
static func mesh_of(asset_name: String) -> Mesh:
	var path := ENV % asset_name
	if not ResourceLoader.exists(path):
		return null
	var o: Node = (load(path) as PackedScene).instantiate()
	var mi: MeshInstance3D = o.find_children("*", "MeshInstance3D", true, false)[0]
	var m := mi.mesh
	o.free()
	return m


## Shortcut for a band definition: `FoliageField.band("grass_a", 6.0, 28.0, 6.0)`.
static func band(asset_name: String, density: float, end_distance: float, fade_distance := 6.0, cast_shadow := false) -> FoliageBand:
	var b := FoliageBand.new()
	b.mesh = mesh_of(asset_name)
	b.density = density
	b.end_distance = end_distance
	b.fade_distance = fade_distance
	b.cast_shadow = cast_shadow
	return b


## Places every band in chunks and returns the number of instances created.
func build() -> int:
	var total: int = 0
	var nx := maxi(1, ceili(area.size.x / chunk_size))
	var nz := maxi(1, ceili(area.size.y / chunk_size))
	for bi in bands.size():
		var b: FoliageBand = bands[bi]
		if b == null or b.mesh == null or b.density <= 0.0:
			continue
		var mat: ShaderMaterial = null
		var src := b.mesh.surface_get_material(0) as ShaderMaterial
		if src != null:
			mat = src.duplicate()
			mat.set_shader_parameter("fade_start", maxf(0.0, b.end_distance - b.fade_distance))
			mat.set_shader_parameter("fade_end", b.end_distance)
		for iz in nz:
			for ix in nx:
				total += _chunk(bi, b, mat, ix, iz)
	return total


func _chunk(bi: int, b: FoliageBand, mat: ShaderMaterial, ix: int, iz: int) -> int:
	var x0 := area.position.x + ix * chunk_size
	var z0 := area.position.y + iz * chunk_size
	var cw := minf(chunk_size, area.end.x - x0)
	var cd := minf(chunk_size, area.end.y - z0)
	if cw <= 0.0 or cd <= 0.0:
		return 0
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([seed, bi, ix, iz])
	var n := int(round(cw * cd * b.density / 100.0))
	var list: Array[Transform3D] = []
	for i in n:
		var x := x0 + rng.randf() * cw
		var z := z0 + rng.randf() * cd
		var chance: float = 1.0
		if mask_fn.is_valid():
			chance = mask_fn.call(x, z)
		if rng.randf() >= chance:
			continue
		var y: float = height_fn.call(x, z) if height_fn.is_valid() else 0.0
		var s := rng.randf_range(scale_range.x, scale_range.y)
		var basis := Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * s)
		list.append(Transform3D(basis, Vector3(x, y - sink, z)))
	if list.is_empty():
		return 0
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = b.mesh
	mm.instance_count = list.size()
	for i in list.size():
		mm.set_instance_transform(i, list[i])
	var mi := MultiMeshInstance3D.new()
	mi.name = "band%d_%d_%d" % [bi, ix, iz]
	mi.multimesh = mm
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if b.cast_shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# the engine measures to the middle of the chunk: add half its diagonal, so that no plant disappears
	# before the shader has faded it
	mi.visibility_range_end = b.end_distance + Vector2(cw, cd).length() * 0.5 + 1.0
	mi.visibility_range_end_margin = 1.0
	mi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
	# one MultiMesh has no useful automatic bounds; give it the box of this chunk
	var box := b.mesh.get_aabb()
	var top := box.position.y + box.size.y
	var grow := (box.position.x + box.size.x) * 0.35 * scale_range.y
	mi.custom_aabb = AABB(Vector3(x0 - grow, (height_fn.call(x0 + cw * 0.5, z0 + cd * 0.5) if height_fn.is_valid() else 0.0) - sink - 1.0, z0 - grow),
			Vector3(cw + grow * 2.0, top + 2.0, cd + grow * 2.0))
	add_child(mi)
	return list.size()
