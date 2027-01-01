extends Node3D
## Review scene of the Mission 3 sky fortress, put together from the M3-FORTRESS and M3-CLOUDS kit
## (scene written by blender/mission3/layout.py). Storm sky with a bright break near the sun, so that brass
## and steel have something to mirror; mechs for scale; cameras for every beat.
##
## SCENE=res://scenes/test/FortressReview.tscn tools/review_surfaces.sh out=/abs/dir [options]
##   views=arrival,deck,bridge,docks,under,courtyard,finale,far   (or shots=name:px;py;pz:tx;ty;tz[:fov],...)
##   size=1920x1080  mechs=0  flash=0..1  strike=1  cell=0|1|2 (where the lightning sits)  clouds=0  sky=flat  dump=1  bank=1 (cloud_wall behind the finale)  gaps=1 (magenta background, no clouds)  rust=0..1
##   arena=1  puts the duel court (ArenaReview.gd) on the finale platform
##   core=open:charge:dying:..  puts the Aether core there (AetherCoreRig.review), broken=claw_1,.. shows stumps
##   bench=view (or a shot as in shots=) frames=200 (measures GPU/CPU frame time of one view with viewport timers)

const VIEWS := {
	"arrival": [Vector3(72, 84, 92), Vector3(0, 6, -150), 55.0],
	"deck": [Vector3(-9, 4.7, 14), Vector3(0, 9.0, -150), 62.0],
	"bridge": [Vector3(30, 10, -198), Vector3(0, 2.5, -252), 55.0],
	"docks": [Vector3(76, 17, -42), Vector3(0, 13, -140), 55.0],
	"under": [Vector3(46, -26, -28), Vector3(0, -9, -96), 62.0],
	"under_low": [Vector3(104, -46, -128), Vector3(-10, -14, -158), 62.0],
	"courtyard": [Vector3(60, 14, -468), Vector3(-8, 8, -560), 58.0],
	"gate": [Vector3(22, 7, -636), Vector3(0, 8, -662), 58.0],
	"finale": [Vector3(102, 27, -722), Vector3(0, 13, -800), 55.0],
	"far": [Vector3(330, 150, 180), Vector3(0, 0, -420), 50.0],
}
const STORM := preload("res://src/systems/StormSky.gd")
const IRON := "res://assets/models/mission3/materials/fortress_iron.tres"
const STONE := "res://assets/models/mission3/materials/fortress_stone.tres"

var opt := {}
var stage: SubViewport
var storm: Node3D
var sun: DirectionalLight3D
var next_strike := 2.0


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=", true, 1)
		opt[kv[0]] = kv[1] if kv.size() > 1 else "1"
	if not SurfaceLibrary.is_ready:
		await SurfaceLibrary.ready_to_use
	storm = STORM.new()
	add_child(storm)
	await storm.prepare()
	print("SHOT storm baked in %.0f ms" % storm.bake_ms)
	if opt.has("dump"):                                  # the generated pictures themselves
		for k: String in ["panorama", "bolts"]:
			var t: Texture2D = storm.sky_material.get_shader_parameter(k)
			t.get_image().save_exr("%s/%s.exr" % [opt["out"], k])
		(storm._shared["sea_tex"] as Texture2D).get_image().save_exr("%s/sea.exr" % opt["out"])
		((storm._shared["noise_tex"] as Texture3D).get_data()[40] as Image).save_png("%s/noise.png" % opt["out"])
	_materials()
	_light()
	_mechs()
	if opt.get("arena", "0") == "1":
		_arena()
	if opt.has("core"):
		_core()
	if opt.has("out"):
		await _shoot()


func _process(delta: float) -> void:
	# lightning every few seconds, unless flash= holds it for a picture
	if storm == null or not storm.is_ready:
		return
	if opt.has("flash"):
		storm.flash = float(opt["flash"])
		storm.flash_pos = STORM.CELLS[int(opt.get("cell", "0"))]
	elif not opt.has("out"):
		next_strike -= delta
		if next_strike < 0.0:
			next_strike = randf_range(4.0, 11.0)
			storm.strike(randf_range(0.5, 1.0), STORM.CELLS[randi() % 3])


func _materials() -> void:
	var iron: ShaderMaterial = load(IRON)
	var stone: ShaderMaterial = load(STONE)
	SurfaceLibrary.apply_to(iron)
	SurfaceLibrary.apply_env_to(stone)
	if opt.has("rust"):
		iron.set_shader_parameter("rust_amount", float(opt["rust"]))
	for k: String in ["puddles", "oil_amount", "wetness", "soot"]:      # everything else: fortress_stone.tres
		if opt.has(k):
			stone.set_shader_parameter(k, float(opt[k]))
	if opt.has("bank"):
		var bank: Node3D = load("res://assets/models/mission3/cloud_wall.glb").instantiate()
		bank.position = Vector3(-500, 110, -1750)
		$Fortress/Clouds.add_child(bank)
	storm.adopt($Fortress/Clouds)
	if opt.get("clouds", "1") != "1":
		$Fortress/Clouds.visible = false
	var root: Node = $Fortress
	for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		for i in mi.mesh.get_surface_count():
			var m: Material = mi.mesh.surface_get_material(i)
			if m == null:
				continue
			var rn := m.resource_name
			if rn == "cloud":
				continue
			elif rn.begins_with("machine") or m.resource_path.ends_with("/machine.tres"):      # the import script already gave it
				mi.set_surface_override_material(i, iron)
			elif rn.begins_with("env") or m.resource_path.ends_with("/env.tres"):
				mi.set_surface_override_material(i, stone)


func _light() -> void:
	var gaps := opt.has("gaps")
	var env := Environment.new()
	storm.use_environment(env)
	if gaps or opt.get("sky", "") == "flat":
		env.background_mode = Environment.BG_COLOR
	env.background_color = Color(1, 0, 1)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR if gaps else Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = float(opt.get("ambient", "0.55"))
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = float(opt.get("exposure", "1.1"))
	env.ssao_enabled = true
	env.ssao_radius = 3.0
	env.ssao_intensity = 1.6
	env.glow_enabled = not gaps
	env.glow_intensity = 0.5
	env.glow_hdr_threshold = 1.1
	if not gaps:
		env.fog_enabled = true
		env.fog_light_color = Color(0.25, 0.29, 0.37)
		env.fog_density = 0.00075
		env.fog_aerial_perspective = 0.30
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	sun = DirectionalLight3D.new()
	# the sun sits low ahead-left of the flight direction, in the same place as the break in the sky
	sun.rotation_degrees = Vector3(-28, 100, 0)
	sun.light_color = Color(1.0, 0.84, 0.68)
	sun.light_energy = 3.1
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 420.0
	sun.directional_shadow_split_1 = 0.06
	sun.directional_shadow_split_2 = 0.18
	sun.directional_shadow_split_3 = 0.45
	add_child(sun)
	if gaps:
		# hide the clouds so that only real geometry is seen
		for n: Node3D in $Fortress/Clouds.get_children():
			n.visible = false
		get_viewport().transparent_bg = false


## The duel court with its fighters on the seat of the finale platform, laid out by ArenaReview.gd itself.
func _arena() -> void:
	var tool: Node3D = load("res://scenes/test/ArenaReview.gd").new()
	var box := SubViewport.new()
	tool.stage = box
	tool.opt = opt
	tool.material = load("res://assets/materials/mech_part.tres")
	tool.machine = load("res://assets/materials/machine.tres")
	add_child(box)
	tool._court()
	var seat := Node3D.new()
	add_child(seat)
	seat.position = Vector3(0, 8.0, -800.0)
	for n: Node in box.get_children():
		n.reparent(seat, false)
	box.queue_free()
	tool.free()


## The last target of the game in its place, a Klinge in front of it for scale.
func _core() -> void:
	var tool: Node3D = load("res://scenes/test/ModelReview.gd").new()
	tool.material = load("res://assets/materials/mech_part.tres")
	var core: Node3D = load("res://assets/models/enemies/aether_core_boss.glb").instantiate()
	var mech: Node3D = tool.build_mech("klinge", "default")
	for row: Array in [[core, Vector3(0, 8.0, -800.0), 0.0], [mech, Vector3(8.5, 8.0, -786.5), 212.0]]:
		add_child(row[0])
		row[0].position = row[1]
		row[0].rotation_degrees.y = row[2]
	var gone := str(opt.get("broken", "")).split(",", false)
	for mi: MeshInstance3D in core.find_children("*", "MeshInstance3D", true, false):
		var part := String(mi.name).trim_suffix("_broken")
		mi.visible = String(mi.name).ends_with("_broken") == (part in gone)
	load("res://src/enemies/AetherCoreRig.gd").review(core, str(opt["core"]))
	tool.free()


func _mechs() -> void:
	if opt.get("mechs", "1") != "1":
		return
	var tool: Node3D = load("res://scenes/test/ModelReview.gd").new()
	tool.material = load("res://assets/materials/mech_part.tres")
	# engine axes: x across, y up, z = -flight distance
	var who := [
		["klinge", Vector3(-11, 0.05, 4.0), 180.0],
		["falke", Vector3(9, 0.0, -72.0), 195.0],
		["bastion", Vector3(12, 0.0, -558.0), 170.0],
		["klinge", Vector3(0.6, 0.0, -250.0), 180.0],
		["bastion", Vector3(0, 6.0, -362.0), 0.0],
		["falke", Vector3(4, 0.0, -288.0), 160.0],
	]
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
	stage = SubViewport.new()
	stage.size = Vector2i(int(size[0]), int(size[1]))
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	stage.msaa_3d = Viewport.MSAA_4X
	add_child(stage)
	stage.world_3d = get_world_3d()
	var cam := Camera3D.new()
	cam.fov = float(opt.get("fov", "55"))
	cam.far = 4000.0
	cam.near = 0.2
	stage.add_child(cam)
	cam.make_current()
	if opt.has("bench"):
		await _bench(cam, str(opt["bench"]))
		get_tree().quit()
		return
	var list := str(opt.get("shots", ""))
	var rows: Array = []
	if list != "":
		rows = list.split(",")
	else:
		rows = str(opt.get("views", "arrival,deck,bridge,docks,under,courtyard,finale,far")).split(",")
	for row in rows:
		var nm: String = row
		if VIEWS.has(row):
			cam.fov = VIEWS[row][2]
			cam.position = VIEWS[row][0]
			cam.look_at(VIEWS[row][1])
		else:
			var p: PackedStringArray = row.split(":")
			cam.position = _vec(p[1])
			cam.look_at(_vec(p[2]))
			if p.size() > 3:
				cam.fov = float(p[3])
			nm = p[0]
		if opt.has("strike"):                                # a real stroke, caught in its third pulse
			storm.strike(1.0, STORM.CELLS[int(opt.get("cell", "0"))])
		for i in 18:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var path := "%s/%s%s.png" % [opt["out"], opt.get("name", "fortress_"), nm]
		stage.get_texture().get_image().save_png(path)
		print("SHOT %s prims=%d draws=%d" % [path, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
	get_tree().quit()


## Average GPU and CPU render time of one view over `frames` frames (default 200) at the size given by size=.
func _bench(cam: Camera3D, v: String) -> void:
	if VIEWS.has(v):
		cam.fov = VIEWS[v][2]
		cam.position = VIEWS[v][0]
		cam.look_at(VIEWS[v][1])
	else:
		var p: PackedStringArray = v.split(":")
		v = p[0]
		cam.position = _vec(p[1])
		cam.look_at(_vec(p[2]))
		if p.size() > 3:
			cam.fov = float(p[3])
	for i in 40:
		await get_tree().process_frame
	var n := int(opt.get("frames", "200"))
	var rid := stage.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid, true)
	var gpu := 0.0
	var cpu := 0.0
	var t := Time.get_ticks_usec()
	for i in n:
		await get_tree().process_frame
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(rid)
		cpu += RenderingServer.viewport_get_measured_render_time_cpu(rid)
	var wall := float(Time.get_ticks_usec() - t) / 1000.0 / n
	await RenderingServer.frame_post_draw
	print("BENCH view=%s size=%s frames=%d gpu_ms=%.2f cpu_ms=%.2f wall_ms=%.2f prims=%d draws=%d" % [v, str(stage.size), n, gpu / n, cpu / n, wall,
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
	get_tree().quit()


func _vec(s: String) -> Vector3:
	var v := s.split(";")
	return Vector3(float(v[0]), float(v[1]), float(v[2]))
