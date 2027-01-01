class_name FortressTerrain
extends Node3D
## Placeholder sky fortress for Mission 3 "The Thirteenth Strike": floating platforms in a storm.
## Players glide between them; falling below FALL_Y sends them back to the checkpoint.
## Layout (player flows toward -Z): landing deck -> docks -> bridge gap -> courtyard (finale).

const FALL_Y := -80.0
const LANDING := Vector3(0, 0, 0)
const DOCKS_Z := -140.0
const COURTYARD_Z := -560.0
const FINALE_Z := -620.0

var nav_region: NavigationRegion3D

func build() -> void:
	nav_region = NavigationRegion3D.new()
	add_child(nav_region)
	var g := Node3D.new()
	g.name = "Platforms"
	nav_region.add_child(g)
	_plat(g, "Landing", Vector3(0, -1, 0), Vector2(90, 90))
	_plat(g, "Docks", Vector3(0, -1, DOCKS_Z), Vector2(220, 200))
	_plat(g, "Bridge1", Vector3(0, -1, -300), Vector2(40, 60))      # stepping stones between docks and courtyard
	_plat(g, "Bridge2", Vector3(30, 9, -390), Vector2(50, 50))
	_plat(g, "Bridge3", Vector3(-20, 0, -470), Vector2(50, 50))
	_plat(g, "Courtyard", Vector3(0, -1, COURTYARD_Z), Vector2(200, 200))
	_towers(g)
	_sky()
	nav_region.navigation_mesh = NavigationMesh.new()
	nav_region.navigation_mesh.agent_radius = 0.5
	nav_region.navigation_mesh.agent_height = 2.0
	nav_region.navigation_mesh.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
	nav_region.bake_navigation_mesh(false)

func _plat(parent: Node, n: String, pos: Vector3, size: Vector2) -> void:
	var b := StaticBody3D.new()
	b.name = n
	b.position = pos
	var cs := CollisionShape3D.new()
	var sh := BoxShape3D.new()
	sh.size = Vector3(size.x, 2, size.y)
	cs.shape = sh
	b.add_child(cs)
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = sh.size
	mi.mesh = bm
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.32, 0.34, 0.4)
	mi.material_override = m
	b.add_child(mi)
	# rock underside so it reads as a floating island
	var under := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = minf(size.x, size.y) * 0.45
	cm.bottom_radius = 2.0
	cm.height = 40.0
	under.mesh = cm
	under.position.y = -21.0
	under.material_override = m
	b.add_child(under)
	parent.add_child(b)

func _towers(parent: Node) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for i in 10:
		var side := -1.0 if i % 2 == 0 else 1.0
		var b := StaticBody3D.new()
		b.position = Vector3(side * rng.randf_range(60, 95), 20, DOCKS_Z + rng.randf_range(-80, 80))
		var cs := CollisionShape3D.new()
		var sh := BoxShape3D.new()
		sh.size = Vector3(8, 40, 8)
		cs.shape = sh
		b.add_child(cs)
		var mi := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = sh.size
		mi.mesh = bm
		b.add_child(mi)
		parent.add_child(b)

func _sky() -> void:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-25, 60, 0)
	sun.light_color = Color(0.7, 0.75, 1.0)
	sun.light_energy = 0.8
	sun.shadow_enabled = true
	add_child(sun)
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.1, 0.12, 0.2)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.3, 0.33, 0.45)
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.fog_enabled = true
	e.fog_light_color = Color(0.25, 0.28, 0.4)
	e.fog_density = 0.003
	var we := WorldEnvironment.new()
	we.environment = e
	add_child(we)
