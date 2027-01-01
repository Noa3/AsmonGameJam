extends Node3D
## Places the environment kit in a small river valley and saves pictures (a review tool, not a level).
##
## SCENE=res://scenes/test/ValleyReview.tscn tools/review_surfaces.sh out=/abs/dir [views=mech,castle,...]
## Options: soot=0..1 moss=0..1 wet=0..1 size=1600x900
## hulks=1 (or lod1) adds the wrecks of ENM-HULK with living mechs for scale, views=hulks,hulk_klinge,hulk_falke,hulk_bastion
## captain=14 puts the Hammer Captain with Klinge and two soldiers that many metres in front of view mobs_near
## mobs=40 adds that many mixed iron soldiers 15 to 60 m in front of the camera of view mobs; mobs_lod=metres (default 30)
##          is the distance where the _lod1 mesh takes over, mobs_dir= takes them from another folder. bench=mobs measures them.
## cannon=12 puts the siege cannon with four soldiers that many metres in front of view mobs_near
## guests=steam_lancer:5,wasp_drone:6 adds other enemies to the same ground (drones fly), with the same mobs_lod

const ENV := "res://assets/models/env/%s.glb"
## name: [camera position, target, field of view]. 5 m mech: the camera floats at 6 m behind it.
const VIEWS := {
	"mech": [Vector3(6, 6.5, 62), Vector3(-6, 7.5, -20), 60.0],
	"castle": [Vector3(30, 9, 30), Vector3(20, 22, -80), 50.0],
	"meadow": [Vector3(13, 2.0, 42), Vector3(4, 1.4, 20), 55.0],
	"forest": [Vector3(38, 5.0, 46), Vector3(54, 7, 6), 60.0],
	"cliffs": [Vector3(-4, 7, 22), Vector3(-40, 10, -14), 60.0],
	"ruins": [Vector3(20, 5, 20), Vector3(26, 3.5, -4), 60.0],
	"air": [Vector3(20, 70, 110), Vector3(4, 4, -30), 55.0],
	# with hulks=1: the three wrecks of ENM-HULK beside living mechs
	"hulks": [Vector3(17.5, 7.5, 30), Vector3(18.5, 1.6, 2), 74.0],
	"hulk_klinge": [Vector3(22.8, 3.4, 17.5), Vector3(26.3, 1.9, 9), 48.0],
	"hulk_falke": [Vector3(14.0, 4.6, 24.5), Vector3(12.8, 1.2, 13), 55.0],
	"hulk_bastion": [Vector3(11.5, 4.6, 9.5), Vector3(14.2, 2.9, -3.0), 62.0],
	# with mobs=40: the crowd of ENM-MOB, seen from the height of a player mech
	"mobs": [Vector3(6, 6.0, 62), Vector3(7, 0.6, 26), 62.0],
	"mobs_near": [Vector3(11.5, 3.4, 56), Vector3(15.5, 0.9, 40), 46.0],
}
const WATER := -1.1

var opt := {}
var stage: SubViewport
var rng := RandomNumberGenerator.new()
var noise := FastNoiseLite.new()


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=", true, 1)
		opt[kv[0]] = kv[1] if kv.size() > 1 else "1"
	stage = SubViewport.new()
	var size: PackedStringArray = str(opt.get("size", "1600x900")).split("x")
	stage.size = Vector2i(int(size[0]), int(size[1]))
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	stage.own_world_3d = true
	stage.msaa_3d = Viewport.MSAA_4X
	add_child(stage)
	if not SurfaceLibrary.is_ready:
		await SurfaceLibrary.ready_to_use
	var env: ShaderMaterial = load("res://assets/materials/env.tres")
	env.set_shader_parameter("soot", float(opt.get("soot", "0")))
	env.set_shader_parameter("moss_amount", float(opt.get("moss", "0.5")))
	env.set_shader_parameter("wetness", float(opt.get("wet", "0")))
	env.set_shader_parameter("water_line", WATER)
	(load("res://assets/materials/foliage.tres") as ShaderMaterial).set_shader_parameter("soot", float(opt.get("soot", "0")))
	rng.seed = 7
	noise.seed = 3
	noise.frequency = 0.02
	_light()
	_ground(env)
	_fill()
	if opt.has("hulks"):
		_hulks("_lod1" if opt["hulks"] == "lod1" else "")
	if opt.has("mobs"):
		_mobs(int(opt["mobs"]))
	if opt.has("guests"):
		_guests(str(opt["guests"]))
	if opt.has("captain"):
		_captain(float(opt["captain"]))
	if opt.has("cannon"):
		_cannon(float(opt["cannon"]))
	# props: draw distance by size, shadows only where they can be seen (see ViewBudget.gd)
	ViewBudget.apply(stage, {
		"castle": [700.0, true], "windmill": [380.0, true], "cliff_": [700.0, true],
		"scree_": [130.0, false], "boulder_": [150.0, true],
		"tower_stump": [280.0, true], "stairs": [200.0, true], "roof_part": [150.0, false],
		"rubble_": [150.0, false], "column": [200.0, true], "gate": [240.0, true],
		"wall_": [240.0, true], "corner": [240.0, true], "window_": [240.0, true],
		"arcade": [240.0, true], "buttress": [240.0, true],
	})
	var cam := Camera3D.new()
	stage.add_child(cam)
	cam.far = 1500.0
	cam.make_current()
	if opt.has("bench"):
		await _bench(cam, str(opt["bench"]))
		get_tree().quit()
		return
	for v: String in str(opt.get("views", "mech,castle,cliffs,ruins,meadow,forest")).split(","):
		cam.fov = VIEWS[v][2] * 0.72
		cam.position = VIEWS[v][0]
		cam.look_at(VIEWS[v][1])
		for i in 14:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var path := "%s/%s%s.png" % [opt["out"], opt.get("name", "valley_"), v]
		stage.get_texture().get_image().save_png(path)
		print("SHOT %s prims=%d draws=%d" % [path, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
	get_tree().quit()


## Average GPU and CPU render time of the valley view over `frames` frames (default 240), measured by the engine's
## viewport timers (not the vsync rate). usage: tools/review_surfaces.sh out=/abs/dir bench=mech frames=240 size=1920x1080
func _bench(cam: Camera3D, v: String) -> void:
	cam.fov = VIEWS[v][2] * 0.72
	cam.position = VIEWS[v][0]
	cam.look_at(VIEWS[v][1])
	for i in 40:
		await get_tree().process_frame
	var n := int(opt.get("frames", "240"))
	if opt.get("vsync", "0") == "0":       # frame time without the monitor refresh cap, for the FPS figure
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps = 0
	var rid := stage.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid, true)
	var gpu := 0.0
	var cpu := 0.0
	var wall := 0.0
	var t0 := Time.get_ticks_usec()
	for i in n:
		await get_tree().process_frame
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(rid)
		cpu += RenderingServer.viewport_get_measured_render_time_cpu(rid)
	wall = float(Time.get_ticks_usec() - t0) / 1000.0 / n
	await RenderingServer.frame_post_draw
	print("BENCH view=%s frames=%d gpu_ms=%.2f cpu_ms=%.2f wall_ms=%.2f prims=%d draws=%d" % [v, n, gpu / n, cpu / n, wall,
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])


func _river_x(z: float) -> float:
	return -14.0 + 7.0 * sin(z * 0.035 + 0.6) + z * 0.10


func height(x: float, z: float) -> float:
	var d := absf(x - _river_x(z))
	var h := lerpf(-3.0, 0.0, smoothstep(7.0, 13.0, d))
	h += noise.get_noise_2d(x, z) * 1.1 * smoothstep(9.0, 22.0, d)
	h += 11.0 * smoothstep(-22.0, -48.0, x - 0.3 * (_river_x(z) + 14.0)) * smoothstep(9.0, 20.0, d)   # slope behind the cliffs
	var hill := Vector2(x - 24.0, (z + 92.0) * 0.9).length()
	h += 17.0 * smoothstep(74.0, 30.0, hill)
	h += 24.0 * smoothstep(70.0, 190.0, absf(x - 8.0)) + 26.0 * smoothstep(-130.0, -260.0, z) + noise.get_noise_2d(x * 0.4 + 90.0, z * 0.4) * 22.0 * smoothstep(90.0, 200.0, Vector2(x, z).length())
	return h


func _light() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	var sky := ProceduralSkyMaterial.new()
	sky.sky_top_color = Color(0.36, 0.45, 0.56)
	sky.sky_horizon_color = Color(0.66, 0.71, 0.76)
	sky.ground_bottom_color = Color(0.16, 0.17, 0.14)
	sky.ground_horizon_color = Color(0.62, 0.66, 0.69)
	sky.sun_angle_max = 12.0
	env.sky.sky_material = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.9
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = float(opt.get("exposure", "1.25"))
	env.ssao_enabled = true
	env.fog_enabled = true
	env.fog_light_color = Color(0.60, 0.67, 0.74)
	env.fog_density = 0.0011
	env.fog_sky_affect = 0.2
	var we := WorldEnvironment.new()
	we.environment = env
	stage.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-38, float(opt.get("sun", "-52")), 0)
	sun.light_energy = float(opt.get("light", "2.6"))
	sun.light_color = Color(1.0, 0.955, 0.89)
	sun.light_angular_distance = 1.2
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 190.0
	sun.directional_shadow_split_1 = 0.08
	sun.directional_shadow_split_2 = 0.22
	sun.directional_shadow_split_3 = 0.5
	stage.add_child(sun)


func _ground(env: ShaderMaterial) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 200
	var s := 3.0
	var id_turf := Color(1.0, 0.0, 10.0 / 255.0, 0.5)
	var id_soil := Color(1.0, 0.0, 11.0 / 255.0, 0.5)
	for iz in n:
		for ix in n:
			var x := (ix - n / 2) * s
			var z := (iz - n * 0.72) * s
			var q := [Vector3(x, 0, z), Vector3(x + s, 0, z), Vector3(x + s, 0, z + s), Vector3(x, 0, z + s)]
			for p in 4:
				q[p].y = height(q[p].x, q[p].z)
			var bank := absf(x + 1.5 - _river_x(z)) < 11.5
			for k: int in [0, 1, 2, 0, 2, 3]:
				st.set_color(id_soil if bank else id_turf)
				st.set_uv(Vector2(q[k].x, q[k].z))
				st.set_smooth_group(0)
				st.add_vertex(q[k])
	st.generate_normals()
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	var m: ShaderMaterial = env.duplicate()
	SurfaceLibrary.apply_env_to(m)
	m.set_shader_parameter("foot_height", 0.0)
	mi.material_override = m
	stage.add_child(mi)
	var water := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(90, 620)
	water.mesh = pm
	water.position = Vector3(-14, WATER, -120)
	var wm := StandardMaterial3D.new()
	wm.albedo_color = Color(0.055, 0.095, 0.10)
	wm.roughness = 0.12
	wm.normal_enabled = true
	var nt := NoiseTexture2D.new()
	nt.as_normal_map = true
	nt.seamless = true
	nt.bump_strength = 3.0
	nt.noise = FastNoiseLite.new()
	wm.normal_texture = nt
	wm.normal_scale = 0.5
	wm.uv1_scale = Vector3(10, 60, 1)
	water.material_override = wm
	stage.add_child(water)


func _put(n: String, x: float, z: float, yaw := 0.0, y := INF, scale_by := 1.0) -> void:
	var f := ENV % n
	if not ResourceLoader.exists(f):
		return
	var o: Node3D = (load(f) as PackedScene).instantiate()
	stage.add_child(o)
	o.position = Vector3(x, height(x, z) if y == INF else y, z)
	o.rotation_degrees.y = yaw
	o.scale = Vector3.ONE * scale_by


## Wrecks in the small ruin, Bastion against the wall, each with a living mech of its class beside it.
func _hulks(lod: String) -> void:
	var builder: Node3D = load("res://scenes/test/ModelReview.gd").new()
	builder.opt = {}
	builder.material = load("res://assets/materials/mech_part.tres")
	for row in [["klinge", 25, 9, 12, 29.0, 8.0], ["falke", 13, 14, -10, 6.5, 10.0], ["bastion", 15.5, -3.2, -6, 8.5, -1.0]]:
		var o: Node3D = (load("res://assets/models/enemies/hulk_%s%s.glb" % [row[0], lod]) as PackedScene).instantiate()
		stage.add_child(o)
		o.position = Vector3(row[1], height(row[1], row[2]), row[2])
		o.rotation_degrees.y = row[3]
		var alive: Node3D = builder.build_mech(row[0], "default")
		stage.add_child(alive)
		alive.position = Vector3(row[4], height(row[4], row[5]), row[5])
	builder.free()


## A crowd of iron soldiers in front of view "mobs", standing as the game shows them: spears, shield bearers and one
## commander in 20. The far version hangs on the same skeleton and takes over at mobs_lod metres.
func _mobs(count: int) -> void:
	var eye: Vector3 = VIEWS["mobs"][0]
	var dir: String = opt.get("mobs_dir", "res://assets/models/enemies/")
	var r := RandomNumberGenerator.new()
	r.seed = 11
	var used: Array[Vector2] = []
	var tries := 0
	while used.size() < count and tries < 9000:
		tries += 1
		var d := lerpf(15.0, 60.0, pow(r.randf(), 0.85))
		var p := Vector2(eye.x + d * r.randf_range(-0.30, 0.52), eye.z - d)
		if _bank(p.x, p.y) < 13.0 or used.any(func(q: Vector2) -> bool: return q.distance_to(p) < 1.9):
			continue
		var i := used.size()
		used.append(p)
		var kind := "commander" if i % 20 == 6 else ("shield" if i % 5 == 1 else ("spear" if i % 3 == 0 else "soldier"))
		var o: Node3D = (load("%smob_%s.glb" % [dir, kind]) as PackedScene).instantiate()
		stage.add_child(o)
		o.add_to_group(&"crowd")
		o.position = Vector3(p.x, height(p.x, p.y), p.y)
		o.rotation.y = atan2(eye.x - p.x, eye.z - p.y) + r.randf_range(-0.5, 0.5)
		_far_version(o, "%smob_%s_lod1.glb" % [dir, kind], float(opt.get("mobs_lod", "30")))
		var look := r.randf()
		for mi: MeshInstance3D in o.find_children("*", "MeshInstance3D", true, false):
			mi.set_instance_shader_parameter("variant", look)


## Hammer Captain `metres` in front of view "mobs_near" with Klinge (5 m) and two soldiers for scale.
func _captain(metres: float) -> void:
	var eye: Vector3 = VIEWS["mobs_near"][0]
	var ahead: Vector3 = ((VIEWS["mobs_near"][1] - eye) * Vector3(1, 0, 1)).normalized()
	var right := ahead.cross(Vector3.UP)
	var builder: Node3D = load("res://scenes/test/ModelReview.gd").new()
	builder.opt = {}
	builder.material = load("res://assets/materials/mech_part.tres")
	var dir := "res://assets/models/enemies/"
	var captain: Node3D = (load(dir + "hammer_captain.glb") as PackedScene).instantiate()
	var grip := BoneAttachment3D.new()
	(captain.find_children("*", "Skeleton3D", true, false)[0] as Node).add_child(grip)
	grip.bone_name = "socket_weapon_R"
	grip.add_child((load(dir + "hammer_captain_hammer.glb") as PackedScene).instantiate())
	for mi: Node in captain.find_children("*_broken*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).visible = false
	for row in [[captain, 0.0, 0.0, 12.0], [builder.build_mech("klinge", "default"), 4.2, 0.8, -14.0],
			[(load(dir + "mob_soldier.glb") as PackedScene).instantiate(), -3.0, -0.6, 10.0], [(load(dir + "mob_spear.glb") as PackedScene).instantiate(), -4.3, 1.2, 20.0]]:
		var o: Node3D = row[0]
		stage.add_child(o)
		var p: Vector3 = eye + ahead * (metres + row[2]) + right * row[1]
		o.position = Vector3(p.x, height(p.x, p.z), p.z)
		o.rotation.y = atan2(-ahead.x, -ahead.z) + deg_to_rad(row[3])
	builder.free()


## Siege cannon `metres` in front of view "mobs_near" with four soldiers as its crew and guard.
func _cannon(metres: float) -> void:
	var eye: Vector3 = VIEWS["mobs_near"][0]
	var ahead: Vector3 = ((VIEWS["mobs_near"][1] - eye) * Vector3(1, 0, 1)).normalized()
	var right := ahead.cross(Vector3.UP)
	for row in [["siege_cannon", 0.0, 0.0, 34.0], ["mob_soldier", -2.6, -1.6, 12.0], ["mob_spear", 3.1, -0.9, -16.0], ["mob_shield", -3.9, 0.9, 20.0], ["mob_commander", 2.5, 2.3, -6.0]]:
		var o: Node3D = (load("res://assets/models/enemies/%s.glb" % row[0]) as PackedScene).instantiate()
		for mi: Node in o.find_children("*_broken", "MeshInstance3D", true, false):
			(mi as MeshInstance3D).visible = false
		stage.add_child(o)
		var p: Vector3 = eye + ahead * (metres + row[2]) + right * row[1]
		o.position = Vector3(p.x, height(p.x, p.z), p.z)
		o.rotation.y = atan2(-ahead.x, -ahead.z) + deg_to_rad(row[3])


## guests=file:count,...: other enemies among the crowd, 14 to 42 m in front of the camera; files with "drone" hover.
func _guests(spec: String) -> void:
	var eye: Vector3 = VIEWS["mobs"][0]
	var r := RandomNumberGenerator.new()
	r.seed = 5
	for row in spec.split(",", false):
		var file := "res://assets/models/enemies/%s.glb" % row.get_slice(":", 0)
		var flies := "drone" in file
		var left := int(row.get_slice(":", 1))
		for tries in 6000:
			if left == 0:
				break
			var d := lerpf(14.0, 42.0, r.randf())
			var p := Vector3(eye.x + d * r.randf_range(-0.26, 0.46), 0.0, eye.z - d)
			p.y = height(p.x, p.z) + (r.randf_range(2.2, 7.5) if flies else 0.0)
			if _bank(p.x, p.z) < 13.0 or get_tree().get_nodes_in_group(&"crowd").any(func(n: Node3D) -> bool: return n.position.distance_to(p) < 2.7):
				continue
			left -= 1
			var o: Node3D = (load(file) as PackedScene).instantiate()
			stage.add_child(o)
			o.add_to_group(&"crowd")
			o.position = p
			o.rotation.y = atan2(eye.x - p.x, eye.z - p.z) + r.randf_range(-0.6, 0.6)
			var near: Array[Node] = o.find_children("*", "MeshInstance3D", true, false)
			for mi: MeshInstance3D in near:
				mi.visible = not String(mi.name).trim_suffix("_part").ends_with("_broken")
			_far_version(o, file.replace(".glb", "_lod1.glb"), float(opt.get("mobs_lod", "30")))
			for mi: MeshInstance3D in near:
				mi.visibility_range_end = float(opt.get("mobs_lod", "30"))


## Hangs the mesh of the _lod1 file on the skeleton of the near figure: same bones, same bind pose, one pose for both.
func _far_version(figure: Node3D, file: String, metres: float) -> void:
	var near: MeshInstance3D = figure.find_children("*", "MeshInstance3D", true, false)[0]
	var source: Node = (load(file) as PackedScene).instantiate()
	var far: MeshInstance3D = source.find_children("*", "MeshInstance3D", true, false)[0]
	far.owner = null
	far.get_parent().remove_child(far)
	near.get_parent().add_child(far)
	far.skeleton = near.skeleton
	source.free()
	near.visibility_range_end = metres
	far.visibility_range_begin = metres


func _mesh(n: String) -> Mesh:
	var o: Node = (load(ENV % n) as PackedScene).instantiate()
	var m: Mesh = (o.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
	o.free()
	return m


## Scatters one mesh with a MultiMesh: where(x, z) returns the chance 0..1. `far` ends the draw distance
## of the whole scatter (small plants and stones never need 200 m), `shadow` switches its sun shadow.
func _scatter(n: String, count: int, area: Rect2, size: Vector2, where: Callable, sink := 0.03, shadow := true, far := 400.0) -> void:
	if not ResourceLoader.exists(ENV % n):
		return
	var list: Array[Transform3D] = []
	for i in count:
		var x := rng.randf_range(area.position.x, area.end.x)
		var z := rng.randf_range(area.position.y, area.end.y)
		var chance: float = where.call(x, z)
		var s := rng.randf_range(size.x, size.y)
		var yaw := rng.randf() * TAU
		if rng.randf() < chance:
			list.append(Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3.ONE * s), Vector3(x, height(x, z) - sink, z)))
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = _mesh(n)
	mm.instance_count = list.size()
	for i in list.size():
		mm.set_instance_transform(i, list[i])
	var mi := MultiMeshInstance3D.new()
	mi.name = n
	mi.multimesh = mm
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visibility_range_end = far
	mi.visibility_range_end_margin = 4.0
	mi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
	mi.custom_aabb = AABB(Vector3(area.position.x, -6.0, area.position.y), Vector3(area.size.x, 40.0, area.size.y))
	stage.add_child(mi)


func _bank(x: float, z: float) -> float:
	return absf(x - _river_x(z))


func _fill() -> void:
	_put("castle", 24, -92, -14, 16.5)
	for c in [["cliff_a", -33, 4, 72, 0.0], ["cliff_d", -30, 27, 82, -0.3], ["cliff_b", -37, -22, 62, 0.0], ["cliff_c", -38, -40, 70, 0.0],
			["cliff_e", -31, 44, 100, 0.0], ["cliff_f", 40, -26, -40, 0.5], ["cliff_c", 60, -40, -30, 1.0]]:
		_put(c[0], c[1], c[2], c[3], c[4])
	_put("windmill", 50, -10, -30)
	# a small ruin at the foot of the hill
	var r := Vector2(20, -6)
	for m in [["gate", 5, 0, 0], ["wall_4_worn", 10, 0, 0], ["wall_4_broken_a", 14, 0, 0], ["wall_4_broken_b", -4, 0, 0], ["wall_4_low", -8, 0, 0],
			["corner_broken", 18, -10, 180], ["window_4_broken", 4, -10, 0], ["wall_2_broken", 8, -10, 0], ["arcade", 12, 7, 20], ["column", 0, 6, 0],
			["column_broken", 4, 7.5, 40], ["column_fallen", 20, 8, 60], ["rubble_l", 16, 2.5, 30], ["rubble_s", -2, 3, 0], ["tower_stump", -12, -2, -30],
			["stairs", 7, -5, 0], ["roof_part", 13, -5, 20], ["buttress", 10.5, 0, 0]]:
		_put(m[0], r.x + m[1], r.y - m[2] * -1.0, m[3])
	for b in [["boulder_a", 2, 34, 20], ["boulder_b", 12, 24, 130], ["boulder_c", 8, 36.5, 250], ["boulder_d", 0, 18, 80], ["boulder_e", 4.6, 32.6, 10],
			["boulder_f", 30, 14, 40], ["boulder_e", -4, 30, 190], ["boulder_d", 44, 20, 200], ["boulder_a", -5, 46, 120]]:
		_put(b[0], b[1], b[2], b[3], height(b[1], b[2]) - 0.05)
	_put("scree_a", -24, 8, 75)
	_put("scree_b", -27, -12, 65)
	var all := Rect2(-60, -60, 130, 130)
	var bank := func(x: float, z: float) -> float: return 1.0 if _bank(x, z) > 7.0 and _bank(x, z) < 12.5 else 0.0
	for n in ["river_a", "river_b", "river_c", "river_d"]:
		_scatter(n, 1500 if n != "river_d" else 500, all, Vector2(0.5, 1.5), bank, 0.06)
	# trees: three levels of detail by distance (TreeField), solid shadows only near the camera
	var forest := Node3D.new()
	forest.name = "Pines"
	stage.add_child(forest)
	var wood_chance := func(x: float, z: float) -> float:
		if _bank(x, z) < 15.0 or Rect2(4, -22, 46, 34).has_point(Vector2(x, z)) or Vector2(x - 24, z + 92).length() < 42.0:
			return 0.0
		var left := 1.0 if x < -44.0 else 0.0
		return maxf(left, smoothstep(0.0, 0.35, noise.get_noise_2d(x * 1.6 + 40.0, z * 1.6)) * smoothstep(10.0, 40.0, x))
	var wood := func(x: float, z: float) -> float: return wood_chance.call(x, z)
	for row in [["pine_a", 130, 1], ["pine_b", 130, 2], ["pine_c", 130, 3], ["pine_dead", 12, 4]]:
		var tf := TreeField.new()
		tf.name = str(row[0])
		tf.seed = int(row[2])
		tf.count = int(row[1])
		tf.area = all
		tf.chunk_size = 16.0
		tf.near_distance = 32.0
		tf.mid_distance = 90.0
		tf.scale_range = Vector2(0.75, 1.15) if row[0] != "pine_c" else Vector2(0.6, 1.2)
		tf.near_mesh = TreeField.mesh_of(str(row[0]))
		tf.mid_mesh = TreeField.mesh_of(str(row[0]) + "_lod1")
		tf.far_mesh = TreeField.mesh_of(str(row[0]) + "_far")
		tf.height_fn = func(x: float, z: float) -> float: return height(x, z)
		tf.mask_fn = wood
		forest.add_child(tf)
		tf.build()
	var far := func(x: float, z: float) -> float:
		if all.has_point(Vector2(x, z)) or _bank(x, z) < 25.0 or Vector2(x - 24, z + 92).length() < 40.0:
			return 0.0
		return smoothstep(-0.05, 0.3, noise.get_noise_2d(x * 1.3 + 40.0, z * 1.3))
	for n in ["pine_a_far", "pine_b_far", "pine_c_far"]:
		_scatter(n, 2600, Rect2(-240, -380, 480, 420), Vector2(0.75, 1.2), far, 0.1, false, 700.0)
	var meadow := func(x: float, z: float) -> float: return smoothstep(11.5, 15.0, _bank(x, z)) * (1.0 if x > -24.0 else 0.25)
	var near := Rect2(-24, 0, 70, 62)
	# grass: dense near band, sparse cheap band to the middle distance, ground colour far away
	var grass := FoliageField.new()
	grass.name = "Grass"
	grass.area = all
	grass.chunk_size = 14.0
	grass.seed = 3
	grass.scale_range = Vector2(0.7, 1.3)
	grass.bands = [
		FoliageField.band("grass_a", 800.0, 34.0, 9.0),
		FoliageField.band("grass_b", 1000.0, 32.0, 9.0),
		FoliageField.band("grass_c", 150.0, 36.0, 9.0),
		FoliageField.band("grass_lod", 520.0, 85.0, 24.0),
	]
	grass.height_fn = func(x: float, z: float) -> float: return height(x, z)
	# thinner and patchy below the trees and towards the slopes, so that the meadow has no straight edge
	grass.mask_fn = func(x: float, z: float) -> float:
		var open := 1.0 - 0.75 * float(wood_chance.call(x, z))
		var patchy := smoothstep(-0.45, 0.10, noise.get_noise_2d(x * 2.2 + 90.0, z * 2.2))
		var edge := minf(minf(x - all.position.x, all.end.x - x), minf(z - all.position.y, all.end.y - z))
		return float(meadow.call(x, z)) * open * lerpf(0.35, 1.0, patchy) * smoothstep(0.0, 14.0, edge)
	stage.add_child(grass)
	grass.build()
	var patch := func(x: float, z: float) -> float: return meadow.call(x, z) * smoothstep(0.1, 0.4, noise.get_noise_2d(x * 4.0, z * 4.0))
	_scatter("flower_a", 2400, near, Vector2(0.8, 1.2), patch, 0.03, false, 55.0)
	_scatter("flower_b", 1500, near, Vector2(0.8, 1.2), patch, 0.03, false, 55.0)
	_scatter("heather", 260, near, Vector2(0.7, 1.3), patch, 0.03, false, 70.0)
	_scatter("fern", 130, all, Vector2(0.7, 1.2), patch, 0.03, false, 90.0)
	_scatter("bush_a", 90, all, Vector2(0.6, 1.2), patch, 0.03, false, 140.0)
	_scatter("bush_b", 110, all, Vector2(0.6, 1.3), patch, 0.03, false, 140.0)
	_scatter("bush_c", 110, all, Vector2(0.7, 1.3), patch, 0.03, false, 140.0)
	# scale figure: 5 m tall, as high as the Klinge
	var who := MeshInstance3D.new()
	var cap := CapsuleMesh.new()
	cap.radius = 0.9
	cap.height = 5.0
	who.mesh = cap
	who.position = Vector3(8, height(8, 20) + 2.5, 20)
	stage.add_child(who)
