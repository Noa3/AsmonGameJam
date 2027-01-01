class_name FortressTerrain
extends Node3D
## Placeholder sky fortress for Mission 3 "The Thirteenth Strike": floating platforms in a storm.
## Players glide between them; falling below FALL_Y sends them back to the checkpoint.
## Layout (player flows toward -Z): landing deck -> docks -> bridge gap -> courtyard (finale).

const M3 := "res://assets/models/mission3/"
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
	var keels := ["keel_a", "keel_b", "keel_c"]
	var tiled := PropKit.exists(M3 + "deck_20.glb")
	if tiled:   # kit: deck tiles on top (box mesh hidden, collider kept), keel underneath
		mi.visible = false
		var nx := int(ceil(size.x / 20.0))
		var nz := int(ceil(size.y / 20.0))
		for ix in nx:
			for iz in nz:
				var t: Node3D = PropKit.place(b, M3 + "deck_20.glb", Vector3(-size.x * 0.5 + 10.0 + ix * 20.0, 1.0, -size.y * 0.5 + 10.0 + iz * 20.0), 0.0, 1.0, false)
		var ks := clampf(minf(size.x, size.y) / 45.0, 0.6, 3.5)
		PropKit.place(b, M3 + keels[n.length() % 3] + ".glb", Vector3(0, -1.0, 0), float(n.length()), ks, false)
	# rock underside so it reads as a floating island
	var under := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = minf(size.x, size.y) * 0.45
	cm.bottom_radius = 2.0
	cm.height = 40.0
	under.mesh = cm
	under.position.y = -21.0
	under.material_override = m
	under.visible = not tiled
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
		if PropKit.place(b, M3 + "tower_anchor.glb", Vector3(0, -20, 0), 0.0, 1.0, false) == null:
			b.add_child(mi)
		parent.add_child(b)
	_props(parent)

func _props(parent: Node) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 9
	var dock := ["dock_crate_stack", "dock_crane", "dock_aether_rack", "dock_ammo_rack", "dock_cargo_net", "dock_chain_coil", "dock_mooring", "dock_signal_lamp"]
	for i in 26:   # docks: cargo, cranes, racks (cover for the fights)
		var pos := Vector3(rng.randf_range(-95, 95), 1.0, DOCKS_Z + rng.randf_range(-90, 90))
		PropKit.place(parent, M3 + dock[i % dock.size()] + ".glb", pos, rng.randf() * TAU, 1.0, i % 8 < 4)
	PropKit.place(parent, M3 + "fortress_gate.glb", Vector3(0, 1.0, COURTYARD_Z + 100), 0.0, 1.5, false)
	var fl: Node3D = PropKit.place(parent, M3 + "finale_floor.glb", Vector3(0, 1.0, FINALE_Z), 0.0, 1.6, false)
	for i in 6:   # arena pieces frame the finale
		var a := float(i) / 6.0 * TAU
		PropKit.place(parent, M3 + "arena_column.glb", Vector3(cos(a) * 55, 1.0, FINALE_Z + sin(a) * 55), 0.0, 1.5, true)
	# storm backdrop, far from the play space
	for i in 0:   # clouds off until their material renders (magenta) - see report
		PropKit.place(self, M3 + "cloud_0%d.glb" % (1 + i % 8), Vector3(rng.randf_range(-420, 420), rng.randf_range(-90, 40), rng.randf_range(-800, 100)), rng.randf() * TAU, rng.randf_range(4.0, 9.0), false)
	PropKit.place(self, M3 + "enemy_airship_far.glb", Vector3(-260, 70, -330), 0.6, 2.0, false)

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
