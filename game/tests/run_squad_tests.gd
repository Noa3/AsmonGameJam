extends SceneTree
## Headless checks for Sanaa (squad_a.glb), Dayo (squad_b.glb) and the hangar crew (crew_a.glb, crew_b.glb): bones, sockets, face, materials, poses, budget.
## godot --headless --path game -s tests/run_squad_tests.gd

const FILES := {"squad_a": "res://assets/models/characters/squad_a.glb", "squad_b": "res://assets/models/characters/squad_b.glb"}
const CREW := {"crew_a": "res://assets/models/characters/crew_a.glb", "crew_b": "res://assets/models/characters/crew_b.glb"}
const KEYS := ["blink", "smile", "angry", "surprised", "sad", "mouth_open", "blink_l", "blink_r", "mouth_a", "mouth_i", "mouth_u", "mouth_e", "mouth_o"]

var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, msg: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + msg)
	if not ok:
		failures += 1


func _run() -> void:
	var kite := KiteModel.create()
	root.add_child(kite)
	for file: String in ["kite", "captain", "mechanic", "squad_a", "squad_b", "crew_a", "crew_b"]:
		var person := KiteModel.create("res://assets/models/characters/%s.glb" % file)
		root.add_child(person)
		await process_frame
		_check(person.face_mesh != null, "%s: KiteModel finds the face, so the figure blinks" % file)
		person.queue_free()
	for id: String in FILES:
		var who := KiteModel.create(FILES[id])
		root.add_child(who)
		await process_frame
		var sk := who.skeleton
		var missing: Array[String] = []
		for i in kite.skeleton.get_bone_count():
			var n := kite.skeleton.get_bone_name(i)
			if n[0] == n[0].to_upper() and sk.find_bone(n) < 0:
				missing.append(n)
		_check(missing.is_empty(), "%s: has every humanoid bone of Kite %s" % [id, missing])
		var extra := ["cape_1", "cape_3", "cape_side_1", "cape_side_3", "socket_hand_l", "socket_hand_r"]
		if id == "squad_a":
			extra.append_array(["hair_tail_3", "skirt_front_l_1", "skirt_back_r_2"])
		for n: String in extra:
			_check(sk.find_bone(n) >= 0, "%s: bone %s" % [id, n])
		_check(sk.get_bone_name(sk.get_bone_parent(sk.find_bone("socket_hand_l"))) == "LeftHand", "%s: socket hangs on the hand" % id)

		_check(who.face_mesh != null and who.has_face_shapes(), "%s: KiteModel finds the face and its shapes" % id)
		for k: String in KEYS:
			_check(who.face_mesh.find_blend_shape_by_name(k) >= 0, "%s: shape key %s" % [id, k])
		who.driver.auto_blink = false
		who.set_expression(&"smile")
		for i in 40:
			who.driver._process(0.05)
		_check(who.face_mesh.get_blend_shape_value(who.face_mesh.find_blend_shape_by_name("smile")) > 0.8, "%s: face driver sets the smile" % id)

		var bare: Array[String] = []
		for mi: MeshInstance3D in who.model.find_children("*", "MeshInstance3D", true, false):
			for s in mi.mesh.get_surface_count():
				var m := mi.mesh.surface_get_material(s)
				if not (m is ShaderMaterial and m.resource_path.get_file().begins_with("toon_")):
					bare.append("%s/%d" % [mi.name, s])
		_check(bare.is_empty(), "%s: every surface has a toon material %s" % [id, bare])

		var poses := {"stand": SquadPoses.SANAA_STAND, "talk": SquadPoses.SANAA_TALK, "action": SquadPoses.SANAA_ACTION} if id == "squad_a" \
				else {"stand": SquadPoses.DAYO_STAND, "talk": SquadPoses.DAYO_TALK, "action": SquadPoses.DAYO_ACTION}
		for p: String in poses:
			SquadPoses.apply(sk, poses[p])
			_feet(sk, "%s %s" % [id, p], 0.006)
		who.relaxed()
		_feet(sk, "%s with KitePose.RELAXED" % id, 0.02)
		who.relaxed(false)
		print("SQUAD %s %d triangles, height %.3f m" % [id, who.triangle_count(), sk.get_bone_global_rest(sk.find_bone("Head")).origin.y])
		_check(who.triangle_count() <= 42000, "%s: at most 42000 triangles" % id)
		who.queue_free()
	for id: String in CREW:
		await _crew(id, kite)
	kite.queue_free()
	await process_frame
	print("FAILURES: %d" % failures)
	quit(1 if failures > 0 else 0)


## Background figures: no dialogue, two poses each, tools on the hand sockets that can be put away.
func _crew(id: String, kite: KiteModel) -> void:
	var who := KiteModel.create(CREW[id])
	root.add_child(who)
	await process_frame
	var sk := who.skeleton
	var missing: Array[String] = []
	for i in kite.skeleton.get_bone_count():
		var n := kite.skeleton.get_bone_name(i)
		if n[0] == n[0].to_upper() and sk.find_bone(n) < 0:
			missing.append(n)
	_check(missing.is_empty(), "%s: has every humanoid bone of Kite %s" % [id, missing])
	for n: String in ["skirt_front_l_1", "skirt_front_r_2", "skirt_back_l_1", "skirt_back_r_2", "socket_hand_l", "socket_hand_r"]:
		_check(sk.find_bone(n) >= 0, "%s: bone %s" % [id, n])
	for side: String in ["Left", "Right"]:
		_check(sk.get_bone_name(sk.get_bone_parent(sk.find_bone("socket_hand_" + side[0].to_lower()))) == side + "Hand", "%s: socket hangs on the %s hand" % [id, side])
	_check(who.face_mesh != null and who.has_face_shapes(), "%s: KiteModel finds the face and its shapes" % id)
	who.driver.auto_blink = false
	who.set_expression(&"smile")
	for i in 40:
		who.driver._process(0.05)
	_check(who.face_mesh.get_blend_shape_value(who.face_mesh.find_blend_shape_by_name("smile")) > 0.8, "%s: face driver sets the smile" % id)
	var bare: Array[String] = []
	var tools: Array[MeshInstance3D] = []
	for mi: MeshInstance3D in who.model.find_children("*", "MeshInstance3D", true, false):
		if String(mi.name) in CrewPoses.TOOLS:
			tools.append(mi)
		for s in mi.mesh.get_surface_count():
			var m := mi.mesh.surface_get_material(s)
			if not (m is ShaderMaterial and m.resource_path.get_file().begins_with("toon_")):
				bare.append("%s/%d" % [mi.name, s])
	_check(bare.is_empty(), "%s: every surface has a toon material %s" % [id, bare])
	_check(tools.size() == (2 if id == "crew_a" else 1), "%s: the things in the hands are meshes of their own" % id)
	var poses := {"stand": CrewPoses.MARSHALLER_STAND, "signal": CrewPoses.MARSHALLER_SIGNAL} if id == "crew_a" \
			else {"stand": CrewPoses.LINEHAND_STAND, "hook": CrewPoses.LINEHAND_HOOK}
	for p: String in poses:
		CrewPoses.apply(sk, poses[p])
		sk.force_update_all_bone_transforms()
		_feet(sk, "%s %s" % [id, p], 0.006)
	if id == "crew_b":                                       # both hands on the pole
		var r := sk.get_bone_global_pose(sk.find_bone("socket_hand_r"))
		var l := sk.get_bone_global_pose(sk.find_bone("socket_hand_l")).origin - r.origin
		var off := (l - r.basis.y.normalized() * l.dot(r.basis.y.normalized())).length()
		_check(off < 0.012, "crew_b hook: the left hand holds the pole (%.1f mm beside it)" % (off * 1000.0))
	CrewPoses.show_tools(sk, false)
	_check(tools.all(func(m: MeshInstance3D) -> bool: return not m.visible), "%s: tools can be put away" % id)
	CrewPoses.show_tools(sk, true)
	_check(tools.all(func(m: MeshInstance3D) -> bool: return m.visible), "%s: and taken up again" % id)
	who.relaxed()
	sk.force_update_all_bone_transforms()
	_feet(sk, "%s with KitePose.RELAXED" % id, 0.02)
	who.relaxed(false)
	print("CREW %s %d triangles, height %.3f m" % [id, who.triangle_count(), sk.get_bone_global_rest(sk.find_bone("Head")).origin.y])
	_check(who.triangle_count() <= 30000, "%s: at most 30000 triangles" % id)
	who.queue_free()


## The ball of each foot stays on the floor; a sole may only leave it where the heel is lifted.
func _feet(sk: Skeleton3D, what: String, slack: float) -> void:
	for side: String in ["Left", "Right"]:
		var i := sk.find_bone(side + "Toes")
		var d := sk.get_bone_global_pose(i).origin.y - sk.get_bone_global_rest(i).origin.y
		_check(absf(d) < slack, "%s: %s toes on the floor (%.1f mm)" % [what, side, d * 1000.0])
