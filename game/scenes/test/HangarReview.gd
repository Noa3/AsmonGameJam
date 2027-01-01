extends "res://scenes/test/ModelReview.gd"
## Pictures from inside the hangar: closed interior, gate, three cradles with their mechs, warm lamps.
##
## tools/review_hangar.sh out=/abs/dir shots=wide,gate   (names of SHOTS, or name:x;y;z:tx;ty;tz in metres)
## Options: doors=0..1 (leaves open), ramp=0..1 (ramp down), mechs=klinge,falke,bastion or none, clamps=degrees,
##          bridge=degrees, props=0, station=0, size=1600x900, fov=70, bench=frames (GPU time)
##          room=cargo shows the stern bay with Bastion instead (shots as name:camera:target, ramp=0..1)
##          fit=1 prints where a mech cuts through its stand, leak=1 counts pixels that show the outside (doors closed)
## Placement and lamp positions are the ones the hub scene can copy (LAMPS, CRADLES).

const DIR := "res://assets/models/ship/"
const CRADLES := {"klinge": Vector3(-15.6, 0.3, 12.0), "falke": Vector3(-15.6, 0.3, 0.0), "bastion": Vector3(-15.6, 0.3, -12.0)}
## Hanging lamps of hangar.glb (bulb positions).
const LAMPS: Array[Vector3] = [
	Vector3(-5.6, 10.9, 16), Vector3(-15.6, 10.9, 16), Vector3(-10.6, 10.9, 12), Vector3(-5.6, 10.9, 8), Vector3(-15.6, 10.9, 8),
	Vector3(-10.6, 10.9, 4), Vector3(-5.6, 10.9, 0), Vector3(-15.6, 10.9, 0), Vector3(-10.6, 10.9, -4), Vector3(-5.6, 10.9, -8),
	Vector3(-15.6, 10.9, -8), Vector3(-10.6, 10.9, -12), Vector3(-5.6, 10.9, -16), Vector3(-15.6, 10.9, -16)]
## name, position, yaw in degrees (0 = working side towards +Z)
const PROPS := [
	["workbench", Vector3(-20.1, 0, 5.6), 90], ["shelf", Vector3(-20.25, 0, 8.1), 90], ["tool_cart", Vector3(-17.9, 0, 6.6), 70],
	["blueprint_table", Vector3(-9.2, 0, 6.6), 115], ["stool", Vector3(-8.2, 0, 7.2), 20], ["stool", Vector3(-18.8, 0, 5.2), 0],
	["anvil", Vector3(-10.6, 0, 16.6), 30], ["gears", Vector3(-12.4, 0, 17.6), 10], ["lamp_floor", Vector3(-10.4, 0, 8.4), 60],
	["pipe_rack", Vector3(-17.6, 0, 18.6), 90], ["gas_bottles", Vector3(-11.4, 0, -4.9), 60], ["drum", Vector3(-20.0, 0, -5.3), 90], ["drum", Vector3(-19.9, 0, -4.6), 60],
	["crate_large", Vector3(-10.6, 0, -18.7), 4], ["crate_small", Vector3(-12.2, 0, -18.6), -12], ["crate_small", Vector3(-10.4, 1.2, -18.7), 18],
	["crate_open", Vector3(-9.0, 0, -17.4), 24], ["barrel", Vector3(-13.3, 0, -18.9), 0], ["barrel", Vector3(-14.1, 0, -19.1), 40],
	["rope_coil", Vector3(-9.0, 0, -15.6), 10], ["oil_cans", Vector3(-10.0, 0, 15.9), 0], ["ladder", Vector3(-1.2, 0, 13.4), 0],
	["banner", Vector3(-0.9, 9.9, 15.0), -90], ["banner", Vector3(-0.9, 9.9, -15.0), -90], ["crane", Vector3(-7.4, 0.35, -6.0), 0],
]
const SHOTS := {
	"wide": [Vector3(-2.2, 3.4, 17.5), Vector3(-15.0, 4.6, -4.0)],
	"gate": [Vector3(-18.6, 3.0, 6.5), Vector3(-1.0, 5.0, -1.5)],
	"stands": [Vector3(-1.6, 4.5, 0.0), Vector3(-18.0, 5.2, 0.0)],
	"klinge": [Vector3(-7.4, 2.4, 14.6), Vector3(-15.6, 3.1, 12.0)],
	"falke": [Vector3(-5.4, 3.4, 3.6), Vector3(-15.6, 4.3, 0.0)],
	"bastion": [Vector3(-2.6, 4.2, -7.0), Vector3(-15.6, 5.3, -12.0)],
	"gallery": [Vector3(-19.6, 6.9, 18.9), Vector3(-5.0, 4.0, -6.0)],
	"floor": [Vector3(-3.0, 1.7, 3.0), Vector3(-15.0, 2.5, -6.0)],
	"station": [Vector3(-10.4, 2.6, 15.4), Vector3(-14.3, 2.3, 11.9)],
	"station_side": [Vector3(-13.9, 2.9, 7.4), Vector3(-14.4, 2.5, 12.0)],
}
## Repair station at work in front of Klinge's cradle: the nozzle ends 0.1 m in front of the chest crystal (station=0 leaves it out).
const STATION := [Vector3(-13.4, 0, 11.85), -90.0]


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
	if opt.get("room", "") == "cargo":
		await _cargo()
		return
	var room := _put("hangar", Vector3.ZERO)
	room.name = "hangar"
	var doors := _put("hangar_doors", Vector3.ZERO)
	var leaf := deg_to_rad(180.0 * float(opt.get("doors", "1")))
	doors.find_child("door_fore").rotation.y = leaf
	doors.find_child("door_aft").rotation.y = -leaf
	doors.find_child("ramp").rotation.z = -deg_to_rad(117.5 * float(opt.get("ramp", "1")))
	var mechs := str(opt.get("mechs", "klinge,falke,bastion")).split(",")
	for c: String in CRADLES:
		var stand := _put("cradle_" + c, CRADLES[c])
		stand.rotation.y = PI / 2.0
		if opt.has("clamps"):
			stand.find_child("clamp_l").rotation.y = deg_to_rad(float(opt["clamps"]))
			stand.find_child("clamp_r").rotation.y = -deg_to_rad(float(opt["clamps"]))
		if opt.has("bridge"):
			stand.find_child("bridge").rotation.y = deg_to_rad(float(opt["bridge"]))
		if c in mechs and ResourceLoader.exists("res://assets/parts/%s/%s_skeleton.glb" % [c, c]):
			var m := build_mech(c, "default")
			m.position = CRADLES[c]
			m.rotation.y = PI / 2.0
			stage.add_child(m)
	if opt.has("fit"):
		for i in 5:
			await get_tree().process_frame
		for c: String in CRADLES:
			_fit(c)
		if opt.get("station", "1") != "0":
			var unit := _put("repair_station", STATION[0])
			unit.rotation.y = deg_to_rad(STATION[1])
			for i in 3:
				await get_tree().process_frame
			for other in ["klinge", "cradle_klinge"]:
				_crossings(unit, stage.get_node(other))
			unit.free()
	if opt.get("props", "1") != "0":
		for row in PROPS:
			if ResourceLoader.exists(DIR + "prop_%s.glb" % row[0]):
				_put("prop_" + row[0], row[1]).rotation.y = deg_to_rad(row[2])
		if opt.get("station", "1") != "0":
			_put("repair_station", STATION[0]).rotation.y = deg_to_rad(STATION[1])
	for mi: MeshInstance3D in stage.find_children("*", "MeshInstance3D", true, false):
		if mi.material_override == null:
			mi.set_instance_shader_parameter("part_rarity", 0.0)   # no blue rarity rim on the ship
	var cam := Camera3D.new()
	cam.fov = float(opt.get("fov", "62"))
	cam.near = 0.05
	stage.add_child(cam)
	cam.make_current()
	await _take(cam)
	if opt.has("leak"):
		await _leak(cam)
	get_tree().quit()


func _take(cam: Camera3D) -> void:
	for s in str(opt.get("shots", "wide,gate,stands")).split(","):
		var bits := s.split(":")
		if bits.size() > 2:
			cam.position = _vec(bits[1])
			cam.look_at(_vec(bits[2]))
		else:
			cam.position = SHOTS[s][0]
			cam.look_at(SHOTS[s][1])
		for i in 12:
			await get_tree().process_frame
		if opt.has("bench"):
			await _bench(int(opt["bench"]), bits[0])
		await RenderingServer.frame_post_draw
		var path := "%s/%s_%s.png" % [opt.get("out", "user://"), opt.get("name", "hangar"), bits[0]]
		stage.get_texture().get_image().save_png(path)
		print("SHOT %s prims=%d draws=%d" % [path, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])


func _cargo() -> void:
	for l: Node in stage.find_children("*", "OmniLight3D", true, false) + stage.find_children("*", "ReflectionProbe", true, false):
		l.free()
	var bay := _put("cargo_bay", Vector3.ZERO)
	bay.find_child("ramp").rotation.x = -deg_to_rad(116.0 * float(opt.get("ramp", "1")))
	var m := build_mech("bastion", "default")
	m.position = Vector3(0, 0, 8.0)
	m.rotation.y = PI
	stage.add_child(m)
	for mi: MeshInstance3D in bay.find_children("*", "MeshInstance3D", true, false):
		mi.set_instance_shader_parameter("part_rarity", 0.0)
	for z in [3.0, 7.5, 12.0]:
		for x in [-2.6, 2.6]:
			var l := OmniLight3D.new()
			l.position = Vector3(x, 10.0, z)
			l.light_color = Color(1.0, 0.83, 0.62)
			l.light_energy = 5.0
			l.omni_range = 15.0
			stage.add_child(l)
	var cam := Camera3D.new()
	cam.fov = float(opt.get("fov", "62"))
	stage.add_child(cam)
	cam.make_current()
	await _take(cam)
	get_tree().quit()


## Edges of the mech that cross the stand and the other way round, in the stand's space; also the air at the clamp pads.
func _fit(c: String) -> void:
	var stand: Node3D = stage.get_node("cradle_" + c)
	var inv := stand.global_transform.affine_inverse()
	var a := _triangles(stand, inv)
	var b := _triangles(stage.get_node(c), inv)
	for pair: Array in [[b, a, "mech edges through the stand"], [a, b, "stand edges through the mech"]]:
		var tm := TriangleMesh.new()
		tm.create_from_faces(pair[1])
		var f: PackedVector3Array = pair[0]
		var hits := 0
		var box := AABB()
		for i in range(0, f.size(), 3):
			for k in 3:
				var hit := tm.intersect_segment(f[i + k], f[i + (k + 1) % 3])
				if not hit.is_empty() and hit.position.y > 0.03:
					hits += 1
					box = AABB(hit.position, Vector3.ZERO) if hits == 1 else box.expand(hit.position)
		print("SHOT FIT %s: %d %s%s" % [c, hits, pair[2], "" if hits == 0 else " in %s .. %s" % [box.position, box.end]])
	for n in ["clamp_l", "clamp_r"]:
		var near := INF
		var pad := AABB()
		for v in _triangles(stand.find_child(n), inv):
			if absf(v.z) < 0.5:
				pad = AABB(v, Vector3.ZERO) if pad == AABB() else pad.expand(v)
		for v in b:
			if v.y > pad.position.y and v.y < pad.end.y and v.z > pad.position.z and v.z < pad.end.z:
				near = minf(near, (pad.position.x - v.x) if n == "clamp_l" else (v.x - pad.end.x))
		print("SHOT FIT %s %s: %.3f m air between pad and armour" % [c, n, near])


## Edges of a prop that cross another model and the other way round.
func _crossings(a: Node3D, b: Node3D) -> void:
	var fa := _triangles(a, Transform3D.IDENTITY)
	var fb := _triangles(b, Transform3D.IDENTITY)
	var hits := 0
	var last := Vector3.ZERO
	for pair: Array in [[fa, fb], [fb, fa]]:
		var tm := TriangleMesh.new()
		tm.create_from_faces(pair[1])
		var f: PackedVector3Array = pair[0]
		for i in range(0, f.size(), 3):
			for k in 3:
				var hit := tm.intersect_segment(f[i + k], f[i + (k + 1) % 3])
				if not hit.is_empty():
					hits += 1
					last = hit.position
	var near := INF
	for i in range(0, fa.size(), 3):
		if fa[i].y > 3.2:
			for j in range(0, fb.size(), 3):
				near = minf(near, fa[i].distance_squared_to(fb[j]))
	print("SHOT FIT %s / %s: %d crossings%s, nearest vertices above 3.2 m: %.3f m" % [a.name, b.name, hits, "" if hits == 0 else " near %s" % last, sqrt(near)])


func _triangles(root: Node, inv: Transform3D) -> PackedVector3Array:
	var out := PackedVector3Array()
	var list := root.find_children("*", "MeshInstance3D", true, false)
	if root is MeshInstance3D:
		list.append(root)
	for mi: MeshInstance3D in list:
		var mesh: Mesh = mi.bake_mesh_from_current_skeleton_pose() if mi.skin != null else mi.mesh
		for v in mesh.get_faces():
			out.append(inv * mi.global_transform * v)
	return out


## Control first: with the gate open the count must be large, otherwise the test itself is blind.
func _leak(cam: Camera3D) -> void:
	var env: Environment = (stage.find_children("*", "WorldEnvironment", true, false)[0] as WorldEnvironment).environment
	env.background_color = Color(1, 0, 1)
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.tonemap_exposure = 1.0
	env.glow_enabled = false
	env.ssao_enabled = false
	stage.msaa_3d = Viewport.MSAA_DISABLED
	for l: Light3D in stage.find_children("*", "Light3D", true, false):
		l.visible = false
	cam.fov = 90.0
	(stage.get_node("hangar_doors").find_child("door_fore") as Node3D).rotation.y = PI
	(stage.get_node("hangar_doors").find_child("door_aft") as Node3D).rotation.y = -PI
	(stage.get_node("hangar_doors").find_child("ramp") as Node3D).rotation.z = -deg_to_rad(117.5)
	print("SHOT LEAK control, gate open: %d" % await _count(cam, Vector3(-10, 2, 0), Vector3.RIGHT))
	for n in ["door_fore", "door_aft", "ramp"]:
		(stage.get_node("hangar_doors").find_child(n) as Node3D).rotation = Vector3.ZERO
	var total := 0
	for at in [Vector3(-10, 2, 0), Vector3(-10, 11, 15), Vector3(-10, 11, -15), Vector3(-3, 1, 17), Vector3(-3, 1, -17), Vector3(-18, 7, 5),
			Vector3(-9, 1, 9), Vector3(-9, 1, -9)]:
		for d in [Vector3.RIGHT, Vector3.LEFT, Vector3.FORWARD, Vector3.BACK, Vector3(0.01, 1, 0), Vector3(0.01, -1, 0)]:
			total += await _count(cam, at, d)
	print("SHOT LEAK total, gate closed: %d" % total)


func _count(cam: Camera3D, at: Vector3, d: Vector3) -> int:
	cam.position = at
	cam.look_at(at + d)
	for i in 3:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img := stage.get_texture().get_image()
	var bad := 0
	var where := Vector2i.ZERO
	for y in img.get_height():
		for x in img.get_width():
			var p := img.get_pixel(x, y)
			if p.r > 0.9 and p.b > 0.9 and p.g < 0.1:
				bad += 1
				where = Vector2i(x, y)
	if bad > 0:
		print("SHOT LEAK from %s to %s: %d pixels, e.g. %s" % [at, d, bad, where])
	return bad


func _vec(s: String) -> Vector3:
	var v := s.split(";")
	return Vector3(float(v[0]), float(v[1]), float(v[2]))


func _put(file: String, at: Vector3) -> Node3D:
	var n: Node3D = (load(DIR + file + ".glb") as PackedScene).instantiate()
	stage.add_child(n)
	n.name = file
	n.position = at
	return n


func _stage() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.60, 0.62, 0.64)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.96, 0.91, 0.84)
	env.ambient_light_energy = 0.9
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.1
	env.ssao_enabled = true
	env.glow_enabled = true
	env.glow_intensity = 0.5
	env.glow_bloom = 0.03
	env.glow_hdr_threshold = 1.1
	var we := WorldEnvironment.new()
	we.environment = env
	stage.add_child(we)
	var probe := ReflectionProbe.new()          # gold and brass need something to mirror
	probe.size = Vector3(20.4, 14.4, 40.4)
	probe.position = Vector3(-10.6, 7.0, 0.0)
	probe.origin_offset = Vector3(0, -2.0, 0)
	probe.interior = true
	probe.box_projection = true
	probe.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
	probe.max_distance = 60.0
	stage.add_child(probe)
	for i in LAMPS.size():
		var l := OmniLight3D.new()
		l.position = LAMPS[i] + Vector3(0, -0.35, 0)
		l.light_color = Color(1.0, 0.83, 0.62)
		l.light_energy = 6.5
		l.omni_range = 18.0
		l.omni_attenuation = 1.1
		l.shadow_enabled = i % 2 == 0
		stage.add_child(l)
	var day := DirectionalLight3D.new()          # daylight through the gate
	day.rotation_degrees = Vector3(-28, 74, 0)
	day.light_color = Color(1.0, 0.95, 0.88)
	day.light_energy = 1.6
	day.shadow_enabled = true
	day.directional_shadow_max_distance = 60.0
	stage.add_child(day)
