class_name FoliageBand
extends Resource
## One distance band of a scattered plant (see FoliageField.gd).
##
## The dense band uses a detailed mesh with a short end_distance, the middle band a cheap mesh
## (for example grass_lod.glb) with a longer reach. The far ground keeps its own colour: no band
## at all. In the last `fade_distance` metres the shader thins the alpha of every instance, so the
## density falls off smoothly and nothing pops.

## Mesh of one plant (a PackedScene's MeshInstance3D.mesh, e.g. FoliageField.mesh_of("grass_a")).
@export var mesh: Mesh
## Instances per 100 m² inside the area, before the placement mask (ground rules) is applied.
@export_range(0.0, 3000.0, 0.5) var density := 5.0
## Chunks farther away than this from the camera are not drawn at all, in metres.
@export_range(1.0, 600.0, 0.5) var end_distance := 30.0
## The last metres before end_distance in which the shader fades the instances out, in metres.
@export_range(0.0, 100.0, 0.5) var fade_distance := 6.0
## Plants normally do not cast shadows (they would be 90 % of all shadow draws).
@export var cast_shadow := false
