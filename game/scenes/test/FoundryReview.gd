extends Node3D
## The foundry hall of Mission 2, put together from its modules (scene written by blender/mission2/layout.py).
## With `outdoor` it lights works_example.tscn instead: gorge, railway bridge, train, crane, furnace.
##
## SCENE=res://scenes/test/FoundryReview.tscn tools/review_surfaces.sh out=/abs/dir [options]
##   shots=name:px;py;pz:tx;ty;tz,...   camera and target in engine axes, default: the list below
##   size=1600x900  gate=0..1 (open)  mechs=0  soot=0..1  rust=0..1  fov=55  exposure=  ambient=
##   gaps=1   bright magenta outside and dark glass, so that every gap between modules shows

const OUTDOOR := "gorge:-58;14;22:4;-3;-20,train:-13;6;24:1;1;4,yard:-30;20;-20:12;9;-62,smelter:-30;5;-50:-30;5;-80"
const SHOTS := "nave:36;5;-3:-30;8;2,aisle:-34;5;14.5:30;7;14,catwalk:24;8;13:-38;7;8,outside:78;16;46:10;12;0,back:-66;30;-74:0;9;-8"

const WORKS := preload("res://assets/models/mission2/materials/works_materials.gd")

@export var outdoor := false

var opt := {}


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=", true, 1)
		opt[kv[0]] = kv[1] if kv.size() > 1 else "1"
	_light()
	_ground()
	if opt.get("mechs", "1") == "1":
		_mechs()
	for n: Node3D in find_children("*_broken", "MeshInstance3D", true, false):   # damaged versions wait inside the same file
		n.visible = false
	var open := float(opt.get("gate", "0.8")) * PI * 0.5
	for n: Node3D in find_children("leaf_l", "", true, false):
		n.rotation.y = open
	for n: Node3D in find_children("leaf_r", "", true, false):
		n.rotation.y = -open
	if not opt.has("out"):
		return
	if not SurfaceLibrary.is_ready:
		await SurfaceLibrary.ready_to_use
	WORKS.apply($Hall)
	if opt.has("gaps"):   # black panes; magenta then shows only through gaps and lost panes
		var black := StandardMaterial3D.new()
		black.albedo_color = Color.BLACK
		black.cull_mode = BaseMaterial3D.CULL_DISABLED
		black.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		for mi: MeshInstance3D in $Hall.find_children("*glass*", "MeshInstance3D", true, false):
			for i in mi.mesh.get_surface_count():
				mi.set_surface_override_material(i, black)
	for train: Node3D in $Hall.find_children("locomotive*", "", true, false):
		drive_locomotive(train, float(opt.get("way", "0")))
	load(WORKS.DIR + "works_brick.tres").set_shader_parameter("soot", float(opt.get("soot", "0.45")))
	for m: String in ["works_iron", "works_rolling"]:
		load(WORKS.DIR + m + ".tres").set_shader_parameter("rust_amount", float(opt.get("rust", "0.38")))
	await _shoot()
	get_tree().quit()


func _process(delta: float) -> void:
	for n: Node3D in find_children("blades", "", true, false):
		n.rotate_object_local(Vector3.BACK, delta * 1.5)


## Motion of wheels and rods for a way in metres; the model faces +Z. Blueprint for the train script of the game.
static func drive_locomotive(loco: Node3D, way: float) -> void:
	const CRANK := 0.33       # crank radius, rail.py: CRK
	const ROD := 2.05         # connecting rod
	const RADIUS := {"axle_1": 0.48, "axle_2": 0.9, "axle_3": 0.9, "axle_4": 0.9, "axle_5": 0.48}
	const PIN := {"l": 20.0, "r": 110.0}   # crank angles as delivered, 0 = front, 90 = up
	for n: String in RADIUS:
		(loco.find_child(n, true, false) as Node3D).rotation.x = way / RADIUS[n]
	var axle: Vector3 = (loco.find_child("axle_3", true, false) as Node3D).position
	for side: String in PIN:
		var turn := deg_to_rad(PIN[side])
		var now := turn - way / 0.9
		var rise := func(a: float) -> float: return asin((0.02 - CRANK * sin(a)) / ROD)
		var at := axle + Vector3(0, CRANK * sin(now), CRANK * cos(now))
		for n: String in ["rod_", "main_"]:
			var rod: Node3D = loco.find_child(n + side, true, false)
			rod.position = Vector3(rod.position.x, at.y, at.z)
			if n == "main_":
				rod.rotation.x = rise.call(turn) - rise.call(now)
		(loco.find_child("cross_" + side, true, false) as Node3D).position.z = at.z + ROD * cos(rise.call(now))


func _light() -> void:
	var gaps := opt.has("gaps")
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR if gaps else Environment.BG_SKY
	env.background_color = Color(1, 0, 1)
	env.sky = Sky.new()
	var sky := ShaderMaterial.new()
	sky.shader = load("res://assets/shaders/review_sky.gdshader")
	env.sky.sky_material = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR if gaps else Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = float(opt.get("ambient", "0.9" if outdoor else "0.8"))
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = float(opt.get("exposure", "1.15"))
	env.ssao_enabled = true
	env.ssao_radius = 2.0
	env.glow_enabled = not gaps
	env.glow_intensity = 0.4
	env.glow_hdr_threshold = 1.2
	if not gaps:
		env.fog_enabled = true
		env.fog_density = 0.0018
		env.fog_light_color = Color(0.56, 0.55, 0.53)
		env.fog_sky_affect = 0.15
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-36, 38, 0)
	sun.light_color = Color(1.0, 0.93, 0.82)
	sun.light_energy = 2.4
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 160.0
	add_child(sun)
	if outdoor:
		return
	var probe := ReflectionProbe.new()            # without it iron mirrors the sky inside the hall
	probe.position = Vector3(0, 12, 0)
	probe.size = Vector3(80, 32, 40)
	probe.interior = true
	probe.ambient_mode = ReflectionProbe.AMBIENT_COLOR
	probe.ambient_color = Color(0.62, 0.60, 0.56)
	probe.ambient_color_energy = 0.42
	probe.max_distance = 120.0
	add_child(probe)
	for x: float in [-34.0, -22.0, -10.0, 2.0]:   # melt in the casting runner
		var l := OmniLight3D.new()
		l.position = Vector3(x, 0.5, -8)
		l.omni_range = 9.0
		l.light_color = Color(1.0, 0.45, 0.15)
		l.light_energy = 3.0
		add_child(l)
	for n: Node3D in find_children("lamp_wall*", "", true, false):   # gas flames
		var l := OmniLight3D.new()
		l.position = Vector3(0, -0.35, 0.85)
		l.omni_range = 7.0
		l.light_color = Color(1.0, 0.72, 0.42)
		l.light_energy = 0.9
		n.add_child(l)


## Ground around the halls; inside them the floor modules lie.
func _ground() -> void:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.17, 0.155, 0.14)
	mat.roughness = 0.95
	var holes := [[-200, 200, 20.3, 200], [-200, -40.3, -40.3, 20.3], [40.3, 200, -40.3, 20.3], [-200, 200, -200, -40.3],
			[-40.3, -20.3, -40.3, -20.3], [20.3, 40.3, -40.3, -20.3]]
	if outdoor:   # two banks and the bottom of the gorge; x0, x1, z0, z1, top
		holes = [[-250, 250, 38.5, 250, 0], [-250, 250, -250, -38.5, 0], [-250, 250, -40, 40, -17.6]]
	for r: Array in holes:
		var mi := MeshInstance3D.new()
		var box := BoxMesh.new()
		var deep := 18.0 if r.size() > 4 and r[4] == 0 else 1.5
		box.size = Vector3(r[1] - r[0], deep, r[3] - r[2])
		mi.mesh = box
		mi.material_override = mat
		mi.position = Vector3((r[0] + r[1]) * 0.5, (r[4] if r.size() > 4 else 0.0) - deep * 0.5 - 0.01, (r[2] + r[3]) * 0.5)
		add_child(mi)


## The three player mechs as scale: 5, 7 and 9 m.
func _mechs() -> void:
	var tool: Node3D = load("res://scenes/test/ModelReview.gd").new()
	tool.material = load("res://assets/materials/mech_part.tres")
	var who := [["klinge", Vector3(8, 0, 4), 60.0], ["bastion", Vector3(12, 0, 9), 70.0], ["falke", Vector3(-12, 0, 2), 80.0]]
	if outdoor:
		who = [["klinge", Vector3(0, 1.77, -1), 180.0], ["bastion", Vector3(-20, 0, -64), 20.0], ["falke", Vector3(-9, 0, -42), -30.0]]
	for row: Array in who:
		if not ResourceLoader.exists("res://assets/parts/%s/%s_skeleton.glb" % [row[0], row[0]]):
			continue
		var m: Node3D = tool.build_mech(row[0], "default")
		add_child(m)
		m.position = row[1]
		m.rotation_degrees.y = row[2]
	tool.free()


func _shoot() -> void:
	var size: PackedStringArray = str(opt.get("size", "1600x900")).split("x")
	var stage := SubViewport.new()
	stage.size = Vector2i(int(size[0]), int(size[1]))
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	stage.msaa_3d = Viewport.MSAA_4X
	add_child(stage)
	stage.world_3d = get_world_3d()
	var cam := Camera3D.new()
	cam.fov = float(opt.get("fov", "55"))
	cam.far = 1000.0
	stage.add_child(cam)
	cam.make_current()
	for row in str(opt.get("shots", OUTDOOR if outdoor else SHOTS)).split(","):
		var p := row.split(":")
		cam.position = _vec(p[1])
		cam.look_at(_vec(p[2]))
		for i in 14:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var path := "%s/%s.png" % [opt["out"], p[0]]
		stage.get_texture().get_image().save_png(path)
		print("SHOT %s prims=%d draws=%d" % [path, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])


func _vec(s: String) -> Vector3:
	var v := s.split(";")
	return Vector3(float(v[0]), float(v[1]), float(v[2]))
