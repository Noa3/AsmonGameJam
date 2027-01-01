extends SceneTree
## Boss models: godot --headless --path game -s tests/run_model_tests.gd

var failures := 0

func _initialize() -> void:
	MechInput.ensure_actions()
	_run.call_deferred()

func _check(ok: bool, msg: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + msg)
	if not ok:
		failures += 1

func _ticks(n: int) -> void:
	for i in n:
		await physics_frame

func _run() -> void:
	var f := StaticBody3D.new()
	var col := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(400, 2, 400)
	col.shape = box
	f.add_child(col)
	f.position.y = -1.0
	root.add_child(f)
	var mech := Klinge.new()
	mech.external_input = true
	root.add_child(mech)
	mech.global_position = Vector3(0, 0.1, 20)
	for cls in [IronPaladin, FoundryColossus, CrimsonClaw, BlueRapier]:
		var b: BossBase = cls.new()
		b.auto_start = false
		b.offer_reward = false
		b.mark_seen = false
		b.honor_save = false
		b.cinematic_scale = 0.05
		root.add_child(b)
		b.global_position = Vector3(0, 0.1, 0)
		await _ticks(3)
		var name := b.boss_name
		_check(b.model != null and b.model_skeleton != null, "%s uses its real model" % name)
		var missing: Array[String] = []
		for limb: StringName in b._limb_parts:
			for pn: String in b._limb_parts[limb]:
				if not b._parts.has(pn):
					missing.append(pn)
		_check(missing.is_empty(), "%s: every limb part exists in the file %s" % [name, missing])
		var bad_bones: Array[String] = []
		for limb: StringName in b._limb_bones:
			if b.model_skeleton.find_bone(String(b._limb_bones[limb])) < 0:
				bad_bones.append(String(b._limb_bones[limb]))
		_check(bad_bones.is_empty(), "%s: swing bones exist %s" % [name, bad_bones])
		# the tell lights the attacking limb and swings its bone
		b._set_state(BossBase.State.CHASE)
		b._cooldown = 99.0
		var defs := b._attack_defs(1)
		var arm_attack: Dictionary = {}
		for d in defs:
			if b._limb_bones.has(d["limb"]):
				arm_attack = d
				break
		if not arm_attack.is_empty():
			var limb: StringName = arm_attack["limb"]
			var bone := b.model_skeleton.find_bone(String(b._limb_bones[limb]))
			var rest := b.model_skeleton.get_bone_pose_rotation(bone)
			b.start_attack(arm_attack["id"])
			await _ticks(25)
			var first_part: String = b._limb_parts[limb][0]
			var tc: Color = (b._parts[first_part] as MeshInstance3D).get_instance_shader_parameter("tell_color")
			_check(tc.a > 0.2, "%s: tell lights %s (alpha %.2f)" % [name, first_part, tc.a])
			_check(b.model_skeleton.get_bone_pose_rotation(bone).angle_to(rest) > 0.2, "%s: arm bone swings during the tell" % name)
		# the model stands on the floor and has the boss's size
		var top := 0.0
		for i in b.model_skeleton.get_bone_count():
			var p := b.model_skeleton.to_global(b.model_skeleton.get_bone_global_rest(i).origin)
			top = maxf(top, p.y)
		_check(top > b.height_m * 0.7 and top < b.height_m * 1.4, "%s: model height %.1f m fits the boss (%.1f m)" % [name, top, b.height_m])
		# faces the game's forward (-Z)? the head/weapon side must be towards -Z of the boss
		b.queue_free()
		await _ticks(2)
	# colossus weak points and their broken parts
	var c := FoundryColossus.new()
	c.auto_start = false
	c.offer_reward = false
	root.add_child(c)
	c.global_position = Vector3(0, 0.1, 0)
	await _ticks(3)
	_check(c.weak_points.size() == 8, "Colossus model: 4 knees + 4 pipes are weak points (%d)" % c.weak_points.size())
	var w: Dictionary = c.weak_points[0]
	c._break_weak(w)
	var whole := c._parts[w["part"]] as MeshInstance3D
	var torn := c._parts[w["part"] + "_broken"] as MeshInstance3D
	_check(not whole.visible and torn.visible, "a burst weak point shows its broken model")
	c.queue_free()
	var p := IronPaladin.new()
	p.auto_start = false
	p.offer_reward = false
	root.add_child(p)
	await _ticks(3)
	p._on_phase_enter(2)
	_check(not (p._parts["shield_1_part"] as MeshInstance3D).visible and (p._parts["torso_broken"] as MeshInstance3D).visible, "Paladin phase 2: shield gone, torn armour shown")
	var visor := p._parts["head_broken"] as MeshInstance3D
	_check(visor.visible and (visor.get_instance_shader_parameter("tell_color") as Color).a > 0.3, "Paladin phase 2: the visor of the broken helm glows")
	p.queue_free()
	# armour sets of the player mechs: single parts can be swapped, missing files fall back to the standard part
	for cls: String in ["klinge", "falke", "bastion"]:
		var plain := MechModel.new()
		root.add_child(plain)
		_check(plain.build(cls) and plain.meshes.size() >= 9, "%s: eight parts and cape" % cls)
		var boilers := plain.meshes.keys().filter(func(s: String) -> bool: return s.ends_with("_boiler")).size()
		_check(boilers == (2 if cls == "bastion" else 0), "%s: %d boilers on the standard shoulders" % [cls, boilers])
		var odd := MechModel.new()
		root.add_child(odd)
		_check(odd.build(cls, "default", {"helm": "no_such_set"}) and (odd.meshes["helm"] as MeshInstance3D).mesh == (plain.meshes["helm"] as MeshInstance3D).mesh, "%s: a missing part falls back to the standard one" % cls)
		for variant: String in ["alt1", "alt2"]:
			if not ResourceLoader.exists("res://assets/parts/%s/helm/%s.glb" % [cls, variant]):
				continue
			var alt := MechModel.new()
			root.add_child(alt)
			_check(alt.build(cls, variant), "%s %s builds" % [cls, variant])
			for slot in MechModel.SLOTS:
				_check((alt.meshes[slot] as MeshInstance3D).mesh != (plain.meshes[slot] as MeshInstance3D).mesh, "%s %s: own %s" % [cls, variant, slot])
			_check(not alt.meshes.has("l_shoulder_boiler"), "%s %s: no copper boilers" % [cls, variant])
			alt.queue_free()
		# flight poses: the arms spread and never turn into the body
		var owner_body: MechBody = {"klinge": Klinge, "falke": Falke, "bastion": Bastion}[cls].new()
		owner_body.external_input = true
		root.add_child(owner_body)
		owner_body.set_physics_process(false)
		plain.body = owner_body
		plain.set_process(false)
		var span := {}
		for state: int in [MechBody.State.GROUND, MechBody.State.GLIDE, MechBody.State.HOVER]:
			for i in 90:
				plain.animate(0.016, state, 22.0 if state == MechBody.State.GLIDE else 0.0, 0.0)
			var l := plain.skeleton.get_bone_global_pose(plain.skeleton.find_bone("hand.L")).origin
			var r := plain.skeleton.get_bone_global_pose(plain.skeleton.find_bone("hand.R")).origin
			span[state] = l.x - r.x
		_check(span[MechBody.State.GLIDE] > span[MechBody.State.GROUND] * 1.15 and span[MechBody.State.HOVER] > span[MechBody.State.GROUND], "%s: arms spread in flight (stand %.1f m, glide %.1f m, hover %.1f m)" % [cls, span[MechBody.State.GROUND], span[MechBody.State.GLIDE], span[MechBody.State.HOVER]])
		# worn as suits: the trunk stays stiff, the lean is in the hips and the feet do not notice it
		var foot := {}
		for hips: bool in [false, true]:
			plain.lean_in_hips = hips
			for i in 90:
				plain.animate(0.016, MechBody.State.BOOST, 0.0, 0.0)
			foot[hips] = plain.skeleton.get_bone_global_pose(plain.skeleton.find_bone("foot.L")).origin
		var bent := (plain.skeleton.get_bone_global_pose(plain.skeleton.find_bone("spine_upper")).basis.get_rotation_quaternion() * plain.skeleton.get_bone_global_rest(plain.skeleton.find_bone("spine_upper")).basis.get_rotation_quaternion().inverse()).angle_to(
				plain.skeleton.get_bone_global_pose(plain.skeleton.find_bone("pelvis")).basis.get_rotation_quaternion() * plain.skeleton.get_bone_global_rest(plain.skeleton.find_bone("pelvis")).basis.get_rotation_quaternion().inverse())
		_check((foot[true] as Vector3).distance_to(foot[false]) < 0.002 and bent < 0.01, "%s: lean in the hips, feet stay (%.4f m), trunk stiff (%.4f rad)" % [cls, (foot[true] as Vector3).distance_to(foot[false]), bent])
		_check(plain.has_suit() == (cls == "klinge"), "%s: inside of the suit %s" % [cls, "fitted" if cls == "klinge" else "not built yet"])
		if plain.has_suit():
			_check(not plain.inner.visible, "the inside is hidden while the suit is closed")
			plain.set_suit_open(1.0)
			var leaf := plain.skeleton.find_bone("chest_door_L")
			_check(plain.inner.visible and plain.skeleton.get_bone_pose_rotation(leaf).angle_to(plain.skeleton.get_bone_rest(leaf).basis.get_rotation_quaternion()) > 1.5, "the suit opens: inside visible, chest door turned")
			var pilot := KiteModel.create()
			root.add_child(pilot)
			KlingeSuit.place_kite(pilot, plain)
			_check(pilot.position.y > 2.5 and pilot.position.y < 2.9, "Kite stands in the hips of the suit (%.2f m)" % pilot.position.y)
			_check(_hair_before_face(pilot) == 0, "no blown lock of her hair goes through the face in the suit (%d points)" % _hair_before_face(pilot))
			pilot.queue_free()
			plain.set_suit_open(0.0)
			_check(not plain.inner.visible and plain.skeleton.get_bone_pose_rotation(leaf).angle_to(plain.skeleton.get_bone_rest(leaf).basis.get_rotation_quaternion()) < 0.001, "the suit closes again")
			_check(not odd.meshes.has("suit_inner") and MechModel.SLOTS.size() == 8, "eight slots stay eight")
		owner_body.queue_free()
		plain.queue_free()
		odd.queue_free()
	# Aether core: real model, chained drum, claws break with the armour points, 24 shards
	var k := AetherCore.new()
	k.auto_start = false
	k.offer_reward = false
	k.mark_seen = false
	k.honor_save = false
	k.cinematic_scale = 0.05
	root.add_child(k)
	await _ticks(3)
	_check(k.rig != null and k.model_skeleton != null, "Aether core uses its real model")
	if k.rig != null:
		var yaw := k._visual.global_rotation.y
		k._set_state(BossBase.State.CHASE)
		k._cooldown = 99.0
		k.ap = int(k.max_ap * 0.5)   # AetherCoreRig.break_at: 0.85, 0.70, 0.55
		await _ticks(30)
		_check(absf(angle_difference(k._visual.global_rotation.y, yaw)) < 0.001, "the drum of the core does not turn")
		_check(k.rig.broken.count(true) == 3, "three claws are torn off at half armour (%d)" % k.rig.broken.count(true))
		var shards := k.rig.burst()
		_check(shards.size() == 24, "the crystal bursts into 24 shards")
		for s in shards:
			s.free()
	k.queue_free()
	# regular enemies: near and far mesh on one skeleton, individual look
	for elite: bool in [false, true]:
		for i in (1 if elite else 4):
			var mob := Node3D.new()
			root.add_child(mob)
			_check(EnemyModels.attach(mob, elite, i), "soldier %d (elite %s) gets a model" % [i, elite])
			var meshes := mob.find_children("*", "MeshInstance3D", true, false)
			var near := meshes[0] as MeshInstance3D
			var far := mob.find_child("Far", true, false) as MeshInstance3D
			_check(far != null and far.get_node_or_null(far.skeleton) is Skeleton3D and far.get_node(far.skeleton) == near.get_node(near.skeleton), "its far version hangs on the same skeleton")
			if far != null:
				_check(near.visibility_range_end == far.visibility_range_begin and far.visibility_range_begin > 0.0, "near and far version take turns")
				_check(far.get_instance_shader_parameter("variant") == near.get_instance_shader_parameter("variant") and near.get_instance_shader_parameter("variant") != null, "both show the same variant")
			mob.queue_free()
	await _ticks(2)
	print("--- %d failure(s)" % failures)
	quit(1 if failures > 0 else 0)


## Points of the blown locks (bones hair_sweep_*) in the box before Kite's face, skinned like the engine does it.
func _hair_before_face(kite: KiteModel) -> int:
	var sk := kite.skeleton
	sk.force_update_all_bone_transforms()
	var head := sk.find_bone("Head")
	var to_rest := sk.get_bone_global_rest(head) * sk.get_bone_global_pose(head).affine_inverse()
	var hair := sk.find_child("kite_hair", true, false) as MeshInstance3D
	var bones: Array[int] = []
	var moves: Array[Transform3D] = []
	for i in hair.skin.get_bind_count():
		var b := sk.find_bone(hair.skin.get_bind_name(i)) if hair.skin.get_bind_name(i) != &"" else hair.skin.get_bind_bone(i)
		bones.append(b)
		moves.append(to_rest * sk.get_bone_global_pose(b) * hair.skin.get_bind_pose(i))
	var n := 0
	for s in hair.mesh.get_surface_count():
		var a := hair.mesh.surface_get_arrays(s)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var per := (a[Mesh.ARRAY_BONES] as PackedInt32Array).size() / v.size()
		for i in v.size():
			var p := Vector3.ZERO
			var blown := 0.0
			for j in per:
				var w: float = a[Mesh.ARRAY_WEIGHTS][i * per + j]
				if w > 0.0:
					var bind: int = a[Mesh.ARRAY_BONES][i * per + j]
					p += moves[bind] * v[i] * w
					if sk.get_bone_name(bones[bind]).begins_with("hair_sweep"):
						blown += w
			if blown > 0.02 and p.z > 0.0 and absf(p.x) < 0.075 and p.y > 1.40 and p.y < 1.70:
				n += 1
	return n
