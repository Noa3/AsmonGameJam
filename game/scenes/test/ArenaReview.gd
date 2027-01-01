extends "res://scenes/test/ModelReview.gd"
## Mission 3 review scene: the duel court (M3-ARENA) with Blue Rapier and Klinge, and the dock (M3-DOCKPROPS).
##
## SCENE=res://scenes/test/ArenaReview.tscn tools/review_surfaces.sh out=/abs/dir [options]
##   out=/abs/dir  shots=eye,wide,above,tower,floor,arcade   size=1600x900  fov=55
##   dock=1        dock props instead: the enemy airship beside the player's airship, crane, cargo
##                 shots=airship,airship_wide,airship_dock,airship_stern,airship_far,gangway,docktop,crane,crates
##                 far=1 shows the far version of the enemy airship
##   sun=deg       yaw of the sun (default 28), time=seconds shown on the tower clock (default 10:08:40)
##   dust=0..1     soil on the marble (dirt amount of the env material), lamps=0..1, bays=2|3, collision=1
##   more shots: duel,back,balustrade,flying,behind,arcadeback,dial,banner,stairs; own ones: name:x;y;z:x;y;z (camera, target)
## The court is assembled from the delivered files only; placement values are what the finale scene copies.

const M3 := "res://assets/models/mission3/"
const SHIP := "res://assets/models/ship/"

## Court layout (engine axes, metres): court centre at the origin, backdrop towards -Z.
## The arcade bends around the court; angles in degrees from the tower axis, positive = right-hand wing (+X).
const TOWER_AT := Vector3(0, 0, -24.85)
const TERRACE_Y := 1.1            # top of the terrace
const BAY_R := 23.5               # radius of the column axes
const BAY_ANGLE := 14.668         # one 6 m bay: 2 * asin(3.0 / BAY_R)
const BAY_FROM := 8.2             # first column axis, engaged in the tower wall
const BAYS := 2                   # bays per wing (bays=3 shows a longer arcade)
const RIM_R := 28.85              # balustrade ring
const RIM_FROM := 189.43          # degrees from +Z towards +X: runs from one flank of the tower to the other
const RIM_TO := 530.57
const RIM_PIECES := 43
const LAMPS := [205.0, 225.0, 255.0, 285.0, 315.0, 345.0, 15.0, 45.0, 75.0, 105.0, 135.0, 155.0]     # degrees, radius 27.2
const BRAZIERS := [Vector3(-4.9, 0, -20.3), Vector3(4.9, 0, -20.3)]
const RAPIER_AT := Vector3(3.6, 0, 2.2)
const KLINGE_AT := Vector3(-4.2, 0, 1.2)
const EYE := 3.2                  # camera height at mech eye level

const SHOTS := {
	"eye": [Vector3(9.5, 3.2, 16.5), Vector3(0.0, 8.0, -14.0)],
	"wide": [Vector3(14.0, 10.0, 24.0), Vector3(0.0, 8.0, -11.0)],
	"above": [Vector3(0.0, 52.0, 22.0), Vector3(0.0, 0.0, -3.0)],
	"tower": [Vector3(0.0, 8.0, 8.0), Vector3(0.0, 20.0, -24.6)],
	"floor": [Vector3(2.6, 1.25, 7.2), Vector3(-2.4, 0.2, -1.4)],
	"arcade": [Vector3(-11.0, 2.3, 4.0), Vector3(3.0, 7.5, -19.5)],
	"duel": [Vector3(-0.6, 2.8, 12.5), Vector3(0.2, 4.0, -1.0)],
	"back": [Vector3(-17.0, 5.0, -6.0), Vector3(2.0, 5.0, 2.0)],
	"balustrade": [Vector3(6.0, 1.4, 20.5), Vector3(22.0, 1.0, 12.0)],
	"flying": [Vector3(13.0, 25.0, 6.0), Vector3(-2.0, 13.0, -23.0)],          # mech in the air
	"behind": [Vector3(21.0, 25.0, -46.0), Vector3(1.0, 12.0, -20.0)],
	"arcadeback": [Vector3(17.5, 4.2, -26.0), Vector3(5.0, 8.0, -19.0)],
	"dial": [Vector3(0.0, 20.0, 14.5), Vector3(0.0, 22.2, -20.6)],              # 35 m from the dial
	"banner": [Vector3(4.5, 7.5, -12.5), Vector3(9.3, 11.6, -21.5)],
	"stairs": [Vector3(10.5, 2.6, -9.5), Vector3(16.0, 1.6, -18.5)],
}
const DOCK_SHOTS := {
	"airship": [Vector3(5.0, 7.0, 66.0), Vector3(6.0, 13.0, 0.0)],             # both ships from the front
	"airship_wide": [Vector3(78.0, 20.0, 52.0), Vector3(12.0, 10.0, -2.0)],
	"airship_dock": [Vector3(13.5, 4.0, 27.0), Vector3(29.0, 8.5, 2.0)],       # from the deck, eye of a small mech
	"airship_stern": [Vector3(8.0, 9.0, -44.0), Vector3(29.0, 9.5, -8.0)],
	"airship_far": [Vector3(210.0, 45.0, 240.0), Vector3(14.0, 12.0, 0.0)],    # silhouettes at 300 m
	"gangway": [Vector3(17.5, 3.0, 2.5), Vector3(25.5, 2.2, -8.0)],
	"docktop": [Vector3(19.0, 15.0, 27.0), Vector3(8.0, 1.0, 5.0)],
	"crane": [Vector3(3.0, 3.2, 22.0), Vector3(12.0, 5.6, 7.0)],
	"crates": [Vector3(8.5, 2.2, 17.5), Vector3(5.5, 0.8, 7.0)],
}

var court: Node3D
var dock: Node3D


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=", true, 1)
		opt[kv[0]] = kv[1] if kv.size() > 1 else "1"
	var size: PackedStringArray = str(opt.get("size", "1600x900")).split("x")
	stage = SubViewport.new()
	stage.size = Vector2i(int(size[0]), int(size[1]))
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	stage.own_world_3d = true
	stage.msaa_3d = Viewport.MSAA_4X
	add_child(stage)
	_stage()
	if not SurfaceLibrary.is_ready:
		await SurfaceLibrary.ready_to_use
	material = load("res://assets/materials/mech_part.tres")
	machine = load("res://assets/materials/machine.tres")
	if opt.get("dock", "0") == "1":
		_dock()
	else:
		_court()
	var cam := Camera3D.new()
	cam.fov = float(opt.get("fov", "55"))
	cam.near = 0.05
	cam.far = 1200.0
	stage.add_child(cam)
	cam.make_current()
	await _take(cam)
	get_tree().quit()


# ---------------------------------------------------------------- court
func _court() -> void:
	court = Node3D.new()
	court.name = "Court"
	stage.add_child(court)
	_put(M3 + "arena_floor", Vector3.ZERO)
	_put(M3 + "arena_tower", TOWER_AT)
	var bays := int(opt.get("bays", str(BAYS)))
	for s: float in [-1.0, 1.0]:
		for k in bays + 1:
			var axis := BAY_FROM + k * BAY_ANGLE
			_ring("arena_column", s * axis, BAY_R, TERRACE_Y)
			if k < bays:
				var mid := s * (axis + BAY_ANGLE * 0.5)
				var r := BAY_R * cos(deg_to_rad(BAY_ANGLE * 0.5))
				_ring("arena_balcony", mid, r, 0.0)
				_ring("arena_arch", mid, r, TERRACE_Y)
		# the ends are the same on both sides, turned by 180 degrees for the left wing
		var turn := 0.0 if s > 0.0 else 180.0
		var last := s * (BAY_FROM + bays * BAY_ANGLE)
		_ring("arena_arch_end", last, BAY_R, TERRACE_Y, turn)
		_ring("arena_stairs", last, BAY_R, 0.0, turn)
		# banners hang in front of the column axes, their brackets sit on the wall
		for k in range(1, bays + 1):
			var bn := _ring("arena_banner", s * (BAY_FROM + k * BAY_ANGLE), BAY_R - 0.90, 12.92)
			bn.scale = Vector3(1.0, [1.0, 0.97, 1.02][(k + int(s > 0.0)) % 3], 1.0)
	# balustrade around the open rim, from the tower to the tower
	var step := deg_to_rad((RIM_TO - RIM_FROM) / RIM_PIECES)
	for i in RIM_PIECES:
		var a := deg_to_rad(RIM_FROM) + (i + 0.5) * step
		var b: Node3D = _put(M3 + "arena_balustrade", Vector3(RIM_R * sin(a), 0, RIM_R * cos(a)))
		b.rotation.y = a
	for d: float in [RIM_FROM, RIM_TO]:
		var a := deg_to_rad(d)
		_put(M3 + "arena_pedestal", Vector3(RIM_R * sin(a), 0, RIM_R * cos(a)))
	# lamps and their warm light
	var scale_l := float(opt.get("lamps", "1"))
	for d: float in LAMPS:
		var a := deg_to_rad(d)
		var p := Vector3(27.2 * sin(a), 0, 27.2 * cos(a))
		_put(M3 + "arena_lamp", p)
		if scale_l > 0.0:
			var l := OmniLight3D.new()
			l.position = p + Vector3(0, 3.15, 0)
			l.light_color = Color(1.0, 0.74, 0.45)
			l.light_energy = 2.2 * scale_l
			l.omni_range = 9.0
			l.omni_attenuation = 1.4
			court.add_child(l)
	for p: Vector3 in BRAZIERS:
		_put(M3 + "arena_brazier", p)
		var l := OmniLight3D.new()
		l.position = p + Vector3(0, 1.35, 0)
		l.light_color = Color(1.0, 0.58, 0.28)
		l.light_energy = 1.6
		l.omni_range = 7.0
		court.add_child(l)
	# clock: hands and gears move as one train
	_set_clock(float(opt.get("time", "36520")))      # 10:08:40
	if opt.get("collision", "0") == "1":
		_show_collision()
	# fighters
	_add_rapier(RAPIER_AT, -68.0)
	_add_klinge(KLINGE_AT, 62.0)


## Piece of the backdrop on a circle around the court, its front towards the centre.
func _ring(asset: String, angle: float, r: float, y: float, turn := 0.0) -> Node3D:
	var a := deg_to_rad(angle)
	var n := _put(M3 + asset, Vector3(r * sin(a), y, -r * cos(a)))
	n.rotation.y = -a + deg_to_rad(turn)
	return n


## collision=1: the documented boxes and cylinders (arena_collision.json) as see-through red bodies.
func _show_collision() -> void:
	var table: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(M3 + "arena_collision.json"))["assets"]
	var red := StandardMaterial3D.new()
	red.albedo_color = Color(1.0, 0.1, 0.05, 0.38)
	red.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	for n: Node in stage.get_children():
		var key := n.scene_file_path.get_file().get_basename()
		if not table.has(key):
			continue
		for row: Array in table[key]["boxes"]:
			var m := BoxMesh.new()
			m.size = Vector3(row[3], row[5], row[4]) + Vector3.ONE * 0.05      # grown a little, or it flickers in the faces
			_add_shape(n, m, Vector3(row[0], row[2], -row[1]), red)
		for row: Array in table[key]["cylinders"]:
			var m := CylinderMesh.new()
			m.top_radius = row[3]
			m.bottom_radius = row[3]
			m.height = row[4]
			_add_shape(n, m, Vector3(row[0], row[2] + row[4] * 0.5, -row[1]), red)


func _add_shape(parent: Node, mesh: Mesh, at: Vector3, mat: Material) -> void:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = at
	parent.add_child(mi)


func _set_clock(sec: float) -> void:
	var hour: Node3D = stage.find_child("hand_hour", true, false)
	var minute: Node3D = stage.find_child("hand_minute", true, false)
	if hour != null:
		hour.rotation.z = -TAU * fmod(sec, 43200.0) / 43200.0
	if minute != null:
		minute.rotation.z = -TAU * fmod(sec, 3600.0) / 3600.0
	var g1: Node3D = stage.find_child("gear_1", true, false)
	if g1 == null:
		return
	var a1 := -TAU * fmod(sec, 3600.0) / 3600.0 * 4.0
	var teeth := {"gear_1": 18.0, "gear_2": 12.0, "gear_3": 21.0, "gear_4": 9.0}
	for gn: String in teeth:
		var g: Node3D = stage.find_child(gn, true, false)
		g.rotation.z = a1 * teeth["gear_1"] / teeth[gn] * (-1.0 if gn in ["gear_2", "gear_4"] else 1.0)


func _add_rapier(at: Vector3, yaw: float) -> void:
	if not ResourceLoader.exists("res://assets/models/enemies/blue_rapier.glb"):
		return
	var n: Node3D = (load("res://assets/models/enemies/blue_rapier.glb") as PackedScene).instantiate()
	court.add_child(n)
	n.position = at
	n.rotation.y = deg_to_rad(yaw)


func _add_klinge(at: Vector3, yaw: float) -> void:
	if not ResourceLoader.exists("res://assets/parts/klinge/klinge_skeleton.glb"):
		return
	var m := build_mech("klinge", "default")
	court.add_child(m)
	m.position = at
	m.rotation.y = deg_to_rad(yaw)


# ---------------------------------------------------------------- dock
func _dock() -> void:
	dock = Node3D.new()
	dock.name = "Dock"
	stage.add_child(dock)
	# deck
	var deck := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3(70, 1.0, 46)
	deck.mesh = box
	deck.position = Vector3(0, -0.5, 8)
	var dm := StandardMaterial3D.new()
	dm.albedo_color = Color(0.22, 0.21, 0.2)
	dm.roughness = 0.85
	deck.material_override = dm
	dock.add_child(deck)
	# the player's airship (origin on the ground under its middle, hull axis 21 m up), bow to -Z
	if ResourceLoader.exists(SHIP + "airship.glb"):
		var ship: Node3D = _put(SHIP + "airship.glb", Vector3(-19.0, 0, -8.0))
		ship.rotation.y = deg_to_rad(0.0)
	# the enemy airship beside it
	var enemy := M3 + ("enemy_airship_far.glb" if opt.get("far", "0") == "1" else "enemy_airship.glb")
	if ResourceLoader.exists(enemy):
		var foe: Node3D = _put(enemy, Vector3(31.0, 0.3, 2.0))
		if ResourceLoader.exists(M3 + "dock_gangway.glb"):       # its tip lies on the step of the boarding door
			var step: Vector3 = (foe.find_child("gangway", true, false) as Node3D).global_position
			var gw: Node3D = _put(M3 + "dock_gangway.glb", Vector3(step.x - 9.85, 0, step.z))
			gw.rotation.y = deg_to_rad(90.0)
			(gw.find_child("bridge", true, false) as Node3D).rotation.x = deg_to_rad(-1.85)     # the ship floats 0.3 m above the deck
			(gw.find_child("apron", true, false) as Node3D).rotation.x = deg_to_rad(1.85)
			(gw.find_child("jack", true, false) as Node3D).position.y += 0.20
	if ResourceLoader.exists(M3 + "dock_crane.glb"):
		var crane: Node3D = _put(M3 + "dock_crane.glb", Vector3(13.0, 0, 4.0))
		(crane.find_child("jib", true, false) as Node3D).rotation.y = deg_to_rad(-24.0)
		if ResourceLoader.exists(M3 + "dock_cargo_net.glb"):     # the net hangs on the hook, its origin is the eye
			var net: Node3D = (load(M3 + "dock_cargo_net.glb") as PackedScene).instantiate()
			crane.find_child("hook_seat", true, false).add_child(net)
	if ResourceLoader.exists(M3 + "dock_signal_lamp.glb"):
		_put(M3 + "dock_signal_lamp.glb", Vector3(7.0, 0, 13.0))
	if ResourceLoader.exists(M3 + "dock_mooring_post.glb"):
		for p: Vector3 in [Vector3(9.0, 0, -3.0), Vector3(3.5, 0, -4.0), Vector3(15.0, 0, 10.0)]:
			_put(M3 + "dock_mooring_post.glb", p)
	if ResourceLoader.exists(M3 + "dock_chain_coil.glb"):
		_put(M3 + "dock_chain_coil.glb", Vector3(4.2, 0, 11.0))
	if ResourceLoader.exists(M3 + "dock_crate_stack.glb"):
		for row in [[Vector3(5.6, 0, 4.4), 12.0], [Vector3(8.9, 0, 5.4), -74.0]]:
			var c: Node3D = _put(M3 + "dock_crate_stack.glb", row[0])
			c.rotation.y = deg_to_rad(row[1])
	if ResourceLoader.exists(M3 + "dock_ammo_rack.glb"):
		_put(M3 + "dock_ammo_rack.glb", Vector3(10.5, 0, 11.5))
	if ResourceLoader.exists(M3 + "dock_aether_rack.glb"):
		_put(M3 + "dock_aether_rack.glb", Vector3(1.2, 0, 12.3))
	# reused props of the ship kit
	for row in [["prop_barrel", Vector3(3.4, 0, 6.9), 0.0], ["prop_barrel", Vector3(4.2, 0, 7.3), 40.0],
			["prop_crate_large", Vector3(8.6, 0, 9.6), 14.0], ["prop_crate_small", Vector3(10.1, 0, 9.9), -20.0],
			["prop_rope_coil", Vector3(2.2, 0, 10.0), 20.0], ["prop_gas_bottles", Vector3(1.0, 0, 9.0), -30.0]]:
		if ResourceLoader.exists(SHIP + str(row[0]) + ".glb"):
			var n: Node3D = _put(SHIP + str(row[0]) + ".glb", row[1])
			n.rotation.y = deg_to_rad(row[2])


# ---------------------------------------------------------------- engine scaffolding
func _put(file: String, at: Vector3) -> Node3D:
	if not file.ends_with(".glb"):
		file += ".glb"
	var n: Node3D = (load(file) as PackedScene).instantiate()
	stage.add_child(n)
	n.name = file.get_file().get_basename()
	n.position = at
	return n


func _stage() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	var sky := ShaderMaterial.new()
	sky.shader = load("res://assets/shaders/review_sky.gdshader")
	sky.set_shader_parameter("energy", float(opt.get("sky", "1.0")))
	sky.set_shader_parameter("trees", 0.0)        # sky fortress: open sky and a sea of cloud below
	env.sky.sky_material = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = float(opt.get("ambient", "0.62"))
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = float(opt.get("exposure", "0.92"))
	env.ssao_enabled = true
	env.ssao_radius = 1.6
	env.glow_enabled = true
	env.glow_intensity = 0.4
	env.glow_hdr_threshold = 1.25
	env.fog_enabled = true
	env.fog_density = 0.0006
	env.fog_light_color = Color(0.62, 0.62, 0.64)
	env.fog_sky_affect = 0.1
	var we := WorldEnvironment.new()
	we.environment = env
	stage.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-38, float(opt.get("sun", "28")), 0)
	sun.light_color = Color(1.0, 0.9, 0.78)
	sun.light_energy = 1.75
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 110.0
	sun.directional_shadow_max_distance = 110.0
	stage.add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-24, float(opt.get("sun", "28")) + 150.0, 0)
	fill.light_color = Color(0.72, 0.82, 1.0)
	fill.light_energy = 0.45
	fill.shadow_enabled = false
	stage.add_child(fill)
	var probe := ReflectionProbe.new()      # brass and polished marble need the court to mirror
	probe.position = Vector3(0, 6.0, 2.0)
	probe.size = Vector3(64, 24, 64)
	probe.origin_offset = Vector3(0, -4.0, 0)
	probe.box_projection = false
	probe.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
	probe.max_distance = 120.0
	probe.update_mode = ReflectionProbe.UPDATE_ONCE
	stage.add_child(probe)
	var env_mat: ShaderMaterial = load("res://assets/materials/env.tres")
	env_mat.set_shader_parameter("moss_amount", float(opt.get("moss", "0.0")))
	env_mat.set_shader_parameter("dirt_amount", float(opt.get("dust", "0.35")))
	env_mat.set_shader_parameter("streak_strength", float(opt.get("streak", "0.5")))
	env_mat.set_shader_parameter("soot", 0.0)


func _take(cam: Camera3D) -> void:
	var table: Dictionary = DOCK_SHOTS if opt.get("dock", "0") == "1" else SHOTS
	var default := "airship,docktop,crane" if opt.get("dock", "0") == "1" else "eye,wide,above,tower,floor,arcade,balustrade"
	for s in str(opt.get("shots", default)).split(","):
		var bits := s.split(":")
		if bits.size() > 2:
			cam.position = _vec(bits[1])
			cam.look_at(_vec(bits[2]))
		elif table.has(bits[0]):
			cam.position = table[bits[0]][0]
			cam.look_at(table[bits[0]][1])
		else:
			continue
		for i in 16:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var path := "%s/%s_%s.png" % [opt.get("out", "user://"), opt.get("name", "dock" if opt.get("dock", "0") == "1" else "arena"), bits[0]]
		stage.get_texture().get_image().save_png(path)
		print("SHOT %s prims=%d draws=%d" % [path, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])


func _vec(s: String) -> Vector3:
	var v := s.split(";")
	return Vector3(float(v[0]), float(v[1]), float(v[2]))
