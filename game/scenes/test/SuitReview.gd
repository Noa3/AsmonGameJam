extends Node3D
## The player mechs as worn suits, built and posed by the game's own MechModel: game poses, open suit, Kite inside or climbing in.
##
## SCENE=res://scenes/test/SuitReview.tscn tools/review_surfaces.sh out=/abs/dir cls=klinge states=stand,run,boost views=-30,90
## states: stand run run2 pass land launch glide boost hover light light2 heavy heavy2 shield
## Options: lean=spine (old way, for comparison)  open=0..1  kite=in|step|climb  inner=1  variant=alt1  mix=helm:alt1,torso:alt2
##          hide=slot,slot  wear=0..1  primary=#hex secondary= tertiary=  black=1 (silhouette)  trophies=1  feet=1 (prints the feet)
##          size=700x1000  at=x;y;z  tall=metres in the picture  pitch=  near=metres (camera distance, default far)  lamp=1  name=
## Engine axes of the picture: the mech looks to +Z, as in ModelReview.

const PHASE := {"run": 0.25, "run2": 0.75, "pass": 0.0}
var opt := {}
var stage: SubViewport


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=", true, 1)
		opt[kv[0]] = kv[1] if kv.size() > 1 else "1"
	MechInput.ensure_actions()
	stage = SubViewport.new()
	var size: PackedStringArray = str(opt.get("size", "700x1000")).split("x")
	stage.size = Vector2i(int(size[0]), int(size[1]))
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	stage.own_world_3d = true
	stage.msaa_3d = Viewport.MSAA_4X
	add_child(stage)
	_light()
	if not SurfaceLibrary.is_ready:
		await SurfaceLibrary.ready_to_use
	for cls: String in str(opt.get("cls", "klinge")).split(","):
		await _review(cls)
	get_tree().quit()


func _review(cls: String) -> void:
	var mix := {}
	for row in str(opt.get("mix", "")).split(",", false):
		mix[row.get_slice(":", 0)] = row.get_slice(":", 1)
	var body: MechBody = {"klinge": Klinge, "falke": Falke, "bastion": Bastion}[cls].new()
	body.external_input = true
	body.visible = false
	body.process_mode = Node.PROCESS_MODE_DISABLED
	add_child(body)
	var cam := Camera3D.new()
	stage.add_child(cam)
	cam.make_current()
	for state: String in str(opt.get("states", "stand")).split(","):
		var m := MechModel.new()
		stage.add_child(m)
		m.build(cls, str(opt.get("variant", "default")), mix)
		m.rotation.y = 0.0
		m.set_process(false)
		m.body = body
		m.lean_in_hips = opt.get("lean", "hips") != "spine"
		for c: String in ["primary", "secondary", "tertiary"]:
			if opt.has(c):
				m.material.set_shader_parameter(c + "_color", Color(opt[c]))
		m.material.set_shader_parameter("rarity", 1.0)
		for s: String in m.meshes:
			(m.meshes[s] as MeshInstance3D).set_instance_shader_parameter("part_wear", float(opt.get("wear", "0")))
			if s in str(opt.get("hide", "")).split(","):
				(m.meshes[s] as MeshInstance3D).visible = false
		_pose(m, state)
		if opt.has("feet"):
			_feet(m, cls, state)
		m.suit_worn = opt.get("kite", "") == "in"
		if opt.has("open") and m.has_method("set_suit_open"):
			m.call("set_suit_open", float(opt["open"]))
		if opt.has("inner") and m.get("inner") != null:
			(m.get("inner") as MeshInstance3D).visible = opt["inner"] != "0"
		if opt.get("weapon", "1") == "0":   # weapon=0: hands free, for the boarding pictures
			for at: BoneAttachment3D in m.find_children("*", "BoneAttachment3D", true, false):
				at.visible = false
		if opt.has("kite"):
			_kite(m, str(opt["kite"]))
		if opt.has("black"):
			var ink := StandardMaterial3D.new()
			ink.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			ink.albedo_color = Color.BLACK
			ink.cull_mode = BaseMaterial3D.CULL_DISABLED
			for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
				mi.material_override = ink
		await _shoot(cam, cls, state)
		m.free()
	cam.free()
	body.free()


func _pose(m: MechModel, state: String) -> void:
	var s: int = {"land": MechBody.State.LAND, "launch": MechBody.State.LAUNCH, "glide": MechBody.State.GLIDE, "boost": MechBody.State.BOOST,
			"hover": MechBody.State.HOVER}.get(state, MechBody.State.GROUND)
	var speed := m.body.run_speed if PHASE.has(state) else 22.0 if s == MechBody.State.GLIDE else 0.0
	m.body.state_time = 0.0
	m.set_shield(state == "shield")
	if state.begins_with("light") or state.begins_with("heavy"):
		m.set_attack(2 if state.begins_with("heavy") else 1, 0.55 if state.ends_with("2") else 0.0)
	for i in 6:
		m._phase = float(PHASE.get(state, 0.0)) * TAU - speed / float(MechModel.HEIGHT[m.cls]) * TAU
		m.animate(1.0, s, speed, 0.0)


func _feet(m: MechModel, cls: String, state: String) -> void:
	var sk := m.skeleton
	var out := ""
	for b: String in ["foot.L", "toe.L", "foot.R", "toe.R", "head"]:
		var p := sk.get_bone_global_pose(sk.find_bone(b)).origin
		out += " %s (%.3f %.3f %.3f)" % [b, p.x, p.y, p.z]
	print("SHOT FEET %s %s %s%s" % [cls, state, opt.get("lean", "hips"), out])


func _kite(m: MechModel, how: String) -> void:
	var suit := load("res://src/player/KlingeSuit.gd")
	var k := KiteModel.create()
	stage.add_child(k)
	suit.call("place_kite", k, m, how)


func _light() -> void:
	var env := Environment.new()
	if opt.has("black"):
		env.background_mode = Environment.BG_COLOR
		env.background_color = Color.WHITE
	else:
		env.background_mode = Environment.BG_SKY
		env.sky = Sky.new()
		var sky := ShaderMaterial.new()
		sky.shader = load("res://assets/shaders/review_sky.gdshader")
		env.sky.sky_material = sky
		env.sky.radiance_size = Sky.RADIANCE_SIZE_512
		env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
		env.ambient_light_energy = 0.9
		env.tonemap_mode = Environment.TONE_MAPPER_AGX
		env.ssao_enabled = true
		env.glow_enabled = true
		env.glow_intensity = 0.5
		env.glow_bloom = 0.02
		env.glow_hdr_threshold = 1.1
	var we := WorldEnvironment.new()
	we.environment = env
	stage.add_child(we)
	for l in [[Vector3(-42, float(opt.get("sun", "-38")), 0), 1.9, Color(1.0, 0.94, 0.85)], [Vector3(-28, 150, 0), 0.5, Color(0.93, 0.95, 1.0)]]:
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = l[0]
		sun.light_energy = l[1]
		sun.light_color = l[2]
		sun.shadow_enabled = true
		sun.directional_shadow_max_distance = 60.0
		stage.add_child(sun)
	if opt.has("black"):
		return
	var floor_mi := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(400, 400)
	floor_mi.mesh = pm
	var fm := StandardMaterial3D.new()
	fm.albedo_color = Color(0.20, 0.21, 0.19)
	fm.roughness = 0.9
	floor_mi.material_override = fm
	stage.add_child(floor_mi)


func _shoot(cam: Camera3D, cls: String, state: String) -> void:
	var h: float = MechModel.HEIGHT[cls]
	var tall := float(opt.get("tall", str(h * 1.12)))
	var at := Vector3(0, h * 0.5, 0)
	if opt.has("at"):
		var v: PackedStringArray = str(opt["at"]).split(";")
		at = Vector3(float(v[0]), float(v[1]), float(v[2]))
	for view in str(opt.get("views", "-30")).split(","):
		var yaw := deg_to_rad(float(view))
		var pitch := deg_to_rad(float(opt.get("pitch", "4")))
		var dist := float(opt.get("near", "0"))
		if dist > 0.0:
			cam.projection = Camera3D.PROJECTION_PERSPECTIVE
			cam.fov = rad_to_deg(2.0 * atan(tall * 0.5 / dist))
			cam.near = 0.05
		elif opt.has("black"):
			cam.projection = Camera3D.PROJECTION_ORTHOGONAL
			cam.size = tall
			dist = 30.0
		else:
			cam.fov = 24.0
			dist = tall * 0.5 / tan(deg_to_rad(12.0))
		cam.position = at + Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)) * dist
		cam.look_at(at)
		cam.far = dist * 20.0
		for i in 8:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var path := "%s/%s_%s_%s.png" % [opt.get("out", "user://"), opt.get("name", cls), state, view]
		stage.get_texture().get_image().save_png(path)
		print("SHOT %s" % path)
