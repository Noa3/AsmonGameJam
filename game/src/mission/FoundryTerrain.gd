class_name FoundryTerrain
extends Node3D
## Placeholder terrain for Mission 2 "The Brass Foundry" (docs/MISSIONS.md). Primitives only.
## Player flows toward -Z. Gorge floor with a slag river (hazard), rail yard (Zone A),
## crane towers (traverse, Falke hook), foundry hall (Zone B), boss arena where the
## Foundry Colossus (12 m) rises out of the hall floor.

const M2 := "res://assets/models/mission2/"
const ENV := "res://assets/models/env/"
const LENGTH := 1000.0
const SLAG_W := 50.0
const WIDTH := 300.0
const LANDING := Vector3(0, 0, -20)
const YARD_Z := -230.0
const CRANES_Z := -420.0
const HALL_Z := -600.0
const BOSS_Z := -820.0

var nav_region: NavigationRegion3D
var slag_zones: Array[Area3D] = []   ## touching slag hurts; Mission02 applies the damage

func build() -> void:
	nav_region = NavigationRegion3D.new()
	add_child(nav_region)
	var g := Node3D.new()
	g.name = "Ground"
	nav_region.add_child(g)
	# Floors run right up to both slag banks (docs/LEVEL_LAYOUTS.md fix 2: no endless fall).
	var bank_n := CRANES_Z + SLAG_W * 0.5
	var bank_s := CRANES_Z - SLAG_W * 0.5
	_box(g, "Yard", Vector3(0, -1, (60 + bank_n) * 0.5), Vector3(WIDTH, 2, 60 - bank_n), Color(0.2, 0.2, 0.22))
	_box(g, "Hall", Vector3(0, -1, (bank_s + BOSS_Z - 100) * 0.5), Vector3(WIDTH, 2, bank_s - (BOSS_Z - 100)), Color(0.22, 0.21, 0.22))
	# Rail bridge over the slag, solid deck, so every mech crosses by just holding thrust or walking.
	# Klinge and Falke can still glide straight across, Falke can swing along the cranes.
	var deck := _box(g, "RailBridge", Vector3(0, -0.5, CRANES_Z), Vector3(16, 1, SLAG_W + 2.0), Color(0.26, 0.25, 0.27))
	for k in int(SLAG_W / 10.0) + 1:
		PropKit.place(deck, M2 + "rail_straight.glb", Vector3(-5, 0.5, -SLAG_W * 0.5 + k * 10.0), 0.0, 1.0, false)
		PropKit.place(deck, M2 + "rail_straight.glb", Vector3(5, 0.5, -SLAG_W * 0.5 + k * 10.0), 0.0, 1.0, false)
	_slag_river(Vector3(0, -3, CRANES_Z), 120.0)
	_walls()
	_dress_gorge()
	_rail_yard(nav_region)
	_cranes()
	_hall(nav_region)
	_arena()
	_sky()
	nav_region.navigation_mesh = NavigationMesh.new()
	nav_region.navigation_mesh.agent_radius = 0.5
	nav_region.navigation_mesh.agent_height = 2.0
	nav_region.navigation_mesh.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
	nav_region.bake_navigation_mesh(false)

func _box(parent: Node, n: String, pos: Vector3, size: Vector3, color: Color, collide := true, emissive := false) -> StaticBody3D:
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
	if emissive:
		m.emission_enabled = true
		m.emission = color
		m.emission_energy_multiplier = 2.5
	mi.material_override = m
	b.add_child(mi)
	parent.add_child(b)
	return b

func _slag_river(pos: Vector3, hazard_depth: float) -> void:
	var w := SLAG_W
	var mesh := _box(self, "Slag", pos + Vector3(0, 0.2, 0), Vector3(WIDTH, 0.4, w), Color(1.0, 0.4, 0.08), false, true)
	if hazard_depth > 0.0:
		var a := Area3D.new()
		a.name = "SlagHazard"
		a.collision_layer = 0
		a.collision_mask = 0xFFFFFFFF
		var cs := CollisionShape3D.new()
		var sh := BoxShape3D.new()
		sh.size = Vector3(WIDTH, 3.0, w)   # top at -0.6 m: the bridge deck and the banks are safe
		cs.shape = sh
		a.add_child(cs)
		a.position = pos + Vector3(0, 0.9, 0)
		add_child(a)
		slag_zones.append(a)
		var light := OmniLight3D.new()
		light.light_color = Color(1.0, 0.5, 0.15)
		light.omni_range = 90.0
		light.light_energy = 3.0
		mesh.add_child(light)
	# bed under the slag so nothing falls forever
	_box(self, "SlagBed", pos + Vector3(0, -6, 0), Vector3(WIDTH, 2, w), Color(0.15, 0.12, 0.1))

func _walls() -> void:
	for side in [-1, 1]:
		_box(self, "Wall%d" % side, Vector3(side * (WIDTH * 0.5 + 25), 50, -LENGTH * 0.5 + 60), Vector3(50, 110, LENGTH + 140), Color(0.22, 0.2, 0.2))
	_box(self, "WallBack", Vector3(0, 50, BOSS_Z - 120), Vector3(WIDTH + 100, 110, 40), Color(0.22, 0.2, 0.2))
	_box(self, "WallFront", Vector3(0, 50, 90), Vector3(WIDTH + 100, 110, 40), Color(0.22, 0.2, 0.2))

func _dress_gorge() -> void:
	var names := ["gorge_cliff_a", "gorge_cliff_b", "gorge_cliff_c", "gorge_cliff_d"]
	var z := 60.0
	var i := 0
	while z > BOSS_Z - 120.0:
		for side in [-1, 1]:
			PropKit.place(self, ENV + names[(i + (2 if side > 0 else 0)) % names.size()] + ".glb", Vector3(side * (WIDTH * 0.5 - 6.0), -1.0, z), PI * 0.5 * side * -1.0 + PI, 3.0)
		z -= 60.0
		i += 1

func _rail_yard(parent: Node) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 21
	for i in 2:   # rails
		_box(self, "Rail%d" % i, Vector3(-12 + i * 24, 0.15, YARD_Z), Vector3(1.0, 0.3, 260), Color(0.4, 0.4, 0.42), false)
		for k in 26:
			PropKit.place(self, M2 + "rail_straight.glb", Vector3(-12 + i * 24, 0, YARD_Z + 125 - k * 10.0), 0.0, 1.0, false)
	for i in 6:   # train cars as cover (moving platforms come with the models)
		var cars := ["locomotive", "wagon_ore", "wagon_flat", "tender", "wagon_ore", "wagon_flat"]
		var cpos := Vector3(-12 if i % 2 == 0 else 12, 0.3, YARD_Z + 70 - i * 28)
		if PropKit.place(parent, M2 + cars[i] + ".glb", cpos, 0.0, 1.4, true) == null:
			_box(parent, "TrainCar%d" % i, cpos + Vector3(0, 2.2, 0), Vector3(5, 5, 14), Color(0.35, 0.22, 0.15))
	for i in 14:   # crates and pipes
		var sz := Vector3(rng.randf_range(2, 6), rng.randf_range(2, 5), rng.randf_range(2, 6))
		var cp := Vector3(rng.randf_range(-100, 100), 0, YARD_Z + rng.randf_range(-100, 100))
		if absf(cp.x) < 20:   # keep the rails clear
			cp.x += 40.0 * signf(cp.x + 0.01)
		if PropKit.place(parent, ENV + ("crate.glb" if i % 3 != 0 else "barrel.glb"), cp, rng.randf() * TAU, rng.randf_range(2.0, 3.0), true) == null:
			_box(parent, "Crate%d" % i, cp + Vector3(0, sz.y * 0.5, 0), sz, Color(0.4, 0.33, 0.2))

func _cranes() -> void:
	for i in 6:   # crane towers along the slag river: hook anchors for Falke
		var x := -110.0 + i * 44.0
		var cz := CRANES_Z + (28 if i % 2 == 0 else -28)
		if PropKit.place(self, M2 + "foundry_crane.glb", Vector3(x, 0, cz), 0.0, 1.5, true) == null:
			_box(self, "CraneTower%d" % i, Vector3(x, 30, cz), Vector3(4, 60, 4), Color(0.5, 0.38, 0.12))
			_box(self, "CraneArm%d" % i, Vector3(x + 8, 58, cz), Vector3(20, 2, 2), Color(0.5, 0.38, 0.12), false)

func _hall(parent: Node) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 33
	for i in 10:   # catwalks (turret positions later)
		var wp := Vector3(rng.randf_range(-110, 110), rng.randf_range(8, 16), HALL_Z + rng.randf_range(-100, 100))
		var wl := rng.randf_range(16, 34)
		_box(parent, "Catwalk%d" % i, wp, Vector3(wl, 1, 4), Color(0.3, 0.3, 0.32))
		for k in int(wl / 4.0):   # straight catwalk pieces along the walkway
			PropKit.place(parent, M2 + "foundry_catwalk_straight.glb", wp + Vector3(-wl * 0.5 + 2.0 + k * 4.0, 0.5, 0), PI * 0.5, 1.0, false)
	for i in 12:   # furnaces and pipe stacks
		var h := rng.randf_range(10, 26)
		var fp := Vector3(rng.randf_range(-120, 120), 0, HALL_Z + rng.randf_range(-110, 110))
		var fsz := Vector3(rng.randf_range(5, 10), h, rng.randf_range(5, 10))
		var fmodel: String = ["furnace", "smelter_furnaces", "stove_20", "water_tower_12"][i % 4]
		if PropKit.place(parent, M2 + fmodel + ".glb", fp, rng.randf() * TAU, 0.8, true) == null:
			_box(parent, "Furnace%d" % i, fp + Vector3(0, h * 0.5, 0), fsz, Color(0.2, 0.17, 0.16))
	for i in 5:
		_box(self, "FurnaceGlow%d" % i, Vector3(-100 + i * 50, 2, HALL_Z - 120), Vector3(10, 4, 1), Color(1.0, 0.5, 0.1), false, true)

func _arena() -> void:
	_box(self, "ArenaFloor", Vector3(0, -0.4, BOSS_Z), Vector3(120, 0.8, 120), Color(0.3, 0.26, 0.24))
	_box(self, "BossHatch", Vector3(0, 0.05, BOSS_Z - 10), Vector3(40, 0.2, 40), Color(0.15, 0.12, 0.1), false)   # the Colossus rises from here
	for i in 8:
		var a := float(i) / 8.0 * TAU
		var ap := Vector3(cos(a) * 62, 0, BOSS_Z + sin(a) * 62)
		if PropKit.place(self, M2 + ["stack_40", "stack_26", "stack_twin_12", "stack_iron_18"][i % 4] + ".glb", ap, 0.0, 1.0, true) == null:
			_box(self, "ArenaStack%d" % i, ap + Vector3(0, 12, 0), Vector3(5, 24, 5), Color(0.22, 0.2, 0.2))

func _sky() -> void:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-30, 200, 0)
	sun.light_color = Color(1.0, 0.7, 0.5)
	sun.light_energy = 0.9
	sun.shadow_enabled = true
	add_child(sun)
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.16, 0.12, 0.1)   # smoke-dark
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.55, 0.5, 0.48)
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.glow_enabled = true
	e.fog_enabled = true
	e.fog_light_color = Color(0.36, 0.27, 0.22)
	e.fog_density = 0.0025
	var we := WorldEnvironment.new()
	we.environment = e
	add_child(we)
