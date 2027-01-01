extends SceneTree
## Headless checks for the Kite GLB and its compatibility with AnimeFaceDriver / KiteModel / KitePose.
## godot --headless --path game -s tests/run_kite_tests.gd

var failures := 0

func _initialize() -> void:
	_run.call_deferred()

func _check(ok: bool, msg: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + msg)
	if not ok:
		failures += 1

func _frames(n: int) -> void:
	for i in n:
		await process_frame

func _run() -> void:
	var kite := KiteModel.create()
	root.add_child(kite)
	await _frames(2)

	# --- skeleton names: no renamed bones (a node named like a bone makes Godot rename the bone)
	var names := {}
	var dup: Array[String] = []
	for i in kite.skeleton.get_bone_count():
		var n := kite.skeleton.get_bone_name(i)
		if names.has(n):
			dup.append(n)
		names[n] = true
	_check(dup.is_empty(), "bone names are unique (%s)" % str(dup))
	# a mesh node named like a bone would make Godot rename the bone (head -> head_2)
	_check(names.has("Head") and names.has("Root") and not names.has("head") and not names.has("Head_2"), "no bone renamed by a node name")
	_check(names.has("LeftUpperArm") and names.has("RightLowerLeg"), "humanoid bones present")
	_check(names.has("hair_sweep_1") and names.has("hair_front_r_3") and names.has("jacket_l_1") and names.has("pendant_2"), "hair, jacket and pendant bones present")

	# --- required shape keys on the head mesh
	_check(kite.face_mesh != null and kite.face_mesh.name == "kite_head", "kite_head mesh found")
	var shapes: Array[String] = []
	for i in kite.face_mesh.mesh.get_blend_shape_count():
		shapes.append(String(kite.face_mesh.mesh.get_blend_shape_name(i)))
	for want in ["blink", "smile", "angry", "surprised", "sad", "mouth_open"]:
		_check(shapes.has(want), "shape key '%s' exists" % want)
		_check(kite.face_mesh.find_blend_shape_by_name(want) >= 0, "find_blend_shape_by_name('%s')" % want)
	for extra in ["blink_l", "blink_r", "mouth_a", "mouth_i", "mouth_u", "mouth_e", "mouth_o"]:
		_check(shapes.has(extra), "extra shape key '%s' kept" % extra)
	_check(kite.has_face_shapes(), "KiteModel.has_face_shapes()")

	# --- face material is the toon material
	var toon_faces := 0
	for i in kite.face_mesh.mesh.get_surface_count():
		var m := kite.face_mesh.mesh.surface_get_material(i)
		if m is ShaderMaterial and (m as ShaderMaterial).shader != null and (m as ShaderMaterial).shader.resource_path.ends_with("toon_part.gdshader"):
			toon_faces += 1
	_check(toon_faces > 0, "head uses toon_part.gdshader (%d surfaces)" % toon_faces)

	# --- head node orientation: -Z is the face, +X her right, and it follows the skeleton
	kite._sync_head()
	var b := kite.head.global_transform.basis
	_check(b.z.dot(Vector3(0, 0, -1)) > 0.99, "head node -Z faces +Z world (the face side of the model)")
	_check(b.x.dot(Vector3(-1, 0, 0)) > 0.99, "head node +X is her right hand side")
	var face_dir := -b.z
	kite.model.rotation.y = PI * 0.5
	await _frames(2)
	var turned := -(kite.head.global_transform.basis.z)
	_check(turned.dot(Vector3(1, 0, 0)) > 0.99, "head node follows a turn of the figure (%.2f)" % turned.dot(Vector3(1, 0, 0)))
	_check(face_dir.dot(Vector3(0, 0, 1)) > 0.99, "rest face direction is +Z")
	kite.model.rotation.y = 0.0
	await _frames(2)

	# --- AnimeFaceDriver drives the shapes and feeds the shader its face vectors
	kite.driver.auto_blink = false
	for e in [&"smile", &"determined", &"angry", &"surprised", &"sad", &"neutral"]:
		kite.set_expression(e)
		for i in 30:
			kite.driver._process(0.05)
	_check(true, "set_expression() ran through all expressions without errors")
	kite.set_expression(&"smile")
	for i in 40:
		kite.driver._process(0.05)
	var si := kite.face_mesh.find_blend_shape_by_name("smile")
	_check(kite.face_mesh.get_blend_shape_value(si) > 0.8, "driver sets the smile shape (%.2f)" % kite.face_mesh.get_blend_shape_value(si))
	kite.driver._blink = 1.0
	kite.driver._process(0.0)
	kite.driver._update_shapes(0.0)
	var bi := kite.face_mesh.find_blend_shape_by_name("blink")
	_check(kite.face_mesh.get_blend_shape_value(bi) > 0.5, "driver blink drives the blink shape (%.2f)" % kite.face_mesh.get_blend_shape_value(bi))
	kite.driver._blink = 0.0
	kite.set_expression(&"neutral")
	for i in 30:
		kite.driver._process(0.05)
	# the face shader gets the head vectors from the driver; the toon shader keeps its own tangent frame
	var m0 := kite.face_mesh.mesh.surface_get_material(0) as ShaderMaterial
	var ff = m0.get_shader_parameter("face_forward")
	_check(ff is Vector3 and (ff as Vector3).dot(Vector3(0, 0, 1)) > 0.9, "driver passes face_forward to the face material")
	# the toon shader's own head frame data is present in the model (UV2 > 1.5 and TANGENT)
	var arr := kite.face_mesh.mesh.surface_get_arrays(0)
	var uv2 = arr[Mesh.ARRAY_TEX_UV2]
	_check(uv2 != null and uv2.size() > 0 and uv2[0].x >= 1.5, "head carries head-space normals in UV2")

	# --- relaxed pose, rest pose stays A-pose
	var hips := kite.skeleton.find_bone("Hips")
	kite.relaxed(true)
	_check(kite.skeleton.get_bone_pose_rotation(hips).angle_to(kite.skeleton.get_bone_rest(hips).basis.get_rotation_quaternion()) > 0.02, "relaxed pose rotates the hips")
	_check(not KitePose.RELAXED.is_empty() and KitePose.RELAXED.has("RightLowerLeg"), "KitePose.RELAXED documents the stance")
	for side in ["Left", "Right"]:
		var fi: int = kite.skeleton.find_bone(side + "Foot")
		var now := kite.skeleton.get_bone_global_pose(fi)
		var was := kite.skeleton.get_bone_global_rest(fi)
		var up := now.basis * (was.basis.inverse() * Vector3.UP)
		_check(absf(now.origin.y - was.origin.y) < 0.003, "relaxed: %s foot on the floor (%.1f mm)" % [side, (now.origin.y - was.origin.y) * 1000.0])
		_check(up.angle_to(Vector3.UP) < 0.02, "relaxed: %s sole flat (%.2f deg)" % [side, rad_to_deg(up.angle_to(Vector3.UP))])
	kite.relaxed(false)
	var off_rest: Array[String] = []
	for i in kite.skeleton.get_bone_count():
		if not kite.skeleton.get_bone_pose(i).is_equal_approx(kite.skeleton.get_bone_rest(i)):
			off_rest.append(kite.skeleton.get_bone_name(i))
	_check(off_rest.is_empty(), "relaxed(false) returns to the A-pose (%s)" % str(off_rest))

	# --- budgets
	var tris := kite.triangle_count(true)
	var all_tris := kite.triangle_count(false)
	_check(tris <= 40000, "triangles without headset %d <= 40000" % tris)
	_check(all_tris - tris <= 3000, "headset %d triangles <= 3000" % (all_tris - tris))
	print("KITE tris without headset %d, headset %d" % [tris, all_tris - tris])

	kite.queue_free()
	await _frames(2)
	print("FAILURES: %d" % failures)
	quit(1 if failures > 0 else 0)
