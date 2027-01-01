class_name ValleyTerrain
extends Node3D
## Placeholder terrain for Mission 1 "Valley of the Sword", built from primitives so the
## 3D-model agent can swap in kit pieces later (each piece sits in a named group node).
## Axes: the player flows toward -Z. All z values are metres from the drop point.
##   Drop 0 | Zone A -120..-330 | River -380..-410 | Camp (+60,-395) | Zone B -470..-650 | Boss arena -760

const LENGTH := 900.0
const WIDTH := 420.0
const ZONE_A_Z := -230.0
const RIVER_Z := -395.0
const ZONE_B_Z := -560.0
const BOSS_Z := -770.0
const CAMP_POS := Vector3(150.0, 0.0, -395.0)

var nav_region: NavigationRegion3D

func build() -> void:
	nav_region = NavigationRegion3D.new()
	nav_region.name = "Navigation"
	add_child(nav_region)
	var ground := Node3D.new()
	ground.name = "Ground"
	nav_region.add_child(ground)
	# valley floor, split so the river reads as a gap the player glides across
	_floor(ground, "FloorA", 60.0, RIVER_Z + 20.0, Color(0.32, 0.4, 0.22))
	_floor(ground, "FloorB", RIVER_Z - 20.0, BOSS_Z - 90.0, Color(0.4, 0.38, 0.3))
	_river()
	_cliffs()
	_ruins()
	_hill_castle()
	_boss_arena()
	_props()
	_sky()
	nav_region.navigation_mesh = NavigationMesh.new()
	nav_region.navigation_mesh.agent_radius = 0.5
	nav_region.navigation_mesh.agent_height = 2.0
	nav_region.navigation_mesh.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
	nav_region.bake_navigation_mesh(false)

func _floor(parent: Node, n: String, z_from: float, z_to: float, color: Color) -> void:
	var len := absf(z_from - z_to)
	_box(parent, n, Vector3(0, -1, (z_from + z_to) * 0.5), Vector3(WIDTH, 2, len), color)

func _box(parent: Node, n: String, pos: Vector3, size: Vector3, color: Color = Color(0.5, 0.5, 0.5), collide := true) -> StaticBody3D:
	var b := StaticBody3D.new()
	b.name = n
	b.position = pos
	if collide:
		var cs := CollisionShape3D.new()
		var sh := BoxShape3D.new()
		sh.size = size
		cs.shape = sh
		b.add_child(cs)
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	mi.material_override = m
	b.add_child(mi)
	parent.add_child(b)
	return b

func _river() -> void:
	var river := MeshInstance3D.new()
	river.name = "River"
	var pm := PlaneMesh.new()
	pm.size = Vector2(WIDTH, 40)
	river.mesh = pm
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.2, 0.45, 0.7, 0.85)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	river.material_override = m
	river.position = Vector3(0, -2.5, RIVER_Z)
	add_child(river)
	# riverbed (kills nothing, just a safe floor below the water)
	_box(self, "Riverbed", Vector3(0, -5, RIVER_Z), Vector3(WIDTH, 2, 40), Color(0.25, 0.25, 0.2))

func _cliffs() -> void:
	var g := Node3D.new()
	g.name = "Cliffs"
	add_child(g)
	for side in [-1, 1]:
		_box(g, "Cliff%d" % side, Vector3(side * (WIDTH * 0.5 + 25), 40, -LENGTH * 0.5 + 60), Vector3(50, 90, LENGTH + 120), Color(0.45, 0.42, 0.4))
	_box(g, "CliffBack", Vector3(0, 40, BOSS_Z - 110), Vector3(WIDTH + 100, 90, 40), Color(0.45, 0.42, 0.4))
	_box(g, "CliffFront", Vector3(0, 40, 90), Vector3(WIDTH + 100, 90, 40), Color(0.45, 0.42, 0.4))

func _ruins() -> void:
	var g := Node3D.new()
	g.name = "Ruins"
	nav_region.add_child(g)
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	for i in 28:   # broken walls and pillars in Zone B, cover for fights
		var pos := Vector3(rng.randf_range(-150, 150), 0, ZONE_B_Z + rng.randf_range(-90, 90))
		var sz := Vector3(rng.randf_range(2, 14), rng.randf_range(3, 12), rng.randf_range(2, 6))
		pos.y = sz.y * 0.5
		var b := _box(g, "Wall%d" % i, pos, sz, Color(0.62, 0.6, 0.55))
		b.rotation.y = rng.randf() * PI
	for i in 4:   # broken mech hulks (environmental storytelling, GDD 8.3)
		_box(g, "Hulk%d" % i, Vector3(-70 + i * 45, 3, ZONE_B_Z + 40 - i * 12), Vector3(6, 6, 9), Color(0.3, 0.32, 0.36))

func _hill_castle() -> void:
	# the weenie: visible from the drop point (GDD 8.3)
	var g := Node3D.new()
	g.name = "HillCastle"
	add_child(g)
	_box(g, "Hill", Vector3(0, 30, BOSS_Z - 70), Vector3(120, 60, 60), Color(0.35, 0.4, 0.28))
	_box(g, "Keep", Vector3(0, 75, BOSS_Z - 70), Vector3(40, 30, 30), Color(0.6, 0.58, 0.55))
	for x in [-18, 18]:
		_box(g, "Tower%d" % x, Vector3(x, 95, BOSS_Z - 70), Vector3(8, 40, 8), Color(0.6, 0.58, 0.55))

func _boss_arena() -> void:
	var g := Node3D.new()
	g.name = "BossArena"
	add_child(g)
	# slightly raised ring so the fight space reads, 100 m across
	_box(g, "ArenaFloor", Vector3(0, -0.4, BOSS_Z), Vector3(100, 0.8, 100), Color(0.5, 0.48, 0.44))
	for i in 8:
		var a := float(i) / 8.0 * TAU
		_box(g, "ArenaPillar%d" % i, Vector3(cos(a) * 52, 5, BOSS_Z + sin(a) * 52), Vector3(3, 10, 3), Color(0.65, 0.62, 0.58))

func _props() -> void:
	var g := Node3D.new()
	g.name = "Props"
	add_child(g)
	_box(g, "WindmillTower", Vector3(-90, 12, ZONE_A_Z), Vector3(8, 24, 8), Color(0.55, 0.4, 0.3))   # war-damaged windmill
	_box(g, "WindmillBlade", Vector3(-90, 22, ZONE_A_Z + 4.5), Vector3(22, 1.2, 1), Color(0.4, 0.3, 0.2), false)
	_box(g, "CampHut", CAMP_POS + Vector3(0, 2, 0), Vector3(10, 4, 8), Color(0.5, 0.35, 0.25))   # riverside camp
	_box(g, "CampChest", CAMP_POS + Vector3(8, 0.5, 2), Vector3(1.6, 1, 1), Color(0.2, 0.35, 0.8))
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	for i in 90:   # pines: cylinders as trees, pushed toward the valley edges
		var side := -1.0 if rng.randf() < 0.5 else 1.0
		var x := side * rng.randf_range(150, 195)
		var z := rng.randf_range(BOSS_Z + 60, 50)
		var h := rng.randf_range(10, 18)
		var t := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.2
		cm.bottom_radius = 1.4
		cm.height = h
		t.mesh = cm
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(0.12, 0.3, 0.16)
		t.material_override = m
		t.position = Vector3(x, h * 0.5, z)
		g.add_child(t)

func _sky() -> void:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-45, 25, 0)
	sun.light_energy = 0.9
	sun.shadow_enabled = true
	add_child(sun)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.62, 0.66, 0.72)   # warm overcast
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.75, 0.75, 0.78)
	env.environment.fog_enabled = true
	env.environment.fog_light_color = Color(0.7, 0.72, 0.76)
	env.environment.fog_density = 0.0012
	add_child(env)
