extends SceneTree
## Pose picture (needs a display):  godot --path game -s tests/shot_pose.gd -- out_dir
var n := 0
var mechs: Array = []
func _initialize() -> void:
	var f := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = Vector3(200, 1, 200)
	f.mesh = b
	f.position.y = -0.5
	root.add_child(f)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, -30, 0)
	root.add_child(sun)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.6, 0.7, 0.85)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.8, 0.8, 0.85)
	root.add_child(env)
	var cam := Camera3D.new()
	cam.current = true
	root.add_child(cam)
	cam.look_at_from_position(Vector3(2, 4.0, 19), Vector3(0, 2.3, 0))
	for i in 4:
		var m := Klinge.new()
		m.external_input = true
		root.add_child(m)
		m.set_physics_process(false)   # poses only; the floor here has no collision
		m.position = Vector3(-9 + i * 6, 0.0, 0)
		m.rotation.y = 0.0
		mechs.append(m)
	cam.make_current()   # the mechs bring their own camera
func _process(_d: float) -> bool:
	n += 1
	var states := [MechBody.State.GROUND, MechBody.State.GLIDE, MechBody.State.BOOST, MechBody.State.GROUND]
	var speeds := [12.0, 22.0, 40.0, 0.0]
	for i in mechs.size():
		var m: MechBody = mechs[i]
		m.position = Vector3(-9 + i * 6, 0.0, 0)   # the test floor has no collision
		m.state = states[i]
		m.model.set_process(false)
		m.model.animate(0.016, states[i], speeds[i], 0.0)
		if i == 3:
			m.model.set_attack(2, 0.32)
	if n == 119 or n == 3:
		for mm in mechs:
			print("P ", n, " ", mm.global_position, " mvis ", mm.model.is_visible_in_tree(), " sk ", mm.model.skeleton.get_bone_global_pose(mm.model.skeleton.find_bone("head")).origin)
	if n == 120:
		root.get_texture().get_image().save_png((OS.get_cmdline_user_args()[0]) + "/poses.png")
		quit()
	return false
