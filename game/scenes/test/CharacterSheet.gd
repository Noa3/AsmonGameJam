extends Node3D
## Pictures of people for concept sheets: several figures in solved poses, one engine run, many pictures.
##
## SCENE=res://scenes/test/CharacterSheet.tscn tools/review_surfaces.sh job=/abs/job.json
## The job is written by blender/characters/npc_sheets.py:
##   figures: [{id, file (absolute .glb or res://), pose: {turns: {bone: [x, y, z, w]}, shift: [x, y, z]} or "relaxed"}]
##   shots:   [{path, size: [w, h], show: [{id, x, z, yaw, keys: {shape: value}, pose: as above, hide: [mesh names]}], black: bool, sun: degrees,
##              lamp: [x, y, z] (only this warm lamp, no sun), shade: true (the sun is covered by something large, as below a mech),
##              frame: [centre x, centre y, height in metres]  or  head: id, height: metres, yaw: degrees}]
## Figures are loaded at run time, so studies never have to be imported into the project.

const FOV := 12.0

var stage: SubViewport
var cam := Camera3D.new()
var sun := DirectionalLight3D.new()
var floor_mi := MeshInstance3D.new()
var wall := MeshInstance3D.new()
var figures := {}
var fill := DirectionalLight3D.new()
var lamp := OmniLight3D.new()
var cover := MeshInstance3D.new()


func _ready() -> void:
	var job := {}
	for a in OS.get_cmdline_user_args():
		if a.begins_with("job="):
			job = JSON.parse_string(FileAccess.get_file_as_string(a.trim_prefix("job=")))
	stage = SubViewport.new()
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	stage.own_world_3d = true
	stage.msaa_3d = Viewport.MSAA_4X
	add_child(stage)
	_stage()
	if not SurfaceLibrary.is_ready:
		await SurfaceLibrary.ready_to_use
	for f: Dictionary in job["figures"]:
		_load(f)
	for s: Dictionary in job["shots"]:
		await _shoot(s)
	get_tree().quit()


func _load(f: Dictionary) -> void:
	var n: Node3D
	if String(f["file"]).begins_with("res://"):
		n = (load(f["file"]) as PackedScene).instantiate()
	else:
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		if doc.append_from_file(f["file"], state) != OK:
			print("SHOT cannot read ", f["file"])
			return
		n = doc.generate_scene(state)
		for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
			for i in mi.mesh.get_surface_count():
				var m := mi.mesh.surface_get_material(i)
				var path := "res://assets/materials/%s.tres" % ("" if m == null else m.resource_name.get_slice(".", 0))
				if ResourceLoader.exists(path):
					mi.mesh.surface_set_material(i, load(path))
				else:
					print("SHOT no material ", path)
	stage.add_child(n)
	for sk: Skeleton3D in n.find_children("*", "Skeleton3D", true, false):
		if f.get("pose") is String:
			KitePose.apply_relaxed(sk)
		elif f.has("pose"):
			_pose(sk, f["pose"])
	figures[f["id"]] = n


## Same meaning as KitePose: turns about the model axes, carried by the parent; here as quaternions.
func _pose(sk: Skeleton3D, p: Dictionary) -> void:
	sk.reset_bone_poses()
	for i in sk.get_bone_count():
		var n := sk.get_bone_name(i)
		if not p["turns"].has(n):
			continue
		var t: Array = p["turns"][n]
		var q := Quaternion(t[0], t[1], t[2], t[3]).normalized()
		var g := sk.get_bone_global_rest(i).basis.get_rotation_quaternion()
		sk.set_bone_pose_rotation(i, sk.get_bone_pose_rotation(i) * (g.inverse() * q * g))
	var hips := sk.find_bone("Hips")
	var turn := sk.get_bone_global_rest(sk.get_bone_parent(hips)).basis
	sk.set_bone_pose_position(hips, sk.get_bone_rest(hips).origin + turn.inverse() * Vector3(p["shift"][0], p["shift"][1], p["shift"][2]))


func _shoot(s: Dictionary) -> void:
	stage.size = Vector2i(int(s["size"][0]), int(s["size"][1]))
	sun.rotation_degrees.y = float(s.get("sun", -38.0))
	sun.visible = not s.has("lamp")
	fill.visible = sun.visible
	lamp.visible = s.has("lamp")
	if s.has("lamp"):
		lamp.position = Vector3(s["lamp"][0], s["lamp"][1], s["lamp"][2])
	cover.visible = s.get("shade", false)
	cover.position = sun.basis.z * 4.5 + Vector3(0, 1.4, 0)
	var black: bool = s.get("black", false)
	floor_mi.visible = not black
	(wall.material_override as StandardMaterial3D).albedo_color = Color.WHITE if black else Color(0.93, 0.92, 0.89)
	for id in figures:
		figures[id].visible = false
	var ink := StandardMaterial3D.new()
	ink.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ink.albedo_color = Color.BLACK
	for row: Dictionary in s["show"]:
		if not figures.has(row["id"]):
			continue
		var n: Node3D = figures[row["id"]]
		n.visible = true
		if row.has("pose"):                                 # another pose than the one the figure was loaded with
			for sk: Skeleton3D in n.find_children("*", "Skeleton3D", true, false):
				if row["pose"] is String:
					KitePose.apply_relaxed(sk)
				else:
					_pose(sk, row["pose"])
		n.position = Vector3(float(row.get("x", 0.0)), 0.0, float(row.get("z", 0.0)))
		n.rotation_degrees.y = float(row.get("yaw", 0.0))
		for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
			mi.material_override = ink if black else null
			mi.visible = not String(mi.name) in row.get("hide", [])      # hide: names of meshes, such as a tool in the hand
			for k in mi.get_blend_shape_count():
				mi.set_blend_shape_value(k, 0.0)
			for key: String in row.get("keys", {}):
				var i := mi.find_blend_shape_by_name(key)
				if i >= 0:
					mi.set_blend_shape_value(i, float(row["keys"][key]))
	await get_tree().process_frame
	var at := Vector3.ZERO
	var height := 1.0
	var yaw := 0.0
	var pitch := float(s.get("pitch", 2.5))
	if s.has("head"):
		var sk: Skeleton3D = figures[s["head"]].find_children("*", "Skeleton3D", true, false)[0]
		var g := sk.global_transform * sk.get_bone_global_pose(sk.find_bone("Head"))
		at = g.origin + Vector3(0.0, float(s.get("up", 0.09)), 0.0)
		height = float(s.get("height", 0.5))
		yaw = deg_to_rad(float(s.get("yaw", 0.0)))
	else:
		at = Vector3(s["frame"][0], s["frame"][1], 0.0)
		height = s["frame"][2]
		yaw = deg_to_rad(float(s.get("yaw", 0.0)))
	pitch = deg_to_rad(pitch)
	var dist := height * 0.5 / tan(deg_to_rad(FOV * 0.5))
	cam.position = at + Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)) * dist
	cam.look_at(at)
	cam.far = dist + 60.0
	sun.directional_shadow_max_distance = dist + 4.0    # one sharp map for the figures, otherwise its stairs show on round cloth
	wall.global_transform = cam.global_transform.translated_local(Vector3(0, 0, -dist - 30.0))
	for i in 8:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	stage.get_texture().get_image().save_png(s["path"])
	print("SHOT ", s["path"])


func _stage() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	var sky := ShaderMaterial.new()
	sky.shader = load("res://assets/shaders/review_sky.gdshader")
	env.sky.sky_material = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.9
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.ssao_enabled = true
	env.glow_enabled = false
	var we := WorldEnvironment.new()
	we.environment = env
	stage.add_child(we)
	# the light of ModelReview, so that the figures can be compared with its pictures
	sun.rotation_degrees = Vector3(-42, -38, 0)
	sun.light_energy = 1.9
	sun.light_color = Color(1.0, 0.94, 0.85)
	sun.shadow_enabled = true
	sun.shadow_bias = 0.06
	sun.shadow_normal_bias = 3.0
	sun.shadow_blur = 0.0                                # the toon step turns a soft border into grain
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	RenderingServer.directional_shadow_atlas_set_size(8192, false)
	stage.add_child(sun)
	fill.rotation_degrees = Vector3(-28, 150, 0)
	fill.light_energy = 0.5
	fill.light_color = Color(0.93, 0.95, 1.0)
	stage.add_child(fill)
	lamp.light_color = Color(1.0, 0.68, 0.38)            # the lamp of the cockpit
	lamp.light_energy = 2.4
	lamp.omni_range = 3.4
	lamp.shadow_enabled = true
	lamp.visible = false
	stage.add_child(lamp)
	var slab := BoxMesh.new()
	slab.size = Vector3(4, 4, 4)
	cover.mesh = slab
	cover.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	cover.visible = false
	stage.add_child(cover)
	var pm := PlaneMesh.new()
	pm.size = Vector2(60, 60)
	floor_mi.mesh = pm
	var fm := StandardMaterial3D.new()
	fm.albedo_color = Color(0.62, 0.61, 0.58)
	fm.roughness = 1.0
	fm.metallic_specular = 0.1
	floor_mi.material_override = fm
	stage.add_child(floor_mi)
	var qm := QuadMesh.new()
	qm.size = Vector2(200, 200)
	wall.mesh = qm
	var wm := StandardMaterial3D.new()
	wm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	wall.material_override = wm
	wall.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	stage.add_child(wall)
	cam.fov = FOV
	stage.add_child(cam)
	cam.make_current()
