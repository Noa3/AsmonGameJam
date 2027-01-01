extends Node3D
## The cockpit (PRP-COCKPIT) with Kite in the saddle: pose, film cameras, lights and the view through the open hatch.
##
## SCENE=res://scenes/test/CockpitReview.tscn tools/review_surfaces.sh out=/abs/dir views=front,shoulder
## views: names of SHOTS. Options: size=1600x900  kite=0  hide=shell_left,shell_front  hatch=0..1  turns=bone:x;y;z,...
##        face=smile  bench=frames (GPU time)  shot=x;y;z:x;y;z:fov (own camera and target)  name=
## Everything in engine axes: the pilot looks to +Z, her left hand is +X.

const COCKPIT := "res://assets/models/characters/cockpit.glb"

## Riding pose for KitePose.apply(skeleton, PILOT); Kite stands at the origin of the cockpit.
const PILOT_SHIFT := Vector3(0.000, -0.065, -0.030)
const PILOT := {
	"Hips": Vector3(7.0, 0.0, 0.0), "Spine": Vector3(3.0, 0.0, 0.0), "Chest": Vector3(2.0, 0.0, 0.0),
	"Neck": Vector3(-4.0, 0.0, 0.0), "Head": Vector3(-6.0, 0.0, 0.0), "LeftUpperArm": Vector3(-33.6, -11.8, -6.5),
	"LeftLowerArm": Vector3(-28.6, -19.4, -4.1), "LeftHand": Vector3(-17.2, -3.3, -22.7), "LeftThumbProximal": Vector3(-11.2, 17.7, -23.4),
	"LeftThumbDistal": Vector3(1.3, -2.0, -23.9), "LeftIndexProximal": Vector3(1.5, -4.8, -51.8), "LeftIndexIntermediate": Vector3(1.2, -6.1, -65.8),
	"LeftIndexDistal": Vector3(1.5, -3.0, -33.9), "LeftMiddleProximal": Vector3(1.5, -5.1, -55.0), "LeftMiddleIntermediate": Vector3(1.0, -6.5, -69.7),
	"LeftMiddleDistal": Vector3(1.5, -3.2, -35.9), "LeftRingProximal": Vector3(1.4, -5.4, -58.1), "LeftRingIntermediate": Vector3(0.8, -6.8, -73.7),
	"LeftRingDistal": Vector3(1.6, -3.4, -37.9), "LeftLittleProximal": Vector3(1.3, -5.7, -61.2), "LeftLittleIntermediate": Vector3(0.6, -7.2, -77.6),
	"LeftLittleDistal": Vector3(1.6, -3.6, -40.0), "LeftUpperLeg": Vector3(-68.7, 13.5, 3.5), "LeftLowerLeg": Vector3(62.6, 1.8, 1.3),
	"LeftFoot": Vector3(-5.7, -3.1, -3.0), "RightUpperArm": Vector3(-33.6, 11.8, 6.5), "RightLowerArm": Vector3(-28.6, 19.4, 4.1),
	"RightHand": Vector3(-17.2, 3.3, 22.7), "RightThumbProximal": Vector3(-11.2, -17.7, 23.4), "RightThumbDistal": Vector3(1.3, 2.0, 23.9),
	"RightIndexProximal": Vector3(1.5, 4.8, 51.8), "RightIndexIntermediate": Vector3(1.2, 6.1, 65.8), "RightIndexDistal": Vector3(1.5, 3.0, 33.9),
	"RightMiddleProximal": Vector3(1.5, 5.1, 55.0), "RightMiddleIntermediate": Vector3(1.0, 6.5, 69.7), "RightMiddleDistal": Vector3(1.5, 3.2, 35.9),
	"RightRingProximal": Vector3(1.4, 5.4, 58.1), "RightRingIntermediate": Vector3(0.8, 6.8, 73.7), "RightRingDistal": Vector3(1.6, 3.4, 37.9),
	"RightLittleProximal": Vector3(1.3, 5.7, 61.2), "RightLittleIntermediate": Vector3(0.6, 7.2, 77.6), "RightLittleDistal": Vector3(1.6, 3.6, 40.0),
	"RightUpperLeg": Vector3(-68.7, -13.5, -3.5), "RightLowerLeg": Vector3(62.6, -1.8, -1.3), "RightFoot": Vector3(-5.7, 3.1, 3.0),
	"hair_sweep_1": Vector3(-0.0, -18.0, 38.0), "hair_sweep_2": Vector3(-0.0, -6.0, 22.0), "hair_sweep_3": Vector3(-0.0, 0.0, 14.0),
}

## name: camera, target, field of view, hidden parts, open hatch 0..1
const SHOTS := {
	"front": [Vector3(-0.32, 1.46, 1.17), Vector3(0.01, 1.27, 0.10), 55.0, [], 0.0],
	"shoulder": [Vector3(0.50, 1.80, -0.30), Vector3(0.10, 1.14, 0.95), 64.0, [], 0.0],
	"over": [Vector3(3.3, 2.9, 3.5), Vector3(0.0, 1.0, 0.05), 32.0, ["shell_left", "shell_front", "hatch_leaf"], 0.0],
	"over_r": [Vector3(-3.3, 2.5, 3.5), Vector3(0.0, 1.0, 0.05), 32.0, ["shell_right", "shell_front", "hatch_leaf"], 0.0],
	"side": [Vector3(4.6, 1.3, 0.0), Vector3(0.0, 1.05, 0.0), 30.0, ["shell_left"], 0.0],
	"hands": [Vector3(0.10, 1.38, 0.86), Vector3(0.24, 1.00, 0.38), 42.0, [], 0.0],
	"gauges": [Vector3(0.16, 1.34, 0.28), Vector3(0.03, 0.93, 0.86), 50.0, [], 0.0],
	"seat": [Vector3(0.95, 1.35, 0.95), Vector3(0.0, 0.92, 0.0), 40.0, ["shell_left", "shell_front", "hatch_leaf", "console_organ", "controls"], 0.0],
	"feet": [Vector3(0.75, 0.75, 1.05), Vector3(0.10, 0.28, 0.28), 45.0, ["shell_left", "shell_front", "hatch_leaf", "console_organ"], 0.0],
	"left": [Vector3(-0.45, 1.45, 0.30), Vector3(0.90, 1.20, 0.22), 62.0, [], 0.0],
	"right": [Vector3(0.45, 1.45, 0.25), Vector3(-0.90, 1.15, 0.10), 62.0, [], 0.0],
	"back": [Vector3(0.45, 1.75, 1.10), Vector3(0.0, 1.20, -0.80), 62.0, [], 0.0],
	"crystal": [Vector3(0.30, 1.50, 0.30), Vector3(0.0, 1.35, -0.82), 60.0, [], 0.0],
	"grip": [Vector3(0.46, 1.24, 0.80), Vector3(0.295, 1.02, 0.40), 32.0, [], 0.0],
	"saddle": [Vector3(0.75, 1.30, 0.85), Vector3(0.0, 0.98, -0.05), 48.0, ["shell_left", "shell_front", "hatch_leaf", "console_organ", "controls"], 0.0],
	"lamp": [Vector3(0.0, 1.62, 0.40), Vector3(0.30, 1.72, 1.05), 50.0, [], 0.0],
	"peri": [Vector3(-0.02, 1.60, 1.02), Vector3(-0.34, 1.60, 0.40), 55.0, [], 0.0],
	"charges": [Vector3(0.15, 1.45, 0.35), Vector3(0.70, 1.40, 0.95), 50.0, [], 0.0],
	"outside_15": [Vector3(-1.55, 1.75, 7.3), Vector3(0.0, 1.46, 1.40), 16.0, [], 1.0],
	"nose": [Vector3(0.0, 1.50, 0.30), Vector3(0.0, 1.38, 1.40), 75.0, [], 0.0],
	"outside": [Vector3(-3.0, 1.75, 6.6), Vector3(0.0, 1.50, 1.30), 20.0, [], 1.0],
	"outside_wide": [Vector3(-3.0, 1.75, 6.6), Vector3(0.0, 1.50, 1.30), 40.0, [], 1.0],
}

var opt := {}
var stage: SubViewport
var cockpit: Node3D
var kite: KiteModel
var cam := Camera3D.new()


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
	_world()
	if not SurfaceLibrary.is_ready:
		await SurfaceLibrary.ready_to_use
	cockpit = (load(COCKPIT) as PackedScene).instantiate()
	stage.add_child(cockpit)
	var with_kite: bool = opt.get("kite", "1") != "0"
	if with_kite:
		kite = KiteModel.create()
		stage.add_child(kite)
		sit(kite.skeleton)
		if opt.has("face"):
			kite.set_expression(StringName(str(opt["face"])))
	_show("harness_worn", with_kite)
	_show("harness_open", not with_kite)
	_lights()
	stage.add_child(cam)
	cam.near = 0.02
	cam.make_current()
	var sk := _skeleton()
	if opt.has("turns"):
		var t := {}
		for row in str(opt["turns"]).split(","):
			var v := row.get_slice(":", 1).split(";")
			t[row.get_slice(":", 0)] = Vector3(float(v[0]), float(v[1]), float(v[2]))
		KitePose.apply(sk, t)
	var shots := SHOTS.duplicate()
	if opt.has("shot"):
		var p := str(opt["shot"]).split(":")
		shots["shot"] = [_vec(p[0]), _vec(p[1]), float(p[2]), [], float(opt.get("hatch", "0"))]
	for v in str(opt.get("views", "shot" if opt.has("shot") else "front,shoulder")).split(","):
		await _shoot(v, shots[v])
	get_tree().quit()


## Puts a Kite skeleton into the saddle.
static func sit(sk: Skeleton3D) -> void:
	KitePose.reset(sk)
	KitePose.apply(sk, PILOT)
	var hips := sk.find_bone("Hips")
	var turn := sk.get_bone_global_rest(sk.get_bone_parent(hips)).basis
	sk.set_bone_pose_position(hips, sk.get_bone_rest(hips).origin + turn.inverse() * PILOT_SHIFT)


func _vec(s: String) -> Vector3:
	var v := s.split(";")
	return Vector3(float(v[0]), float(v[1]), float(v[2]))


func _skeleton() -> Skeleton3D:
	return cockpit.find_children("*", "Skeleton3D", true, false)[0]


func _show(part: String, on: bool) -> void:
	for mi: MeshInstance3D in cockpit.find_children(part, "MeshInstance3D", true, false):
		mi.visible = on


func _at(bone: String) -> BoneAttachment3D:
	var at := BoneAttachment3D.new()
	_skeleton().add_child(at)
	at.bone_name = bone
	return at


## The lights that belong to the set: warm lamp, cold crystal, daylight from the slit.
func _lights() -> void:
	var rows := [["socket_lamp", Vector3(0, -0.04, 0), Color(1.0, 0.68, 0.38), 2.4, 3.4, true], ["socket_crystal", Vector3(0, 0.0, 0.0), Color(0.35, 0.78, 1.0), 1.4, 2.6, false],
			["hatch", Vector3(0, 0, 0), Color(0.80, 0.88, 1.0), 0.35, 2.2, false]]
	for r in rows:
		var l := OmniLight3D.new()
		l.light_color = r[2]
		l.light_energy = r[3]
		l.omni_range = r[4]
		l.light_specular = 1.0 if r[0] == "socket_lamp" else 0.0
		l.shadow_enabled = r[5]
		l.light_size = 0.03
		if r[0] == "hatch":
			stage.add_child(l)
			l.position = Vector3(0, 1.50, 1.18)
			l.light_specular = 0.0
		else:
			_at(r[0]).add_child(l)
			l.position = r[1]
	var probe := ReflectionProbe.new()
	probe.size = Vector3(2.4, 2.5, 3.0)
	probe.position = Vector3(0, 1.1, 0.15)
	probe.origin_offset = Vector3(0, 0.3, 0.45)
	probe.interior = true
	probe.ambient_mode = ReflectionProbe.AMBIENT_COLOR
	probe.ambient_color = Color(0.55, 0.60, 0.70)
	probe.ambient_color_energy = 0.15
	probe.update_mode = ReflectionProbe.UPDATE_ONCE
	stage.add_child(probe)


func _world() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	var sky := ShaderMaterial.new()
	sky.shader = load("res://assets/shaders/review_sky.gdshader")
	env.sky.sky_material = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.40
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.ssao_enabled = true
	env.glow_enabled = true
	env.glow_intensity = 0.5
	env.glow_bloom = 0.02
	env.glow_hdr_threshold = 1.1
	var we := WorldEnvironment.new()
	we.environment = env
	stage.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, -38, 0)
	sun.light_energy = 1.0
	sun.light_color = Color(1.0, 0.94, 0.85)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 14.0
	stage.add_child(sun)


func _shoot(v: String, s: Array) -> void:
	var hidden: Array = s[3] + Array(str(opt.get("hide", "")).split(",", false))
	for mi: MeshInstance3D in cockpit.find_children("*", "MeshInstance3D", true, false):
		if not String(mi.name).begins_with("harness"):
			mi.visible = not String(mi.name) in hidden
	var sk := _skeleton()
	var i := sk.find_bone("hatch")
	sk.reset_bone_pose(i)
	KitePose.apply(sk, {"hatch": Vector3(-100.0 * float(opt.get("hatch", s[4])), 0, 0)})
	cam.fov = s[2]
	cam.position = s[0]
	cam.look_at(s[1])
	for k in 14:
		await get_tree().process_frame
	if opt.has("bench"):
		await _bench(int(opt["bench"]), v)
	await RenderingServer.frame_post_draw
	var path := "%s/%s%s.png" % [opt.get("out", "user://"), opt.get("name", ""), v]
	stage.get_texture().get_image().save_png(path)
	print("SHOT ", path, " prims=", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))


func _bench(frames: int, v: String) -> void:
	var rid := stage.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid, true)
	var t: Array[float] = []
	for i in frames + 30:
		await get_tree().process_frame
		if i >= 30:
			t.append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
	t.sort()
	print("SHOT BENCH %s gpu median %.3f ms, p95 %.3f ms" % [v, t[t.size() / 2], t[int(t.size() * 0.95)]])
